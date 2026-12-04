"""Translation. translate_lines() takes a list of lines and returns the same number of
translated lines, in order.

Providers:
  google      - free Google Translate, no key. Fine, sometimes stiff.
  gemini      - Google Gemini, free key at aistudio.google.com/apikey. Natural, follows the glossary.
                (default: the newest free Flash model, falling back to Flash-Lite)
  groq        - Groq's hosted Llama models, free key at console.groq.com.
  openai      - OpenAI (paid key).
  deepseek    - DeepSeek (cheap key).
  openrouter  - OpenRouter (one key, many models, some free).
  custom      - any OpenAI-compatible /chat/completions endpoint (base_url + key + model),
                including a local Ollama: base_url http://localhost:11434/v1
  deepl       - DeepL (free key with 500K characters a month; fewer languages).
"""
import hashlib
import json
import os
import re
import time

from .util import CJK, Fatal, clean_text, http_error, log_nothing, with_retries

OPENAI_PRESETS = {
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "openai": ("https://api.openai.com/v1", "gpt-5.6-luna"),
    "deepseek": ("https://api.deepseek.com", "deepseek-v4-flash"),
    "openrouter": ("https://openrouter.ai/api/v1", "deepseek/deepseek-v4-flash:free"),
    "custom": (None, None),
}

CLEAN_RULE = ("Keep it family-friendly for TikTok and YouTube: tone anything sexual, crude or "
              "suggestive down to something innocent (a hug or a kiss at most), and soften graphic "
              "violence, without changing what happens in the story.")


# ----------------------------------------------------------------- glossary

def parse_glossary(text):
    """'Lin Xiaoxi=Lucy' pairs, one per line or separated by ';'. Returns [(from, to)]."""
    pairs = []
    for part in re.split(r"[;\n]", text or ""):
        if "=" in part:
            a, b = (x.strip() for x in part.split("=", 1))
            if a and b:
                pairs.append((a, b))
    return sorted(pairs, key=lambda p: -len(p[0]))   # longest first: "Lin Xiaoxi" before "Xiaoxi"


def apply_after(t, pairs):
    """Swap names in the translated text (only the non-CJK entries)."""
    for a, b in pairs:
        if not CJK.search(a):
            t = re.sub(r"\b" + re.escape(a) + r"\b", b, t, flags=re.I)
    return t


# ----------------------------------------------------------- free Google

def google_free(text, sl, tl):
    import requests
    r = requests.get("https://translate.googleapis.com/translate_a/single",
                     params={"client": "gtx", "sl": sl or "auto", "tl": tl, "dt": "t", "q": text},
                     timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Google Translate error {r.status_code}")
    data = r.json()
    return "".join(seg[0] for seg in data[0] if seg and seg[0])


def _google_block(lines, sl, tl, cancel, log, pause=1.0):
    """Translate lines joined by newlines; if Google merges lines, split in half and retry."""
    out = with_retries("translation", lambda: google_free("\n".join(lines), sl, tl),
                       cancel, log, waits=(0, 20, 60, 120, 300))
    if out is None:
        return None
    parts = [p.strip() for p in out.split("\n")]
    while parts and not parts[-1]:
        parts.pop()
    if len(parts) == len(lines):
        return parts
    if len(lines) == 1:
        return [" ".join(parts)]
    time.sleep(pause)
    half = len(lines) // 2
    a = _google_block(lines[:half], sl, tl, cancel, log, pause)
    b = _google_block(lines[half:], sl, tl, cancel, log, pause) if a is not None else None
    return None if b is None else a + b


# ------------------------------------------------------------------ AI models

def _prompt(lines, src, tgt, pairs, clean, context):
    names = "; ".join(f"{a} = {b}" for a, b in pairs) or "none"
    rules = [
        f"Return ONLY a JSON array of exactly {len(lines)} strings: one translation per input line, same order.",
        "Never merge, split, skip or add lines.",
        f"Write natural, spoken {tgt} that sounds good read aloud by a narrator, about as long as the original.",
        f"Use these names exactly as given: {names}.",
        "Do not use em dashes or en dashes.",
    ]
    if clean:
        rules.append(CLEAN_RULE)
    ctx = ("\nThe story just before these lines (for context only, do not translate):\n" + context
           if context else "")
    body = "\n".join(f"{i}. {t}" for i, t in enumerate(lines, 1))
    return (f"Translate these {len(lines)} video subtitle lines from {src or 'the original language'} "
            f"to {tgt}.\nRules:\n- " + "\n- ".join(rules) + ctx + f"\n\nLines:\n{body}")


SYSTEM = "You translate video subtitles for voice-over dubs. You always answer with a JSON array of strings."


def _json_list(text, n):
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    a, b = t.find("["), t.rfind("]")
    if a < 0 or b < a:
        raise ValueError("no JSON array in the answer")
    arr = json.loads(t[a:b + 1])
    if not isinstance(arr, list) or len(arr) != n:
        raise ValueError(f"expected {n} lines, got {len(arr) if isinstance(arr, list) else 'none'}")
    return [str(x).strip() for x in arr]


GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]   # free-tier models, best first


def _gemini_call(prompt, key, model):
    import requests
    cfg = {"temperature": 0.3, "responseMimeType": "application/json"}
    if model.startswith("gemini-2.5-flash"):
        cfg["thinkingConfig"] = {"thinkingBudget": 0}
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      params={"key": key}, timeout=180,
                      json={"systemInstruction": {"parts": [{"text": SYSTEM}]},
                            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                            "generationConfig": cfg})
    if r.status_code == 429:
        raise RuntimeError(f"Gemini free limit reached for {model} for the moment")
    if r.status_code != 200:
        http_error("Gemini", r)
    c = (r.json().get("candidates") or [{}])[0]
    parts = (c.get("content") or {}).get("parts") or []
    if not parts:
        raise ValueError(f"Gemini gave no text (finish reason {c.get('finishReason')})")
    return parts[0].get("text", "")


def gemini(prompt, key, model=None, **_):
    """Uses the model you set, or the best free model that answers (Google retires models often)."""
    if not key:
        raise Fatal("Gemini needs a key (free at aistudio.google.com/apikey).")
    if model:
        return _gemini_call(prompt, key, model)
    last = None
    for m in GEMINI_MODELS:
        try:
            return _gemini_call(prompt, key, m)
        except Fatal as e:
            msg = str(e).lower()
            if "api key" in msg or "permission" in msg or "403" in msg or "401" in msg:
                raise                                  # a key problem: another model won't help
            last = e                                   # model not found / retired: try the next
        except RuntimeError as e:                      # this model's free limit is used up
            last = e
    raise RuntimeError(str(last))


def chat(prompt, key, model=None, base_url=None, service="AI translator", **_):
    import requests
    if not key and not (base_url and ("localhost" in base_url or "127.0.0.1" in base_url)):
        raise Fatal(f"{service} needs an API key.")
    if not base_url or not model:
        raise Fatal(f"{service} needs a base URL and a model name.")
    body = {"model": model, "temperature": 0.3,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {key or 'none'}"}
    r = requests.post(url, timeout=300, headers=headers, json=body)
    if r.status_code == 400 and "temperature" in r.text:       # newer reasoning models only allow the default
        body.pop("temperature")
        r = requests.post(url, timeout=300, headers=headers, json=body)
    if r.status_code == 429:
        raise RuntimeError(f"{service} rate limit reached for the moment")
    if r.status_code != 200:
        http_error(service, r)
    text = r.json()["choices"][0]["message"].get("content") or ""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()    # some models show their thinking


# ------------------------------------------------------------------- DeepL

DEEPL_TARGETS = {"en": "EN-US", "pt": "PT-BR", "zh-CN": "ZH-HANS", "es": "ES", "fr": "FR",
                 "de": "DE", "it": "IT", "ja": "JA", "ko": "KO", "ru": "RU", "tr": "TR",
                 "id": "ID", "ar": "AR"}


def deepl(lines, tl, key):
    import requests
    if not key:
        raise Fatal("DeepL needs a key.")
    target = DEEPL_TARGETS.get(tl)
    if not target:
        raise Fatal("DeepL doesn't support that target language. Pick Google or Gemini instead.")
    host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
    r = requests.post(f"https://{host}/v2/translate", timeout=120,
                      headers={"Authorization": f"DeepL-Auth-Key {key}"},
                      json={"text": lines, "target_lang": target})
    if r.status_code != 200:
        http_error("DeepL", r)
    return [t["text"] for t in r.json()["translations"]]


# --------------------------------------------------------------------- main

def translate_lines(texts, src_name, tgt_name, sl, tl, provider="google", key=None, model=None,
                    base_url=None, glossary="", clean=False, cache_path=None, cancel=None,
                    log=log_nothing):
    """texts: source lines. src_name/tgt_name: language names for AI prompts.
    sl/tl: language codes for Google/DeepL. Returns a list of the same length, or None if cancelled."""
    pairs = parse_glossary(glossary)
    pre = [(a, b) for a, b in pairs if CJK.search(a)]

    def prep(t):                                       # source-language names swapped before Google
        for a, b in pre:
            t = t.replace(a, f" {b} ")
        return re.sub(r"\s+", " ", t).strip()

    ai = provider == "gemini" or provider in OPENAI_PRESETS
    src = list(texts) if ai else [prep(t) for t in texts]
    tag = f"{provider}|{model}|{base_url}|{sl}|{tl}|{glossary}|{clean}"
    keys = [hashlib.sha1(f"{tag}|{t}".encode("utf-8")).hexdigest()[:16] for t in src]
    cache = {}
    if cache_path and os.path.isfile(cache_path):
        try:
            cache = json.load(open(cache_path, encoding="utf-8"))
        except Exception:                              # noqa: BLE001
            cache = {}

    def save():
        if cache_path:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False)

    todo = [i for i, k in enumerate(keys) if k not in cache]
    size = 40 if ai else 30
    budget = 6000 if ai else 800
    chunks, cur, n = [], [], 0
    for i in todo:
        if cur and (n + len(src[i]) > budget or len(cur) >= size):
            chunks.append(cur)
            cur, n = [], 0
        cur.append(i)
        n += len(src[i]) + 1
    if cur:
        chunks.append(cur)

    if ai:
        base, default_model = OPENAI_PRESETS.get(provider, (None, None))
        base = base_url or base
        mdl = model or default_model
        call = (lambda p: gemini(p, key, model)) if provider == "gemini" else \
               (lambda p: chat(p, key, mdl, base, service=provider.capitalize()))

    done = len(texts) - len(todo)
    for ch in chunks:
        lines = [src[i] for i in ch]
        parts = None
        if provider == "deepl":
            parts = with_retries("DeepL", lambda: deepl(lines, tl, key), cancel, log)
        elif ai:
            prev = [cache[keys[j]] for j in range(max(0, ch[0] - 3), ch[0]) if keys[j] in cache]

            def attempt(ls=lines, ctx="\n".join(prev)):
                return _json_list(call(_prompt(ls, src_name, tgt_name, pairs, clean, ctx)), len(ls))
            try:
                parts = with_retries("AI translation", attempt, cancel, log, waits=(0, 10, 30, 60))
            except Fatal:
                raise
            except RuntimeError as e:                  # keeps failing: free Google for this bit
                log(f"AI translation gave up on lines {ch[0] + 1}-{ch[-1] + 1} ({e}), using Google for those")
                parts = _google_block([prep(t) for t in lines], sl, tl, cancel, log)
        else:
            parts = _google_block(lines, sl, tl, cancel, log)
        if parts is None:
            return None
        for i, p in zip(ch, parts):
            cache[keys[i]] = p
        save()
        done += len(ch)
        log(f"translated {done}/{len(texts)}", progress=done / max(1, len(texts)))
        if not ai and provider != "deepl":
            time.sleep(1.0)                            # the free one blocks if hammered
    return [clean_text(apply_after(cache.get(k, ""), pairs)) for k in keys]
