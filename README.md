# FreeDub-Phone (FreeDub by Cazzidy007)

**Translate and dub any video for free, even if all you have is a phone.**

FreeDub listens to a video, writes down what's said, translates it, reads it out in a new voice, keeps the background music, puts subtitles on, and gives you the finished video. It runs on Google Colab's free computers, so a cheap phone and a Google account are enough. No payment and no API keys needed.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Cazzidy007/FreeDub-Phone/blob/main/notebooks/FreeDub.ipynb)

I started making videos with nothing but a phone and a lot of hunger to create. This is the tool I wish I'd had back then. Free, open source, yours to use and change.

Have a Windows PC? **[FreeDub for PC](https://github.com/Cazzidy007/FreeDub)** is the same tool as a Windows app. Both use the same steps and the same words, so whatever you learn on one works on the other.

📖 **[The full tutorial](TUTORIAL.md)** walks through everything step by step, with my own settings for TikTok.

## Use it on your phone

1. Tap **Open in Colab** above and sign in with your Google account. Tap **File → Save a copy in Drive**.
2. Top menu: **Runtime → Change runtime type → T4 GPU → Save** (free, about 10x faster).
3. Tap ▶ on **Step ①** and wait for **✅ Ready** (about a minute).
4. Tap ▶ on **Step ②** to open the **FreeDub panel**: the same settings as the PC app, with buttons, lists and sliders. Pick your languages and voice, and tap **▶ Hear it**.
5. Tap ▶ on **Step ③ Start** and choose your videos. Each video gets a card with its progress, and the finished video downloads to your phone.

Free Groq and Gemini keys (optional) go in the panel's **🔑 Services & keys**, or in Colab's 🔑 Secrets.

**What you get, same as the PC app**

- **Hear it:** listen to the voice and see every voice for your language before you dub.
- **Several videos at once:** pick them together, they're done one after another and download as one .zip.
- **Your own subtitles:** pick a ready `.srt` with the same name as the video and FreeDub uses it.
- **Check the translation first:** fix any line before the voice is made.
- **Your logo** in the corner you choose, **family-friendly mode**, and **names** that always stay the same.
- **Always a free voice:** if Microsoft's Edge voices don't answer from Colab, FreeDub switches to a free voice that runs on Colab itself (Kokoro, or Google's voice), so the job still finishes.

**Good to know**

- A 25 minute video takes roughly 10 to 20 minutes with the GPU on.
- You upload the video and download the result, so a 25 minute video uses about 150 MB of data each way at 720p.
- Keep the tab open while it works. If the download doesn't start, run **Step ④**.
- Big videos upload more reliably through Google Drive: put the file (or a whole folder) in Drive and type its path in the panel.
- Free Colab has limits. The GPU isn't always available and idle sessions close after a while. If it stops, run Steps ① and ② again (tick **remember_my_settings** to keep your settings in Drive).

## What it does

| Step | Free default (no key) | Optional upgrades (your own key) |
|---|---|---|
| Speech to text | Whisper, running on Colab's free GPU | Groq (free key), ElevenLabs, Deepgram, OpenAI, any OpenAI-compatible API |
| Translation | Google Translate | **Gemini (free key, best)**, Groq (free key), OpenRouter (free models), DeepSeek, OpenAI, DeepL, any OpenAI-compatible API, a local Ollama |
| Voice | Microsoft Edge voices, 25+ languages, with free Colab voices (Kokoro) as backup | Google Chirp 3 HD, ElevenLabs, OpenAI, any OpenAI-compatible API |
| Background | Original voices removed, music and sound effects kept (Demucs) | |
| Video | Subtitles burned in, optional 720p, optional speed-up | |

**Languages:** English, Chinese, Japanese, Korean, Spanish, Portuguese, Hindi, Bengali, Urdu, Tamil, Telugu, Marathi, Nepali, Indonesian, Malay, Filipino, Vietnamese, Thai, Arabic, Turkish, Russian, French, German, Italian, Swahili. Any of them to any other.

**When the new voice runs longer than the original line** (it often does), you choose:

- **Slow the video a little** (default): the voice stays natural, and just that moment of the video plays slower. Every line starts exactly with its scene.
- **Speed up the voice**: the video keeps its exact length.

### Free keys worth getting

- **Gemini** (much more natural translation, follows your names, family-friendly mode): [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- **Groq** (very fast speech to text and translation): [console.groq.com/keys](https://console.groq.com/keys)

**🔑 Services & keys** also has a **model** box for speech to text and for translation. Leave it on **Automatic** for the best free default, or pick or type another (for example `whisper-large-v3-turbo` on Groq, or a model ending in `:free` on OpenRouter). If you pick a model that belongs to a different service, FreeDub says so and uses the default.

In Colab, put keys in **🔑 Secrets** in the left bar with **Notebook access** on (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `DEEPGRAM_API_KEY`, `GOOGLE_API_KEY`, `DEEPL_API_KEY`, `DEEPSEEK_API_KEY`, `OPENROUTER_API_KEY`) instead of typing them into the form. Keys typed into the form are saved inside your copy of the notebook.

## Use it on a computer

Needs Python 3.9+ and [ffmpeg](https://ffmpeg.org/download.html).

```bash
git clone https://github.com/Cazzidy007/FreeDub-Phone
cd FreeDub-Phone
pip install -r requirements.txt

# Chinese video to English, all free
python -m freedub story.mp4 --to English

# better translation with a free Gemini key, fixed names, family-friendly, 10% faster
export GEMINI_API_KEY=your_key
python -m freedub story.mp4 --from Chinese --to English --translator gemini \
    --glossary "Lin Xiaoxi=Lucy; 小泉=Jack" --clean --speed 1.1

# you already have translated subtitles: just voice them
python -m freedub story.mp4 --srt story_en.srt --to English --voice en-US-AndrewMultilingualNeural
```

`python -m freedub --help` lists everything: other providers (`--asr groq`, `--translator deepseek`, `--voice-provider elevenlabs`), custom endpoints (`--tr-url`, `--tr-model`), subtitles only (`--make subs`), just the .srt (`--make srt`), 720p (`--height 720`) and more.

Everything slow or paid is cached in `name_work` next to the output, so running the same video again only redoes what changed.

## Please use it fairly

Only dub videos you have the rights to use: your own, licensed, or with the creator's permission. FreeDub has no voice cloning on purpose; it uses stock voices.

## Thanks

Built on [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [edge-tts](https://github.com/rany2/edge-tts), [Demucs](https://github.com/facebookresearch/demucs) and [ffmpeg](https://ffmpeg.org).

## License

MIT. Free to use, change and share.
