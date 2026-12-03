"""FreeDub: translate and dub videos for free. Speech to text, translation, a new voice,
subtitles, and the finished video, with free providers by default and your own API keys
for anything better."""
__version__ = "0.1.0"

from .pipeline import DEFAULTS, dub  # noqa: F401
from .languages import LANGS, SOURCE_LANGS, TARGET_LANGS  # noqa: F401
