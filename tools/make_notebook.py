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

LOGO_URL = "https://raw.githubusercontent.com/Cazzidy007/FreeDub/main/assets/freedub.png"
GUIDE = REPO + "/blob/main/TUTORIAL.md"

INTRO = f"""<img src="{LOGO_URL}" width="60" align="left" style="margin-right:14px">

# FreeDub <font color="#7C5CFF">by Cazzidy007</font>
**Translate and dub videos for free, right from your phone.** New voice, subtitles, background music kept. It runs on Google's free computers, so any phone is enough. No payment, no keys.

**Every time:**
1. Menu **Runtime → Change runtime type → T4 GPU → Save** (free, about 10x faster).
2. Tap ▶ on **Step ①** and wait for ✅ Ready.
3. In **Step ③** pick your languages and voice, tap ▶, then pick your videos.
4. Wait. The finished video downloads to your phone.

**Step ②** is optional: free Groq and Gemini keys make it faster and more natural.

**Good to know:** keep this tab open while it works. A 25 minute video takes about 10 to 20 minutes with the GPU. Only dub videos you have the rights to use.

📖 [Full guide with pictures]({GUIDE}) · Made by **Cazzidy007** · Free and open source: {REPO}"""

SETUP = '''#@title ① Set up (tap ▶ once per session, about a minute) { display-mode: "form" }
import os, subprocess, sys, glob, zipfile, base64, io, shutil as _shutil
_EMBED = "''' + EMBED + '''"
REPO = "''' + REPO + '''"
HOME = "/content/FreeDub" if os.path.isdir("/content") else os.path.abspath("FreeDub")
_base = os.path.dirname(HOME)
print("getting FreeDub...")
def _is_code(z):                            # a FreeDub code zip, not a zip of dubbed videos
    try:
        return "FreeDub/freedub/__init__.py" in zipfile.ZipFile(z).namelist()
    except Exception:
        return False
_zips = [z for z in sorted(glob.glob(os.path.join(_base, "FreeDub*.zip"))) if _is_code(z)]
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
if _src is None:                            # GitHub not reachable: use the copy built into this notebook
    _shutil.rmtree(HOME, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(_EMBED))) as _z:
        _z.extractall(_base)
    _src = "the copy inside this notebook"
if HOME not in sys.path:
    sys.path.insert(0, HOME)
for _m in [m for m in sys.modules if m == "freedub" or m.startswith("freedub.")]:
    del sys.modules[_m]
from freedub import colab as fd
_p = fd.Panel("Set up")
_p.add(f"✓ FreeDub from {_src}", "fd-muted")
if not os.environ.get("FREEDUB_SKIP_INSTALL"):
    _p.add("installing speech, voice and music tools...")
    _r = subprocess.run(f"{sys.executable} -m pip install -q -r {HOME}/requirements-colab.txt",
                        shell=True, capture_output=True, text=True)
    if _r.returncode != 0:
        print(_r.stdout[-1500:], _r.stderr[-1500:])
        raise SystemExit("Set-up hit a problem. Run Step ① again. If it keeps failing: Runtime → Restart session.")
    _p.replace("✓ speech, voice and music tools", "fd-muted")
import freedub
from freedub.video import has_gpu
GPU = has_gpu()
_p.add(f"<b>✅ Ready</b> (FreeDub {freedub.__version__}). " +
       ("GPU is on: fast mode." if GPU else
        '<span class="fd-warn">No GPU: it still works, just slowly. For speed: Runtime → Change runtime type → '
        "T4 GPU, then run Step ① again.</span>"), "fd-ok")
'''

SERVICES = '''#@title ② Services & keys (optional) { display-mode: "form" }
#@markdown Everything works free with no keys. Free keys from **Groq** and **Gemini** make it faster and more natural. Skip this step to stay on the free defaults.
#@markdown
#@markdown 🔒 **Safest:** tap 🔑 **Secrets** in the left bar, add `GROQ_API_KEY` or `GEMINI_API_KEY`, turn on notebook access, and leave the key boxes here empty. Keys typed here are saved in your copy of the notebook.

#@markdown ### Speech to text
speech_to_text = "Whisper here (free, no key)" #@param ["Whisper here (free, no key)", "Groq (free key)", "ElevenLabs Scribe", "Deepgram", "OpenAI Whisper", "Custom (OpenAI-compatible)"]
speech_key = "" #@param {type:"string"}
#@markdown Model: *Automatic* is best. Groq: `whisper-large-v3` (most accurate) or `whisper-large-v3-turbo` (faster).
speech_model = "Automatic" #@param ["Automatic", "whisper-large-v3", "whisper-large-v3-turbo", "large-v3-turbo", "large-v3", "medium", "small", "scribe_v2", "nova-3", "nova-2"] {allow-input: true}
speech_url = "" #@param {type:"string"}

#@markdown ### Translation
translator = "Google Translate (free, no key)" #@param ["Google Translate (free, no key)", "Gemini (free key, best)", "Groq (free key)", "OpenRouter (free models)", "DeepSeek", "OpenAI", "DeepL", "Custom or Ollama"]
translator_key = "" #@param {type:"string"}
#@markdown Model: *Automatic* is best. Groq: `llama-3.3-70b-versatile`, or `moonshotai/kimi-k2-instruct-0905` for Chinese. OpenRouter: any model ending in `:free`.
translator_model = "Automatic" #@param ["Automatic", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "moonshotai/kimi-k2-instruct-0905", "qwen/qwen3-32b", "deepseek/deepseek-v4-flash:free", "openrouter/free", "deepseek-v4-flash"] {allow-input: true}
translator_url = "" #@param {type:"string"}

#@markdown ### Voices
#@markdown Pick the voice engine in Step ③. Add keys here only for the paid ones.
google_voice_key = "" #@param {type:"string"}
elevenlabs_voice_key = "" #@param {type:"string"}
openai_voice_key = "" #@param {type:"string"}
custom_voice_key = "" #@param {type:"string"}
voice_model = "" #@param {type:"string"}
custom_voice_url = "" #@param {type:"string"}

try:
    from freedub import colab as fd
except ImportError:
    raise SystemExit("Run Step ① first.")
SERVICES = fd.services(speech_to_text, speech_key, speech_model, speech_url,
                       translator, translator_key, translator_model, translator_url,
                       google_voice_key, elevenlabs_voice_key, openai_voice_key,
                       custom_voice_key, voice_model, custom_voice_url)
'''

DUB = '''#@title ③ Dub your videos (tap ▶, then pick them) { display-mode: "form" }
#@markdown ### What to make
make = "Dubbed video" #@param ["Dubbed video", "Subtitles only", "Just .srt"]

#@markdown ### Languages
original_language = "Auto-detect" #@param ''' + LANG_SRC + '''
new_language = "English" #@param ''' + LANG_TGT + '''

#@markdown ### Voice
voice_engine = "Free (Edge)" #@param ["Free (Edge)", "Free (Colab)", "Google", "ElevenLabs", "OpenAI", "Custom"]
gender = "Male" #@param ["Male", "Female"]
#@markdown *Automatic* picks a good voice for the language. Tick **hear it** to listen and see every voice.
voice = "Automatic" #@param ["Automatic"] {allow-input: true}
voice_speed = 0 #@param {type:"slider", min:-20, max:40, step:5}
hear_it = False #@param {type:"boolean"}
#@markdown 🔊 With **hear it** ticked, ▶ only plays the voice. Untick it to dub.
#@markdown *Free (Colab)* runs on Google's computer itself. FreeDub switches to it by itself if Microsoft's Edge voices don't answer.

#@markdown ### When the new voice runs long
when_the_voice_runs_long = "Slow the video" #@param ["Slow the video", "Speed up voice"]
#@markdown *Slow the video* keeps the voice natural (like pyVideoTrans).

#@markdown ### Video speed
video_speed = 1 #@param {type:"slider", min:1, max:1.3, step:0.05}

#@markdown ### Background sound
background_sound = "Keep music" #@param ["Keep music", "Original, quiet", "Voice only"]
volume = 0.35 #@param {type:"slider", min:0.05, max:0.8, step:0.05}

#@markdown ### Subtitles and look
subtitles_on_the_video = True #@param {type:"boolean"}
subtitle_size = 13 #@param {type:"slider", min:8, max:26, step:1}
subtitle_height = 40 #@param {type:"slider", min:10, max:200, step:10}
smaller_file_720p = True #@param {type:"boolean"}
#@markdown Your logo on the video (it asks for the image once):
my_logo = "None" #@param ["None", "top right", "top left", "bottom right", "bottom left"]

#@markdown ### Translation
family_friendly = False #@param {type:"boolean"}
check_the_translation_first = False #@param {type:"boolean"}
#@markdown *Family-friendly* keeps it safe for TikTok and YouTube (needs Gemini, Groq or another AI translator in Step ②).
#@markdown Names that must stay the same (original = new, separated by `;`), e.g. `Lin Xiaoxi=Lucy; 小泉=Jack`
names = "" #@param {type:"string"}

#@markdown ### Your videos
#@markdown Leave empty to pick from your phone (you can pick several, plus a ready `.srt` with the same name). Big videos: put them in Google Drive and type the file or folder, e.g. `MyDrive/stories`.
from_google_drive = "" #@param {type:"string"}
save_to_google_drive = False #@param {type:"boolean"}

import os
try:
    from freedub import colab as fd
except ImportError:
    raise SystemExit("Run Step ① first.")
_svc = globals().get("SERVICES") or fd.DEFAULT_SERVICES
try:
    _voice = fd.voice_settings(voice_engine, gender, voice, voice_speed, new_language, _svc)
except fd.Fatal as _e:
    raise SystemExit(f"❌ {_e}")
if hear_it or make == "Dubbed video":
    _voice = fd.ready_voice(_voice, new_language, say=fd.notice)
if hear_it:
    _path, _used = fd.hear(_voice, new_language)
    fd.show_voices(_voice, new_language, _used)
    fd.play(_path)
else:
    IN_DIR, OUT_DIR = "/content/in", "/content/out"
    os.makedirs(OUT_DIR, exist_ok=True)
    _make = fd.MAKE[make]
    _font = fd.ensure_fonts(new_language) if subtitles_on_the_video and _make != "srt" else None
    _logo = None
    if my_logo != "None" and _make != "srt":
        if not (globals().get("LOGO_FILE") and os.path.isfile(LOGO_FILE)):
            print("Pick your logo image ⬇️ (a PNG with a see-through background looks best)")
            _got = fd.upload("/content/logo")
            LOGO_FILE = _got[0] if _got else None
        if LOGO_FILE:
            _logo = {"path": LOGO_FILE, "position": my_logo, "size": 0.12, "opacity": 0.9}
    if from_google_drive.strip():
        _paths = fd.from_drive(from_google_drive)
    else:
        print("Pick your videos ⬇️ (several are fine; big files take a while on mobile data)")
        _paths = fd.upload(IN_DIR)
    _rows = fd.pair_up(_paths, new_language)
    if not _rows:
        raise SystemExit("No video picked. Run Step ③ again.")
    _bg = fd.BG[background_sound]
    opts = {"source_lang": original_language, "target_lang": new_language, "make": _make,
            "asr": dict(_svc["asr"]), "translator": dict(_svc["translator"]), "voice": _voice,
            "fit": fd.FIT[when_the_voice_runs_long], "background": _bg,
            "bg_volume": round(volume * 0.4, 3) if _bg == "original" else volume,
            "burn_subs": bool(subtitles_on_the_video), "sub_size": int(subtitle_size), "sub_margin": int(subtitle_height),
            "speed": float(video_speed), "height": 720 if smaller_file_720p else None, "logo": _logo,
            "glossary": names, "clean": bool(family_friendly), "out_dir": OUT_DIR}
    for _part in ("asr", "translator"):
        opts[_part]["key"] = fd.key_for(opts[_part]["provider"], opts[_part].get("key"))
    if _font:
        opts["font"] = _font
    if family_friendly and opts["translator"]["provider"] in ("google", "deepl"):
        print("Note: family-friendly needs an AI translator (Gemini, Groq, OpenRouter...). Set one in Step ②.")
    _chips = [f"{original_language} → {new_language}", make]
    if _make == "dub":
        _chips += [f"Voice: {voice_engine}, {gender}", f"Background: {background_sound}"]
    RESULTS = fd.run(_rows, opts, _chips, review=check_the_translation_first)
    RESULT = next((res for _, res in reversed(RESULTS) if res), None)
    fd.deliver(RESULTS, OUT_DIR, to_drive=save_to_google_drive)
'''

DOWNLOAD = '''#@title ④ Download again (if the download didn't start) { display-mode: "form" }
what = "Video" #@param ["Video", "Subtitles (.srt)", "Original-language subtitles (.srt)", "Everything (.zip)"]
try:
    from freedub import colab as fd
except ImportError:
    raise SystemExit("Run Step ① first.")
fd.download_again(globals().get("RESULTS"), what, "/content/out")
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
      "cells": [md(INTRO), code(SETUP), code(SERVICES), code(DUB), code(DOWNLOAD)]}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notebooks", "FreeDub.ipynb")
with open(out, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("wrote", out)
