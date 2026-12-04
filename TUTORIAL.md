# FreeDub by Cazzidy007 on your phone: the full tutorial

This guide takes you from zero to your first dubbed video using only a phone, then to the settings I use for my own channel. It works on Android and iPhone. Follow it top to bottom the first time. Later, jump to the part you need.

FreeDub on the phone is the same as **[FreeDub for PC](https://github.com/Cazzidy007/FreeDub)**: the same steps, the same words, the same results. It just runs on Google's free computers instead of yours.

**Contents**

1. [What you need](#1-what-you-need)
2. [Open FreeDub](#2-open-freedub)
3. [Turn on the free GPU](#3-turn-on-the-free-gpu)
4. [A quick tour](#4-a-quick-tour)
5. [Your first dub, all free](#5-your-first-dub-all-free)
6. [Get two free keys (better and faster)](#6-get-two-free-keys-better-and-faster)
7. [Every setting explained](#7-every-setting-explained)
8. [Use your own subtitles](#8-use-your-own-subtitles)
9. [Dubbing many videos at once](#9-dubbing-many-videos-at-once)
10. [Big videos: use Google Drive](#10-big-videos-use-google-drive)
11. [Better voices](#11-better-voices)
12. [My recipe for TikTok](#12-my-recipe-for-tiktok)
13. [What FreeDub makes](#13-what-freedub-makes)
14. [Problems and fixes](#14-problems-and-fixes)
15. [Free Colab limits and mobile data](#15-free-colab-limits-and-mobile-data)

---

## 1. What you need

- **Any Android phone or iPhone** with Chrome or Safari. A cheap phone is fine: the work happens on Google's computers, not on your phone.
- **A Google account** (the one you use for Gmail or YouTube).
- **Internet.** Wi-Fi is best for long videos; see section 15 for mobile data.
- **A video you have the rights to use**: your own, licensed, or one the creator lets you use.

No payment and no keys are needed. Two free keys (section 6) make the results noticeably better.

## 2. Open FreeDub

1. Open **github.com/Cazzidy007/FreeDub-Phone** and tap the **Open in Colab** button.
2. Sign in with your Google account if it asks.
3. Tap **File → Save a copy in Drive** (or **Copy to Drive** at the top). Your copy remembers your choices, so next time you open it from **Google Drive → Colab Notebooks**.

> **Can't see the menus?** Turn your phone sideways, or turn on **Desktop site** in your browser's menu. Colab shows everything then.

## 3. Turn on the free GPU

1. Tap **Runtime → Change runtime type**.
2. Choose **T4 GPU** and tap **Save**.

It's free and makes everything about 10 times faster. If Colab says no GPU is available right now, FreeDub still works, just slowly. Try again later for the GPU.

## 4. A quick tour

The notebook has four steps. Each has a ▶ button on its left. Tap ▶ to run that step.

| Step | What it is | On the PC app it's... |
|---|---|---|
| **① Set up** | Gets FreeDub ready. Run it once each time you open the notebook. | Install.bat |
| **② FreeDub** | Opens the FreeDub panel: every setting, ▶ Hear it, and 🔑 Services & keys. | The settings panel on the right |
| **③ Start** | Pick your videos; FreeDub dubs them, one card per video. | The **Start ▶** button |
| **④ Download again** | Downloads the results again if the download didn't start. | The **📁 Folder** button |

The panel works like the PC app: tap the buttons, pick from the lists, drag the sliders. Your choices are saved as you go. You never need to look at code.

## 5. Your first dub, all free

1. Tap ▶ on **Step ①** and wait for **✅ Ready** (about a minute). It should say **GPU is on: fast mode**.
2. Tap ▶ on **Step ②**. The FreeDub panel opens.
3. Under **What to make**, keep **Dubbed video**.
4. Under **Languages**, set the original language on the left (or leave **Auto-detect**) and the new language on the right, for example **Chinese → English**.
5. Under **Voice**, keep **Free (Edge)**, pick **Male** or **Female**, and tap **▶ Hear it** to listen. Open the voice list to try others.
6. Tap ▶ on **Step ③ Start**. Tap **Choose files** and pick your video.

A card appears for your video, just like on the PC:
- **turning speech into text:** it listens to the video and writes down every line;
- **translating:** it turns each line into your language;
- **voiced 40/120:** it reads each line out in the new voice;
- **placing lines / building the video:** it puts the voice on the picture, adds subtitles and saves the video.

When the card says **Done ✓**, the video downloads to your phone by itself. If it doesn't, run **Step ④**.

> **Keep the tab open** while it works. Your screen can dim, but if the browser closes the tab, the work stops. Tap ▶ on Step ③ again with the same video and it continues where it stopped.

## 6. Get two free keys (better and faster)

You don't need these, but they make a big difference:

| Key | What it improves |
|---|---|
| **Groq** | Speech to text. Very accurate, and done in seconds. |
| **Gemini** | Translation. It sounds like a real story, keeps your character names, and can make videos family-friendly. |

### Groq (speech to text)
1. Go to **console.groq.com/keys** and sign in (Google sign-in works).
2. Tap **Create API Key**, give it any name, and tap **Submit**.
3. Tap **Copy**. Keep this key private: it's like a password.

### Gemini (translation)
1. Go to **aistudio.google.com/apikey** and sign in with your Google account.
2. Tap **Create API key**. If it asks, pick or create a project.
3. Tap **Copy**.

### Put them in FreeDub (the safe way)
1. In the left bar of Colab, tap the **🔑 key icon (Secrets)**.
2. Tap **Add new secret**. Name: `GROQ_API_KEY`. Value: paste your Groq key. Turn on **Notebook access**.
3. Add another secret. Name: `GEMINI_API_KEY`. Value: your Gemini key. Turn on **Notebook access**.
4. In the FreeDub panel (Step ②), tap **🔑 Services & keys**. Under **Speech to text** pick **Groq (free key)**; under **Translation** pick **Gemini (free key, best)**. Leave the key boxes empty.

The panel's **Services** line now shows **Speech to text: Groq** and **Translation: Gemini**. Secrets stay in your Google account, so you add them only once. You can also paste a key straight into the key box; it's kept only until the session ends.

> **Recording a tutorial yourself?** Never open the Secrets panel or type a key while recording.

### Pick a model (optional)
**🔑 Services & keys** has a **model** box for speech to text and for translation. **Automatic** is the best free option, so most people never touch it. The line under it says what the chosen model is good at.

| Service | Models worth knowing |
|---|---|
| Whisper here | **Automatic** picks large-v3-turbo with the GPU and small without. |
| Groq speech to text | **whisper-large-v3** is the most accurate. **whisper-large-v3-turbo** is faster. Both free. |
| Gemini | **Automatic** uses the newest free Flash and switches to Flash-Lite if Google retires a model or your daily limit runs out. |
| Groq translation | **llama-3.3-70b-versatile** is a good all-rounder. **moonshotai/kimi-k2-instruct-0905** and **qwen/qwen3-32b** are strong with Chinese. All free. |
| OpenRouter | Models ending in **:free** cost nothing. **deepseek/deepseek-v4-flash:free** is great with Chinese. |

You can also type any model name. If you pick one that belongs to a different service, FreeDub tells you and uses the default.

## 7. Every setting explained

All of these are in the **FreeDub panel (Step ②)**, in the same order and with the same names as the PC app.

### What to make
- **Dubbed video:** a new voice, subtitles, and the background sound you choose.
- **Subtitles only:** the original sound stays, with translated subtitles drawn on.
- **Just .srt:** only the subtitle files, to use in CapCut or any editor.

### Languages
- **Left** is the language spoken in the video; **Auto-detect** works most of the time.
- **Right** is the language you want: 25 languages including English, Spanish, Portuguese, Hindi, Indonesian, Arabic, French and Vietnamese.

### Voice
- **Engine:** **Free (Edge)** needs no key. **Free (Colab)** also needs no key and runs on Google's computer itself. **Google** (Chirp 3 HD), **ElevenLabs**, **OpenAI** and **Custom** need a key; see section 11.
- **Male / Female** and the **voice list.** Tap **▶ Hear it** before you commit. You can also type a voice name.
- **Voice speed:** makes the voice read faster or slower. **0** is natural; **10** sounds snappier.

### When the new voice runs long
A translation is often longer than the original line.
- **Slow the video** (recommended): the voice stays natural, and just that moment of the video plays a little slower, so every line starts exactly with its scene.
- **Speed up voice:** the video keeps its exact length and the voice speeds up where it has to.

### Video speed
Plays the whole finished video faster: picture, voice and music together. **1.10** feels snappy without sounding rushed.

### Background sound
- **Keep music:** removes the original voices and keeps the music and sound effects.
- **Original, quiet:** the original sound stays quietly under the new voice.
- **Voice only:** no background.
- **Background volume** sets how loud the background is.

### Subtitles and look
- **Subtitles on the video:** draws the subtitles onto the picture. **Size** and **Height** set how big they are and where they sit.
- **Smaller file (720p):** faster downloads, less data, and plenty for TikTok, Reels and Shorts.
- **Your logo:** puts **your own** logo in the corner you choose. When you press Start, it asks you to pick the image once. A PNG with a transparent background looks best.

### Translation
- **Family-friendly:** tones down adult jokes, swearing and gore, so videos stay safe for TikTok and YouTube monetization. Needs an AI translator like Gemini (section 6).
- **Check the translation before voicing:** before any voice is made, Start shows every line (the original, and your language below it in purple). Type a line number and tap Enter to change that line, or just tap Enter when it looks good.
- **Names:** one per line, like `Lin Xiaoxi = Lucy`. The same name every time, in every video.

### Your videos
- **Google Drive box:** leave it empty to pick videos from your phone when you press Start. See section 10 for big videos.
- **Also save results to Google Drive:** keeps a copy in **Google Drive → FreeDub**.

### Keep your settings for next time
Colab forgets everything when a session ends. In Step ②, tick **remember_my_settings** (above the panel) and tap ▶: your settings are kept in Google Drive and come back next time. Keys in 🔑 Secrets are always remembered.

## 8. Use your own subtitles

Already have subtitles? When you press Start and pick your video, pick the `.srt` file too. Give it the same name as the video, like `story.mp4` and `story_en.srt`.

- If the subtitles are in your **new** language, FreeDub skips speech to text and translation and voices your lines word for word.
- If they're in the **original** language, FreeDub skips speech to text and translates them.

The card shows **Subtitles: use story_en.srt** so you know it found them.

## 9. Dubbing many videos at once

When you press Start and tap **Choose files**, select several videos. Each gets its own card, and they're done one after another. When all are finished, you get one download: **FreeDub results.zip** with every video and subtitle file.

Long batch? Put the videos in a Google Drive folder instead (section 10), and tick **Also save results to Google Drive** so nothing depends on the download.

## 10. Big videos: use Google Drive

Uploading a big video from the phone can be slow or stop halfway. Google Drive is more reliable:

1. Upload the video to Google Drive with the Drive app (it keeps going in the background).
2. In the panel's **Your videos** box, type its path, like `MyDrive/story.mp4`. Or type a folder, like `MyDrive/stories`, to dub every video in it.
3. Tick **Also save results to Google Drive**.
4. Tap ▶ on Step ③ Start. The first time, allow Colab to use your Drive.

The results appear in **Google Drive → FreeDub**, and you can download them from the Drive app any time.

## 11. Better voices

| Voice engine | Cost | How to set it up |
|---|---|---|
| **Free (Edge)** | Free | Nothing to do. Microsoft sometimes refuses Google's shared computers; when that happens FreeDub switches to Free (Colab) by itself and tells you. |
| **Free (Colab)** | Free | Nothing to do. Natural Kokoro voices for English, Spanish, French, Hindi, Italian, Portuguese and Chinese (open the voice list to see them all); Google's voice for other languages. The first time, it installs in about a minute. |
| **Google Chirp 3 HD** (what I use) | 1 million characters free each month (roughly 20 long videos), then paid | See the steps below. |
| **ElevenLabs** | Paid plans | Copy your API key at elevenlabs.io → Settings → API Keys. Add it as the secret `ELEVENLABS_API_KEY` (or paste it in **🔑 Services & keys → Voices**). In the panel pick **ElevenLabs** and paste a voice ID from your ElevenLabs voice library into the voice box. |
| **OpenAI** | Paid | Copy a key from platform.openai.com/api-keys. Add it as the secret `OPENAI_API_KEY` (or paste it in **🔑 Services & keys → Voices**). |

**Google Chirp 3 HD setup:**
1. Go to **console.cloud.google.com** and create a project. Google asks for a card to turn on billing, but the first million characters each month are free.
2. Search for **Cloud Text-to-Speech API** and tap **Enable**.
3. Go to **APIs & Services → Credentials → Create credentials → API key**, then copy the key.
4. Add it as the secret `GOOGLE_API_KEY` (or paste it in **🔑 Services & keys → Voices**).
5. In the panel pick **Google**, open the voice list, and tap **▶ Hear it** to try them.

## 12. My recipe for TikTok

These are the settings I use for my own videos:

| Setting | My choice |
|---|---|
| Speech to text | **Groq** |
| Translation | **Gemini**, with **Family-friendly** on and my character **Names** filled in |
| Check the translation | **On** for a new story |
| Voice | **Google Chirp 3 HD**, one voice per story (Edge works great if you don't want a key) |
| When the voice runs long | **Slow the video** |
| Video speed | **1.10** |
| Background | **Keep music** |
| Subtitles | **On**, size about 13 |
| File | **720p** |
| Logo | My own, top right |

## 13. What FreeDub makes

For a video called `story.mp4` dubbed into English:

| File | What it is |
|---|---|
| `story_en.mp4` | The finished video. This is what downloads to your phone. |
| `story_en.srt` | The English subtitles |
| `story_zh.srt` | What was said in the original language |

Run **Step ④** to download the subtitles, or **Everything (.zip)** for all files at once. FreeDub also keeps its progress on Google's computer while the session lasts, so running the same video again (for example with another voice) only redoes what changed.

## 14. Problems and fixes

| Problem | Fix |
|---|---|
| "Run Step ① first" | Colab forgets everything when a session ends. Run Step ① again, then Step ②, then Step ③. Tick **remember_my_settings** so your settings come back. |
| No GPU / "GPU not available" | Google's free GPUs are busy. It still works, just slower. Try again later, or use a free Groq key so speech to text doesn't need the GPU. |
| The upload stops halfway | Use Google Drive for big videos (section 10), or connect to Wi-Fi. |
| The download didn't start | Run **Step ④**. On iPhone, Safari may ask whether to download: tap **Download**. |
| "Edge voices aren't answering" | Microsoft is refusing Google's shared computers right now. FreeDub already switched to **Free (Colab)**, so just let it finish. To pick it yourself, choose **Free (Colab)** in the panel. Edge voices always work in FreeDub for PC. |
| "needs a key" when you press Start | Add the key in 🔑 Secrets with **Notebook access** on, or paste it in **🔑 Services & keys**, then press Start again. |
| "model not found" or "decommissioned" | The company retired that model. Set the model to **Automatic** in **🔑 Services & keys**. |
| The panel doesn't show, or shows plain text | Run Step ② again. If it still doesn't show, tap **Runtime → Restart session**, then Steps ① and ②. |
| "Check Step ②" on a card | The key is wrong or has a typo, or that service isn't turned on in your account (for Google voices, the Text-to-Speech API must be enabled). |
| Family-friendly does nothing | It needs an AI translator. Pick **Gemini** in **🔑 Services & keys**. |
| The session disconnected | Free Colab closes idle sessions. Run Steps ①, ② and ③ again with the same video; finished parts are reused if the session is still the same, otherwise it starts fresh. |
| Anything else | Open an issue on the GitHub page with what the card says. Never paste your keys. |

## 15. Free Colab limits and mobile data

- **Free GPU time is limited.** Google gives free users a few hours of GPU at a time. If you hit the limit, wait a few hours or keep going without the GPU.
- **Idle sessions close.** If you leave the tab for a long time, Colab may disconnect. Keep it open while a video is being made.
- **Mobile data:** you upload your video and download the result. A 25 minute video at 720p is about 150 MB each way. Google Drive (section 10) saves the upload if the video is already there.
- **Your files are deleted when the session ends.** Download the results, or tick **Also save results to Google Drive**.

---

**FreeDub by Cazzidy007.** Free and open source (MIT). Only dub videos you have the rights to use.
