"""Small shared helpers: ffmpeg, subtitles, retries."""
import os
import re
import shutil
import subprocess
import time

SR = 24000                                   # sample rate of every voice clip we handle
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
DUR_RE = re.compile(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)")
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯豈-﫿]")
RETRY_WAITS = (0, 5, 15, 30, 60, 120)


class Fatal(Exception):
    """An error that retrying won't fix (bad key, unknown voice, service not enabled)."""


def log_nothing(msg, progress=None):
    pass


def find_ffmpeg():
    """ffmpeg next to the app, on the PATH, or where winget / the usual installs put it."""
    import glob
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("ffmpeg.exe", "ffmpeg"):
        for d in (here, os.path.dirname(here), os.path.join(os.path.dirname(here), "ffmpeg", "bin")):
            p = os.path.join(d, name)
            if os.path.isfile(p):
                return p
    found = shutil.which("ffmpeg")
    if found:
        return found
    if os.name == "nt":
        la = os.environ.get("LOCALAPPDATA", "")
        spots = [os.path.join(la, "Microsoft", "WinGet", "Links", "ffmpeg.exe"),
                 r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"]
        spots += glob.glob(os.path.join(la, "Microsoft", "WinGet", "Packages", "*FFmpeg*", "*", "bin", "ffmpeg.exe"))
        for p in spots:
            if os.path.isfile(p):
                return p
    return ""


def run(cmd, **kw):
    return subprocess.run(cmd, creationflags=NO_WINDOW, **kw)


def media_seconds(ffmpeg, path):
    r = run([ffmpeg, "-hide_banner", "-nostdin", "-i", path],
            capture_output=True, text=True, errors="replace")
    m = DUR_RE.search(r.stderr)
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def video_info(ffmpeg, path):
    """(width, height, fps) of the first video stream."""
    r = run([ffmpeg, "-hide_banner", "-nostdin", "-i", path],
            capture_output=True, text=True, errors="replace")
    w = h = 0
    fps = 30.0
    for line in r.stderr.splitlines():
        if "Video:" in line:
            m = re.search(r"\b(\d{2,5})x(\d{2,5})\b", line)
            if m:
                w, h = int(m.group(1)), int(m.group(2))
            m = re.search(r"([\d.]+) fps", line) or re.search(r"([\d.]+) tbr", line)
            if m:
                try:
                    fps = float(m.group(1)) or 30.0
                except ValueError:
                    pass
            break
    return w, h, min(fps, 60.0)


def secs(t):
    h, m, s = t.strip().replace(".", ",").split(":")
    s, ms = (s.split(",") + ["0"])[:2]
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000


def ts(x):
    ms = int(round(max(0.0, x) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_srt(path):
    raw = open(path, encoding="utf-8-sig", errors="replace").read().replace("\r\n", "\n")
    out = []
    for b in re.split(r"\n\s*\n", raw.strip()):
        ls = b.split("\n")
        for k, l in enumerate(ls):
            if "-->" in l:
                a, z = l.split("-->")
                text = " ".join(x.strip() for x in ls[k + 1:] if x.strip())
                text = re.sub(r"<[^>]+>", "", text)
                if text:
                    out.append((secs(a), secs(z), text))
                break
    out.sort(key=lambda x: x[0])
    return out


def write_srt(path, lines):
    blocks = [f"{i}\r\n{ts(s)} --> {ts(max(e, s + 0.3))}\r\n{t}\r\n"
              for i, (s, e, t) in enumerate(lines, 1)]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(blocks))


def with_retries(what, fn, cancel=None, log=log_nothing, waits=RETRY_WAITS):
    """Run fn, retrying network hiccups with growing waits. Fatal errors are not retried.
    Returns None if cancelled."""
    err = None
    for wait in waits:
        if cancel is not None and cancel.is_set():
            return None
        if wait:
            log(f"{what}: no answer ({err}), trying again in {wait}s")
            for _ in range(int(wait * 10)):
                if cancel is not None and cancel.is_set():
                    return None
                time.sleep(0.1)
        try:
            return fn()
        except Fatal:
            raise
        except Exception as e:                        # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:160]}"
    raise RuntimeError(f"{what} still failed after {len(waits)} tries ({err}).")


def http_error(service, r):
    """Turn a failed HTTP response into a readable error. Key and permission problems are Fatal."""
    try:
        msg = r.json()
        if isinstance(msg, dict):
            msg = msg.get("error", msg.get("detail", msg.get("message", msg)))
        if isinstance(msg, dict):
            msg = msg.get("message", msg)
    except Exception:                                  # noqa: BLE001
        msg = r.text
    msg = str(msg)[:300]
    if r.status_code in (400, 401, 403, 404, 422):
        raise Fatal(f"{service} said {r.status_code}: {msg}")
    raise RuntimeError(f"{service} error {r.status_code}: {msg}")


TRIM = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-50dB,afade=t=in:d=0.04,areverse,"
        "afade=t=in:d=0.01")


def pcm_of(ffmpeg, path, tempo=1.0, trim=False):
    """Decode any audio file to raw mono 16-bit PCM at SR. trim cuts the silence
    voice services add at both ends; tempo speeds it up without changing pitch."""
    af, t = ([TRIM] if trim else []), tempo
    while t > 2.0:
        af.append("atempo=2.0")
        t /= 2.0
    if abs(t - 1.0) > 1e-3:
        af.append(f"atempo={t:.4f}")
    cmd = [ffmpeg, "-v", "error", "-i", path]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-ar", str(SR), "-ac", "1", "-f", "s16le", "-"]
    r = run(cmd, capture_output=True)
    if r.returncode != 0 and trim:                     # very old ffmpeg: skip the trim
        return pcm_of(ffmpeg, path, tempo, False)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
    return r.stdout


def clean_text(t):
    """No em/en dashes, tidy spaces around punctuation."""
    t = t.replace("—", ", ").replace("–", ", ")
    t = re.sub(r"\s+([,.!?;:])", r"\1", t)
    t = re.sub(r",\s*,", ",", t)
    return re.sub(r"\s+", " ", t).strip(" ,")
