# Privacy policy

CS2 Chat Translator translates Counter-Strike 2 chat on your own PC. It does not use an online translation or AI service, requires no account, and contains no advertising, analytics or tracking.

## What stays on your PC

- **Game chat:** the app reads Counter-Strike 2's `console.log` text file while it runs. Up to 200 messages are kept in memory for the **Chat** page and are discarded as soon as you close the app. Chat logs and player names are not saved to disk by the app.
- **Local files:** your settings, your own translation edits (`corrections.json`), recent error locations (`problems.json`, storing only timestamps, error types and line numbers in the app's code — never error text, chat messages or folder paths), and phrases the app probably did not understand (`unknown_phrases.csv`, without player names) are stored on your PC:
  - Installed version: `%LOCALAPPDATA%\CS2ChatTranslator`
  - Portable version: the `data` folder next to `CS2 Chat Translator.exe`

Uninstalling the installed version offers to remove `%LOCALAPPDATA%\CS2ChatTranslator` as well. For the portable version, deleting its folder removes everything.

## Network connections

The app makes network connections only for the purposes listed below:

1. **Downloading the translation model and language detector (once):**
   During installation, or when you click **Download** in the portable version, the app downloads the NLLB-200 model files from Hugging Face (`huggingface.co`) and the Lingua language detector package from PyPI (`files.pythonhosted.org`). Every downloaded file is checked against a fixed SHA-256 hash before it is used.
2. **Checking for updates (optional):**
   Once a day on start-up, and when you click **Check for updates**, the app requests the latest release entry from GitHub (`https://api.github.com/repos/tibrusjer/cs2-chat-translator/releases/latest`). No personal information, identifiers or usage statistics are sent. You can turn automatic update checks off at any time under **Settings > Advanced**. New versions are downloaded and installed only when you ask the app to update.
3. **Sharing unknown phrases automatically (off by default, opt-in):**
   If — and only if — you turn on **Settings > Improve the translations > Send automatically after each match** (or agree when the app asks once), the app sends phrases it probably misunderstood after a match to the project's phrase server on Cloudflare Workers (`workers.dev`, configured in `cs2trans/share_url.txt`).
   - **Sent:** the unknown message (at most 200 characters), the guessed language, the app's own translation (or your correction), why it was unsure, your target language, and the app version.
   - **Never sent:** player names, your name, Steam details, timestamps, match details, or any user identifier. Messages containing names of players seen in the match, web links, e-mail addresses, Discord tags, Steam IDs, or numbers of six or more digits are filtered out before anything leaves your PC.
   - Turning the setting off immediately clears any phrases still waiting to be sent.
4. **Opening forms on GitHub in your browser (only when clicked):**
   Clicking **Send** under **Settings > Improve the translations** or **Report** under **Settings > About** opens a pre-filled issue form on GitHub (`github.com/tibrusjer/cs2-chat-translator/issues/new`) in your web browser. Nothing is sent until you review the text and submit it yourself on GitHub.

## Third-party services and project website

When your PC connects to GitHub (`github.com`, `api.github.com`, `tibrusjer.github.io`), Hugging Face (`huggingface.co`), PyPI (`files.pythonhosted.org`), or Cloudflare (`workers.dev`, only when automatic phrase sharing is switched on), those services receive standard HTTPS connection data such as your IP address and `User-Agent` header (`CS2ChatTranslator`) under their own privacy policies.

The project's start page at `https://tibrusjer.github.io/cs2-chat-translator/` only redirects your browser to the README in your browser's language. It sets no cookies, stores nothing, and loads no third-party scripts.

## System changes

- The installer runs without administrator rights and installs under `%LOCALAPPDATA%\Programs\CS2 Chat Translator`, with a standard Windows uninstaller in **Installed apps**.
- **Start automatically with CS2** (only when turned on) registers a per-user Windows start-up entry for the app's lightweight `--wait` helper; turning it off or uninstalling removes it.
- **Add to OBS** (only when clicked on the **Stream** page) copies the OBS plugin (`cs2-chat-translator.dll` and `overlay.html`) into OBS Studio's plugin folder.

## Questions

If you have a question about privacy in CS2 Chat Translator, open an issue at [github.com/tibrusjer/cs2-chat-translator/issues](https://github.com/tibrusjer/cs2-chat-translator/issues).
