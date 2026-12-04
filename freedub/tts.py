"""Text to speech. voice_lines() makes one audio clip per line and caches them, so a rerun
never pays twice.

Providers:
  edge        - Microsoft Edge voices. Free, no key, 25+ languages. The default.
  google      - Google Chirp 3 HD (key; 1M characters a month free, then paid).
  elevenlabs  - ElevenLabs (key; voice id from your ElevenLabs voice library).
  openai      - OpenAI voices (paid key), or any OpenAI-compatible /audio/speech (custom).
"""
import asyncio
import base64
import hashlib
import os
import threading
from concurrent.futures import ThreadPoolExecutor

from .util import SR, Fatal, http_error, log_nothing, with_retries

_EDGE_VOICES = None


def _factor(rate):
    """'+10%' -> 1.10"""
    try:
        return 1.0 + int(str(rate or "+0%").replace("%", "")) / 100.0
    except ValueError:
        return 1.0


def run_async(make):
    """Run make() (a coroutine factory) to the end, even inside Jupyter or Colab, where an event
    loop is already running and asyncio.run() refuses to start."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(make())
    box = {}

    def worker():
        try:
            box["r"] = asyncio.run(make())
        except BaseException as e:                     # noqa: BLE001
            box["e"] = e
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join()
    if "e" in box:
        raise box["e"]
    return box.get("r")


_EDGE_TRIED = [0.0]


def edge_voices():
    """Live list of Edge voices (cached). Empty list if it can't be fetched (tried again later)."""
    global _EDGE_VOICES
    import time
    if _EDGE_VOICES is None and time.time() - _EDGE_TRIED[0] > 120:
        _EDGE_TRIED[0] = time.time()
        try:
            import edge_tts
            _EDGE_VOICES = run_async(edge_tts.list_voices) or None
        except Exception:                              # noqa: BLE001
            _EDGE_VOICES = None
    return _EDGE_VOICES or []


def resolve_edge_voice(voice, locales, gender="Male"):
    """Keep the chosen voice if it exists, otherwise pick one for the language and gender."""
    vs = edge_voices()
    if not vs:
        return voice
    names = {v["ShortName"] for v in vs}
    if voice in names:
        return voice
    g = "Male" if str(gender).lower().startswith("m") else "Female"
    for loc in locales:
        same = [v["ShortName"] for v in vs if v["Locale"] == loc]
        pick = [n for n in same if any(v["ShortName"] == n and v.get("Gender") == g for v in vs)]
        if pick or same:
            return (pick or same)[0]
    return voice


def edge(text, voice, rate, path, **_):
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, voice, rate=rate or "+0%").save(path)

    run_async(go)


def google_chirp(text, voice, rate, path, key=None, **_):
    import requests
    if not key:
        raise Fatal("Google voices need a key with the Text-to-Speech API enabled.")
    lang = "-".join(voice.split("-")[:2])
    body = {"input": {"text": text},
            "voice": {"languageCode": lang, "name": voice},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": SR,
                            "speakingRate": round(_factor(rate), 3)}}
    r = requests.post("https://texttospeech.googleapis.com/v1/text:synthesize",
                      params={"key": key}, json=body, timeout=90)
    if r.status_code != 200:
        http_error("Google voice", r)
    with open(path, "wb") as f:
        f.write(base64.b64decode(r.json().get("audioContent", "")))


_EL_DEFAULT = {}


def elevenlabs(text, voice, rate, path, key=None, model=None, **_):
    import requests
    if not key:
        raise Fatal("ElevenLabs needs an API key.")
    if not voice:                                      # first voice in the account
        if key not in _EL_DEFAULT:
            r = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key}, timeout=60)
            if r.status_code != 200:
                http_error("ElevenLabs", r)
            vs = r.json().get("voices") or []
            if not vs:
                raise Fatal("No voices in this ElevenLabs account. Add one in their Voice Library.")
            _EL_DEFAULT[key] = vs[0]["voice_id"]
        voice = _EL_DEFAULT[key]
    speed = max(0.7, min(1.2, _factor(rate)))
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                      params={"output_format": "mp3_44100_128"}, headers={"xi-api-key": key},
                      json={"text": text, "model_id": model or "eleven_multilingual_v2",
                            "voice_settings": {"speed": speed}}, timeout=120)
    if r.status_code != 200:
        http_error("ElevenLabs", r)
    with open(path, "wb") as f:
        f.write(r.content)


def openai_speech(text, voice, rate, path, key=None, model=None, base_url=None, **_):
    import requests
    if not key and not (base_url and "localhost" in base_url):
        raise Fatal("OpenAI voices need an API key.")
    url = (base_url or "https://api.openai.com/v1").rstrip("/") + "/audio/speech"
    r = requests.post(url, headers={"Authorization": f"Bearer {key or 'none'}"}, timeout=120,
                      json={"model": model or "gpt-4o-mini-tts", "input": text,
                            "voice": voice or "alloy", "speed": max(0.25, min(4.0, _factor(rate))),
                            "response_format": "mp3"})
    if r.status_code != 200:
        http_error("Voice API", r)
    with open(path, "wb") as f:
        f.write(r.content)


PROVIDERS = {"edge": edge, "google": google_chirp, "elevenlabs": elevenlabs,
             "openai": openai_speech, "custom": openai_speech}

VOICE_REQUESTS_AT_ONCE = 8
_GATE = threading.BoundedSemaphore(VOICE_REQUESTS_AT_ONCE)


def voice_lines(lines, cache_dir, provider="edge", voice="", rate="+0%", key=None, model=None,
                base_url=None, workers=4, cancel=None, log=log_nothing):
    """Make sure every line has a clip in cache_dir. Returns (paths, new_characters)."""
    save = PROVIDERS.get(provider)
    if save is None:
        raise Fatal(f"Unknown voice provider: {provider}")
    os.makedirs(cache_dir, exist_ok=True)
    ext = ".wav" if provider == "google" else ".mp3"
    paths, todo = [None] * len(lines), []
    for i, (_, _, text) in enumerate(lines):
        k = hashlib.sha1(f"{provider}|{model}|{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:10]
        p = os.path.join(cache_dir, f"{i + 1:04d}_{k}{ext}")
        paths[i] = p
        if not (os.path.isfile(p) and os.path.getsize(p) > 0):
            todo.append((i, text, p))
    done = [len(lines) - len(todo)]
    lock = threading.Lock()
    failed = threading.Event()

    def one(job):
        if failed.is_set():
            return
        i, text, p = job
        part = p[:-4] + ".part" + ext

        def attempt():
            with _GATE:
                save(text, voice, rate, part, key=key, model=model, base_url=base_url)
            if not (os.path.isfile(part) and os.path.getsize(part) > 0):
                raise RuntimeError("no audio came back")
            os.replace(part, p)
            return True

        try:
            r = with_retries(f"line {i + 1}", attempt, cancel, log)
        except Fatal as e:
            failed.set()
            raise Fatal(f"Line {i + 1}: {e}") from None
        except RuntimeError as e:
            failed.set()
            raise RuntimeError(f"{e} Text: {text[:80]}") from None
        finally:
            if os.path.exists(part):
                os.remove(part)
        if r is None:
            return
        with lock:
            done[0] += 1
            log(f"voiced {done[0]}/{len(lines)}", progress=done[0] / len(lines))

    if todo:
        log(f"voicing {len(todo)} lines ({len(lines) - len(todo)} already done)")
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            for f in [ex.submit(one, j) for j in todo]:
                f.result()
    return paths, sum(len(t) for _, t, _ in todo)
