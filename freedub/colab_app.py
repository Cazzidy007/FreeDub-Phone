"""The FreeDub panel for Google Colab: the PC app's settings panel, built from buttons,
dropdowns and sliders. Step 2 shows it; Step 3 (Start) reads it and does the work.

Long work runs in the Start cell, not in a button, because Colab only uploads and
downloads big files reliably from a running cell.
"""
import json
import os

from . import colab as fd
from . import models
from .languages import LANGS, SOURCE_LANGS, TARGET_LANGS
from .util import Fatal

SESSION_FILE = "/content/freedub_settings.json" if os.path.isdir("/content") else os.path.abspath(
    "freedub_settings.json")
DRIVE_FILE = "/content/drive/MyDrive/FreeDub/settings.json"
LOGO_POSITIONS = ["No logo", "top right", "top left", "bottom right", "bottom left"]

DEFAULTS = {
    "make": "Dubbed video", "source_lang": "Auto-detect", "target_lang": "English",
    "voice_engine": "Free (Edge)", "gender": "Male", "voice": "Automatic", "voice_rate": 0,
    "fit": "Slow the video", "speed": 1.0, "background": "Keep music", "volume": 0.35,
    "burn_subs": True, "sub_size": 13, "sub_margin": 40, "height720": True, "logo": "No logo",
    "clean": False, "review": False, "glossary": "", "drive_path": "", "save_to_drive": False,
    "asr": "Whisper here (free, no key)", "asr_model": "Automatic", "asr_url": "",
    "translator": "Google Translate (free, no key)", "tr_model": "Automatic", "tr_url": "",
    "voice_model": "", "voice_url": "",
}
SECRET_KEYS = ("asr_key", "tr_key", "google_key", "elevenlabs_key", "openai_key", "custom_key")

APP = None                 # the panel shown in this session

CSS = """<style>
.fd-app{font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;background:#111216;color:#ECEDF2;
border-radius:16px;padding:14px 16px 18px;max-width:760px;box-sizing:border-box}
.fd-app *{box-sizing:border-box}
.fd-app .widget-html,.fd-app .widget-html-content,.fd-app .widget-label,.fd-app label,
.fd-app .widget-inline-hbox .widget-label{color:#ECEDF2;font-size:13px}
.fd-app .fd-sec .widget-html-content{font-size:11px;font-weight:700;letter-spacing:.06em;color:#9095A3;
text-transform:uppercase;margin-top:10px;line-height:20px}
.fd-app .fd-note .widget-html-content{font-size:12px;color:#9095A3;line-height:16px;white-space:normal}
.fd-app select,.fd-app input[type=text],.fd-app input[type=password],.fd-app textarea{
background:#2A2B33!important;color:#ECEDF2!important;border:1px solid #34353F!important;border-radius:8px!important;
font-size:13px!important}
.fd-app select,.fd-app input[type=text],.fd-app input[type=password]{height:34px!important}
.fd-app select option{background:#202128;color:#ECEDF2}
.fd-app .widget-toggle-buttons .btn-group,.fd-app .widget-toggle-buttons{display:flex;flex-wrap:wrap;gap:4px}
.fd-app .jupyter-button{background:#2A2B33;color:#ECEDF2;border:none;border-radius:8px;height:32px;
padding:0 12px;margin:0;font-size:12.5px;width:auto;min-width:0;box-shadow:none;outline:none}
.fd-app .jupyter-button:hover{background:#34353F}
.fd-app .jupyter-button.mod-active,.fd-app .widget-toggle-button.mod-active{background:#7C5CFF;color:#fff}
.fd-app .fd-soft .jupyter-button,.fd-app .jupyter-button.fd-soft{background:#2A2342;color:#A996FF;font-weight:600}
.fd-app .ui-slider{background:#2A2B33;border:none}
.fd-app .ui-slider .ui-slider-handle{background:#7C5CFF;border-color:#7C5CFF}
.fd-app .ui-slider .ui-slider-range{background:#7C5CFF}
.fd-app .noUi-target{background:#2A2B33;border:none;box-shadow:none}
.fd-app .noUi-handle{background:#7C5CFF;border-color:#7C5CFF}
.fd-app .noUi-connect{background:#7C5CFF}
.fd-app .widget-readout{color:#A996FF;font-weight:700;border:none!important;background:transparent!important}
.fd-app .widget-checkbox input{accent-color:#7C5CFF}
.fd-app .fd-box{background:#1A1B21;border:1px solid #2C2D36;border-radius:12px;padding:10px 12px;margin-top:8px}
.fd-app .fd-next .widget-html-content{background:#2A2342;color:#ECEDF2;border-radius:12px;padding:12px 14px;
font-size:14px;line-height:20px;white-space:normal;margin-top:14px}
.fd-app .p-Collapse-header,.fd-app .lm-Collapse-header{background:#2A2B33;color:#ECEDF2}
</style>"""


# ------------------------------------------------------------------- settings on disk
def load():
    s = dict(DEFAULTS)
    for path in (DRIVE_FILE, SESSION_FILE):
        try:
            with open(path, encoding="utf-8") as f:
                s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
            break
        except Exception:                                  # noqa: BLE001
            continue
    return s


def save(s, drive=False):
    clean = {k: v for k, v in s.items() if k in DEFAULTS}
    paths = [SESSION_FILE] + ([DRIVE_FILE] if drive and os.path.isdir("/content/drive/MyDrive") else [])
    for path in paths:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(clean, f, ensure_ascii=False, indent=1)
        except Exception:                                  # noqa: BLE001
            pass


def services_from(s, keys=None):
    """The same services dict Step 2's form used to build, from the panel's settings."""
    keys = keys or {}
    out = {"asr": {"provider": fd.ASR[s["asr"]], "key": keys.get("asr_key", ""), "base_url": s["asr_url"].strip()},
           "translator": {"provider": fd.TRANSLATORS[s["translator"]], "key": keys.get("tr_key", ""),
                          "base_url": s["tr_url"].strip()},
           "voice_keys": {"google": keys.get("google_key", ""), "elevenlabs": keys.get("elevenlabs_key", ""),
                          "openai": keys.get("openai_key", ""), "custom": keys.get("custom_key", "")},
           "voice_model": s["voice_model"].strip(), "voice_url": s["voice_url"].strip()}
    out["asr"]["model"], _ = models.fit("asr", out["asr"]["provider"], s["asr_model"])
    out["translator"]["model"], _ = models.fit("translator", out["translator"]["provider"], s["tr_model"])
    return out


def model_options(kind, provider):
    ids = [m for m, _ in models.choices(kind, provider)]
    return ["Automatic"] + [m for m in ids if m]


# ------------------------------------------------------------------- the panel
class App:
    def __init__(self, s, remember=False):
        import ipywidgets as W
        self.W, self.s, self.remember = W, s, remember
        self.keys = {k: "" for k in SECRET_KEYS}

        def full():
            return W.Layout(width="100%")

        def sec(title):
            h = W.HTML(title)
            h.add_class("fd-sec")
            return h

        def note(text=""):
            h = W.HTML(text)
            h.add_class("fd-note")
            return h

        def toggles(options, key, **kw):
            t = W.ToggleButtons(options=options, value=s[key] if s[key] in options else options[0],
                                style={"button_width": "auto"}, layout=W.Layout(width="auto"), **kw)
            t.observe(lambda c: self.put(key, c["new"]), "value")
            return t

        def slider(cls, key, lo, hi, step, fmt=None, label=""):
            kw = {"readout_format": fmt} if fmt else {}
            w = cls(value=s[key], min=lo, max=hi, step=step, description=label, continuous_update=False,
                    style={"description_width": "initial"}, layout=W.Layout(width="100%", max_width="460px"), **kw)
            w.observe(lambda c: self.put(key, c["new"]), "value")
            return w

        def check(text, key):
            w = W.Checkbox(value=bool(s[key]), description=text, indent=False, layout=full())
            w.observe(lambda c: self.put(key, c["new"]), "value")
            return w

        # header and services summary
        self.head = W.HTML(fd.CSS + '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">'
                           f'<img src="{fd.LOGO}" style="width:34px;height:34px;border-radius:8px">'
                           '<span style="font-size:24px;font-weight:700">FreeDub</span>'
                           '<span style="font-size:15px;font-weight:700;color:#7C5CFF;margin-left:-6px;padding-top:6px">'
                           'by Cazzidy007</span><span style="font-size:13px;color:#9095A3;padding-top:6px">'
                           'translate and dub videos, free</span></div>')

        # what to make
        self.make = toggles(list(fd.MAKE), "make")
        # languages
        self.src = W.Dropdown(options=SOURCE_LANGS, value=s["source_lang"], layout=W.Layout(width="46%"))
        self.tgt = W.Dropdown(options=TARGET_LANGS, value=s["target_lang"], layout=W.Layout(width="46%"))
        self.src.observe(lambda c: self.put("source_lang", c["new"]), "value")
        self.tgt.observe(lambda c: self.put("target_lang", c["new"], refresh=True), "value")
        arrow = W.HTML('<span style="color:#7C5CFF;font-size:18px;font-weight:700;padding:0 4px">→</span>')
        langs = W.HBox([self.src, arrow, self.tgt], layout=W.Layout(width="100%", align_items="center"))
        # voice
        self.engine = toggles(list(fd.ENGINES), "voice_engine")
        self.engine.observe(lambda c: self.refresh_voices(), "value")
        self.gender = toggles(["Male", "Female"], "gender")
        self.gender.observe(lambda c: self.refresh_voices(), "value")
        self.voice = W.Combobox(value=s["voice"] or "Automatic", options=["Automatic"], ensure_option=False,
                                placeholder="Automatic", layout=W.Layout(width="auto", flex="1 1 160px"))
        self.voice.observe(lambda c: self.put("voice", c["new"]), "value")
        self.hear_btn = W.Button(description="▶ Hear it", layout=W.Layout(width="auto"))
        self.hear_btn.add_class("fd-soft")
        self.hear_btn.on_click(lambda b: self.hear())
        self.rate = slider(W.IntSlider, "voice_rate", -20, 40, 5, label="Voice speed %")
        self.hear_out = W.Output(layout=full())
        self.voice_note = note()
        vrow = W.HBox([self.gender, self.voice, self.hear_btn],
                      layout=W.Layout(width="100%", flex_flow="row wrap", align_items="center",
                                      grid_gap="6px"))
        # timing, speed, background
        self.fit = toggles(list(fd.FIT), "fit")
        self.speed = slider(W.FloatSlider, "speed", 1.0, 1.3, 0.05, ".2f", "Video speed ×")
        self.bg = toggles(list(fd.BG), "background")
        self.vol = slider(W.FloatSlider, "volume", 0.05, 0.8, 0.05, ".2f", "Background volume")
        # subtitles and look
        self.burn = check("Subtitles on the video", "burn_subs")
        self.size = slider(W.IntSlider, "sub_size", 8, 26, 1, label="Size")
        self.margin = slider(W.IntSlider, "sub_margin", 10, 200, 10, label="Height")
        self.small = check("Smaller file (720p)", "height720")
        self.logo = W.Dropdown(options=LOGO_POSITIONS, value=s["logo"] if s["logo"] in LOGO_POSITIONS else "No logo",
                               description="Your logo", style={"description_width": "initial"},
                               layout=W.Layout(width="auto"))
        self.logo.observe(lambda c: self.put("logo", c["new"]), "value")
        # translation
        self.clean = check("Family-friendly (safe for TikTok)", "clean")
        self.review = check("Check the translation before voicing", "review")
        self.names = W.Textarea(value=s["glossary"].replace("; ", "\n"), placeholder="Lin Xiaoxi = Lucy\n小泉 = Jack",
                                layout=W.Layout(width="100%", height="72px"))
        self.names.observe(lambda c: self.put("glossary", "; ".join(
            x.strip() for x in c["new"].splitlines() if x.strip())), "value")
        # your videos
        self.drive = W.Text(value=s["drive_path"], placeholder="Optional: MyDrive/stories (a file or a folder)",
                            layout=full())
        self.drive.observe(lambda c: self.put("drive_path", c["new"]), "value")
        self.to_drive = check("Also save results to Google Drive", "save_to_drive")

        # services & keys
        self.svc_note = note()
        self.svc_btn = W.Button(description="🔑 Services & keys", layout=W.Layout(width="auto"))
        self.svc_btn.add_class("fd-soft")
        self.svc_box = self.services_box()
        self.svc_box.layout.display = "none"
        self.svc_btn.on_click(lambda b: self.toggle_services())

        self.next = W.HTML("")
        self.next.add_class("fd-next")

        rows = [self.head,
                sec("What to make"), self.make,
                sec("Languages"), langs, note("Original language → new language"),
                sec("Voice"), self.engine, vrow, self.rate, self.voice_note, self.hear_out,
                sec("When the new voice runs long"), self.fit,
                note("<i>Slow the video</i> keeps the voice natural (like pyVideoTrans)."),
                sec("Video speed"), self.speed,
                sec("Background sound"), self.bg, self.vol,
                sec("Subtitles and look"), self.burn, self.size, self.margin, self.small, self.logo,
                sec("Translation"), self.clean, note("Family-friendly needs an AI translator like Gemini (🔑 Services &amp; keys)."),
                self.review, note("Names that must stay the same (original = new, one per line)"),
                self.names,
                sec("Services"), self.svc_note, self.svc_btn, self.svc_box,
                sec("Your videos"), note("Leave this empty to pick videos from your phone when you press Start."),
                self.drive, self.to_drive,
                self.next]
        self.box = W.VBox([W.HTML(CSS)] + rows, layout=W.Layout(width="100%", max_width="760px"))
        self.box.add_class("fd-app")
        self.refresh_voices()
        self.refresh_services()
        self.refresh_next()

    # ---------------------------------------------------------- helpers
    def put(self, key, value, refresh=False):
        self.s[key] = value
        save(self.s, self.remember)
        if refresh:
            self.refresh_voices()
        if key in ("make", "voice_engine", "translator", "clean"):
            self.refresh_next()

    def refresh_voices(self):
        eng = fd.ENGINES[self.s["voice_engine"]]
        lang, g = self.s["target_lang"], self.s["gender"]
        if eng == "colab":
            opts = [lbl for lbl, _ in fd.colab_choices(lang, g)]
            tip = ("Runs on Google's computer itself, no key. Natural Kokoro voices for English, Spanish, French, "
                   "Hindi, Italian, Portuguese and Chinese; Google's voice for other languages.")
        elif eng == "edge":
            opts = [lbl for lbl, _ in fd.voice_choices("edge", lang, g)]
            tip = "Free, no key. If Microsoft doesn't answer from Colab, FreeDub switches to Free (Colab) by itself."
        elif eng == "elevenlabs":
            opts = []
            tip = "Paste a voice ID from your ElevenLabs Voices page. Add your key in Services & keys."
        else:
            opts = [lbl for lbl, _ in fd.voice_choices(eng, lang, g)]
            tip = "Needs a key: add it in Services & keys below, or in 🔑 Secrets."
        cur = self.voice.value
        self.voice.options = ["Automatic"] + opts
        if cur not in self.voice.options and eng != "elevenlabs":
            self.voice.value = "Automatic"
        self.voice_note.value = tip

    def services_box(self):
        W = self.W
        s = self.s

        def full():
            return W.Layout(width="100%")

        def part(title, kind, table, prov_key, model_key, url_key, key_key):
            prov = W.Dropdown(options=list(table), value=s[prov_key], layout=full())
            key = W.Password(placeholder="API key (leave empty to use 🔑 Secrets)", layout=full())
            model = W.Combobox(value=s[model_key] or "Automatic", options=["Automatic"], ensure_option=False,
                               layout=full())
            url = W.Text(value=s[url_key], placeholder="Base URL, e.g. https://.../v1", layout=full())
            tip = W.HTML("")
            tip.add_class("fd-note")

            def show(*_):
                p = table[prov.value]
                free = p in ("whisper", "google")
                key.layout.display = "none" if free else ""
                url.layout.display = "" if p == "custom" else "none"
                model.layout.display = "" if models.has_models(kind, p) else "none"
                model.options = model_options(kind, p)
                m = model.value if model.value != "Automatic" else ""
                n = models.note(kind, p, m or models.default(kind, p))
                secret = fd.SECRETS.get(p, "")
                tip.value = ("Free, no key." if free else
                             f"Key: paste it above, or add <code>{secret}</code> in 🔑 Secrets (safer).") + \
                            (f"<br>Model: {fd._e(n)}" if n and models.has_models(kind, p) else "")

            def on_prov(c):
                self.put(prov_key, c["new"])
                model.value = "Automatic"
                show()
                self.refresh_services()
            prov.observe(on_prov, "value")
            model.observe(lambda c: (self.put(model_key, c["new"]), show(), self.refresh_services()), "value")
            url.observe(lambda c: self.put(url_key, c["new"]), "value")
            key.observe(lambda c: self.keys.__setitem__(key_key, c["new"].strip()), "value")
            show()
            h = W.HTML(title)
            h.add_class("fd-sec")
            return [h, prov, key, model, url, tip]

        intro = W.HTML('Everything works free with no keys. Free keys from <b>Groq</b> and <b>Gemini</b> make it faster '
                       'and more natural. Safest: add them in 🔑 Secrets (left bar) as <code>GROQ_API_KEY</code> and '
                       '<code>GEMINI_API_KEY</code> with Notebook access on. Keys typed here are only kept until the '
                       'session ends.')
        intro.add_class("fd-note")
        rows = [intro]
        rows += part("Speech to text", "asr", fd.ASR, "asr", "asr_model", "asr_url", "asr_key")
        rows += part("Translation", "translator", fd.TRANSLATORS, "translator", "tr_model", "tr_url", "tr_key")
        vh = W.HTML("Voices")
        vh.add_class("fd-sec")
        rows.append(vh)
        for label, k in (("Google Chirp 3 HD key", "google_key"), ("ElevenLabs key", "elevenlabs_key"),
                         ("OpenAI key", "openai_key"), ("Custom voice key", "custom_key")):
            w = W.Password(placeholder=f"{label} (or 🔑 Secrets)", layout=full())
            w.observe(lambda c, k=k: self.keys.__setitem__(k, c["new"].strip()), "value")
            rows.append(w)
        vm = W.Text(value=s["voice_model"], placeholder="Voice model for ElevenLabs, OpenAI or Custom (optional)",
                    layout=full())
        vm.observe(lambda c: self.put("voice_model", c["new"]), "value")
        vu = W.Text(value=s["voice_url"], placeholder="Custom voice base URL, e.g. http://.../v1", layout=full())
        vu.observe(lambda c: self.put("voice_url", c["new"]), "value")
        rows += [vm, vu]
        box = W.VBox(rows, layout=W.Layout(width="100%"))
        box.add_class("fd-box")
        return box

    def toggle_services(self):
        hidden = self.svc_box.layout.display == "none"
        self.svc_box.layout.display = "" if hidden else "none"
        self.svc_btn.description = "✓ Done with keys" if hidden else "🔑 Services & keys"

    def refresh_services(self):
        svc = services_from(self.s)
        bits = []
        for kind, label, part in (("asr", "Speech to text", svc["asr"]), ("translator", "Translation", svc["translator"])):
            p = part["provider"]
            m = part["model"] or models.default(kind, p)
            bits.append(f"{label}: <b>{fd._e(fd.NICE[p])}</b>" +
                        (f" · {fd._e(m or 'automatic')}" if models.has_models(kind, p) else ""))
        free = svc["asr"]["provider"] == "whisper" and svc["translator"]["provider"] == "google"
        tip = "<br>Tip: a free Groq key and a free Gemini key make it faster and more natural." if free else ""
        self.svc_note.value = "<br>".join(bits) + tip

    def refresh_next(self):
        warn = ""
        if self.s["clean"] and fd.TRANSLATORS[self.s["translator"]] in ("google", "deepl"):
            warn = ('<br><span style="color:#F59E0B">Family-friendly needs an AI translator: pick Gemini or Groq '
                    "in Services &amp; keys.</span>")
        self.next.value = ("✓ <b>Your settings are saved.</b> Next: tap ▶ on <b>Step ③ Start</b> to pick your "
                           "videos and dub them." + warn)

    def hear(self):
        from IPython.display import Audio, HTML, clear_output, display
        W = self.W
        self.hear_btn.disabled, self.hear_btn.description = True, "… listening"
        with self.hear_out:
            clear_output()
            try:
                svc = services_from(self.s, self.keys)
                v = fd.voice_settings(self.s["voice_engine"], self.s["gender"], self.s["voice"],
                                      self.s["voice_rate"], self.s["target_lang"], svc)
                v = fd.ready_voice(v, self.s["target_lang"],
                                   say=lambda m: display(HTML(f'<div style="color:#F59E0B;font-size:12px">{fd._e(m)}</div>')))
                if v["provider"] != fd.ENGINES[self.s["voice_engine"]] and v["provider"] == "colab":
                    self.engine.value = "Free (Colab)"
                path, used = fd.hear(v, self.s["target_lang"])
                shown = fd.colab_name(used) if v["provider"] == "colab" else used
                display(HTML(f'<div style="font-size:12px;color:#9095A3">Playing: <b style="color:#ECEDF2">'
                             f'{fd._e(shown or "automatic")}</b></div>'))
                display(Audio(path, autoplay=True))
            except Fatal as e:
                display(HTML(f'<div style="color:#EF4444;font-size:12.5px">{fd._e(e)}</div>'))
            except Exception as e:                         # noqa: BLE001
                display(HTML(f'<div style="color:#EF4444;font-size:12.5px">Couldn\'t play the voice: {fd._e(e)}</div>'))
        self.hear_btn.disabled, self.hear_btn.description = False, "▶ Hear it"


def show(remember=False):
    """Step 2: show the panel (with your saved settings)."""
    global APP
    from IPython.display import display
    try:
        import ipywidgets
        if int(ipywidgets.__version__.split(".")[0]) >= 8:
            from google.colab import output
            output.enable_custom_widget_manager()
    except Exception:                                      # noqa: BLE001
        pass
    if remember:
        fd.mount_drive()
    s = APP.s if APP is not None else load()
    APP = App(s, remember)
    save(APP.s, remember)
    display(APP.box)
    return APP


# ------------------------------------------------------------------- Start
def start():
    """Step 3: pick the videos and dub them with the panel's settings. Returns the results."""
    s = APP.s if APP is not None else load()
    keys = APP.keys if APP is not None else {}
    if APP is None:
        fd.notice("Using your saved settings. Run Step ② to see or change them.", "fd-muted")
    remember = bool(APP and APP.remember)
    svc = services_from(s, keys)
    for part in ("asr", "translator"):
        p = svc[part]["provider"]
        svc[part]["key"] = fd.key_for(p, svc[part]["key"])
        if p not in ("whisper", "google") and not svc[part]["key"] and not (
                p == "custom" and "localhost" in svc[part]["base_url"]):
            raise SystemExit(f"❌ {fd.NICE[p]} needs a key. Add {fd.SECRETS[p]} in 🔑 Secrets, or paste it in "
                             "Step ② → 🔑 Services & keys.")
    make = fd.MAKE[s["make"]]
    tgt = s["target_lang"]
    v = None
    if make == "dub":
        try:
            v = fd.voice_settings(s["voice_engine"], s["gender"], s["voice"], s["voice_rate"], tgt, svc)
        except Fatal as e:
            raise SystemExit(f"❌ {e}")
        v = fd.ready_voice(v, tgt, say=fd.notice)
    font = fd.ensure_fonts(tgt) if s["burn_subs"] and make != "srt" else None
    logo = None
    if s["logo"] != "No logo" and make != "srt":
        path = globals().get("LOGO_FILE")
        if not (path and os.path.isfile(path)):
            print("Pick your logo image ⬇️ (a PNG with a see-through background looks best)")
            got = fd.upload("/content/logo")
            path = got[0] if got else None
            globals()["LOGO_FILE"] = path
        if path:
            logo = {"path": path, "position": s["logo"], "size": 0.12, "opacity": 0.9}
    in_dir, out_dir = "/content/in", "/content/out"
    os.makedirs(out_dir, exist_ok=True)
    if s["drive_path"].strip():
        paths = fd.from_drive(s["drive_path"])
    else:
        print("Pick your videos ⬇️ (several are fine; you can add a ready .srt with the same name)")
        paths = fd.upload(in_dir)
    rows = fd.pair_up(paths, tgt)
    if not rows:
        raise SystemExit("No video picked. Tap ▶ on Step ③ again.")
    bg = fd.BG[s["background"]]
    opts = {"source_lang": s["source_lang"], "target_lang": tgt, "make": make,
            "asr": svc["asr"], "translator": svc["translator"], "voice": v or {"provider": "edge"},
            "fit": fd.FIT[s["fit"]], "background": bg,
            "bg_volume": round(s["volume"] * 0.4, 3) if bg == "original" else s["volume"],
            "burn_subs": bool(s["burn_subs"]), "sub_size": int(s["sub_size"]), "sub_margin": int(s["sub_margin"]),
            "speed": float(s["speed"]), "height": 720 if s["height720"] else None, "logo": logo,
            "glossary": s["glossary"], "clean": bool(s["clean"]), "out_dir": out_dir}
    if font:
        opts["font"] = font
    if s["clean"] and svc["translator"]["provider"] in ("google", "deepl"):
        fd.notice("Family-friendly needs an AI translator (Gemini, Groq, OpenRouter...). Set one in Step ② → "
                  "🔑 Services & keys.")
    chips = [f"{s['source_lang']} → {tgt}", s["make"]]
    if make == "dub":
        chips += [f"Voice: {fd.NICE[opts['voice']['provider']]}, {s['gender']}", f"Background: {s['background']}"]
    results = fd.run(rows, opts, chips, review=bool(s["review"]))
    fd.deliver(results, out_dir, to_drive=bool(s["save_to_drive"]))
    save(s, remember)
    return results
