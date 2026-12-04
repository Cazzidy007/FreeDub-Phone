"""Voice lists for pickers: what each voice engine offers for a language."""
from .languages import LANGS
from . import tts

CHIRP_MALE = ["Charon", "Fenrir", "Puck", "Orus", "Iapetus", "Umbriel", "Algenib", "Algieba", "Alnilam",
              "Achird", "Enceladus", "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Zubenelgenubi"]
CHIRP_FEMALE = ["Aoede", "Kore", "Leda", "Zephyr", "Achernar", "Autonoe", "Callirrhoe", "Despina",
                "Erinome", "Gacrux", "Laomedeia", "Pulcherrima", "Sulafat", "Vindemiatrix"]
OPENAI = [("alloy", "Female"), ("ash", "Male"), ("ballad", "Male"), ("coral", "Female"), ("echo", "Male"),
          ("fable", "Male"), ("nova", "Female"), ("onyx", "Male"), ("sage", "Female"), ("shimmer", "Female"),
          ("verse", "Male")]


def voices_for(engine, lang, gender=None):
    """[(label, voice_id)] for a picker. Edge needs the internet the first time (list is cached)."""
    locs = LANGS[lang][2]
    g = (gender or "").lower()[:1]
    if engine == "edge":
        live = [v for v in tts.edge_voices() if v.get("Locale") in locs]
        if live:
            out = []
            for v in sorted(live, key=lambda v: (locs.index(v["Locale"]), v.get("Gender") != "Male", v["ShortName"])):
                if g and v.get("Gender", "")[:1].lower() != g:
                    continue
                name = v["ShortName"].split("-", 2)[-1].replace("Neural", "")
                multi = " multilingual" if "Multilingual" in name else ""
                name = name.replace("Multilingual", "")
                out.append((f"{name} ({v.get('Gender', '?')}, {v['Locale']}{multi})", v["ShortName"]))
            return out
        male, female = LANGS[lang][3], LANGS[lang][4]
        pairs = [(male, "Male"), (female, "Female")]
        return [(f"{v.split('-', 2)[-1].replace('Neural', '')} ({gg}, {v[:5]})", v)
                for v, gg in pairs if not g or gg[0].lower() == g]
    if engine == "google":
        loc = locs[0]
        out = []
        for gg, names in (("Male", CHIRP_MALE), ("Female", CHIRP_FEMALE)):
            if g and gg[0].lower() != g:
                continue
            out += [(f"{n} ({gg}, {loc} Chirp 3 HD)", f"{loc}-Chirp3-HD-{n}") for n in names]
        return out
    if engine in ("openai", "custom"):
        return [(f"{n} ({gg})", n) for n, gg in OPENAI if not g or gg[0].lower() == g]
    return []                                            # ElevenLabs: voice ids from the account
