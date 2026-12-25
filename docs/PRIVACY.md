# Privacy policy

CS2 Chat Translator translates Counter-Strike 2 chat on your own PC. It does not use an online translation or AI service, requires no account, and contains no advertising, analytics or tracking.

## What stays on your PC

- **Game chat:** the app reads Counter-Strike 2's `console.log` text file while it runs. Up to 200 messages are kept in memory for the **Text** page and are discarded as soon as you close the app. Chat logs and player names are not saved to disk by the app.
- **Your name in the game:** the app reads the name of the account you use from Steam's own list on this PC (`config/loginusers.vdf`), to know which messages are yours. It uses nothing else in that file. The name is not saved unless you type one yourself, and it is never sent.
- **Local files:** your settings, your own translation edits (`my_translations.json`), what you corrected in voice chat (`my_voice_corrections.json`, never sent anywhere), recent error locations (`problems.json`, storing only timestamps, error types and line numbers in the app's code — never error text, chat messages or folder paths), and phrases the app probably did not understand (`unknown_phrases.csv`, without player names), plus any opt-in messages waiting to be sent (`share_waiting.json` or `training_waiting.json`, cleared immediately when you turn that option off), are stored on your PC:
  - Installed version: `%LOCALAPPDATA%\CS2ChatTranslator`
  - Portable version: the `data` folder next to `CS2 Chat Translator.exe`

Uninstalling the installed version offers to remove `%LOCALAPPDATA%\CS2ChatTranslator` as well. For the portable version, deleting its folder removes everything.

## Network connections

The app makes network connections only for the purposes listed below:

1. **Downloading the translation model and language detector (once):**
   During installation, or when you click **Download** in the portable version, the app downloads the NLLB-200 model files from Hugging Face (`huggingface.co`) and the Lingua language detector package from PyPI (`files.pythonhosted.org`). Every downloaded file is checked against a fixed SHA-256 hash before it is used.
   **A speech model for voice chat (off by default):** only when you click **Download** on the **Voice** page, the app downloads that model and the programs it needs from Hugging Face (`huggingface.co`), Alpha Cephei (`alphacephei.com`), PyPI (`files.pythonhosted.org`) and GitHub (`github.com`), checked in the same way. A model of your own is only read from the folder you choose. While voice chat is on, the app listens to the sound CS2 plays. Only if you also switch on **Also listen to Discord** does it listen to the sound that Discord (or the program you chose for it) plays, while CS2 runs: that is the voices of the others in your call, not your microphone. It listens to nothing else. The sound is turned into text on your PC and is never saved or sent. The last 200 sentences are kept in memory for the **Voice** page until you close the app. What was said stays on your PC and is never shared with the project unless you separately turn on training collection (point 5) — and nothing from Discord is ever collected even then.
2. **Checking for updates (optional):**
   Once a day on start-up, and when you click **Check for updates**, the app requests the latest release entry from GitHub (`https://api.github.com/repos/tibrusjer/cs2-chat-translator/releases/latest`). No personal information, identifiers or usage statistics are sent. You can turn automatic update checks off at any time under **Settings > Advanced**. New versions are downloaded and installed only when you ask the app to update.
3. **Sharing unknown phrases automatically (off by default, opt-in):**
   If — and only if — you turn on **Settings > Improve the translations > Send automatically after each session** (or agree when the app asks once), the app sends phrases it probably misunderstood after a session (when you are back in the main menu, or after 20 minutes without new phrases) to the project's phrase server on Cloudflare Workers (`workers.dev`, configured in `cs2trans/share_url.txt`).
   - **Sent:** the unknown message (at most 200 characters), the guessed language, the app's own translation (or your correction), why it was unsure, your target language, and the app version.
   - **Never sent:** player names, your name, Steam details, timestamps, match details, or any user identifier. Messages containing names of players seen in the match, web links, e-mail addresses, Discord tags, Steam IDs, or numbers of six or more digits are filtered out before anything leaves your PC.
   - Turning the setting off immediately clears any phrases still waiting to be sent.
4. **Getting new slang (on by default):**
   Once a day the app downloads one list of new and corrected slang from this project's repository (`https://raw.githubusercontent.com/tibrusjer/cs2-chat-translator/main/lists/news.json`). It holds only words and their meanings, and is saved as `slang_news.json`. Nothing about you or your chat is sent. Turn it off under **Settings > Improve the translations > Get new slang every day**.
5. **Sending chat and voice transcripts to train a model (off by default, opt-in):**
   If — and only if — you turn on **Settings > Improve the translations > Send chat and voice transcripts to train the model** and agree to the explanation that appears, the app collects what is written in the game chat and, if you use voice transcripts, what it hears in the game's voice chat. It sends this after a session to the same server as in point 3, in random order.
   - **Used for:** training a custom model for translation and localization, and nothing else.
   - **Sent:** the text (at most 200 characters), its language, your target language, your own correction if you made one, whether it was written or said, and the app version. These are the words of you and of other players.
   - **Never sent:** player names, your name, Steam details, dates, match details, any user identifier, sound, or anything from Discord. The filters of point 3 are used here too. They are not perfect: a name that is misspelled or said out loud can slip through.
   - **Settings > Only gather data** asks for the same agreement. It also turns on voice transcripts if a speech model has been downloaded, and turns them off again afterwards if they were off before.
   - What waits to be sent is in `training_waiting.json`, and **What is sent?** shows it. Turning the setting off deletes it.
   - What has been sent cannot be linked to you, so it cannot be found and removed for you later.
6. **Opening forms on GitHub in your browser (only when clicked):**
   Clicking **Send** under **Settings > Improve the translations** or **Report** under **Settings > About** opens a pre-filled issue form on GitHub (`github.com/tibrusjer/cs2-chat-translator/issues/new`) in your web browser. Nothing is sent until you review the text and submit it yourself on GitHub.

## Third-party services and project website

When your PC connects to GitHub (`github.com`, `api.github.com`, `raw.githubusercontent.com`, `tibrusjer.github.io`), Hugging Face (`huggingface.co`), Alpha Cephei (`alphacephei.com`, only when downloading a Vosk speech model), PyPI (`files.pythonhosted.org`), or Cloudflare (`workers.dev`, only when sending phrases or transcripts is switched on), those services receive standard HTTPS connection data such as your IP address and `User-Agent` header (`CS2ChatTranslator`) under their own privacy policies.

The project's start page at `https://tibrusjer.github.io/cs2-chat-translator/` only redirects your browser to the README in your browser's language. It sets no cookies, stores nothing, and loads no third-party scripts.

## System changes

- The installer runs without administrator rights and installs under `%LOCALAPPDATA%\Programs\CS2 Chat Translator`, with a standard Windows uninstaller in **Installed apps**.
- **Start automatically with CS2** (only when turned on) registers a per-user Windows start-up entry for the app's lightweight `--wait` helper; turning it off or uninstalling removes it.
- **Add to OBS** (only when clicked on the **Stream** page) copies the OBS plugin (`cs2-chat-translator.dll`, `overlay.html` and `voice.html`) into OBS Studio's plugin folder. While the app runs, the messages for your stream are in a file there (`messages.js`); it is emptied when the app closes.

## Questions

If you have a question about privacy in CS2 Chat Translator, open an issue at [github.com/tibrusjer/cs2-chat-translator/issues](https://github.com/tibrusjer/cs2-chat-translator/issues).
