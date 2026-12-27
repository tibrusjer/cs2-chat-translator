<p align="center"><img src="docs/logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><b>English</b> · <a href="docs/README.de.md">Deutsch</a> · <a href="docs/README.pl.md">Polski</a> · <a href="docs/README.pt.md">Português</a> · <a href="docs/README.ru.md">Русский</a> · <a href="docs/README.tr.md">Türkçe</a></p>
<p align="center">Understand your teammates and opponents. Translates Counter-Strike 2 chat in real time, in an overlay on top of the game.<br>
Runs entirely on your own PC: no Google, no AI service, no account.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Download for Windows</b></a></p>

![Chat messages in Russian, Turkish and Polish on the left, their translations in the overlay on the right](docs/demo.gif)

![The Text page](docs/chat.png)

## Features

- **Real-time translation** of the game chat, into any of 202 languages.
- **Speaks your language.** The app itself is in English, German, Polish, Brazilian Portuguese, Russian and Turkish.
- **Works offline.** The translation model runs on your processor. Your chat is not sent to a translation service.
- **Knows gamer slang** in 58 languages, including Russian written in Latin letters, plus callouts, weapons and phrases like "2 on B, one low".
- **Understands dialects and sayings.** "Ka gjør du" (Norwegian), "ich ha kei Gäld" (Swiss) or "вешаешь лапшу" (Russian for "you're lying") come out as what they mean, not word for word. The lists cover the common words, not every local one.
  It comes out the way players say it in English, German, Polish, Portuguese, Russian and Turkish.
- **Reply in their language.** Type in yours, and the translation is copied, ready to paste in the chat. Lines you use a lot are one key away.
- **Mute players**, on your screen and on your stream, with one shortcut.
- **Voice chat too (trial).** What teammates say becomes translated text, on your own PC. You choose the speech model, and it can listen to Discord as well.
- **OBS plugin.** Shows the translated chat to your viewers, also when you only capture the game window. Text and voice can each be switched off, or have their own layer.
- **Put it anywhere**, on any of your screens.
- **A chat window for your second screen**, if you do not want anything on top of the game.
- **Read back the chat** and correct wrong translations. The app remembers yours.
- **Make it yours.** Font, size, colours, background and layout, with a live view. Your stream can have its own look.
- **Shortcuts you can change**, which work while you play.
- **Starts with CS2** if you want, and closes with it.
- **Finds the game by itself** through Steam, or lets you choose the folder.
- **Collects phrases it does not know** in a list on your PC. One click opens GitHub with the list filled in, so you can help improve the app.

## Download

You need 64-bit Windows 10 (version 1809) or 11, and about 1.2 GB of disk space.

| | Installer | Portable |
|---|---|---|
| File | `CS2-Chat-Translator-Setup-….exe` | `CS2-Chat-Translator-Portable-….zip` |
| Set-up | Run it and choose a folder. No administrator rights needed | Unpack it anywhere and start `CS2 Chat Translator.exe` |
| Translation model | Downloaded once during installation (800 MB) | Downloaded once with a button in the app (800 MB) |
| Settings are kept in | `%LOCALAPPDATA%\CS2ChatTranslator` | The `data` folder next to the program, together with the model |
| New versions | Installed from inside the app | Installed from inside the app (from 1.4 on) |

Get either one from the [releases page](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows may warn about an unknown publisher, because the program is not signed. If you downloaded it from the page above, choose **More info**, then **Run anyway**.

## Getting started

1. **Start CS2 Chat Translator.** The first time, one page sets up everything: your language, your name (filled in from Steam), the chat log, the translation model and the place of the overlay.
2. **Turn on the chat log.** Click **Copy and open Steam** on that page and paste `-condebug` under **Launch options**. Or do it yourself: in Steam, right-click Counter-Strike 2 and choose **Properties**. This makes the game write its console, including the chat, to a text file that the app reads.
3. **Use Fullscreen Windowed** in the CS2 video settings. Nothing can be shown on top of exclusive fullscreen.
4. Click **Show test message** to see how it looks, and play. You find the steps again under **Settings > About**.

Turn on **Settings > Keep running when I close the window** if you want closing the window to leave the app running next to the clock. Right-click its icon to quit. That also stops the small helper that waits for CS2, until you open the app or start Windows again. Point at any setting with an ⓘ to read more about it.
Looking for something? Type it in the search field at the top of the menu, or press Ctrl + F: it finds every setting and takes you there.
The switch at the top of the menu turns the whole app on or off, and its colour shows what the app is doing: green is translating, blue is only gathering data, orange is not ready yet, and red is off.
Right-click the icon next to the clock for quick switches: the overlay, voice chat and **Only gather data**. Your own messages are shown like everyone else's. To leave them out, switch off **Settings > Chat > Show my own messages**.

## Using it

### Shortcuts

| Default | Does |
|---|---|
| Ctrl + Alt + F7 | Mute whoever wrote the last message on screen |
| Ctrl + Alt + F8 | Write a reply |
| Ctrl + Alt + F9 | Show or hide the overlay |
| Ctrl + Alt + F10 | Move the overlay |
| Ctrl + Alt + F11 | Hide the chat from your stream |

To change one, open **Settings > Shortcuts**, click it and press the new keys. Backspace switches it off, Esc cancels.

### Moving the overlay

Press Ctrl + Alt + F10, or click **Move** on the **Overlay** page. Drag the box with example messages to any place on any screen, and click **Done**.
During a match, open the CS2 menu with Esc first, so that you have a mouse pointer.

### Changing the look

The **Overlay** page shows every change right away. Its settings are on four short pages: **Position**, **Look**, **Messages** and **Colours**.

![The Overlay page with its live view](docs/overlay.png)

### Chat on a second screen

1. Open **Settings > Chat** and switch on **Chat in its own window**.
2. Drag the window to your other screen and make it as large as you like. The next time it opens in the same place.
3. If you do not want the overlay any more, press Ctrl + Alt + F9.

The window shows the whole chat and what was said, the newest at the top. Its letters are as large as in the overlay: change them on the **Overlay** page under **Look**.

### The language of the app

The app starts in the language of Windows if it has it, and in English otherwise. Change it under **Settings > App language**.

The texts are in [`cs2trans/ui`](cs2trans/ui), one file per language, with the English text on the left. They were not written by native speakers, so corrections are very welcome:
open an issue or a pull request. Leave words in curly brackets, such as `{keys}`, as they are.

### Correcting a translation

The **Text** page shows the last 200 messages since you started the app. If a translation is wrong, click **Wrong?** next to it and type a better one. The app uses yours
from then on. **My translations** lists them, and lets you remove them. The chat itself is not saved: it is gone when you close the app.

If you do not know what a message means, click **Unsure**. It goes to the top of the list of phrases to translate later, under **Settings > Improve the translations**.
Click again to take it back.

If the app took a short message for the wrong language:

1. Open **Settings > Chat** and switch on **Retry with another language**.
2. On the **Text** page, click **Retry** next to the message and choose the right language. It is translated again.

The app remembers the language for that message until you close it.

### Replying

Press Ctrl + Alt + F8, type in your own language and press Enter. The translation is copied. Open the game chat, press Ctrl + V and Enter.
It uses the language of the last foreign message; press Tab to choose another. The app never types or sends anything in the game for you.

For lines you use a lot, open the reply window and press **F1** to **F8**: that line is translated and copied right away. Write your own under **Settings > Quick replies**.

### Muting

Everyone who has written is on the **Text** page, under **Players**. Switch a player off to hide what they write.

### Hide slurs and insults

Puts *** in place of the words, in the translation, the original text and player names. It is off until you turn it on, separately for you and for your viewers:

- **In the game:** open **Overlay**, then **Messages**, and choose **Slurs** or **Slurs, insults, swearing** next to **Hide slurs and insults**.
- **On your stream:** the same choice is on the **Stream** page.

It knows the common words in many languages, also written with digits or stars, but no filter catches everything. The **Text** and **Voice** pages still show everything.

To mute players who keep doing it, choose a number of slurs next to **Mute automatically**, under **Overlay** and **Messages**. It counts for one match, and you can undo it under **Players** on the **Text** page.

### Voice chat (trial)

The app can also show what teammates say in other languages. It is off until you turn it on:

1. Open the **Voice** page and choose a speech model. **Parakeet** is the best one for most people, **GigaAM** if you mostly meet Russians.
2. Click **Download** and wait until it says **In use**.
3. Switch on **Translate voice chat**.
4. Play. What was said in another language appears in the overlay with [VOICE] in front of it, and on the **Voice** page.

It can make the game run slower, as it uses the processor while someone talks and 400 MB to 2 GB of memory, depending on the model. If you notice that, switch it off again.
The app is not larger because of it: nothing is downloaded before you ask. It listens only to the sound of CS2, and to Discord if you want, on your PC, and records nothing. It cannot tell who is speaking.

| Model | Download | Wrong words of 100 | Delay | Memory | Good to know |
|---|---|---|---|---|---|
| Parakeet v3 | 694 MB | 10 | 0.3 s | 1000 MB | The best one for most people. 25 European languages, not Turkish |
| Parakeet Ultra | 692 MB | 11 | 0.6 s | 1050 MB | Better in Russian, weaker in Polish and German |
| GigaAM | 269 MB | 6 (Russian) | 0.2 s | 400 MB | The best one for Russian. Only Russian and English |
| Whisper tiny | 126 MB | more than 70 | 0.5 s | 400 MB | Most sentences come out wrong |
| Whisper base | 183 MB | 40 | 0.8 s | 650 MB | 99 languages. Weak in Polish and Turkish |
| Whisper small | 397 MB | 24 | 3 s | 1300 MB | 99 languages. Late, and heavy on the processor |
| Whisper turbo | 1059 MB | 9 | 4 s | 2000 MB | The most accurate one, and the best for Turkish. Late, and the heaviest on the processor |
| Omnilingual | 314 MB | 34 | 0.8 s | 700 MB | 1600 languages. Every third word is wrong |
| Vosk | 68 to 180 MB | 23 to 46 | 0.3 s | 650 MB | 23 languages, one at a time. Light on the processor |

Measured with read sentences with the sound of the game behind them. Real voice chat is harder.
Models with several versions have a drop-down. With **Your own model** you can use one that you already have: choose the folder with the unpacked files of a model for sherpa-onnx or Vosk.
Voice chat can have its own box in the overlay, with its own place and look: open the **Overlay** page and switch on **Voice chat in its own box**.

**Leave languages out:** on the **Voice** page, click **Choose languages** next to **Languages to leave out** and tick as many as you like, for example your own. What is said in them is not translated or shown anywhere. Text chat stays as it is.

**Heard wrong?** On the **Voice** page, click **Misheard** next to the line and type what was really said. The line is translated again, and the app corrects the same words from now on. This stays on your PC.

**Discord:** switch on **Also listen to Discord** on the **Voice** page to translate a Discord call too, while CS2 runs. It hears everything Discord plays, also a stream you watch there, but not you. The processor has more to do when people talk in both.
The app finds Discord and Vesktop by itself. If you use something else, open it and choose it next to the switch.

### Streaming with OBS

1. Close OBS, open the **Stream** page and click **Add to OBS**. You need OBS 28 or newer.
2. Start OBS. Every scene with a game or window capture gets a layer called **CS2 Chat Translation**.
3. Move, resize, hide or delete it like any other source. To add it yourself: **Tools > Add CS2 chat translation to this scene**.

**Choose what your viewers see.** On the **Stream** page, click **Text chat** or **Voice chat** next to **Show on stream** to leave it out or bring it back. That also works while you are live.

**Something bad on screen?** Press Ctrl + Alt + F11, or click **Hide** next to **Hide the chat now** on the **Stream** page. Everything is gone from your stream at once, until you press it again.

**Split text and voice.** Switch on **Voice chat in its own layer**. Within a few seconds OBS gets a second layer called **CS2 Voice Translation** in every scene that has the chat layer. Move, resize or hide each one in OBS.
With **Same look as in the game** switched off, each has its own style: choose **Text chat** or **Voice chat** next to **Settings for**.

If you added the plugin with an earlier version, close OBS, start this app, and then start OBS again.

Switch off **Same look as in the game** to give your stream its own style, for example with an outline and no background.
Keep the app running while you stream. If you use display capture, the normal overlay is already visible and you do not need the plugin.

### Updating

The app tells you when there is a new version. To look yourself, open **Settings** and click **Check for updates**.

## Good to know

- **Languages:** the app recognises all 202 languages of the translation model. The common ones are recognised best; rare ones need a few words. For very short messages it looks at which languages that player wrote before. If it still cannot tell, it leaves the message alone.
- **Quality:** it is a small model made to run on your PC. Large languages are good, small ones can be rough. Slang works best in English, German, Polish, Portuguese, Russian and Turkish.
- **Is it safe to use?** The app reads a text file that the game writes, and draws a normal window. It does not read the game's memory, change game files or put anything into the game.
  It is not made or approved by Valve, so nobody can promise you how they see it.
- **Internet:** used to download the model and the language detector once, and to look for a new version once a day. You can turn the last one off under **Settings > Advanced**. If you allow it, the app also sends phrases it did not understand; see below.

## When something does not work

| Problem | Try |
|---|---|
| "Turn on the chat log in CS2" | Add `-condebug` to the launch options and start CS2 once |
| No messages in the game | The **Text** page shows every message, and why it is not on screen. By default only messages in other languages are shown; change that on the **Overlay** page. Also use Fullscreen Windowed |
| The test message works, but the chat does not | Check the game folder under **Settings > Advanced** |
| A shortcut says "Used by another program" | Click it and press other keys |
| The OBS layer is empty | Start this app, and wait for a chat message |
| Some messages are not translated | Click **Translate** next to them on the **Text** page and add a translation |
| Something else | Click **Report** under **Settings > About**. It opens a form on GitHub with the app version and recent errors filled in, without chat messages or names |

## Improving the translations

Slang lists are plain text files in [`cs2trans/slang`](cs2trans/slang), one for each language, and [`cs2trans/slang/said`](cs2trans/slang/said) has how players say things in languages other than English. Corrections from native speakers are very welcome: open an issue or a pull request.

New and corrected slang reaches you once a day without a new version: the app downloads one small list from this page on GitHub. You can turn that off with **Settings > Improve the translations > Get new slang every day**.

The app can send the phrases it did not understand by itself after a session, for an update. It asks first, and is off until you say yes: **Settings > Improve the translations > Send automatically after each session**.
It sends the message, the languages, its own translation and the app version. No player names and nothing about you, and messages that seem to contain links, addresses or long numbers are left out.

You can also send them yourself: **Settings > Improve the translations > Send**. It opens a filled-in issue here on GitHub. You need a free
account, and what you send is public, so look through it first. Nothing is sent until you submit it.
How the lists work, and how to run or build the app yourself, is described in [docs/DEVELOPING.md](docs/DEVELOPING.md).

**Help train our own translation model (off by default).** With **Settings > Improve the translations > Send chat and voice transcripts to train the model** the app collects the game chat and voice transcripts and sends them in after a session. They are used to train a custom model for translation and localization, and for nothing else.
The app explains this first and only starts after you agree. No player names, nothing from Discord, and messages that seem to contain links, addresses or long numbers are left out. It is what you and other players wrote and said, and it cannot be taken out again once it is sent.
With **Settings > Only gather data**, at the top of the page, the app does nothing but that: no overlay, nothing on your stream, and no translating. Voice chat is transcribed too, if you have downloaded a speech model.

## Credits and licences

- The code of this app: [MIT](LICENSE). You may use, change and share it, also in your own projects. The translation model has its own, stricter licence:
- Translation model: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) by Meta AI, [converted](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) by JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **for non-commercial use only**.
- The tables that tell the languages apart, and short everyday phrases, were made from [FLORES-200 and NLLB-Seed](https://github.com/facebookresearch/flores) (Meta AI, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)), [Wikipedia](https://www.wikipedia.org) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Steam Reviews](https://www.kaggle.com/datasets/kieranpoc/steam-reviews) (kieranpoc, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- Built with [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, LGPL 3.0), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) and [Lingua](https://github.com/pemistahl/lingua-py).
- Voice chat, downloaded only if you choose it: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and [Vosk](https://alphacephei.com/vosk/) (Apache 2.0), [Silero VAD](https://github.com/snakers4/silero-vad) and [Whisper](https://github.com/openai/whisper) by OpenAI (MIT), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) by NVIDIA ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [Parakeet Ultra](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8) (Moondream, CC BY 4.0), [GigaAM](https://github.com/salute-developers/GigaAM) (MIT), [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Meta, Apache 2.0).
- Not made by or connected to Valve. Counter-Strike is a trademark of Valve Corporation. The logo is original and uses none of Valve's artwork.
- [Privacy policy](docs/PRIVACY.md) · [Code signing policy](docs/CODE_SIGNING.md)
