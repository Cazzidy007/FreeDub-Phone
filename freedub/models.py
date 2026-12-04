"""Model choices for each service, plus live lists from the provider.

CATALOG[(kind, provider)] = [(model_id, short note), ...]; the first one is the default.
kind is "asr" (speech to text) or "translator". Providers retire models often, so
fetch_models() can pull the current list with your key.
"""

CATALOG = {
    # ------------------------------------------------------------ speech to text
    ("asr", "whisper"): [
        ("", "Automatic: large-v3-turbo with an NVIDIA card, small without"),
        ("small", "Fast, fine for clear speech"),
        ("medium", "Slower, a bit more accurate"),
        ("large-v3-turbo", "Most accurate for its speed. Best with an NVIDIA card"),
        ("large-v3", "Most accurate, slowest"),
        ("base", "Fastest, rough. For very old PCs"),
    ],
    ("asr", "groq"): [
        ("whisper-large-v3", "Most accurate. Free"),
        ("whisper-large-v3-turbo", "Faster, nearly as accurate. Free"),
    ],
    ("asr", "elevenlabs"): [
        ("scribe_v2", "Excellent accuracy, great for Chinese"),
        ("scribe_v3", "Newest Scribe, if your account has it"),
    ],
    ("asr", "deepgram"): [
        ("nova-3", "Newest and most accurate"),
        ("nova-2", "Older, covers more languages (use it for Chinese if nova-3 refuses)"),
    ],
    ("asr", "openai"): [
        ("whisper-1", "The only OpenAI model that gives word timings (works until Feb 2027)"),
    ],
    ("asr", "custom"): [],
    # ---------------------------------------------------------------- translation
    ("translator", "gemini"): [
        ("", "Automatic: newest free Flash, falls back to Flash-Lite"),
        ("gemini-3.8-flash", "Free. Most natural"),
        ("gemini-3.6-flash", "Free. Natural"),
        ("gemini-3.5-flash-lite", "Free. Fastest, higher daily limit"),
        ("gemini-3.1-flash-lite", "Free. Older Flash-Lite"),
    ],
    ("translator", "groq"): [
        ("llama-3.3-70b-versatile", "Free. Good all-rounder"),
        ("openai/gpt-oss-120b", "Free. Smarter, a little slower"),
        ("openai/gpt-oss-20b", "Free. Fast"),
        ("moonshotai/kimi-k2-instruct-0905", "Free. Strong with Chinese"),
        ("qwen/qwen3-32b", "Free. Strong with Chinese"),
        ("llama-3.1-8b-instant", "Free. Fastest, weakest"),
    ],
    ("translator", "deepseek"): [
        ("deepseek-v4-flash", "Cheap. Great with Chinese"),
        ("deepseek-v4-pro", "Smarter, costs more"),
    ],
    ("translator", "openai"): [
        ("gpt-5.6-luna", "Cheapest current OpenAI model"),
        ("gpt-5.6-terra", "Smarter, costs more"),
        ("gpt-5.4-mini", "Older, cheap"),
    ],
    ("translator", "openrouter"): [
        ("deepseek/deepseek-v4-flash:free", "Free. Great with Chinese"),
        ("openrouter/free", "Free. Picks any free model for you"),
        ("deepseek/deepseek-v4-flash", "Paid, very cheap, no free-tier queue"),
    ],
    ("translator", "custom"): [],
}

AUTO = "Automatic"


def choices(kind, provider):
    return CATALOG.get((kind, provider), [])


def default(kind, provider):
    c = choices(kind, provider)
    return c[0][0] if c else ""


def note(kind, provider, model):
    for m, n in choices(kind, provider):
        if m == (model or ""):
            return n
    return "Your own choice." if model else ""


def has_models(kind, provider):
    """False for services with nothing to pick (free Google Translate, DeepL)."""
    return provider not in ("google", "deepl")


def can_fetch(kind, provider):
    if kind == "asr":
        return provider in ("groq", "openai", "custom")
    return provider in ("gemini", "groq", "deepseek", "openai", "openrouter", "custom")


_SKIP_CHAT = ("whisper", "tts", "transcribe", "guard", "embed", "moderation", "dall-e", "image",
              "audio", "realtime", "search", "sora", "vision", "computer-use", "codex", "speech")


def fetch_models(kind, provider, key=None, base_url=None, timeout=20):
    """The provider's current model ids for this kind, best guesses first. Raises on errors."""
    import requests
    from .translate import OPENAI_PRESETS
    if provider == "gemini":
        if not key:
            raise ValueError("Add your Gemini key first.")
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         params={"key": key, "pageSize": 200}, timeout=timeout)
        r.raise_for_status()
        out = []
        for m in r.json().get("models", []):
            name = m.get("name", "").split("/")[-1]
            if "generateContent" not in (m.get("supportedGenerationMethods") or []):
                continue
            if not name.startswith(("gemini", "gemma")) or any(s in name for s in _SKIP_CHAT):
                continue
            out.append(name)
        flash = [m for m in out if "flash" in m]
        return sorted(flash, reverse=True) + sorted((m for m in out if m not in flash), reverse=True)

    if kind == "asr":
        base = {"groq": "https://api.groq.com/openai/v1", "openai": "https://api.openai.com/v1"}.get(provider, base_url)
    else:
        base = OPENAI_PRESETS.get(provider, (None, None))[0] or base_url
    if not base:
        raise ValueError("Add the base URL first.")
    if not key and provider != "openrouter" and not ("localhost" in base or "127.0.0.1" in base):
        raise ValueError("Add your key first.")
    r = requests.get(base.rstrip("/") + "/models", timeout=timeout,
                     headers={"Authorization": f"Bearer {key}"} if key else {})
    r.raise_for_status()
    j = r.json()
    rows = j.get("data", j if isinstance(j, list) else [])
    ids = [x.get("id") if isinstance(x, dict) else str(x) for x in rows]
    ids = [i for i in ids if i]
    if kind == "asr":
        if provider != "custom":
            ids = [i for i in ids if "whisper" in i or "transcribe" in i]
        return sorted(ids)
    ids = [i for i in ids if not any(s in i.lower() for s in _SKIP_CHAT)]
    if provider == "openrouter":                       # hundreds of models: free ones first
        free = sorted(i for i in ids if i.endswith(":free") or i == "openrouter/free")
        return free + sorted(i for i in ids if i not in free)[:60]
    return sorted(ids)


def fit(kind, provider, model):
    """The model to use: yours, unless it plainly belongs to a different service (then the default).
    Returns (model, warning or None)."""
    model = (model or "").strip()
    if model.lower() in ("auto", "automatic", "default"):
        model = ""
    if not model or provider == "custom":
        return model, None
    if not has_models(kind, provider):
        return "", None
    mine = {m for m, _ in choices(kind, provider)}
    elsewhere = {m for (k, p), rows in CATALOG.items() if k == kind and p != provider for m, _ in rows} - mine
    if model in elsewhere:
        return default(kind, provider), f"{model} isn't a {provider} model, so the default was used"
    return model, None
