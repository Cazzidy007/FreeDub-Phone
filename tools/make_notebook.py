"""Builds notebooks/FreeDub.ipynb from the cell sources below: python3 tools/make_notebook.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from freedub.languages import SOURCE_LANGS, TARGET_LANGS

REPO = "https://github.com/Cazzidy007/FreeDub-Phone"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _embedded():
    """The freedub package zipped and base64-encoded, so the notebook still works if GitHub
    can't be reached (or before the repo exists)."""
    import base64, io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(os.path.join(ROOT, "freedub"))):
            if f.endswith(".py"):
                z.write(os.path.join(ROOT, "freedub", f), f"FreeDub/freedub/{f}")
        z.write(os.path.join(ROOT, "requirements-colab.txt"), "FreeDub/requirements-colab.txt")
    return base64.b64encode(buf.getvalue()).decode()


EMBED = _embedded()
LANG_SRC = json.dumps(SOURCE_LANGS, ensure_ascii=False)
LANG_TGT = json.dumps(TARGET_LANGS, ensure_ascii=False)

INTRO = """# 🎬 FreeDub by Cazzidy007: translate and dub any video, free, from your phone

Turn a video in one language into a video in another: new voice, subtitles, background music kept. It runs on Google's free computers, so a cheap phone is enough. No payment, no API keys needed.

**How to use it (3 taps):**
1. Top menu: **Runtime → Change runtime type → T4 GPU → Save**. It's free and makes everything about 10x faster.
2. Tap ▶ on **Step ①** and wait for ✅ (about 2 minutes, only once per session).
3. Choose your languages in **Step ③**, tap ▶, pick your video, and wait. The finished video downloads to your phone.

Step ② is optional (better translation with a free key, fixed names, family-friendly mode).

**Good to know**
- Keep this tab open while it works. If your phone sleeps and the download doesn't start, run **Step ④**.
- A 25 minute video takes roughly 10 to 20 minutes with the GPU on.
- Free Colab has limits: the GPU isn't always available and idle sessions close. Just run Step ① again.
- Only dub videos you have the rights to use.

Made by **Cazzidy007**. Free and open source: """ + REPO

SETUP = '''#@title ① Set up (tap ▶ once, about 2 minutes) { display-mode: "form" }
import os, subprocess, sys
_EMBED = "''' + EMBED + '''"
REPO = "''' + REPO + '''"
HOME = "/content/FreeDub" if os.path.isdir("/content") else os.path.abspath("FreeDub")

def _sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit("Setup hit a problem. Run this step again; if it keeps failing, restart: Runtime → Restart session.")

print("1/3 getting FreeDub...")
import glob, zipfile, base64, io, shutil as _shutil
_base = os.path.dirname(HOME)
_zips = sorted(glob.glob(os.path.join(_base, "**", "FreeDub*.zip"), recursive=True))
_src = None
if _zips:                                   # a FreeDub zip uploaded in the Files panel (for testing)
    _shutil.rmtree(HOME, ignore_errors=True)
    with zipfile.ZipFile(_zips[-1]) as _z:
        _z.extractall(_base)
    _src = os.path.basename(_zips[-1])
elif os.path.isdir(os.path.join(HOME, ".git")) and subprocess.run(f"git -C {HOME} pull -q", shell=True).returncode == 0:
    _src = "GitHub (updated)"
else:
    _shutil.rmtree(HOME, ignore_errors=True)
    if subprocess.run(f"git clone -q --depth 1 {REPO} {HOME}", shell=True, capture_output=True,
                      env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).returncode == 0:
        _src = "GitHub"
if _src is None:                            # no internet to GitHub: use the copy built into this notebook
    _shutil.rmtree(HOME, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(_EMBED))) as _z:
        _z.extractall(_base)
    _src = "the copy inside this notebook"
print("   using", _src)
if not os.environ.get("FREEDUB_SKIP_INSTALL"):
    print("2/3 installing speech, voice and music tools...")
    _sh(f"{sys.executable} -m pip install -q -r {HOME}/requirements-colab.txt")
    print("3/3 installing fonts for every language...")
    _sh("apt-get -qq update > /dev/null && apt-get -qq install -y fonts-noto-core > /dev/null")
if HOME not in sys.path:
    sys.path.insert(0, HOME)
import importlib, freedub
importlib.reload(freedub)
from freedub.video import has_gpu
GPU = has_gpu()
print(f"✅ Ready (FreeDub {freedub.__version__}).",
      "GPU is on: fast mode." if GPU else
      "⚠️ No GPU: it still works, just slowly. For speed: Runtime → Change runtime type → T4 GPU, then run Step ① again.")
'''

EXTRAS = '''#@title ② Optional: better translation, names, other services { display-mode: "form" }
#@markdown Skip this step if you're happy with the free defaults.

#@markdown **Names to keep the same every time** (original = new, separated by `;`), e.g. `Lin Xiaoxi=Lucy; 小泉=Jack`
names = "" #@param {type:"string"}
#@markdown **Family-friendly** tones down adult jokes, swearing and gore so videos stay safe on TikTok and YouTube (needs an AI translator below, like Gemini).
family_friendly = False #@param {type:"boolean"}

#@markdown ---
#@markdown **Translator.** Google is free with no key. For more natural, story-like lines get a **free Gemini key** at aistudio.google.com/apikey and choose Gemini.
translator = "Google (free, no key)" #@param ["Google (free, no key)", "Gemini (free key, best)", "Groq (free key)", "DeepSeek", "OpenAI", "OpenRouter (free models)", "DeepL", "Custom (OpenAI-compatible)"]
translator_key = "" #@param {type:"string"}
#@markdown Model: leave on *auto* for the best free default, or pick or type one. Gemini: `gemini-3.8-flash`, `gemini-3.5-flash-lite`. Groq: `llama-3.3-70b-versatile`, `openai/gpt-oss-120b`, `moonshotai/kimi-k2-instruct-0905` (good with Chinese). OpenRouter free: `deepseek/deepseek-v4-flash:free`.
translator_model = "auto" #@param ["auto", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "moonshotai/kimi-k2-instruct-0905", "qwen/qwen3-32b", "deepseek/deepseek-v4-flash:free", "deepseek-v4-flash"] {allow-input: true}
translator_url = "" #@param {type:"string"}

#@markdown **Speech to text.** Whisper runs here for free. Groq is also free (key at console.groq.com) and very fast.
speech_to_text = "Whisper here (free, no key)" #@param ["Whisper here (free, no key)", "Groq (free key, fastest)", "ElevenLabs", "Deepgram", "OpenAI", "Custom (OpenAI-compatible)"]
speech_key = "" #@param {type:"string"}
#@markdown Model: *auto* is best. Whisper here: `large-v3-turbo` (GPU) or `small` (no GPU). Groq: `whisper-large-v3` (most accurate) or `whisper-large-v3-turbo` (faster). ElevenLabs: `scribe_v2`. Deepgram: `nova-3`.
speech_model = "auto" #@param ["auto", "large-v3-turbo", "large-v3", "medium", "small", "whisper-large-v3", "whisper-large-v3-turbo", "scribe_v2", "nova-3", "nova-2"] {allow-input: true}
speech_url = "" #@param {type:"string"}

#@markdown **Voice engine.** Edge is free with no key. For others put the voice name or id in Step ③.
voice_engine = "Edge (free, no key)" #@param ["Edge (free, no key)", "Google Chirp 3 HD", "ElevenLabs", "OpenAI", "Custom (OpenAI-compatible)"]
voice_key = "" #@param {type:"string"}
voice_model = "" #@param {type:"string"}
voice_url = "" #@param {type:"string"}

#@markdown 🔒 **Safer for keys:** tap 🔑 *Secrets* in the left bar, add `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `DEEPGRAM_API_KEY`, `GOOGLE_API_KEY`, `DEEPL_API_KEY`, `DEEPSEEK_API_KEY` or `OPENROUTER_API_KEY`, switch on notebook access, and leave the key boxes here empty. Keys typed here are saved inside your copy of the notebook.

_TR = {"Google (free, no key)": "google", "Gemini (free key, best)": "gemini", "Groq (free key)": "groq",
       "DeepSeek": "deepseek", "OpenAI": "openai", "OpenRouter (free models)": "openrouter", "DeepL": "deepl",
       "Custom (OpenAI-compatible)": "custom"}
_SP = {"Whisper here (free, no key)": "whisper", "Groq (free key, fastest)": "groq", "ElevenLabs": "elevenlabs",
       "Deepgram": "deepgram", "OpenAI": "openai", "Custom (OpenAI-compatible)": "custom"}
_VO = {"Edge (free, no key)": "edge", "Google Chirp 3 HD": "google", "ElevenLabs": "elevenlabs",
       "OpenAI": "openai", "Custom (OpenAI-compatible)": "custom"}
def _model(m):
    m = (m or "").strip()
    return "" if m.lower() in ("", "auto", "automatic", "default") else m
EXTRAS = {"names": names, "clean": family_friendly,
          "translator": {"provider": _TR[translator], "key": translator_key.strip(), "model": _model(translator_model), "base_url": translator_url.strip()},
          "asr": {"provider": _SP[speech_to_text], "key": speech_key.strip(), "model": _model(speech_model), "base_url": speech_url.strip()},
          "voice": {"provider": _VO[voice_engine], "key": voice_key.strip(), "model": voice_model.strip(), "base_url": voice_url.strip()}}
if family_friendly and EXTRAS["translator"]["provider"] in ("google", "deepl"):
    print("Note: family-friendly only works with an AI translator (Gemini, Groq, DeepSeek, OpenAI, OpenRouter, Custom).")
print("✅ Saved. Now run Step ③.")
'''

DUB = '''#@title ③ Dub your video (tap ▶, then pick the video) { display-mode: "form" }
video_language = "Auto-detect" #@param ''' + LANG_SRC + '''
dub_into = "English" #@param ''' + LANG_TGT + '''
make = "Dubbed video (new voice + subtitles)" #@param ["Dubbed video (new voice + subtitles)", "Subtitles only (keep the original sound)", "Just the subtitle file (.srt)"]
voice = "Male" #@param ["Male", "Female"]
#@markdown Leave empty to pick a good voice for the language automatically.
voice_name = "" #@param {type:"string"}
voice_speed = "+0%" #@param ["-10%", "+0%", "+10%", "+20%", "+30%"]
background_sound = "Keep the music, remove the original voices" #@param ["Keep the music, remove the original voices", "Keep the original sound, quietly", "New voice only"]
when_the_new_voice_runs_long = "Slow the video a little (natural voice)" #@param ["Slow the video a little (natural voice)", "Speed up the voice (video keeps its length)"]
#@markdown Play the finished video a bit faster (1 = normal):
video_speed = 1 #@param {type:"slider", min:1, max:1.3, step:0.05}
subtitles_on_the_video = True #@param {type:"boolean"}
subtitle_size = 13 #@param {type:"slider", min:8, max:24, step:1}
#@markdown 720p downloads faster and uses less mobile data:
smaller_file_720p = True #@param {type:"boolean"}
#@markdown **Big video?** Uploading through Google Drive is more reliable. Put it in Drive and type its path, e.g. `MyDrive/story.mp4`. Leave empty to upload from your phone.
video_in_google_drive = "" #@param {type:"string"}
save_result_to_google_drive = False #@param {type:"boolean"}

import os, shutil, subprocess, sys, time, threading
try:
    import freedub
    from freedub import dub
    from freedub.languages import LANGS
except ImportError:
    raise SystemExit("Run Step ① first.")
try:
    from IPython.display import display, HTML
    _bar = display(HTML("<b>starting...</b>"), display_id=True)
except Exception:
    _bar = None

def _secret(name):
    try:
        from google.colab import userdata
        return userdata.get(name) or ""
    except Exception:
        return ""

_ENV = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
        "elevenlabs": "ELEVENLABS_API_KEY", "deepgram": "DEEPGRAM_API_KEY", "google": "GOOGLE_API_KEY",
        "deepl": "DEEPL_API_KEY", "deepseek": "DEEPSEEK_API_KEY", "openrouter": "OPENROUTER_API_KEY",
        "custom": "CUSTOM_API_KEY"}
_x = globals().get("EXTRAS") or {"names": "", "clean": False, "translator": {"provider": "google"},
                                 "asr": {"provider": "whisper"}, "voice": {"provider": "edge"}}
_tr, _asr, _vo = dict(_x["translator"]), dict(_x["asr"]), dict(_x["voice"])
for _part in (_tr, _asr, _vo):
    if not _part.get("key") and _part["provider"] not in ("google", "whisper", "edge"):
        _part["key"] = _secret(_ENV.get(_part["provider"], ""))
    elif _part["provider"] == "google" and _part is _vo and not _part.get("key"):
        _part["key"] = _secret("GOOGLE_API_KEY")

# fonts for Chinese, Japanese and Korean subtitles
if dub_into in ("Chinese", "Japanese", "Korean") and subtitles_on_the_video and not os.environ.get("FREEDUB_SKIP_INSTALL"):
    if not os.path.isdir("/usr/share/fonts/opentype/noto") or not any("CJK" in f for f in os.listdir("/usr/share/fonts/opentype/noto")):
        print("installing fonts for", dub_into, "(once)...")
        subprocess.run("apt-get -qq install -y fonts-noto-cjk > /dev/null", shell=True)

# the video
_drive = "/content/drive"
def _mount():
    if not os.path.isdir(os.path.join(_drive, "MyDrive")):
        from google.colab import drive
        drive.mount(_drive)
IN_DIR, OUT_DIR = "/content/in", "/content/out"
os.makedirs(IN_DIR, exist_ok=True); os.makedirs(OUT_DIR, exist_ok=True)
if video_in_google_drive.strip():
    _mount()
    _p = video_in_google_drive.strip().lstrip("/")
    if _p.startswith("content/drive/"):
        _p = _p[len("content/drive/"):]
    if not _p.startswith(("MyDrive/", "Shareddrives/")):
        _p = "MyDrive/" + _p
    VIDEO = os.path.join(_drive, _p)
    if not os.path.isfile(VIDEO):
        raise SystemExit(f"Couldn't find {VIDEO}. Check the path (it starts with MyDrive/).")
else:
    from google.colab import files
    print("Pick your video ⬇️ (big files take a while to upload on mobile data)")
    _up = files.upload()
    if not _up:
        raise SystemExit("No video picked. Run Step ③ again.")
    _name = list(_up)[0]
    VIDEO = os.path.join(IN_DIR, _name)
    shutil.move(_name, VIDEO) if os.path.exists(_name) else open(VIDEO, "wb").write(_up[_name])

_t0 = time.time()
def log(msg, progress=None):
    _m = f"[{int(time.time() - _t0) // 60:02d}:{int(time.time() - _t0) % 60:02d}] {msg}"
    if progress is not None and _bar is not None:
        _bar.update(HTML(f"<b>{_m}</b>"))
    else:
        print(_m)

_make = {"Dubbed video (new voice + subtitles)": "dub", "Subtitles only (keep the original sound)": "subs",
         "Just the subtitle file (.srt)": "srt"}[make]
_bg = {"Keep the music, remove the original voices": "music", "Keep the original sound, quietly": "original",
       "New voice only": "none"}[background_sound]
_vo.update({"name": voice_name.strip(), "gender": voice, "rate": voice_speed})
opts = {
    "source_lang": video_language, "target_lang": dub_into, "make": _make,
    "asr": _asr, "translator": _tr, "voice": _vo,
    "fit": "slow" if when_the_new_voice_runs_long.startswith("Slow") else "speed",
    "background": _bg, "burn_subs": bool(subtitles_on_the_video), "sub_size": int(subtitle_size),
    "speed": float(video_speed), "height": 720 if smaller_file_720p else None,
    "glossary": _x.get("names", ""), "clean": bool(_x.get("clean")), "out_dir": OUT_DIR,
}
print(f"Dubbing {os.path.basename(VIDEO)}: {video_language} → {dub_into}")
try:
    RESULT = dub(VIDEO, opts, log)
except Exception as e:
    print("\\n❌ Something went wrong:", e)
    print("Your progress is saved. Fix the setting it mentions (or just run Step ③ again) and it continues where it stopped.")
    raise SystemExit()
if _bar is not None:
    _bar.update(HTML("<b>✅ Done</b>"))
_mins = (time.time() - _t0) / 60
print(f"\\n✅ Done in {_mins:.0f} min.")
for _k in ("video", "srt"):
    if RESULT.get(_k):
        print(f"   {_k}: {os.path.basename(RESULT[_k])}")
if save_result_to_google_drive:
    _mount()
    _dst = os.path.join(_drive, "MyDrive", "FreeDub")
    os.makedirs(_dst, exist_ok=True)
    for _k in ("video", "srt"):
        if RESULT.get(_k):
            shutil.copy(RESULT[_k], _dst)
    print("   saved to Google Drive → MyDrive/FreeDub")
try:
    from google.colab import files
    files.download(RESULT.get("video") or RESULT["srt"])
    print("⬇️ Downloading to your phone. If nothing happens, run Step ④.")
except Exception as e:
    print("Download didn't start here. Run Step ④.", e)
'''

DOWNLOAD = '''#@title ④ Download again (if the download didn't start) { display-mode: "form" }
what = "Video" #@param ["Video", "Subtitles (.srt)", "Original-language subtitles (.srt)"]
import os
from google.colab import files
_r = globals().get("RESULT")
if not _r:
    raise SystemExit("Nothing made yet. Run Step ③ first.")
_p = {"Video": _r.get("video"), "Subtitles (.srt)": _r.get("srt"),
      "Original-language subtitles (.srt)": _r.get("source_srt")}[what]
if not _p or not os.path.isfile(_p):
    raise SystemExit("That file wasn't made in this run.")
files.download(_p)
print("⬇️", os.path.basename(_p))
'''


def code(src):
    return {"cell_type": "code", "execution_count": None, "metadata": {"cellView": "form"},
            "outputs": [], "source": src.splitlines(keepends=True)}


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.splitlines(keepends=True)}


nb = {"nbformat": 4, "nbformat_minor": 0,
      "metadata": {"colab": {"provenance": [], "name": "FreeDub.ipynb"}, "accelerator": "GPU",
                   "kernelspec": {"name": "python3", "display_name": "Python 3"},
                   "language_info": {"name": "python"}},
      "cells": [md(INTRO), code(SETUP), code(EXTRAS), code(DUB), code(DOWNLOAD)]}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notebooks", "FreeDub.ipynb")
with open(out, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("wrote", out)
