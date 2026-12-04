"""ffmpeg work: pulling out the audio, removing the original voices, building the final video."""
import os
import re
import subprocess
import sys
import threading

from .util import log_nothing, media_seconds, run, video_info

ENCODER_ORDER = ("h264_nvenc", "h264_videotoolbox", "h264_qsv", "h264_amf", "libx264")
_ENCODERS = {}


def extract_audio(ffmpeg, video, out, rate=16000, kbps=32):
    """Small mono MP3 for speech-to-text (a 25 minute video is about 6 MB)."""
    r = run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", video, "-vn", "-ac", "1",
             "-ar", str(rate), "-b:a", f"{kbps}k", out], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise RuntimeError("Couldn't read the audio: " + r.stderr[-300:])
    return out


def _demucs_worker(in_wav, out_wav):
    """Runs in its own process: split the original sound with Demucs and keep everything
    except the voices. Reads and writes plain 16-bit WAV (no torchaudio file handling)."""
    import wave as wv
    import numpy as np
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    with wv.open(in_wav, "rb") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    x = torch.from_numpy(data.reshape(-1, ch).T.astype(np.float32) / 32768.0)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = get_model("htdemucs")
    model.eval()
    ref = x.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        src = apply_model(model, ((x - mean) / std)[None], device=dev, split=True, overlap=0.25,
                          progress=False)[0]
    src = src * std + mean
    keep = [i for i, n in enumerate(model.sources) if n != "vocals"]
    music = src[keep].sum(0).clamp(-1, 1)
    pcm = (music.T.contiguous().numpy() * 32767).astype(np.int16)
    with wv.open(out_wav, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def has_gpu():
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:                                  # noqa: BLE001
        return False


def separate_music(ffmpeg, video, work, log=log_nothing, allow_cpu=False):
    """Remove the original voices and keep the background music and sound effects with
    Demucs (free; a few minutes on a GPU, very slow on a CPU). Returns the music file or None."""
    out = os.path.join(work, "music.wav")
    if os.path.isfile(out) and os.path.getsize(out) > 1000:
        return out
    try:
        import demucs  # noqa: F401
    except ImportError:
        log("Demucs isn't installed, so the background music can't be kept (pip install demucs)")
        return None
    if not allow_cpu and not has_gpu():
        log("no GPU, so the background music is skipped (it would take very long). "
            "Turn on the T4 GPU to keep the music.")
        return None
    wav = os.path.join(work, "original.wav")
    r = run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", video, "-vn", "-ac", "2",
             "-ar", "44100", wav], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        log("couldn't read the audio for music separation, skipping it")
        return None
    log("removing the original voices to keep the background music")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from freedub.video import _demucs_worker; "
            "_demucs_worker(sys.argv[2], sys.argv[3])")
    r = run([sys.executable, "-c", code, root, wav, out], capture_output=True, text=True, errors="replace")
    try:
        os.remove(wav)
    except OSError:
        pass
    if r.returncode != 0 or not os.path.isfile(out):
        log("music separation failed, continuing with the voice only: " + (r.stderr or "")[-200:])
        return None
    return out


def video_kbps(ffmpeg, path, total):
    r = run([ffmpeg, "-hide_banner", "-nostdin", "-i", path], capture_output=True, text=True, errors="replace")
    for line in r.stderr.splitlines():
        if "Video:" in line:
            m = re.search(r"(\d+) kb/s", line)
            if m:
                return max(800, min(12000, int(m.group(1))))
    m = re.search(r"bitrate: (\d+) kb/s", r.stderr)
    if m:
        return max(800, min(12000, int(m.group(1)) - 160))
    try:
        return max(800, min(12000, int(os.path.getsize(path) * 8 / 1000 / max(1, total)) - 160))
    except OSError:
        return 3000


def encoders(ffmpeg, kbps):
    """Video encoder settings to try, fastest first: graphics card encoders, then the CPU."""
    if ffmpeg not in _ENCODERS:
        r = run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace")
        _ENCODERS[ffmpeg] = r.stdout
    have = _ENCODERS[ffmpeg]
    t = int(kbps * 1.1)
    rate = ["-b:v", f"{t}k", "-maxrate", f"{int(t * 1.5)}k", "-bufsize", f"{t * 2}k"]
    out = []
    for name in ENCODER_ORDER:
        if name not in have:
            continue
        if name == "libx264":
            out.append(["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"])
        elif name == "h264_nvenc":
            out.append(["-c:v", "h264_nvenc", "-preset", "p5", *rate, "-pix_fmt", "yuv420p"])
        else:
            out.append(["-c:v", name, *rate, "-pix_fmt", "yuv420p"])
    return out or [["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"]]


def _progress_run(cmd, total, log, cwd=None, cancel=None):
    cmd = cmd[:1] + ["-progress", "pipe:1", "-nostats"] + cmd[1:]
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
                          text=True, errors="replace", **kw)
    err = []
    t = threading.Thread(target=lambda: err.extend(pr.stderr), daemon=True)
    t.start()
    if cancel is not None:                             # Stop pressed: end ffmpeg right away
        def watch():
            while pr.poll() is None:
                if cancel.wait(0.3):
                    try:
                        pr.kill()
                    except OSError:
                        pass
                    return
        threading.Thread(target=watch, daemon=True).start()
    last = -10.0
    for line in pr.stdout:
        if line.startswith("out_time_ms=") and total:
            try:
                done = int(line.split("=")[1]) / 1e6
            except ValueError:
                continue
            if done - last > 5:
                last = done
                log(f"building the video {int(100 * min(1.0, done / total))}%", progress=min(1.0, done / total))
    pr.wait()
    t.join(timeout=5)
    return pr.returncode, "".join(err)


LOGO_POS = {"top right": "W-w-{m}:{m}", "top left": "{m}:{m}",
            "bottom right": "W-w-{m}:H-h-{m}", "bottom left": "{m}:H-h-{m}"}


def mux(ffmpeg, video, voice_wav, out, total, background=None, bg_volume=0.25, burn=None,
        retime=None, speed=1.0, height=None, logo=None, log=log_nothing, cancel=None):
    """Build the finished video.
    total: length of the voice track (the video's length after any slowing).
    background: music/original audio played under the voice (looped to the end, faded out).
    burn: (srt_path, ass_style) to draw subtitles onto the picture.
    retime: ([(start, length, factor)], fps) parts of the video to slow down.
    speed: play the whole finished video this much faster (e.g. 1.1).
    height: shrink the picture to this height (e.g. 720) for a smaller file.
    logo: (image_path, position, width as a fraction of the video width, opacity) - your own logo."""
    video, voice_wav, out = (os.path.abspath(x) for x in (video, voice_wav, out))
    terms = retime[0] if retime else []
    fast = speed > 1.001
    src_w, src_h, fps = video_info(ffmpeg, video)
    if retime:
        fps = retime[1] or fps
    script = os.path.join(os.path.dirname(voice_wav), "filters.txt")

    fc = "[1:a]aresample=48000,aformat=channel_layouts=stereo[v]"
    inputs = ["-i", video, "-i", voice_wav]
    if background:
        inputs += ["-stream_loop", "-1", "-i", os.path.abspath(background)]
        fade = f",afade=t=out:st={max(0.0, total - 3):.2f}:d=3" if total > 6 else ""
        fc += (f";[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={bg_volume:.3f}{fade}[m]"
               ";[v][m]amix=inputs=2:duration=first:normalize=0[mx]")
        last = "[mx]"
    else:
        last = "[v]"
    fc += f";{last}" + (f"atempo={speed:.4f}" if fast else "anull") + "[a]"

    pre, post = [], []
    if terms:
        # new time = old time + the extra from every slowed part, applied from the end
        # backwards in steps of 8 (newer ffmpeg refuses one very long formula)
        parts = sorted(terms)
        for k in range(len(parts) - (len(parts) - 1) % 8 - 1, -1, -8):
            expr = "T" + "".join(f"+{r - 1:.5f}*clip(T-{a:.4f},0,{ln:.4f})" for a, ln, r in parts[k:k + 8])
            pre.append(f"setpts='({expr})/TB'")
        pre.append(f"fps={fps:g}")
    if height and src_h and src_h > height:
        pre.append(f"scale=-2:{int(height)}")
    if burn:
        post.append(f"subtitles={os.path.basename(burn[0])}:force_style='{burn[1]}'")
    if fast:                                           # last, so the subtitles stay with their lines
        post.append(f"setpts=PTS/{speed:.4f}")
        post.append(f"fps={fps:g}")

    vmap = "0:v:0"
    if logo and logo[0] and os.path.isfile(logo[0]):
        path, pos, frac, alpha = logo
        k = inputs.count("-i")                         # input number of the logo
        inputs += ["-loop", "1", "-i", os.path.abspath(path)]
        where = LOGO_POS.get(pos, LOGO_POS["top right"]).format(m="(main_w*0.025)")
        out_w = src_w or 1280
        if height and src_h and src_h > height:
            out_w = int(round(src_w * height / src_h / 2) * 2)
        lw = max(16, int(out_w * float(frac)) // 2 * 2)
        fc += (f";[0:v:0]{','.join(pre) or 'null'}[base]"
               f";[{k}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={float(alpha):.2f}[lg]"
               f";[base][lg]overlay={where}:shortest=1[ov]"
               f";[ov]{','.join(post) or 'null'}[vo]")
        vmap = "[vo]"
    elif pre or post:
        fc += ";[0:v:0]" + ",".join(pre + post) + "[vo]"
        vmap = "[vo]"

    cwd = os.path.dirname(os.path.abspath(burn[0])) if burn else None
    kbps = video_kbps(ffmpeg, video, media_seconds(ffmpeg, video) or total)
    out_total = total / speed
    with open(script, "w", encoding="utf-8") as f:
        f.write(fc)
    err = ""
    for venc in (encoders(ffmpeg, kbps) if vmap != "0:v:0" else [["-c:v", "copy"]]):
        for how in (["-/filter_complex", script], ["-filter_complex_script", script], ["-filter_complex", fc]):
            if cancel is not None and cancel.is_set():
                return None
            cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *inputs, *how,
                   "-map", vmap, "-map", "[a]", *venc, "-c:a", "aac", "-b:a", "160k",
                   "-movflags", "+faststart", "-shortest", out]
            rc, err = _progress_run(cmd, out_total, log, cwd=cwd, cancel=cancel)
            if rc == 0:
                return out
            if cancel is not None and cancel.is_set():
                return None
            if "Unrecognized option" in err or "Option not found" in err or "Error parsing" in err:
                continue                               # this ffmpeg wants the filter another way
            break                                      # a real failure: try the next encoder
    raise RuntimeError("Couldn't build the video: " + err[-600:])


def subtitle_style(font="Noto Sans", size=13, margin_v=40, margin_lr=20):
    return (f"FontName={font},FontSize={size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            f"BorderStyle=1,Outline=1.5,Shadow=0,MarginL={margin_lr},MarginR={margin_lr},MarginV={margin_v}")
