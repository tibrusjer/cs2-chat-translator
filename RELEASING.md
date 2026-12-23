# Releasing a new version

The app looks for updates in the GitHub repository named in `cs2trans/update_repo.txt`. The repository must be public for that to work.

Each time:

1. Raise the number in `cs2trans/__init__.py`, for example `1.1`.
2. Run the tests (`tests\test_*.py`), then `installer\build.cmd`. It makes `dist\CS2-Chat-Translator-Setup-1.1.exe` and
   `dist\CS2-Chat-Translator-Portable-1.1.zip` (without the translation model: the app downloads it).
3. Install it yourself and try it. Unpack the portable one and try that too.
4. Publish it: `gh release create v1.1 dist\CS2-Chat-Translator-Setup-1.1.exe dist\CS2-Chat-Translator-Portable-1.1.zip --title "1.1" --notes "What is new"`

Keep the installer's file name as it is: the app looks for it, and checks the download against the SHA-256 that GitHub lists. Users see the new version
within a day, or the next time they start the app. Settings and the translation model are kept.
The portable version downloads the zip and replaces itself (from 1.4 on; see `cs2trans/update.py`). Keep the zip's file name and its one folder inside as they are.

Building needs Python 3.14, Inno Setup 6.5 or newer, Git, CMake, Ninja, either MinGW-w64 (`gcc`/`g++`) or Visual Studio C++ (`cl`), and the model in `models/nllb` for the tests. `installer\build.cmd` builds the OBS plugin and an MKL-free `ctranslate2` (using open-source `oneDNN` instead of Intel MKL) automatically. On GitHub, `.github/workflows/build.yml` runs the same build on `windows-latest` and submits the binaries to SignPath when `SIGNPATH_ORGANIZATION_ID` and `SIGNPATH_API_TOKEN` are set. `build/` and `dist/` can be deleted at any time.
