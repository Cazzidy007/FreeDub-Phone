"""End-to-end test with fake providers (no network): python3 tests/test_pipeline.py"""
import os, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from freedub import asr, translate, tts, video, dub
from freedub.util import media_seconds, parse_srt

D = tempfile.mkdtemp(prefix="freedub_test_")
V = os.path.join(D, "story.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=30",
                "-f", "lavfi", "-i", "sine=f=300", "-t", "30", "-c:v", "libx264", "-preset", "veryfast",
                "-c:a", "aac", "-shortest", V], check=True)

ZH = [(1.0, 4.0, "你好，我是小希。"), (4.2, 6.0, "今天天气很好。"), (8.0, 11.0, "我们去吃饭吧！"),
      (11.2, 12.0, "好。"), (15.0, 20.0, "这是一个很长很长的句子，需要更多的时间来读完它。"),
      (22.0, 26.0, "再见，明天见。")]
calls = {"asr": 0}

def fake_asr(audio, **kw):
    calls["asr"] += 1
    assert os.path.getsize(audio) > 0
    return ZH, "zh"
asr.PROVIDERS["whisper"] = fake_asr

def fake_google(text, sl, tl):
    return "\n".join(f"English line about {len(l)} chars long, translated nicely for the voice"
                     for l in text.split("\n"))
translate.google_free = fake_google

def fake_edge(text, voice, rate, path, **kw):
    d = len(text) / 15
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=f=600:d={d:.2f}",
                    "-ar", "24000", "-ac", "1", path], check=True)
tts.PROVIDERS["edge"] = fake_edge
tts.edge_voices = lambda: []

music = os.path.join(D, "music.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=10",
                "-ac", "2", music], check=True)
video.separate_music = lambda ff, v, w, log=None, allow_cpu=False: music

def log(m, progress=None):
    pass

for name, opts in [
    ("slow+music+speed1.1+720p", {"target_lang": "English", "fit": "slow", "speed": 1.1, "height": 480,
                                  "glossary": "小希=Lucy"}),
    ("speed mode, no bg", {"target_lang": "Hindi", "fit": "speed", "background": "none"}),
    ("subs only", {"target_lang": "English", "make": "subs"}),
    ("srt only", {"target_lang": "Spanish", "make": "srt"}),
]:
    out = os.path.join(D, name.replace(" ", "_").replace(",", "").replace("+", "_"))
    opts["out_dir"] = out
    r = dub(V, opts, log)
    n = len(parse_srt(r["srt"]))
    info = f"lines={n}"
    if r["video"]:
        info += f" video={os.path.basename(r['video'])} len={media_seconds('ffmpeg', r['video']):.1f}s"
        info += f" stats={ {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r['stats'].items()} }"
    print(f"OK {name}: {info}")

# second run of the first job must reuse the cached transcript
before = calls["asr"]
dub(V, {"target_lang": "English", "out_dir": os.path.join(D, "slow_music_speed1.1_720p"), "make": "srt"}, log)
assert calls["asr"] == before, "transcript not cached"
print("OK cache reused; files in", D)
