"""Offline checks for the phone (Colab) helpers: python3 tests/test_colab.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from freedub import colab as fd, tts  # noqa: E402

tts.edge_voices = lambda: [{"ShortName": "en-US-AndrewNeural", "Locale": "en-US", "Gender": "Male"},
                           {"ShortName": "en-US-AvaNeural", "Locale": "en-US", "Gender": "Female"}]
fd.secret = lambda name: "from-secrets" if name == "GEMINI_API_KEY" else ""

# voices: short names, labels and ids all work
assert fd.resolve_voice("edge", "English", "Male", "Automatic") == ""
assert fd.resolve_voice("edge", "English", "Male", "andrew") == "en-US-AndrewNeural"
assert fd.resolve_voice("edge", "English", "Male", "Ava (Female, en-US)") == "en-US-AvaNeural"
assert fd.resolve_voice("edge", "English", "Male", "en-US-AvaNeural") == "en-US-AvaNeural"
assert fd.resolve_voice("elevenlabs", "English", "Male", "abc123") == "abc123"
v = fd.voice_settings("Free (Edge)", "Female", "Automatic", 10, "English", fd.DEFAULT_SERVICES)
assert v["rate"] == "+10%" and v["provider"] == "edge", v
try:
    fd.voice_settings("Google", "Male", "", 0, "English", fd.DEFAULT_SERVICES)
    raise AssertionError("Google voice without a key should stop")
except fd.Fatal as e:
    assert "GOOGLE_API_KEY" in str(e)
print("OK voices")

# services: secrets, models, wrong-service models
s = fd.services("Groq (free key)", "", "large-v3-turbo", "", "Gemini (free key, best)", "", "Automatic", "")
assert s["asr"]["model"] == "whisper-large-v3", s["asr"]          # a PC Whisper size isn't a Groq model
assert s["translator"]["model"] == "" and fd.key_for("gemini", "") == "from-secrets"
print("OK services")

# videos and subtitles pair up; the .srt language decides how it's used
d = tempfile.mkdtemp()
def touch(name, text="1\n00:00:01,000 --> 00:00:02,000\nhello there\n"):
    p = os.path.join(d, name)
    open(p, "w", encoding="utf-8").write(text)
    return p
a, b, c = touch("a.mp4", ""), touch("b.mp4", ""), touch("c.mov", "")
sb = touch("b_en.srt")
sc = touch("c.srt", "1\n00:00:01,000 --> 00:00:02,000\n你好\n")
rows = fd.pair_up([a, b, c, sb, sc], "English")
assert rows[0] == {"video": a}
assert rows[1] == {"video": b, "srt": sb}
assert rows[2] == {"video": c, "source_srt": sc}, rows[2]
print("OK pairing")

assert fd.done_text({"stats": {"length_out": 75.2, "stretched": 3, "voice_chars": 1284}}) == \
    "Done ✓  1:15 long  ·  slowed in 3 spots  ·  1,284 voice characters"
print("OK done text")
