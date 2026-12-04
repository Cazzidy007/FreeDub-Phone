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
3. Tap ▶ on **Step ②** to open the FreeDub panel. Pick your languages and voice (▶ Hear it to listen).
4. Tap ▶ on **Step ③ Start**, pick your videos, and wait. The finished video downloads to your phone.

Free Groq and Gemini keys (optional) go in the panel's **🔑 Services & keys**, or in Colab's 🔑 Secrets.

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

PANEL = '''#@title ② FreeDub: your settings (tap ▶ to open the panel) { display-mode: "form" }
#@markdown Tick this to keep your settings in Google Drive for next time. Colab forgets them when the session ends.
remember_my_settings = False #@param {type:"boolean"}
try:
    from freedub import colab_app as app
except ImportError:
    raise SystemExit("Run Step ① first.")
app.show(remember=remember_my_settings)
'''

START = '''#@title ③ Start ▶ (pick your videos and dub them) { display-mode: "form" }
try:
    from freedub import colab_app as app
except ImportError:
    raise SystemExit("Run Step ① first.")
RESULTS = app.start()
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
      "cells": [md(INTRO), code(SETUP), code(PANEL), code(START), code(DOWNLOAD)]}
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notebooks", "FreeDub.ipynb")
with open(out, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("wrote", out)
