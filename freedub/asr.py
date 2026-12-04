"""Speech to text. Every provider returns (segments, language_code), where segments
is a list of (start_seconds, end_seconds, text) sentences.

Providers:
  whisper     - runs on this machine / Colab GPU with faster-whisper. Free, no key.
  groq        - Groq's hosted Whisper. Free key at console.groq.com, very fast.
  openai      - OpenAI Whisper API (paid key).
  custom      - any OpenAI-compatible /audio/transcriptions endpoint (base_url + key + model).
  elevenlabs  - ElevenLabs Scribe (paid key, excellent for Chinese).
  deepgram    - Deepgram (key; free starter credit).
"""
import os
import re

from .util import CJK, Fatal, http_error, log_nothing, run

SENT_END = set("。！？!?…；;.")
SOFT = set("，,、：:")
CLOSERS = set("」』”\"'）)》")

API_LIMIT = 24 * 1024 * 1024          # hosted Whisper APIs refuse files over 25 MB


def segments_from_words(words, pause=0.7, soft_max=9.0, hard_max=15.0):
    """Turn word timings into whole sentences: [(start, end, text)].
    words: dicts with text, start, end, and optionally type ('word', 'spacing',
    'audio_event') and brk=True to force a sentence break after that word."""
    segs, cur = [], []               # cur items: [text, start, end, is_timed]

    def flush():
        timed = [w for w in cur if w[3]]
        if timed:
            text = re.sub(r"\s+", " ", "".join(w[0] for w in cur)).strip()
            if text:
                segs.append([timed[0][1], timed[-1][2], text])
        cur.clear()

    for w in words:
        kind = w.get("type", "word")
        t = w.get("text", "")
        if kind == "audio_event" or not t:
            continue
        if kind == "spacing":
            if cur:
                cur.append([t, 0, 0, False])
            continue
        s, e = float(w.get("start", 0) or 0), float(w.get("end", 0) or 0)
        bare = t.strip()
        punct_only = bool(bare) and all(not ch.isalnum() for ch in bare)
        timed = [x for x in cur if x[3]]
        if timed and not punct_only:
            dur = e - timed[0][1]
            gap = s - timed[-1][2]
            last = "".join(x[0] for x in cur).strip()[-1:]
            if gap > pause or dur > hard_max or (dur > soft_max and last in SOFT):
                flush()
        cur.append([t, s, e, not punct_only])
        if (bare and (bare[-1] in SENT_END or
                      (bare[-1] in CLOSERS and len(bare) > 1 and bare[-2] in SENT_END))) or w.get("brk"):
            flush()
    flush()

    # glue tiny bits ("嗯。") onto the sentence before so the voice isn't choppy
    out = []
    for s in segs:
        if out and s[1] - s[0] < 1.2 and s[0] - out[-1][1] < 0.5 and s[1] - out[-1][0] < 12:
            sep = "" if CJK.search(out[-1][2][-1:] + s[2][:1]) else " "
            out[-1][1], out[-1][2] = s[1], out[-1][2] + sep + s[2]
        else:
            out.append(s)
    return [tuple(s) for s in out]


def _spaced(text):
    """APIs that return bare words: give non-CJK words a leading space so they join right."""
    text = text or ""
    return text if (not text or CJK.search(text[:1]) or text[:1] in ".,!?;:") else " " + text.strip()


# ------------------------------------------------------------- providers

def _preload_cuda_libs():
    """faster-whisper needs cuDNN/cuBLAS. On Colab they ship inside pip packages that aren't
    on the library path, so load them by full path first (harmless if missing)."""
    import ctypes
    import glob
    import site
    roots = site.getsitepackages() + [site.getusersitepackages()]
    if os.name == "nt":                                # Windows: DLLs live in nvidia/*/bin
        for root in roots:
            for d in glob.glob(os.path.join(root, "nvidia", "*", "bin")):
                try:
                    os.add_dll_directory(d)
                    os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
                except (OSError, AttributeError):
                    pass
        return
    for root in roots:
        for pat in ("nvidia/cublas/lib/libcublas*.so*", "nvidia/cudnn/lib/libcudnn*.so*"):
            for f in sorted(glob.glob(os.path.join(root, pat))):
                try:
                    ctypes.CDLL(f, mode=ctypes.RTLD_GLOBAL)
                except OSError:
                    pass


def _whisper_worker(audio, lang, model, device, out_json, ffmpeg="ffmpeg"):
    """Runs in its own process, so a crash in the GPU libraries can't take down the caller.
    Prints 'P <fraction>' progress lines and writes words + language to out_json.
    The audio is decoded with ffmpeg here (not faster-whisper's own decoder, which breaks
    whenever its PyAV library changes)."""
    import json
    import subprocess
    import numpy as np
    if device == "cuda":
        _preload_cuda_libs()
    r = subprocess.run([ffmpeg, "-v", "error", "-i", audio, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError("couldn't read the audio: " + r.stderr.decode("utf-8", "replace")[-300:])
    pcm = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device=device, compute_type="float16" if device == "cuda" else "int8")
    segments, info = m.transcribe(pcm, language=lang or None, word_timestamps=True,
                                  vad_filter=True, beam_size=5)
    words, total = [], max(1.0, float(info.duration or 1))
    for seg in segments:                               # the work happens while reading these
        ws = list(seg.words or [])
        if not ws:
            words.append({"text": seg.text, "start": seg.start, "end": seg.end, "brk": True})
        for k, w in enumerate(ws):
            words.append({"text": w.word, "start": w.start, "end": w.end, "brk": k == len(ws) - 1})
        print(f"P {min(1.0, seg.end / total):.3f}", flush=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"words": words, "language": info.language}, f, ensure_ascii=False)


def whisper_local(audio, lang=None, model=None, log=log_nothing, ffmpeg="ffmpeg", **_):
    import json
    import subprocess
    import sys
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        raise Fatal("Local Whisper isn't installed. Run: pip install faster-whisper") from None
    try:
        import ctranslate2
        gpu = ctranslate2.get_cuda_device_count() > 0
    except Exception:                                  # noqa: BLE001
        gpu = False
    out_json = os.path.splitext(audio)[0] + "_whisper.json"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    on_colab = os.path.isdir("/content") and "COLAB_RELEASE_TAG" in os.environ
    cpu_tip = "turn on the T4 GPU for speed" if on_colab else "a free Groq key is much faster"

    def run_on(device, name):
        log(f"loading Whisper {name} on {'GPU' if device == 'cuda' else f'CPU (slower; {cpu_tip})'}")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from freedub.asr import _whisper_worker; "
                "_whisper_worker(*sys.argv[2:])")
        pr = subprocess.Popen([sys.executable, "-c", code, root, audio, lang or "", name, device, out_json, ffmpeg],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace",
                              creationflags=0x08000000 if os.name == "nt" else 0)
        last = -1.0
        for line in pr.stdout:
            if line.startswith("P "):
                try:
                    f = float(line.split()[1])
                except ValueError:
                    continue
                if f - last >= 0.05:
                    last = f
                    log(f"transcribing {int(100 * f)}%", progress=f)
        err = pr.stderr.read()
        pr.wait()
        if pr.returncode != 0 or not os.path.isfile(out_json):
            lines = [x.strip() for x in (err or "").splitlines() if x.strip()]
            raise RuntimeError("Whisper on this PC failed: " + (lines[-1] if lines else "it stopped"))
        j = json.load(open(out_json, encoding="utf-8"))
        return j["words"], j.get("language")

    if gpu:
        try:
            words, found = run_on("cuda", model or "large-v3-turbo")
        except Exception as e:                         # noqa: BLE001
            log(f"GPU Whisper failed ({str(e)[-160:]}), using the CPU instead")
            words, found = run_on("cpu", "small")
    else:
        words, found = run_on("cpu", model or "small")
    return segments_from_words(words), found


def openai_compatible(audio, lang=None, model=None, key=None, base_url=None, log=log_nothing,
                      service="Speech service", **_):
    import requests
    if not key:
        raise Fatal(f"{service} needs an API key.")
    url = (base_url or "https://api.openai.com/v1").rstrip("/") + "/audio/transcriptions"
    data = [("model", model or "whisper-1"), ("response_format", "verbose_json"),
            ("timestamp_granularities[]", "word"), ("timestamp_granularities[]", "segment")]
    if lang:
        data.append(("language", lang))
    with open(audio, "rb") as f:
        r = requests.post(url, headers={"Authorization": f"Bearer {key}"}, data=data,
                          files={"file": (os.path.basename(audio), f, "audio/mpeg")}, timeout=900)
    if r.status_code != 200:
        http_error(service, r)
    j = r.json()
    seg_ends = [float(s.get("end", 0)) for s in (j.get("segments") or [])]
    words = []
    for w in j.get("words") or []:
        words.append({"text": _spaced(w.get("word", "")), "start": w.get("start", 0), "end": w.get("end", 0)})
    if words and seg_ends:                             # break where Whisper ended a segment
        k = 0
        for w in words:
            while k < len(seg_ends) and seg_ends[k] < float(w["end"]) - 0.01:
                k += 1
            if k < len(seg_ends) and abs(seg_ends[k] - float(w["end"])) < 0.05:
                w["brk"] = True
    if not words:                                      # no word timings: use the segments
        return ([(float(s["start"]), float(s["end"]), s["text"].strip())
                 for s in j.get("segments") or [] if s.get("text", "").strip()], j.get("language"))
    return segments_from_words(words), j.get("language")


def groq(audio, lang=None, model=None, key=None, **kw):
    kw.pop("base_url", None)
    return openai_compatible(audio, lang, model or "whisper-large-v3", key,
                             "https://api.groq.com/openai/v1", service="Groq", **kw)


def elevenlabs(audio, lang=None, model=None, key=None, log=log_nothing, **_):
    import requests
    if not key:
        raise Fatal("ElevenLabs needs an API key.")
    data = {"model_id": model or "scribe_v2", "timestamps_granularity": "word",
            "tag_audio_events": "false", "diarize": "false"}
    if lang:
        data["language_code"] = lang
    with open(audio, "rb") as f:
        r = requests.post("https://api.elevenlabs.io/v1/speech-to-text",
                          headers={"xi-api-key": key}, data=data,
                          files={"file": (os.path.basename(audio), f, "audio/mpeg")}, timeout=3600)
    if r.status_code != 200:
        http_error("ElevenLabs", r)
    j = r.json()
    return segments_from_words(j.get("words") or []), j.get("language_code")


def deepgram(audio, lang=None, model=None, key=None, log=log_nothing, **_):
    import requests
    if not key:
        raise Fatal("Deepgram needs an API key.")

    def call(name):
        params = {"model": name, "smart_format": "true", "punctuate": "true"}
        if lang:
            params["language"] = lang
        else:
            params["detect_language"] = "true"
        with open(audio, "rb") as f:
            return requests.post("https://api.deepgram.com/v1/listen", params=params,
                                 headers={"Authorization": f"Token {key}", "Content-Type": "audio/mpeg"},
                                 data=f, timeout=3600)

    r = call(model or "nova-3")
    if r.status_code == 400 and not model:             # nova-3 doesn't cover every language yet
        log("nova-3 can't do this language, using nova-2")
        r = call("nova-2")
    if r.status_code != 200:
        http_error("Deepgram", r)
    ch = r.json()["results"]["channels"][0]
    alt = ch["alternatives"][0]
    words = [{"text": _spaced(w.get("punctuated_word") or w.get("word", "")),
              "start": w.get("start", 0), "end": w.get("end", 0)} for w in alt.get("words") or []]
    return segments_from_words(words), ch.get("detected_language") or lang


PROVIDERS = {
    "whisper": whisper_local,
    "groq": groq,
    "openai": lambda audio, **kw: openai_compatible(audio, service="OpenAI", **kw),
    "custom": lambda audio, **kw: openai_compatible(audio, service="Custom speech API", **kw),
    "elevenlabs": elevenlabs,
    "deepgram": deepgram,
}


def _pieces(ffmpeg, audio, minutes=10):
    """Split audio into chunks for APIs with a size limit. Returns [(path, offset_seconds)]."""
    d = os.path.splitext(audio)[0] + "_parts"
    os.makedirs(d, exist_ok=True)
    r = run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", audio, "-f", "segment",
             "-segment_time", str(minutes * 60), "-c", "copy", os.path.join(d, "p%03d.mp3")],
            capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-300:])
    parts = sorted(os.listdir(d))
    return [(os.path.join(d, p), k * minutes * 60.0) for k, p in enumerate(parts)]


def transcribe(audio, provider="whisper", lang=None, key=None, model=None, base_url=None,
               ffmpeg="ffmpeg", log=log_nothing):
    fn = PROVIDERS.get(provider)
    if fn is None:
        raise Fatal(f"Unknown speech-to-text provider: {provider}")
    kw = dict(lang=lang, key=key, model=model, log=log, ffmpeg=ffmpeg)
    if provider == "custom":
        kw["base_url"] = base_url
    if provider in ("groq", "openai", "custom") and os.path.getsize(audio) > API_LIMIT:
        segs, found = [], lang
        parts = _pieces(ffmpeg, audio)
        for k, (p, off) in enumerate(parts, 1):
            log(f"transcribing part {k}/{len(parts)}", progress=k / len(parts))
            s, code = fn(p, **kw)
            found = found or code
            segs += [(a + off, b + off, t) for a, b, t in s]
        return segs, found
    return fn(audio, **kw)
