"""Google Colab helpers for FreeDub-Phone: the PC app's look and steps inside a notebook.

The notebook cells are just forms; everything they do lives here so it can be tested.
"""
import base64
import html
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile

from . import models, tts, voices
from .languages import LANGS
from .util import CJK, Fatal, find_ffmpeg, parse_srt

# --------------------------------------------------------------- choices (same words as the PC app)
MAKE = {"Dubbed video": "dub", "Subtitles only": "subs", "Just .srt": "srt"}
ENGINES = {"Free (Edge)": "edge", "Free (Colab)": "colab", "Google": "google", "ElevenLabs": "elevenlabs",
           "OpenAI": "openai", "Custom": "custom"}
FIT = {"Slow the video": "slow", "Speed up voice": "speed"}
BG = {"Keep music": "music", "Original, quiet": "original", "Voice only": "none"}
ASR = {"Whisper here (free, no key)": "whisper", "Groq (free key)": "groq", "ElevenLabs Scribe": "elevenlabs",
       "Deepgram": "deepgram", "OpenAI Whisper": "openai", "Custom (OpenAI-compatible)": "custom"}
TRANSLATORS = {"Google Translate (free, no key)": "google", "Gemini (free key, best)": "gemini",
               "Groq (free key)": "groq", "OpenRouter (free models)": "openrouter", "DeepSeek": "deepseek",
               "OpenAI": "openai", "DeepL": "deepl", "Custom or Ollama": "custom"}
NICE = {"whisper": "Whisper", "groq": "Groq", "elevenlabs": "ElevenLabs", "deepgram": "Deepgram",
        "openai": "OpenAI", "custom": "Custom", "google": "Google", "gemini": "Gemini",
        "openrouter": "OpenRouter", "deepseek": "DeepSeek", "deepl": "DeepL", "edge": "Free (Edge)",
        "colab": "Free (Colab)"}
SECRETS = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
           "elevenlabs": "ELEVENLABS_API_KEY", "deepgram": "DEEPGRAM_API_KEY", "google": "GOOGLE_API_KEY",
           "deepl": "DEEPL_API_KEY", "deepseek": "DEEPSEEK_API_KEY", "openrouter": "OPENROUTER_API_KEY",
           "custom": "CUSTOM_API_KEY"}
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".flv", ".ts")
NEEDS_NOTO = {"Hindi", "Bengali", "Urdu", "Tamil", "Telugu", "Marathi", "Nepali", "Thai", "Arabic"}
CJK_LANGS = {"Chinese", "Japanese", "Korean"}

ACCENT, GOOD, BAD, MUTED = "#7C5CFF", "#22C55E", "#EF4444", "#9095A3"
LOGO = "data:image/png;base64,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"
CSS = """<style>
.fd{font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#ECEDF2;background:#111216;border-radius:16px;
padding:14px 16px;max-width:760px;margin:4px 0;box-sizing:border-box}
.fd *{box-sizing:border-box}
.fd-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.fd-head img{width:34px;height:34px;border-radius:8px}
.fd-title{font-size:24px;font-weight:700}
.fd-by{font-size:15px;font-weight:700;color:#7C5CFF;margin-left:-6px;padding-top:6px}
.fd-tag{font-size:13px;color:#9095A3;padding-top:6px}
.fd-sec{font-size:11px;font-weight:700;letter-spacing:.06em;color:#9095A3;text-transform:uppercase;margin:12px 0 6px}
.fd-row{font-size:13px;line-height:1.55;color:#ECEDF2}
.fd-muted{color:#9095A3}
.fd-ok{color:#22C55E}.fd-bad{color:#EF4444}.fd-warn{color:#F59E0B}.fd-acc{color:#7C5CFF}
.fd-card{display:flex;gap:12px;background:#202128;border:1px solid #2C2D36;border-radius:14px;padding:12px;margin-top:10px}
.fd-thumb{width:128px;height:72px;border-radius:10px;background:#2A2B33;object-fit:cover;flex:none}
.fd-main{flex:1;min-width:0}
.fd-name{font-weight:700;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fd-time{float:right;font-size:12px;color:#9095A3;font-weight:400;margin-left:8px}
.fd-chips{margin:6px 0 4px;display:flex;gap:6px;flex-wrap:wrap}
.fd-chip{background:#2A2B33;border-radius:8px;padding:2px 8px;font-size:11.5px;color:#ECEDF2}
.fd-status{font-size:12.5px;margin:4px 0 6px;overflow-wrap:anywhere}
.fd-bar{height:6px;border-radius:3px;background:#2A2B33;overflow:hidden}
.fd-bar>div{height:100%;background:#7C5CFF;border-radius:3px;transition:width .3s}
.fd-table{width:100%;border-collapse:collapse;font-size:12.5px}
.fd-table td{border-top:1px solid #2C2D36;padding:5px 6px;vertical-align:top}
.fd-table td:first-child{color:#9095A3;width:34px}
.fd-scroll{max-height:420px;overflow:auto;border-radius:10px;background:#1A1B21;padding:4px 6px}
.fd code{background:#2A2B33;border-radius:5px;padding:1px 5px;font-size:12px}
@media (max-width:520px){.fd-thumb{width:96px;height:54px}.fd-title{font-size:21px}}
</style>"""


def _e(t):
    return html.escape(str(t))


def _display(markup, handle=None):
    """Show (or update) HTML in the notebook; plain text when there's no notebook."""
    try:
        from IPython.display import HTML, display
    except ImportError:
        return None
    if handle is not None:
        handle.update(HTML(markup))
        return handle
    return display(HTML(markup), display_id=True)


def header(body=""):
    return (CSS + f'<div class="fd"><div class="fd-head"><img src="{LOGO}"><span class="fd-title">FreeDub</span>'
            f'<span class="fd-by">by Cazzidy007</span><span class="fd-tag">translate and dub videos, free</span></div>'
            f'{body}</div>')


class Panel:
    """A branded box whose lines can be updated, e.g. the set-up steps."""

    def __init__(self, title=None):
        self.lines, self.title, self.h = [], title, None
        self.show()

    def add(self, text, cls=""):
        self.lines.append((text, cls))
        self.show()
        if self.h is None:
            print(text)

    def replace(self, text, cls=""):
        if self.lines:
            self.lines[-1] = (text, cls)
        else:
            self.lines.append((text, cls))
        self.show()
        if self.h is None:
            print(text)

    def show(self):
        body = (f'<div class="fd-sec">{_e(self.title)}</div>' if self.title else "")
        body += "".join(f'<div class="fd-row {c}">{t}</div>' for t, c in self.lines)
        self.h = _display(header(body), self.h)


# ------------------------------------------------------------------- keys and services
def secret(name):
    try:
        from google.colab import userdata
        return userdata.get(name) or ""
    except Exception:                                      # noqa: BLE001
        return ""


def key_for(provider, typed=""):
    return (typed or "").strip() or secret(SECRETS.get(provider, ""))


def services(speech_to_text, speech_key, speech_model, speech_url,
             translator, translator_key, translator_model, translator_url,
             google_voice_key="", elevenlabs_voice_key="", openai_voice_key="",
             custom_voice_key="", voice_model="", custom_voice_url=""):
    """Step 2. Returns the services dict and shows a summary like the PC app's."""
    a, t = ASR[speech_to_text], TRANSLATORS[translator]
    out = {"asr": {"provider": a, "key": (speech_key or "").strip(), "base_url": (speech_url or "").strip()},
           "translator": {"provider": t, "key": (translator_key or "").strip(),
                          "base_url": (translator_url or "").strip()},
           "voice_keys": {"google": (google_voice_key or "").strip(), "elevenlabs": (elevenlabs_voice_key or "").strip(),
                          "openai": (openai_voice_key or "").strip(), "custom": (custom_voice_key or "").strip()},
           "voice_model": (voice_model or "").strip(), "voice_url": (custom_voice_url or "").strip()}
    rows, ok = [], True
    for kind, part, label, typed in (("asr", out["asr"], "Speech to text", speech_model),
                                     ("translator", out["translator"], "Translation", translator_model)):
        p = part["provider"]
        part["model"], warn = models.fit(kind, p, typed)
        m = part["model"] or models.default(kind, p)
        shown = f"{NICE[p]}" + (f" · {m or 'automatic'}" if models.has_models(kind, p) else "")
        if p in ("whisper", "google"):
            state = '<span class="fd-ok">free, no key</span>'
        elif key_for(p, part["key"]):
            state = '<span class="fd-ok">key found ✓</span>'
        elif p == "custom" and "localhost" in part["base_url"]:
            state = '<span class="fd-ok">local</span>'
        else:
            state = f'<span class="fd-bad">needs a key: paste it above or add {SECRETS[p]} in 🔑 Secrets</span>'
            ok = False
        rows.append(f"<b>{label}:</b> {_e(shown)} &nbsp; {state}")
        if warn:
            rows.append(f'<span class="fd-warn">{_e(warn)}</span>')
        if p == "custom" and not part["base_url"]:
            rows.append('<span class="fd-bad">Custom needs a base URL.</span>')
            ok = False
    vk = [NICE[k] for k, v in out["voice_keys"].items() if key_for(k, v)]
    rows.append("<b>Voice keys:</b> " + (_e(", ".join(vk)) if vk else '<span class="fd-muted">none (Free Edge voices need none)</span>'))
    rows.append('<span class="fd-ok">✅ Saved. Now go to Step ③.</span>' if ok else
                '<span class="fd-warn">Saved, but fix the red parts before Step ③.</span>')
    body = '<div class="fd-sec">Services &amp; keys</div>' + "".join(f'<div class="fd-row">{r}</div>' for r in rows)
    if _display(header(body)) is None:
        print("\n".join(rows))
    return out


DEFAULT_SERVICES = {"asr": {"provider": "whisper", "key": "", "model": "", "base_url": ""},
                    "translator": {"provider": "google", "key": "", "model": "", "base_url": ""},
                    "voice_keys": {}, "voice_model": "", "voice_url": ""}


# ------------------------------------------------------------------- voices
def voice_choices(engine, lang, gender=None):
    try:
        return voices.voices_for(engine, lang, gender)
    except Exception:                                      # noqa: BLE001
        return []


def resolve_voice(engine, lang, gender, typed):
    """'Automatic', a short name like 'Andrew', a label from the list or a full id -> voice id ('' = automatic)."""
    t = (typed or "").strip()
    if not t or t.lower() in ("automatic", "auto", "default"):
        return ""
    if engine == "elevenlabs":
        return t
    low = t.lower()
    for label, vid in voice_choices(engine, lang):
        if low in (vid.lower(), label.lower()) or label.lower().startswith(low + " (") \
                or vid.lower().endswith(("-" + low + "neural", "-" + low)):
            return vid
    return t


def voice_settings(engine_label, gender, voice, speed, lang, svc):
    eng = ENGINES[engine_label]
    keys = svc.get("voice_keys", {})
    if eng == "colab":
        return {"provider": "colab", "gender": gender, "name": colab_voice_id(lang, gender, voice),
                "rate": f"{int(speed):+d}%", "key": "", "model": "", "base_url": ""}
    v = {"provider": eng, "gender": gender, "name": resolve_voice(eng, lang, gender, voice),
         "rate": f"{int(speed):+d}%", "key": key_for(eng, keys.get(eng, "")) if eng != "edge" else "",
         "model": svc.get("voice_model", "") if eng in ("elevenlabs", "openai", "custom") else "",
         "base_url": svc.get("voice_url", "") if eng == "custom" else ""}
    if eng not in ("edge",) and not v["key"] and not (eng == "custom" and "localhost" in v["base_url"]):
        raise Fatal(f"The {engine_label} voice needs a key. Add it in Step ② (or {SECRETS[eng]} in 🔑 Secrets), "
                    f"or pick Free (Edge).")
    if eng == "elevenlabs" and not v["name"]:
        raise Fatal("ElevenLabs needs a voice ID in the voice box (from your ElevenLabs Voices page).")
    return v


def hear(v, lang):
    """Make a short sample with this voice. Returns (audio_path, voice_used)."""
    import tempfile
    text = "Hey! This is how I will sound in your videos."
    if lang != "English":
        try:
            from .translate import google_free
            text = google_free(text, "en", LANGS[lang][1]) or text
        except Exception:                                  # noqa: BLE001
            pass
    name = v["name"]
    if v["provider"] == "colab":
        name = setup_colab_voice(name)
    ext = ".wav" if v["provider"] == "google" else ".mp3"
    path = os.path.join(tempfile.gettempdir(), f"freedub_hear_{int(time.time())}{ext}")
    tts.PROVIDERS[v["provider"]](text, name, v["rate"], path, key=v.get("key"), model=v.get("model"),
                                 base_url=v.get("base_url"))
    return path, name


def notice(msg, cls="fd-warn"):
    if _display(header(f'<div class="fd-row {cls}" style="margin-top:8px">{_e(msg)}</div>')) is None:
        print(msg)


def show_voices(v, lang, used):
    rows = (colab_choices(lang, v["gender"]) if v["provider"] == "colab"
            else voice_choices(v["provider"], lang, v["gender"]))
    body = (f'<div class="fd-sec">Hear it · {_e(lang)} · {_e(v["gender"])}</div>'
            f'<div class="fd-row">Playing: <b>{_e(colab_name(used) if v["provider"] == "colab" else used or "automatic")}</b></div>')
    if rows:
        body += ('<div class="fd-row fd-muted" style="margin-top:6px">Other voices: type the first word '
                 '(like <code>' + _e(rows[0][0].split(" (")[0]) + '</code>) in the <b>voice</b> box and run again.</div>'
                 '<div class="fd-scroll" style="max-height:220px;margin-top:6px">' +
                 "".join(f'<div class="fd-row">{_e(lbl)}</div>' for lbl, _ in rows) + "</div>")
    elif v["provider"] == "elevenlabs":
        body += '<div class="fd-row fd-muted">Paste a voice ID from your ElevenLabs Voices page in the voice box.</div>'
    if _display(header(body)) is None:
        print("voice:", used, "|", ", ".join(lbl for lbl, _ in rows))


def play(path):
    try:
        from IPython.display import Audio, display
        display(Audio(path, autoplay=True))
    except ImportError:
        print("sample saved:", path)


# ------------------------------------------------------------------- free voices that run on Colab
# Microsoft's free Edge voices sometimes refuse Google's shared computers. Kokoro (a small,
# natural-sounding voice model, Apache-2.0) runs on Colab itself; Google Translate's voice
# covers the other languages.
KOKORO = {"English": ("am_michael", "af_heart"), "Spanish": ("em_alex", "ef_dora"),
          "French": ("ff_siwis", "ff_siwis"), "Hindi": ("hm_omega", "hf_alpha"),
          "Italian": ("im_nicola", "if_sara"), "Portuguese": ("pm_alex", "pf_dora"),
          "Chinese": ("zm_yunjian", "zf_xiaobei")}
KOKORO_MORE = {"English": ["af_heart", "af_bella", "af_nicole", "af_sarah", "af_sky", "am_michael", "am_fenrir",
                           "am_puck", "am_adam", "am_echo", "am_eric", "am_liam", "am_onyx", "bf_emma",
                           "bf_isabella", "bm_george", "bm_fable", "bm_lewis", "bm_daniel"],
               "Spanish": ["ef_dora", "em_alex", "em_santa"], "French": ["ff_siwis"],
               "Hindi": ["hf_alpha", "hf_beta", "hm_omega", "hm_psi"], "Italian": ["if_sara", "im_nicola"],
               "Portuguese": ["pf_dora", "pm_alex", "pm_santa"],
               "Chinese": ["zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi",
                           "zm_yunxia", "zm_yunyang"]}
_KOKORO = {"model": None, "pipes": {}, "ok": None}
_KLOCK = threading.Lock()


def colab_voice_id(lang, gender, typed=""):
    """'kokoro:am_michael' or 'gtts:id'."""
    t = (typed or "").strip().lower().split(" (")[0]
    if t.startswith(("kokoro:", "gtts:")):
        return t
    if lang in KOKORO and t and t not in ("automatic", "auto", "default"):
        for vid in KOKORO_MORE.get(lang, []):
            if t in (vid, vid.split("_", 1)[1]):
                return "kokoro:" + vid
    if lang in KOKORO:
        return "kokoro:" + KOKORO[lang][0 if str(gender).lower().startswith("m") else 1]
    return "gtts:" + LANGS[lang][1]


def colab_name(vid):
    if str(vid).startswith("kokoro:"):
        return vid[7:].split("_", 1)[1].capitalize() + " (free Colab voice)"
    return "Google's free voice"


def colab_choices(lang, gender=None):
    if lang not in KOKORO:
        return [("Google voice (one voice for this language)", "gtts:" + LANGS[lang][1])]
    g = (gender or "").lower()[:1]
    out = []
    for vid in KOKORO_MORE[lang]:
        vg = "Male" if vid[1] == "m" else "Female"
        if not g or vg[0].lower() == g:
            accent = {"a": "US", "b": "UK"}.get(vid[0], "")
            out.append((f"{vid.split('_', 1)[1].capitalize()} ({vg}{', ' + accent if accent else ''})", "kokoro:" + vid))
    return out


def _pip(*pkgs):
    return subprocess.run([sys.executable, "-m", "pip", "install", "-q", *pkgs], capture_output=True).returncode == 0


def setup_colab_voice(vid, log=print):
    """Install what this Colab voice needs, once. Returns the voice id actually usable."""
    if vid.startswith("kokoro:"):
        if _KOKORO["ok"] is None:
            try:
                import kokoro  # noqa: F401
                _KOKORO["ok"] = True
            except ImportError:
                if os.environ.get("FREEDUB_SKIP_INSTALL"):
                    _KOKORO["ok"] = False
                else:
                    log("installing the free Colab voice (once, about a minute)...")
                    extra = ["misaki[zh]"] if vid[7] == "z" else []
                    _KOKORO["ok"] = _pip("kokoro>=0.9.4", "soundfile", *extra)
                    if _KOKORO["ok"]:
                        try:
                            import importlib
                            importlib.invalidate_caches()
                            import kokoro  # noqa: F401,F811
                        except Exception:                  # noqa: BLE001
                            _KOKORO["ok"] = False
        if _KOKORO["ok"]:
            return vid
        lang_code = {"a": "en", "b": "en", "e": "es", "f": "fr", "h": "hi", "i": "it", "p": "pt", "z": "zh-CN"}
        vid = "gtts:" + lang_code.get(vid[7], "en")
    try:
        import gtts  # noqa: F401
    except ImportError:
        if not os.environ.get("FREEDUB_SKIP_INSTALL"):
            _pip("gTTS")
    return vid


def _kokoro_wav(text, vid, speed, wav):
    import numpy as np
    import soundfile as sf
    import torch
    from kokoro import KModel, KPipeline
    lc = vid[0]
    with _KLOCK:
        if _KOKORO["model"] is None:
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            _KOKORO["model"] = KModel(repo_id="hexgrad/Kokoro-82M").to(dev).eval()
        pipe = _KOKORO["pipes"].get(lc)
        if pipe is None:
            pipe = _KOKORO["pipes"][lc] = KPipeline(lang_code=lc, repo_id="hexgrad/Kokoro-82M", model=_KOKORO["model"])
        parts = [r.audio for r in pipe(text, voice=vid, speed=speed, split_pattern=None) if r.audio is not None]
    if not parts:
        raise RuntimeError("the Colab voice made no audio")
    audio = np.concatenate([p.detach().cpu().numpy() if hasattr(p, "detach") else np.asarray(p) for p in parts])
    sf.write(wav, audio, 24000)


def colab_voice(text, voice, rate, path, **_):
    """Voice provider 'colab': Kokoro on Colab, or Google Translate's voice."""
    ff = find_ffmpeg() or "ffmpeg"
    speed = tts._factor(rate)
    vid = setup_colab_voice(voice or "gtts:en", log=lambda *_: None)
    tmp = path + (".wav" if vid.startswith("kokoro:") else ".g.mp3")
    try:
        if vid.startswith("kokoro:"):
            _kokoro_wav(text, vid[7:], speed, tmp)
            af = []
        else:
            from gtts import gTTS
            gTTS(text=text, lang=vid[5:]).save(tmp)
            af = ["-filter:a", f"atempo={speed:.3f}"] if abs(speed - 1) > 0.01 else []
        r = subprocess.run([ff, "-v", "error", "-y", "-i", tmp, *af, "-ar", "24000", "-ac", "1",
                            "-c:a", "libmp3lame", "-q:a", "3", path], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-200:])
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


tts.PROVIDERS["colab"] = colab_voice

# On Colab, stop waiting on Edge after a few straight refusals (the PC keeps its patient retries),
# so the job can switch to the Colab voice in seconds instead of minutes.
_EDGE_RAW = {"fn": tts.edge}
_EDGE_FAILS = [0]


def _edge_guarded(text, voice, rate, path, **kw):
    try:
        _EDGE_RAW["fn"](text, voice, rate, path, **kw)
        _EDGE_FAILS[0] = 0
    except Exception as e:                                 # noqa: BLE001
        if edge_failed(f"{type(e).__name__}: {e}"):
            _EDGE_FAILS[0] += 1
            if _EDGE_FAILS[0] >= 4:
                raise Fatal(f"Edge voices aren't answering (no audio came back: {type(e).__name__})") from None
        raise


tts.PROVIDERS["edge"] = _edge_guarded


def _edge_says(name):
    """Does Microsoft answer this Edge voice from here? A two-second test."""
    import tempfile
    p = os.path.join(tempfile.gettempdir(), f"freedub_probe_{int(time.time() * 1000)}.mp3")
    try:
        _EDGE_RAW["fn"]("Hello.", name, "+0%", p)
        return os.path.isfile(p) and os.path.getsize(p) > 0
    except Exception:                                      # noqa: BLE001
        return False
    finally:
        if os.path.exists(p):
            os.remove(p)


def to_colab_voice(v, lang):
    _EDGE_FAILS[0] = 0
    c = dict(v, provider="colab", key="", model="", base_url="")
    c["name"] = setup_colab_voice(colab_voice_id(lang, v.get("gender", "Male")))
    return c


def ready_voice(v, lang, say=None):
    """Check the voice works from Google's computers before a long job. Edge voices that don't
    answer are swapped for another Edge voice, then for the free Colab voice. Returns the voice."""
    say = say or (lambda msg: print(msg))
    if v["provider"] == "colab":
        v = dict(v, name=setup_colab_voice(v["name"], log=say))
        return v
    if v["provider"] != "edge":
        return v
    first = v["name"] or LANGS[lang][3 if v["gender"] == "Male" else 4]
    tries = [first] + [vid for _, vid in voice_choices("edge", lang, v["gender"])
                       if vid != first and "Multilingual" not in vid][:2]
    for i, name in enumerate(tries):
        if _edge_says(name):
            if i:
                say(f"The Edge voice {first} isn't answering right now, so {name} is used instead.")
            return dict(v, name=name)
    c = to_colab_voice(v, lang)
    say("Microsoft's free Edge voices aren't answering Google's computers right now (they sometimes block "
        f"shared cloud computers). Using {colab_name(c['name'])} instead. "
        "Edge voices work fine in FreeDub for PC.")
    return c


def edge_failed(err):
    t = str(err)
    return any(k in t for k in ("ConnectionClosedBeforeAudio", "NoAudioReceived", "no audio came back",
                                "WebSocketError", "IncompleteAudio"))


# ------------------------------------------------------------------- fonts
def ensure_fonts(lang, log=print):
    """Install subtitle fonts only when the language needs them (keeps set-up fast)."""
    if os.environ.get("FREEDUB_SKIP_INSTALL"):
        return None
    pkg = "fonts-noto-cjk" if lang in CJK_LANGS else "fonts-noto-core" if lang in NEEDS_NOTO else None
    if pkg and subprocess.run(f"dpkg -s {pkg}", shell=True, capture_output=True).returncode != 0:
        log(f"installing {lang} subtitle fonts (once)...")
        r = subprocess.run(f"apt-get -qq install -y {pkg} > /dev/null 2>&1", shell=True)
        if r.returncode != 0:
            subprocess.run(f"apt-get -qq update > /dev/null 2>&1 && apt-get -qq install -y {pkg} > /dev/null 2>&1",
                           shell=True)
    if pkg:
        return None                                    # the engine's Noto Sans + fallbacks cover it
    fam = subprocess.run(["fc-match", "-f", "%{family}", "Noto Sans"], capture_output=True, text=True).stdout
    if "Noto Sans" in fam:
        return None
    for f in ("Liberation Sans", "DejaVu Sans"):       # Arial look-alike, like the PC app on Windows
        if f in subprocess.run(["fc-match", "-f", "%{family}", f], capture_output=True, text=True).stdout:
            return f
    return None


# ------------------------------------------------------------------- videos in
def srt_role(path, target):
    """'srt' if this .srt is already in the new language (use as is), else 'source_srt'."""
    code = LANGS[target][0]
    name = os.path.basename(path).lower()
    if name.endswith((f"_{code}.srt", f".{code}.srt", f"_{target.lower()}.srt")) or (code == "en" and "_eng" in name):
        return "srt"
    try:
        text = " ".join(t for _, _, t in parse_srt(path)[:30])
    except Exception:                                      # noqa: BLE001
        return "srt"
    return "srt" if bool(CJK.search(text)) == (target in CJK_LANGS) else "source_srt"


def pair_up(paths, target):
    """[{'video', 'srt' or 'source_srt'}] from a mix of videos and .srt files."""
    vids = sorted(p for p in paths if p.lower().endswith(VIDEO_EXT))
    subs = [p for p in paths if p.lower().endswith(".srt")]
    out = []
    for v in vids:
        stem = os.path.splitext(os.path.basename(v))[0]
        row = {"video": v}
        mine = sorted(s for s in subs if os.path.basename(s).startswith(stem))
        if mine:
            row[srt_role(mine[0], target)] = mine[0]
        out.append(row)
    return out


def upload(dest):
    """Pick files on the phone (several allowed). Returns their paths."""
    from google.colab import files
    os.makedirs(dest, exist_ok=True)
    got = files.upload()
    paths = []
    for name, data in (got or {}).items():
        p = os.path.join(dest, os.path.basename(name))
        if os.path.exists(name):
            shutil.move(name, p)
        else:
            with open(p, "wb") as f:
                f.write(data)
        paths.append(p)
    return paths


def mount_drive():
    root = "/content/drive"
    if not os.path.isdir(os.path.join(root, "MyDrive")):
        from google.colab import drive
        drive.mount(root)
    return root


def from_drive(path):
    root = mount_drive()
    p = path.strip().lstrip("/")
    if p.startswith("content/drive/"):
        p = p[len("content/drive/"):]
    if not p.startswith(("MyDrive/", "Shareddrives/")) and p != "MyDrive":
        p = "MyDrive/" + p
    full = os.path.join(root, p)
    if os.path.isdir(full):
        return [os.path.join(full, f) for f in sorted(os.listdir(full))
                if f.lower().endswith(VIDEO_EXT + (".srt",))]
    if os.path.isfile(full):
        stem = os.path.splitext(os.path.basename(full))[0]
        d = os.path.dirname(full)
        return [full] + [os.path.join(d, f) for f in os.listdir(d) if f.startswith(stem) and f.lower().endswith(".srt")]
    raise SystemExit(f"Couldn't find {full}. Check the path (it starts with MyDrive/).")


def thumbnail(video):
    ff = find_ffmpeg() or "ffmpeg"
    for at in ("1", "0"):
        r = subprocess.run([ff, "-v", "error", "-ss", at, "-i", video, "-frames:v", "1", "-vf", "scale=256:-2",
                            "-f", "image2", "-c:v", "mjpeg", "pipe:1"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return "data:image/jpeg;base64," + base64.b64encode(r.stdout).decode()
    return None


# ------------------------------------------------------------------- the video card
class Card:
    """One video, drawn like the PC app's card: thumbnail, chips, status, progress bar."""

    def __init__(self, video, chips):
        self.name, self.chips = os.path.basename(video), chips
        self.thumb = thumbnail(video) if video.lower().endswith(VIDEO_EXT) else None
        self.msg, self.kind, self.progress = "Waiting", "wait", 0.0
        self.t0, self.last, self.h = None, 0.0, None
        self.draw(force=True)

    def start(self):
        self.t0 = time.time()

    def set(self, msg=None, progress=None, kind="run"):
        if msg is not None:
            self.msg = msg
        if progress is not None:
            self.progress = max(0.0, min(1.0, float(progress)))
        self.kind = kind
        self.draw(force=kind != "run")

    def draw(self, force=False):
        now = time.time()
        if not force and now - self.last < 0.4:
            return
        self.last = now
        color = {"done": GOOD, "fail": BAD, "run": "#ECEDF2"}.get(self.kind, MUTED)
        el = ""
        if self.t0:
            s = int(now - self.t0)
            el = f"{s // 60}:{s % 60:02d}"
        thumb = (f'<img class="fd-thumb" src="{self.thumb}">' if self.thumb else '<div class="fd-thumb"></div>')
        chips = "".join(f'<span class="fd-chip">{_e(c)}</span>' for c in self.chips)
        bar = 100 if self.kind == "done" else int(self.progress * 100)
        markup = (CSS + f'<div class="fd"><div class="fd-card" style="margin:0">{thumb}<div class="fd-main">'
                  f'<div class="fd-name"><span class="fd-time">{el}</span>{_e(self.name)}</div>'
                  f'<div class="fd-chips">{chips}</div>'
                  f'<div class="fd-status" style="color:{color}">{_e(self.msg[:160])}</div>'
                  f'<div class="fd-bar"><div style="width:{bar}%;background:{GOOD if self.kind == "done" else ACCENT}">'
                  f'</div></div></div></div></div>')
        h = _display(markup, self.h)
        if h is None and force:
            print(f"[{self.name}] {self.msg}")
        self.h = h


def done_text(res):
    st = res.get("stats", {})
    bits = []
    if st.get("length_out"):
        bits.append(f"{int(st['length_out'] // 60)}:{int(st['length_out'] % 60):02d} long")
    if st.get("stretched"):
        bits.append(f"slowed in {st['stretched']} spots")
    if st.get("voice_chars"):
        bits.append(f"{st['voice_chars']:,} voice characters")
    return "Done ✓  " + "  ·  ".join(bits)


# ------------------------------------------------------------------- check the translation
def review_fn(name):
    """Like the PC app's 'check the translation' window, with the phone keyboard."""
    def review(lines, src):
        lines, src = list(lines), list(src or [])

        def table():
            rows = "".join(
                f"<tr><td>{i + 1}</td><td>{_e(src[i]) if i < len(src) else ''}<br>"
                f'<span class="fd-acc">{_e(t)}</span></td></tr>' for i, (_, _, t) in enumerate(lines))
            body = (f'<div class="fd-sec">Check the translation · {_e(name)}</div>'
                    f'<div class="fd-scroll"><table class="fd-table">{rows}</table></div>'
                    '<div class="fd-row fd-muted" style="margin-top:8px">Type a line number to change it. '
                    'Press Enter (empty) when it looks good. Type <code>stop</code> to skip this video.</div>')
            if _display(header(body)) is None:
                for i, (_, _, t) in enumerate(lines):
                    print(i + 1, t)
        table()
        while True:
            a = input("Line number to change (Enter = looks good): ").strip().lower()
            if not a:
                return lines
            if a in ("stop", "skip", "cancel"):
                return None
            if a.isdigit() and 1 <= int(a) <= len(lines):
                i = int(a) - 1
                s, e, old = lines[i]
                new = input(f"New text for line {i + 1} (Enter keeps it): ").strip()
                if new:
                    lines[i] = (s, e, new)
                    table()
            else:
                print(f"Type a number from 1 to {len(lines)}, or press Enter.")
    return review


# ------------------------------------------------------------------- run everything
def run(rows, opts, chips, review=False):
    """Dub each row one after another. Returns [(row, result or None)]."""
    from .pipeline import dub
    import copy
    cards = [Card(r["video"], chips + ([f"Subtitles: use {os.path.basename(r.get('srt') or r.get('source_srt'))}"]
                                       if r.get("srt") or r.get("source_srt") else [])) for r in rows]
    out = []
    for r, card in zip(rows, cards):
        o = copy.deepcopy(opts)
        if r.get("srt"):
            o["srt"] = r["srt"]
        elif r.get("source_srt"):
            o["source_srt"] = r["source_srt"]
        if review and o["make"] != "srt":
            o["review"] = review_fn(os.path.basename(r["video"]))
        o["workers"] = {"edge": 2, "colab": 1}.get(o["voice"].get("provider"), 4)
        card.start()
        card.set("Starting", 0.0)

        def log(msg, progress=None, card=card):
            card.set(msg, progress)
        try:
            try:
                res = dub(r["video"], o, log)
            except Exception as e:                         # noqa: BLE001
                if o["voice"].get("provider") != "edge" or not edge_failed(e):
                    raise
                card.set("Edge voices stopped answering. Switching to the free Colab voice...", kind="run")
                o["voice"] = opts["voice"] = to_colab_voice(o["voice"], o["target_lang"])
                o["workers"] = 1
                res = dub(r["video"], o, log)          # what's done so far is reused
        except KeyboardInterrupt:
            card.set("Stopped. Run Step ③ again with the same video to continue where it stopped.", kind="fail")
            out.append((r, None))
            break
        except Fatal as e:
            card.set(f"Check Step ②: {e}", kind="fail")
            out.append((r, None))
            continue
        except Exception as e:                             # noqa: BLE001
            card.set(f"Failed: {e}. Run Step ③ again: it continues where it stopped.", kind="fail")
            out.append((r, None))
            continue
        if res is None:
            card.set("Skipped.", kind="fail")
            out.append((r, None))
            continue
        card.set(done_text(res), 1.0, "done")
        out.append((r, res))
    return out


def files_of(res):
    return [p for p in (res.get("video"), res.get("srt"), res.get("source_srt")) if p and os.path.isfile(p)]


def zip_results(results, path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for _, res in results:
            for p in files_of(res or {}):
                z.write(p, os.path.basename(p))
    return path


def deliver(results, out_dir, to_drive=False, download=True):
    """Download the results to the phone (one file, or a .zip for several) and/or copy them to Drive."""
    good = [(r, res) for r, res in results if res]
    if not good:
        return None
    if to_drive:
        dst = os.path.join(mount_drive(), "MyDrive", "FreeDub")
        os.makedirs(dst, exist_ok=True)
        for _, res in good:
            for p in files_of(res):
                shutil.copy(p, dst)
        print("📁 Saved to Google Drive → MyDrive/FreeDub")
    if len(good) == 1:
        res = good[0][1]
        target = res.get("video") or res.get("srt")
    else:
        target = zip_results(good, os.path.join(out_dir, "FreeDub results.zip"))
    if download:
        try:
            from google.colab import files
            files.download(target)
            print(f"⬇️ Downloading {os.path.basename(target)} to your phone. If nothing happens, run Step ④.")
        except Exception as e:                             # noqa: BLE001
            print("The download didn't start here. Run Step ④.", e)
    return target


def download_again(results, what, out_dir):
    """Step 4: download the results again."""
    good = [(r, res) for r, res in (results or []) if res]
    if not good:
        raise SystemExit("Nothing made yet. Run Step ③ first.")
    key = {"Video": "video", "Subtitles (.srt)": "srt", "Original-language subtitles (.srt)": "source_srt"}.get(what)
    if key is None:
        target = zip_results(good, os.path.join(out_dir, "FreeDub results.zip"))
    else:
        paths = [res.get(key) for _, res in good if res.get(key) and os.path.isfile(res.get(key))]
        if not paths:
            raise SystemExit("That file wasn't made in this run.")
        if len(paths) == 1:
            target = paths[0]
        else:
            target = os.path.join(out_dir, f"FreeDub {what.split(' (')[0].lower()}.zip")
            with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as z:
                for p in paths:
                    z.write(p, os.path.basename(p))
    from google.colab import files
    files.download(target)
    print("⬇️", os.path.basename(target))
    return target
