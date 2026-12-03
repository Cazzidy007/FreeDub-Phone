"""Languages FreeDub knows about.

Each entry: name -> (speech code, translate code, Edge voice locales in order of preference,
default male Edge voice, default female Edge voice).
Any Edge voice for the locale works; the defaults are only a starting point, and FreeDub
checks the live voice list and picks another one if a default ever disappears.
"""

LANGS = {
    "English":    ("en", "en", ["en-US", "en-GB", "en-IN", "en-NG"],
                   "en-US-AndrewMultilingualNeural", "en-US-AvaMultilingualNeural"),
    "Chinese":    ("zh", "zh-CN", ["zh-CN"], "zh-CN-YunxiNeural", "zh-CN-XiaoxiaoNeural"),
    "Japanese":   ("ja", "ja", ["ja-JP"], "ja-JP-KeitaNeural", "ja-JP-NanamiNeural"),
    "Korean":     ("ko", "ko", ["ko-KR"], "ko-KR-InJoonNeural", "ko-KR-SunHiNeural"),
    "Spanish":    ("es", "es", ["es-MX", "es-ES", "es-US"], "es-MX-JorgeNeural", "es-MX-DaliaNeural"),
    "Portuguese": ("pt", "pt", ["pt-BR", "pt-PT"], "pt-BR-AntonioNeural", "pt-BR-FranciscaNeural"),
    "Hindi":      ("hi", "hi", ["hi-IN"], "hi-IN-MadhurNeural", "hi-IN-SwaraNeural"),
    "Bengali":    ("bn", "bn", ["bn-IN", "bn-BD"], "bn-IN-BashkarNeural", "bn-IN-TanishaaNeural"),
    "Urdu":       ("ur", "ur", ["ur-PK", "ur-IN"], "ur-PK-AsadNeural", "ur-PK-UzmaNeural"),
    "Tamil":      ("ta", "ta", ["ta-IN"], "ta-IN-ValluvarNeural", "ta-IN-PallaviNeural"),
    "Telugu":     ("te", "te", ["te-IN"], "te-IN-MohanNeural", "te-IN-ShrutiNeural"),
    "Marathi":    ("mr", "mr", ["mr-IN"], "mr-IN-ManoharNeural", "mr-IN-AarohiNeural"),
    "Nepali":     ("ne", "ne", ["ne-NP"], "ne-NP-SagarNeural", "ne-NP-HemkalaNeural"),
    "Indonesian": ("id", "id", ["id-ID"], "id-ID-ArdiNeural", "id-ID-GadisNeural"),
    "Malay":      ("ms", "ms", ["ms-MY"], "ms-MY-OsmanNeural", "ms-MY-YasminNeural"),
    "Filipino":   ("tl", "tl", ["fil-PH"], "fil-PH-AngeloNeural", "fil-PH-BlessicaNeural"),
    "Vietnamese": ("vi", "vi", ["vi-VN"], "vi-VN-NamMinhNeural", "vi-VN-HoaiMyNeural"),
    "Thai":       ("th", "th", ["th-TH"], "th-TH-NiwatNeural", "th-TH-PremwadeeNeural"),
    "Arabic":     ("ar", "ar", ["ar-SA", "ar-EG", "ar-AE"], "ar-SA-HamedNeural", "ar-SA-ZariyahNeural"),
    "Turkish":    ("tr", "tr", ["tr-TR"], "tr-TR-AhmetNeural", "tr-TR-EmelNeural"),
    "Russian":    ("ru", "ru", ["ru-RU"], "ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural"),
    "French":     ("fr", "fr", ["fr-FR", "fr-CA"], "fr-FR-HenriNeural", "fr-FR-DeniseNeural"),
    "German":     ("de", "de", ["de-DE"], "de-DE-ConradNeural", "de-DE-KatjaNeural"),
    "Italian":    ("it", "it", ["it-IT"], "it-IT-DiegoNeural", "it-IT-ElsaNeural"),
    "Swahili":    ("sw", "sw", ["sw-KE", "sw-TZ"], "sw-KE-RafikiNeural", "sw-KE-ZuriNeural"),
}

SOURCE_LANGS = ["Auto-detect"] + list(LANGS)
TARGET_LANGS = list(LANGS)


def speech_code(name):
    return None if not name or name.startswith("Auto") else LANGS[name][0]


def translate_code(name):
    return "auto" if not name or name.startswith("Auto") else LANGS[name][1]


def name_of_code(code):
    """Language name from a speech code like 'zh' (for auto-detect results)."""
    for n, v in LANGS.items():
        if v[0] == code:
            return n
    return None


def default_edge_voice(name, gender="Male"):
    v = LANGS[name]
    return v[3] if str(gender).lower().startswith("m") else v[4]
