"""Unit tests for translation plumbing and SRT helpers (no network)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from freedub import translate as T

calls = []
def fake_gemini(prompt, key, model=None, **_):
    calls.append(prompt)
    n = int(prompt.split("Translate these ")[1].split(" ")[0])
    return "```json\n" + json.dumps([f"Line {i} — with Xiaoxi" for i in range(1, n + 1)]) + "\n```"
T.gemini = fake_gemini
out = T.translate_lines([f"中文{i}" for i in range(45)], "Chinese", "English", "zh-CN", "en",
                        provider="gemini", key="k", glossary="Xiaoxi=Lucy; 小泉=Jack", clean=True)
assert len(out) == 45 and all("Lucy" in x and "—" not in x for x in out), out[:3]
assert len(calls) == 2 and "family-friendly" in calls[0] and "Xiaoxi = Lucy" in calls[0]
print("OK gemini batching, glossary, clean rule, dash removal:", out[0])

# wrong count -> retries then falls back to Google for that chunk
T.gemini = lambda p, k, m=None, **_: json.dumps(["only one"])
T.google_free = lambda text, sl, tl: "\n".join("G:" + l for l in text.split("\n"))
import freedub.util as U
U.RETRY_WAITS = (0,)
orig = T.with_retries
T.with_retries = lambda what, fn, cancel=None, log=None, waits=None: orig(what, fn, cancel, log or U.log_nothing, (0,))
out = T.translate_lines(["一", "二", "三"], "Chinese", "English", "zh-CN", "en", provider="gemini", key="k")
assert out == ["G:一", "G:二", "G:三"], out
print("OK fallback to Google when the AI miscounts")

# openai-compatible preset routes to chat()
seen = {}
def fake_chat(prompt, key, model=None, base_url=None, service=None, **_):
    seen.update(model=model, base_url=base_url)
    return json.dumps(["a", "b"])
T.chat = fake_chat
T.translate_lines(["x", "y"], "English", "Spanish", "en", "es", provider="groq", key="k")
assert seen["base_url"].startswith("https://api.groq.com") and seen["model"] == "llama-3.3-70b-versatile", seen
print("OK groq preset:", seen)
