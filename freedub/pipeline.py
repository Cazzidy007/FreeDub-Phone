"""The whole job for one video: speech to text, translation, voice, final video.

    from freedub import dub
    result = dub("story.mp4", {"target_lang": "English"})

Everything slow or paid is cached in <name>_work next to the output, so running the same
video again (after a crash, or with a different voice) only redoes what changed.
"""
import json
import re
import os
import threading

from . import asr, models, sync, translate, tts, video
from .languages import LANGS, default_edge_voice, name_of_code, speech_code, translate_code
from .util import (CJK, clean_text, find_ffmpeg, log_nothing, media_seconds, parse_srt, run,
                   video_info, write_srt)

ENCODES_AT_ONCE = 2                    # finished videos built at the same time when running several
ENCODE_GATE = threading.BoundedSemaphore(ENCODES_AT_ONCE)

DEFAULTS = {
    "source_lang": "Auto-detect",      # language spoken in the video
    "target_lang": "English",          # language to dub / subtitle into
    "make": "dub",                     # dub: new voice + subtitles | subs: subtitles only | srt: files only
    "asr": {"provider": "whisper"},    # speech to text (see asr.py)
    "translator": {"provider": "google"},
    "voice": {"provider": "edge", "name": "", "gender": "Male", "rate": "+0%"},
    "fit": "slow",                     # slow: slow the video where the voice runs long | speed: speed up the voice
    "background": "music",             # music: keep music, remove voices | original | none | path to a file
    "bg_volume": None,                 # default 0.35 for music, 0.12 for the original audio
    "burn_subs": True,
    "sub_size": 13, "sub_margin": 40, "font": "Noto Sans",
    "speed": 1.0,                      # play the finished video faster, e.g. 1.1
    "height": None,                    # e.g. 720 for a smaller file
    "glossary": "",                    # "Lin Xiaoxi=Lucy; Xiao Quan=Jack"
    "clean": False,                    # AI translators: keep it family-friendly
    "srt": None,                       # ready translated subtitles: skips speech to text and translation
    "source_srt": None,                # ready original-language subtitles: skips speech to text
    "music_on_cpu": False,             # keep music even without a GPU (slow)
    "logo": None,                      # your own logo: {"path", "position": "top right", "size": 0.12, "opacity": 0.9}
    "review": None,                    # optional function(lines, source_texts) -> edited lines, or None to stop
    "workers": 4,
    "out_dir": None,
    "ffmpeg": None,
}


def _merge(opts):
    o = json.loads(json.dumps(DEFAULTS))
    for k, v in (opts or {}).items():
        if isinstance(v, dict) and isinstance(o.get(k), dict):
            o[k].update({a: b for a, b in v.items() if b not in (None, "")})
        elif v is not None:
            o[k] = v
    return o


def dub(video_path, opts=None, log=log_nothing, cancel=None):
    """Returns {'video', 'srt', 'source_srt', 'stats'} (paths may be None)."""
    o = _merge(opts)
    cancel = cancel or threading.Event()
    ff = o["ffmpeg"] or find_ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg not found. Install it (Colab already has it).")
    if not os.path.isfile(video_path):
        raise RuntimeError(f"Video not found: {video_path}")
    stem = os.path.splitext(os.path.basename(video_path))[0]
    out_dir = o["out_dir"] or os.path.dirname(os.path.abspath(video_path))
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(out_dir, stem + "_work")
    os.makedirs(work, exist_ok=True)
    total = media_seconds(ff, video_path)
    if not total:
        raise RuntimeError("Couldn't read the video's length. Is it a real video file?")
    tgt = o["target_lang"]
    if tgt not in LANGS:
        raise RuntimeError(f"Unknown target language: {tgt}")
    tgt_code = LANGS[tgt][1]
    stats = {"length_in": total}
    out_srt = os.path.join(out_dir, f"{stem}_{LANGS[tgt][0]}.srt")
    src_srt = None

    # 1 + 2: subtitles in the target language
    if o["srt"]:
        lines = parse_srt(o["srt"])
        if not lines:
            raise RuntimeError("No lines found in the subtitle file.")
        lines = sync.group_lines(lines, max_chars=260)
        src_texts = None
    else:
        src_name = o["source_lang"]
        if o["source_srt"]:
            segs = parse_srt(o["source_srt"])
            found = speech_code(src_name)
        else:
            a = dict(o["asr"])
            a["model"], warn = models.fit("asr", a.get("provider", "whisper"), a.get("model"))
            if warn:
                log(warn)
            tag = re.sub(r"[^A-Za-z0-9.-]+", "-", a.get("model") or "default")
            cache = os.path.join(work, f"transcript_{a.get('provider')}_{tag}_{speech_code(src_name) or 'auto'}.json")
            if os.path.isfile(cache):
                j = json.load(open(cache, encoding="utf-8"))
                segs, found = [tuple(x) for x in j["segments"]], j.get("language")
            else:
                audio = os.path.join(work, "speech.mp3")
                if not os.path.isfile(audio):
                    log("pulling out the audio")
                    video.extract_audio(ff, video_path, audio)
                log(f"turning speech into text ({a.get('provider')}{', ' + a['model'] if a.get('model') else ''})")
                segs, found = asr.transcribe(audio, a.get("provider", "whisper"), speech_code(src_name),
                                             a.get("key"), a.get("model"), a.get("base_url"), ff, log)
                if not segs:
                    raise RuntimeError("No speech was found in the video.")
                with open(cache, "w", encoding="utf-8") as f:
                    json.dump({"segments": segs, "language": found}, f, ensure_ascii=False)
        if src_name.startswith("Auto"):
            src_name = name_of_code(str(found or "")[:2].lower()) or (str(found).capitalize() if found else "")
            if src_name:
                log(f"the video is in {src_name}")
        cjk = any(CJK.search(t) for _, _, t in segs[:20])
        segs = sync.group_lines(segs, max_chars=90 if cjk else 220, joiner="" if cjk else " ")
        src_srt = os.path.join(out_dir, f"{stem}_{(speech_code(src_name) if src_name in LANGS else 'orig')}.srt")
        write_srt(src_srt, segs)
        if src_name == tgt:                            # same language: just tidy it up
            texts = [clean_text(t) for _, _, t in segs]
        else:
            t = dict(o["translator"])
            t["model"], warn = models.fit("translator", t.get("provider", "google"), t.get("model"))
            if warn:
                log(warn)
            log(f"translating {len(segs)} lines to {tgt} ({t.get('provider')}{', ' + t['model'] if t.get('model') else ''})")
            texts = translate.translate_lines(
                [x for _, _, x in segs], src_name, tgt,
                translate_code(src_name) if src_name in LANGS else "auto", tgt_code,
                t.get("provider", "google"), t.get("key"), t.get("model"), t.get("base_url"),
                o["glossary"], o["clean"], os.path.join(work, "translations.json"), cancel, log)
            if texts is None:
                return None
        lines = [(s, e, x) for (s, e, _), x in zip(segs, texts) if x]
        src_texts = [x for (_, _, x), y in zip(segs, texts) if y]
    if callable(o.get("review")):                      # let the person check the translation first
        saved = os.path.join(work, "reviewed.json")
        if os.path.isfile(saved):
            try:
                old = [tuple(x) for x in json.load(open(saved, encoding="utf-8"))]
                if [x[:2] for x in old] == [x[:2] for x in lines]:
                    lines = old
            except Exception:                          # noqa: BLE001
                pass
        log("waiting for you to check the translation")
        edited = o["review"](lines, src_texts)
        if edited is None:
            return None
        lines = [(s, e, clean_text(t)) for s, e, t in edited if t.strip()]
        with open(saved, "w", encoding="utf-8") as f:
            json.dump(lines, f, ensure_ascii=False)
    write_srt(out_srt, lines)
    stats["lines"] = len(lines)
    log(f"subtitles ready: {len(lines)} lines")
    result = {"video": None, "srt": out_srt, "source_srt": src_srt, "stats": stats}
    if o["make"] == "srt":
        return result

    style = video.subtitle_style(o["font"], o["sub_size"], o["sub_margin"])
    out_mp4 = os.path.join(out_dir, f"{stem}_{LANGS[tgt][0]}.mp4")

    # subtitles only: keep the original sound, burn the translation in
    if o["make"] == "subs":
        burn = os.path.join(work, "burn.srt")
        sync.subtitle_track(lines, [(s, e) for s, e, _ in lines], burn)
        _burn_only(ff, video_path, out_mp4, burn, style, o, total, log)
        result["video"] = out_mp4
        return result

    # 3: the voice
    v = o["voice"]
    vp = v.get("provider", "edge")
    name = v.get("name") or ""
    if vp == "edge":
        name = name or default_edge_voice(tgt, v.get("gender", "Male"))
        name = tts.resolve_edge_voice(name, LANGS[tgt][2], v.get("gender", "Male"))
    log(f"voice: {name or 'default'} ({vp})")
    paths, chars = tts.voice_lines(lines, os.path.join(work, "voice"), vp, name, v.get("rate", "+0%"),
                                   v.get("key"), v.get("model"), v.get("base_url"), o["workers"], cancel, log)
    if cancel.is_set():
        return None
    stats["voice_chars"] = chars

    # 4: place it on the picture
    wav = os.path.join(work, "voice_track.wav")
    report = os.path.join(work, "sync.txt")
    if o["fit"] == "slow":
        st = sync.build_slow(ff, lines, paths, total, wav, log, o["workers"], report)
    else:
        st = sync.build_speed(ff, lines, paths, total, wav, log, o["workers"], report)
    stats.update({k: st[k] for k in st if k not in ("placed", "terms")})
    stats["stretched"] = len(st["terms"])

    # background sound
    bg, vol = None, o["bg_volume"]
    if o["background"] == "music":
        bg = video.separate_music(ff, video_path, work, log, allow_cpu=o.get("music_on_cpu", False))
        vol = 0.35 if vol is None else vol
    elif o["background"] == "original":
        bg, vol = video_path, (0.12 if vol is None else vol)
    elif o["background"] and o["background"] != "none" and os.path.isfile(o["background"]):
        bg, vol = o["background"], (0.25 if vol is None else vol)

    burn = None
    if o["burn_subs"]:
        bp = os.path.join(work, "burn.srt")
        sync.subtitle_track(lines, st["placed"], bp)
        burn = (bp, style)
    retime = (st["terms"], video_info(ff, video_path)[2]) if st["terms"] else None
    lg = o.get("logo") or {}
    logo = ((lg.get("path"), lg.get("position", "top right"), lg.get("size", 0.12), lg.get("opacity", 0.9))
            if lg.get("path") else None)
    if not ENCODE_GATE.acquire(blocking=False):
        log("voice ready, waiting for a free slot to build the video")
        while not ENCODE_GATE.acquire(timeout=0.5):
            if cancel.is_set():
                return None
    try:
        log("building the final video")
        done = video.mux(ff, video_path, wav, out_mp4, st["new_total"], background=bg, bg_volume=vol or 0.0,
                         burn=burn, retime=retime, speed=float(o["speed"] or 1.0), height=o["height"],
                         logo=logo, log=log, cancel=cancel)
    finally:
        ENCODE_GATE.release()
    if done is None:
        return None
    got = media_seconds(ff, out_mp4)
    stats["length_out"] = got
    write_srt(os.path.join(out_dir, f"{stem}_{LANGS[tgt][0]}_timed.srt"),
              [(a / float(o["speed"] or 1.0), b / float(o["speed"] or 1.0), t)
               for (a, b), (_, _, t) in zip(st["placed"], lines)])
    result["video"] = out_mp4
    log("done")
    return result


def _burn_only(ff, video_path, out, srt, style, o, total, log):
    """Subtitles only: original picture and sound, translation drawn on."""
    vf = []
    _, h, _ = video_info(ff, video_path)
    if o["height"] and h and h > o["height"]:
        vf.append(f"scale=-2:{int(o['height'])}")
    vf.append(f"subtitles={os.path.basename(srt)}:force_style='{style}'")
    kbps = video.video_kbps(ff, video_path, total)
    err = ""
    for venc in video.encoders(ff, kbps):
        r = run([ff, "-y", "-hide_banner", "-loglevel", "error", "-i", video_path, "-vf", ",".join(vf),
                 *venc, "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out],
                cwd=os.path.dirname(os.path.abspath(srt)), capture_output=True, text=True, errors="replace")
        if r.returncode == 0:
            return out
        err = r.stderr
    raise RuntimeError("Couldn't build the video: " + err[-600:])
