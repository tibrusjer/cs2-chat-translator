<p align="center"><img src="docs/logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><b>English</b> · <a href="docs/README.de.md">Deutsch</a> · <a href="docs/README.pl.md">Polski</a> · <a href="docs/README.pt.md">Português</a> · <a href="docs/README.ru.md">Русский</a> · <a href="docs/README.tr.md">Türkçe</a></p>
<p align="center">Understand your teammates and opponents. Translates Counter-Strike 2 chat in real time, in an overlay on top of the game.<br>
Runs entirely on your own PC: no Google, no AI service, no account.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Download for Windows</b></a></p>

![Chat messages in Russian, Turkish and Polish on the left, their translations in the overlay on the right](docs/demo.gif)

![The Chat page](docs/chat.png)

## Features

- **Real-time translation** of the game chat, into any of 202 languages.
- **Speaks your language.** The app itself is in English, German, Polish, Brazilian Portuguese, Russian and Turkish.
- **Works offline.** The translation model runs on your processor. Your chat is not sent to a translation service.
- **Knows gamer slang** in 17 languages, including Russian written in Latin letters, plus callouts, weapons and phrases like "2 on B, one low".
  It comes out the way players say it in English, German, Polish, Portuguese, Russian and Turkish.
- **Reply in their language.** Type in yours, and the translation is copied, ready to paste in the chat. Lines you use a lot are one key away.
- **Mute players**, on your screen and on your stream, with one shortcut.
- **OBS plugin.** Shows the translated chat to your viewers, also when you only capture the game window.
- **Put it anywhere**, on any of your screens.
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
| Set-up | Run it. No administrator rights needed | Unpack it anywhere and start `CS2 Chat Translator.exe` |
| Translation model | Downloaded once during installation (800 MB) | Downloaded once with a button in the app (800 MB) |
| Settings are kept in | `%LOCALAPPDATA%\CS2ChatTranslator` | The `data` folder next to the program, together with the model |
| New versions | Installed from inside the app | Installed from inside the app (from 1.4 on) |

Get either one from the [releases page](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Windows may warn about an unknown publisher, because the program is not signed. If you downloaded it from the page above, choose **More info**, then **Run anyway**.

## Getting started

1. **Turn on the chat log.** In Steam, right-click Counter-Strike 2, choose **Properties**, and type `-condebug` under **Launch options**. This makes the game write its
   console, including the chat, to a text file that the app reads.
2. **Use Fullscreen Windowed** in the CS2 video settings. Nothing can be shown on top of exclusive fullscreen.
3. **Start CS2 Chat Translator.** The first time, it takes you through these steps and lets you choose your language. The portable version also asks you to download the translation model.
4. Click **Show test message** to see how it looks, and play. You find the steps again under **Settings > About**.

Closing the window keeps the app running next to the clock. Right-click its icon to quit. That also stops the small helper that waits for CS2, until you open the app or start Windows again. Point at any setting with an ⓘ to read more about it.

## Using it

### Shortcuts

| Default | Does |
|---|---|
| Ctrl + Alt + F7 | Mute whoever wrote the last message on screen |
| Ctrl + Alt + F8 | Write a reply |
| Ctrl + Alt + F9 | Show or hide the overlay |
| Ctrl + Alt + F10 | Move the overlay |

To change one, open **Settings > Shortcuts**, click it and press the new keys. Backspace switches it off, Esc cancels.

### Moving the overlay

Press Ctrl + Alt + F10, or click **Move** on the **Overlay** page. Drag the box with example messages to any place on any screen, and click **Done**.
During a match, open the CS2 menu with Esc first, so that you have a mouse pointer.

### Changing the look

The **Overlay** page shows every change right away. Colours, layout and what to show are under **More options**.

![The Overlay page with its live view](docs/overlay.png)

### The language of the app

The app starts in the language of Windows if it has it, and in English otherwise. Change it under **Settings > App language**.

The texts are in [`cs2trans/ui`](cs2trans/ui), one file per language, with the English text on the left. They were not written by native speakers, so corrections are very welcome:
open an issue or a pull request. Leave words in curly brackets, such as `{keys}`, as they are.

### Correcting a translation

The **Chat** page shows the last 200 messages since you started the app. If a translation is wrong, click **Edit** next to it and type a better one. The app uses yours
from then on. **My translations** lists them, and lets you remove them. The chat itself is not saved: it is gone when you close the app.

If you do not know what a message means, click **Unsure**. It goes to the top of the list of phrases to translate later, under **Settings > Improve the translations**.
Click again to take it back.

### Replying

Press Ctrl + Alt + F8, type in your own language and press Enter. The translation is copied. Open the game chat, press Ctrl + V and Enter.
It uses the language of the last foreign message; press Tab to choose another. The app never types or sends anything in the game for you.

For lines you use a lot, open the reply window and press **F1** to **F8**: that line is translated and copied right away. Write your own under **Settings > Quick replies**.

### Muting

Everyone who has written is on the **Chat** page, under **Players**. Switch a player off to hide what they write.

### Streaming with OBS

1. Close OBS, open the **Stream** page and click **Add to OBS**. You need OBS 28 or newer.
2. Start OBS. Every scene with a game or window capture gets a layer called **CS2 Chat Translation**.
3. Move, resize, hide or delete it like any other source. To add it yourself: **Tools > Add CS2 chat translation to this scene**.

Switch off **Same look as in the game** to give your stream its own style, for example with an outline and no background.
Keep the app running while you stream. If you use display capture, the normal overlay is already visible and you do not need the plugin.

### Updating

The app tells you when there is a new version. To look yourself, open **Settings** and click **Check for updates**.

## Good to know

- **Languages:** the app recognises non-Latin scripts and 27 languages in Latin letters. For very short messages it looks at which languages that player wrote before. If it still cannot tell, it leaves the message alone.
- **Quality:** it is a small model made to run on your PC. Large languages are good, small ones can be rough. Slang works best in English, German, Polish, Portuguese, Russian and Turkish.
- **Is it safe to use?** The app reads a text file that the game writes, and draws a normal window. It does not read the game's memory, change game files or put anything into the game.
  It is not made or approved by Valve, so nobody can promise you how they see it.
- **Internet:** used to download the model and the language detector once, and to look for a new version once a day. You can turn the last one off under **Settings > Advanced**. If you allow it, the app also sends phrases it did not understand; see below.

## When something does not work

| Problem | Try |
|---|---|
| "Turn on the chat log in CS2" | Add `-condebug` to the launch options and start CS2 once |
| No messages in the game | The **Chat** page shows every message, and why it is not on screen. By default only messages in other languages are shown; change that on the **Overlay** page. Also use Fullscreen Windowed |
| The test message works, but the chat does not | Check the game folder under **Settings > Advanced** |
| A shortcut says "Used by another program" | Click it and press other keys |
| The OBS layer is empty | Start this app, and wait for a chat message |
| Some messages are not translated | Click **Edit** next to them on the **Chat** page and add a translation |
| Something else | Click **Report** under **Settings > About**. It opens a form on GitHub with the app version and recent errors filled in, without chat messages or names |

## Improving the translations

Slang lists are plain text files in [`cs2trans/slang`](cs2trans/slang), one for each language, and [`cs2trans/slang/said`](cs2trans/slang/said) has how players say things in languages other than English. Corrections from native speakers are very welcome: open an issue or a pull request.

The app can send the phrases it did not understand by itself after a match, for an update. It asks first, and is off until you say yes: **Settings > Improve the translations > Send automatically after each match**.
It sends the message, the languages, its own translation and the app version. No player names and nothing about you, and messages that seem to contain links, addresses or long numbers are left out.

You can also send them yourself: **Settings > Improve the translations > Send**. It opens a filled-in issue here on GitHub. You need a free
account, and what you send is public, so look through it first. Nothing is sent until you submit it.
How the lists work, and how to run or build the app yourself, is described in [docs/DEVELOPING.md](docs/DEVELOPING.md).

## Credits and licences

- The code of this app: [MIT](LICENSE). You may use, change and share it, also in your own projects. The translation model has its own, stricter licence:
- Translation model: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb) by Meta AI, [converted](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) by JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **for non-commercial use only**.
- Built with [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) and [Lingua](https://github.com/pemistahl/lingua-py).
- Not made by or connected to Valve. Counter-Strike is a trademark of Valve Corporation. The logo is original and uses none of Valve's artwork.
- [Privacy policy](docs/PRIVACY.md) · [Code signing policy](docs/CODE_SIGNING.md)
