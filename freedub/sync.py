"""Placing the voice on the picture.

Two ways to handle a translation that runs longer than the original line:
  slow  - the voice keeps its natural pace, and that stretch of video is slowed down to
          make room (like pyVideoTrans). Every line starts exactly with its scene.
  speed - the video keeps its length and the voice is sped up just enough to stay in sync.
"""
import wave
from concurrent.futures import ThreadPoolExecutor

from .util import CJK, SR, log_nothing, pcm_of, ts, write_srt

EARLY = 0.25          # speed mode: a line may start this much before its original line
BREATH = 0.15         # pause kept after each line so lines never run into each other
VOICE_NUDGE = 1.1     # slow mode: a long line may first be read up to 10% faster
MAX_STRETCH = 3.0     # slow mode: the picture is never slowed below a third of its speed


def group_lines(lines, max_gap=0.45, max_dur=12.0, max_chars=None, joiner=" "):
    """Join neighbouring lines with no real pause between them into one passage, so the
    voice reads them in one breath instead of as separate announcements."""
    out = []
    for s, e, t in lines:
        if out:
            ps, pe, pt = out[-1]
            if (s - pe <= max_gap and e - ps <= max_dur
                    and (max_chars is None or len(pt) + len(t) <= max_chars)):
                sep = joiner
                if not joiner and pt and pt[-1] not in "。！？!?…；;，,、：:」』”":
                    sep = "，"
                out[-1] = (ps, e, pt + sep + t)
                continue
        out.append((s, e, t))
    return out


def _measure(ffmpeg, paths, tempo, workers):
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        return list(ex.map(lambda p: pcm_of(ffmpeg, p, tempo, True), paths))


def _write_wav(path, buf):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(buf))


def build_slow(ffmpeg, lines, paths, total, out_wav, log=log_nothing, workers=4, report=None,
               nudge=VOICE_NUDGE):
    """Slow-video mode. Returns stats including 'terms': [(start, length, factor)] stretches
    for the video, and 'new_total', the video length after slowing."""
    n = len(lines)
    nexts = [lines[i + 1][0] if i + 1 < n else total for i in range(n)]
    log("measuring the voice clips")
    clips = _measure(ffmpeg, paths, 1.0, workers)
    shift, terms, placed, rows, final = 0.0, [], [], [], []
    for i, ((s, _, text), nx, p) in enumerate(zip(lines, nexts, paths)):
        pcm = clips[i]
        d = len(pcm) / 2 / SR
        slot = max(0.05, nx - s)
        need = (d + BREATH) / slot
        v = 1.0
        if need > 1.0:
            v = min(nudge, need)
            if need / v > MAX_STRETCH:                 # extreme line: let the voice take more
                v = min(2.0, need / MAX_STRETCH)
            if v > 1.01:
                pcm = pcm_of(ffmpeg, p, v, True)
                d = len(pcm) / 2 / SR
        r = max(1.0, (d + BREATH) / slot)
        start = s + shift
        if r > 1.001:
            terms.append((s, slot, r))
            shift += slot * (r - 1)
        final.append((start, pcm))
        placed.append((start, start + d))
        rows.append(f"{i + 1:4d}  {ts(s)}  now at {ts(start)}  video slowed {r:.2f}x  voice {v:.2f}x  {text[:70]}")
        if i % 50 == 0:
            log(f"placing lines {i + 1}/{n}", progress=(i + 1) / n)
    new_total = total + shift
    buf = bytearray(int(new_total * SR) * 2)
    for start, pcm in final:
        a = int(start * SR) * 2
        b = min(len(buf), a + len(pcm))
        if b > a:
            buf[a:b] = pcm[:b - a]
    _write_wav(out_wav, buf)
    if report:
        with open(report, "w", encoding="utf-8") as f:
            f.write(f"video slowed in {len(terms)} places, {shift:.1f}s added\n" + "\n".join(rows) + "\n")
    return {"placed": placed, "terms": terms, "new_total": new_total, "added": shift,
            "max_stretch": max((r for _, _, r in terms), default=1.0)}


def _simulate(starts, nexts, durs, g, max_speed):
    cursor, lates = 0.0, []
    for s, nx, d0 in zip(starts, nexts, durs):
        d = d0 / g
        pos = max(s, cursor)
        if d > nx - pos and cursor < s:
            pos = max(cursor, s - EARLY, 0.0)
        room = max(0.3, nx - pos)
        if d > room:
            late = pos - s
            cap = max(g, max_speed if late < 0.25 else min(2.0, max_speed + 0.35))
            d = d0 / min(cap, d0 / room)
        lates.append(max(0.0, pos - s))
        cursor = pos + d + BREATH
    return lates


def _in_sync(lates):
    if not lates:
        return True
    return sum(x > 0.5 for x in lates) <= max(1, 0.03 * len(lates)) and max(lates) <= 2.0


def build_speed(ffmpeg, lines, paths, total, out_wav, log=log_nothing, workers=4, report=None,
                max_speed=1.35):
    """Speed-up mode: the video keeps its length; the voice is sped up evenly by the least
    amount that keeps it on the picture, and single long lines a bit more."""
    n = len(lines)
    nexts = [lines[i + 1][0] if i + 1 < n else total for i in range(n)]
    log("measuring the voice clips")
    clips = _measure(ffmpeg, paths, 1.0, workers)
    starts, durs = [s for s, _, _ in lines], [len(c) / 2 / SR for c in clips]
    g = 1.0
    while g < 1.6 and not _in_sync(_simulate(starts, nexts, durs, g, max_speed)):
        g = round(g + 0.025, 3)
    if g > 1.01:
        log(f"speeding the whole voice up {g:.2f}x to stay in sync")
        clips = _measure(ffmpeg, paths, g, workers)
    buf = bytearray(int(total * SR) * 2)
    cursor, lates, rows, placed = 0.0, [], [], []
    for i, ((s, _, text), p, nx) in enumerate(zip(lines, paths, nexts)):
        pcm, speed = clips[i], g
        d = len(pcm) / 2 / SR
        pos = max(s, cursor)
        if d > nx - pos and cursor < s:
            pos = max(cursor, s - EARLY, 0.0)
        room = max(0.3, nx - pos)
        if d > room:
            late = pos - s
            cap = max(g, max_speed if late < 0.25 else min(2.0, max_speed + 0.35))
            want = min(cap, g * d / room)
            if want > g * 1.02:
                pcm, speed = pcm_of(ffmpeg, p, want, True), want
                d = len(pcm) / 2 / SR
        a = int(pos * SR) * 2
        b = min(len(buf), a + len(pcm))
        if b > a:
            buf[a:b] = pcm[:b - a]
        cursor = pos + d + BREATH
        placed.append((pos, pos + d))
        lates.append(max(0.0, pos - s))
        rows.append(f"{i + 1:4d}  {ts(s)}  voice at {ts(pos)}  late {lates[-1]:5.2f}s  speed {speed:.2f}x  {text[:70]}")
        if i % 50 == 0:
            log(f"placing lines {i + 1}/{n}", progress=(i + 1) / n)
    _write_wav(out_wav, buf)
    if report:
        with open(report, "w", encoding="utf-8") as f:
            f.write(f"whole voice sped up {g:.2f}x\n" + "\n".join(rows) + "\n")
    return {"placed": placed, "terms": [], "new_total": total, "speed": g,
            "late": max(lates, default=0.0)}


def subtitle_track(lines, placed, path, max_chars=84):
    """Subtitles timed to when the voice says each line. Long lines are shown in pieces."""
    out = []
    for i, ((_, _, text), (a, z)) in enumerate(zip(lines, placed)):
        nxt = placed[i + 1][0] if i + 1 < len(placed) else z + 2.0
        end = max(z + 0.3, a + 1.0)
        end = max(a + 0.3, min(end, nxt - 0.05))
        cjk = bool(CJK.search(text))
        limit = max_chars // 2 if cjk else max_chars
        n = max(1, -(-len(text) // limit))
        if cjk:                                        # no spaces: cut by characters
            size = -(-len(text) // n)
            parts = [text[k:k + size] for k in range(0, len(text), size)]
        else:
            words, parts, cur = text.split(), [], ""
            size = len(text) / n
            for w in words:
                if cur and len(cur) + 1 + len(w) > size + 12 and len(parts) < n - 1:
                    parts.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            parts.append(cur)
        total = sum(len(x) for x in parts) or 1
        t = a
        for k, part in enumerate(parts):
            t2 = end if k == len(parts) - 1 else t + (end - a) * len(part) / total
            out.append((t, t2, part))
            t = t2
    write_srt(path, out)
