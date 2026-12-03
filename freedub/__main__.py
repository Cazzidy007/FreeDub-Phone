"""Command line: python -m freedub video.mp4 --to English

Keys can be passed with --asr-key / --tr-key / --voice-key, or set as environment variables:
GROQ_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY, ELEVENLABS_API_KEY, DEEPGRAM_API_KEY,
GOOGLE_API_KEY, DEEPL_API_KEY, DEEPSEEK_API_KEY, OPENROUTER_API_KEY.
"""
import argparse
import os
import sys

from . import __version__, dub
from .languages import SOURCE_LANGS, TARGET_LANGS

ENV = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
       "elevenlabs": "ELEVENLABS_API_KEY", "deepgram": "DEEPGRAM_API_KEY", "google": "GOOGLE_API_KEY",
       "deepl": "DEEPL_API_KEY", "deepseek": "DEEPSEEK_API_KEY", "openrouter": "OPENROUTER_API_KEY",
       "custom": "CUSTOM_API_KEY"}


def key_for(provider, given):
    return given or os.environ.get(ENV.get(provider, ""), "") or None


def main(argv=None):
    p = argparse.ArgumentParser(prog="freedub", description="Translate and dub a video for free.")
    p.add_argument("video", nargs="+")
    p.add_argument("--from", dest="src", default="Auto-detect", choices=SOURCE_LANGS)
    p.add_argument("--to", dest="tgt", default="English", choices=TARGET_LANGS)
    p.add_argument("--make", default="dub", choices=["dub", "subs", "srt"])
    p.add_argument("--asr", default="whisper", choices=["whisper", "groq", "openai", "custom", "elevenlabs", "deepgram"])
    p.add_argument("--asr-key"); p.add_argument("--asr-model"); p.add_argument("--asr-url")
    p.add_argument("--translator", default="google",
                   choices=["google", "gemini", "groq", "openai", "deepseek", "openrouter", "custom", "deepl"])
    p.add_argument("--tr-key"); p.add_argument("--tr-model"); p.add_argument("--tr-url")
    p.add_argument("--voice-provider", default="edge", choices=["edge", "google", "elevenlabs", "openai", "custom"])
    p.add_argument("--voice", default="", help="voice name or id; empty picks one for the language")
    p.add_argument("--gender", default="Male", choices=["Male", "Female"])
    p.add_argument("--voice-rate", default="+0%", help="e.g. +10%%")
    p.add_argument("--voice-key"); p.add_argument("--voice-model"); p.add_argument("--voice-url")
    p.add_argument("--fit", default="slow", choices=["slow", "speed"])
    p.add_argument("--background", default="music", help="music, original, none, or a path to an audio file")
    p.add_argument("--bg-volume", type=float)
    p.add_argument("--no-subs", action="store_true", help="don't burn subtitles into the video")
    p.add_argument("--sub-size", type=int, default=13); p.add_argument("--sub-margin", type=int, default=40)
    p.add_argument("--font", default="Noto Sans")
    p.add_argument("--speed", type=float, default=1.0, help="play the finished video faster, e.g. 1.1")
    p.add_argument("--height", type=int, help="shrink to this height, e.g. 720")
    p.add_argument("--glossary", default="", help='"Lin Xiaoxi=Lucy; Xiao Quan=Jack"')
    p.add_argument("--clean", action="store_true", help="AI translators: keep it family-friendly")
    p.add_argument("--srt", help="ready translated subtitles (skips speech to text and translation)")
    p.add_argument("--source-srt", help="ready original-language subtitles (skips speech to text)")
    p.add_argument("--out-dir"); p.add_argument("--workers", type=int, default=4)
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)

    opts = {
        "source_lang": a.src, "target_lang": a.tgt, "make": a.make,
        "asr": {"provider": a.asr, "key": key_for(a.asr, a.asr_key), "model": a.asr_model, "base_url": a.asr_url},
        "translator": {"provider": a.translator, "key": key_for(a.translator, a.tr_key),
                       "model": a.tr_model, "base_url": a.tr_url},
        "voice": {"provider": a.voice_provider, "name": a.voice, "gender": a.gender, "rate": a.voice_rate,
                  "key": key_for(a.voice_provider, a.voice_key), "model": a.voice_model, "base_url": a.voice_url},
        "fit": a.fit, "background": a.background, "bg_volume": a.bg_volume, "burn_subs": not a.no_subs,
        "sub_size": a.sub_size, "sub_margin": a.sub_margin, "font": a.font, "speed": a.speed,
        "height": a.height, "glossary": a.glossary, "clean": a.clean, "srt": a.srt,
        "source_srt": a.source_srt, "out_dir": a.out_dir, "workers": a.workers,
    }

    def log(msg, progress=None):
        print(msg, flush=True)

    ok = True
    for v in a.video:
        print(f"== {v}")
        try:
            r = dub(v, opts, log)
            if r:
                print(f"video: {r['video']}\nsubtitles: {r['srt']}")
        except Exception as e:                         # noqa: BLE001
            ok = False
            print(f"FAILED: {e}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
