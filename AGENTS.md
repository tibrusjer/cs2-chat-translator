# CS2 Chat Translator: how to work on it

A Windows app (Python 3.14, Qt Widgets through PySide6) that reads Counter-Strike 2's own chat log, translates it on the user's PC and shows it in an overlay. Public repository, MIT.
Read `docs/DEVELOPING.md` for how it fits together and `RELEASING.md` for releases. If there is a `HANDOFF.md`, read it first: it says where the work was left.

## Rules from the owner

- **Publish only when told to.** No commit, push, release or post on your own, and do not ask about it after every change.
- **Nothing private in public places.** The owner is `tibrusjer` everywhere: never a real name, e-mail address or a path with a user name in code, commits, releases or issues.
  Commits use `tibrusjer <114044204+tibrusjer@users.noreply.github.com>`.
- **The game comes first.** Prefer low memory and processor use over speed, as long as a normal message is translated within 0.5 to 1 second.
- **Never touch the game.** Read its log file, draw a normal window. No memory reading, no injected code, no typing or sending in the game for the user.
- **Offline.** No online translation or AI service. Anything that is sent anywhere needs the user's yes first, and never holds player names.
- The owner may be playing or have the app running. Do not stop programs you did not start, and do not open windows or press keys on their desktop.
- No game artwork or Valve logos: the soldiers in the logo are drawn for this project.

## Technical rules

- Qt only from the main thread. Other threads use `self.ui.put(...)` in `cs2trans/app.py`.
- Every text a user can see goes through `t()` or `mark()` with the English text, and needs a translation in all five files in `cs2trans/ui`. `tests/test_lang.py` fails otherwise.
- `README.md` and the five `docs/README.*.md` have the same structure. Change all six.
- Text files are UTF-8 with `\n`. `installer/setup.iss` and `installer/about_*.txt` are UTF-8 with BOM.
- A new data file in `cs2trans` must also be added to `installer/app.spec`, or the packed app does not start.
- Keep the names of the release files, and the one folder inside the zip: older versions look for them when they update.
- `CS2T_TEST=<something>` in the environment gives a test copy its own Windows names, so it does not meet the user's running app. Always set it when you start a second copy.
- `forum_data/` holds posts by other people. It is only for making slang lists and is never committed.
- `server/.wrangler/` holds private account details. Keep it ignored.

## Check your work

    .venv\Scripts\python.exe tools\run_tests.py                 all tests, half a minute, hidden desktop
    installer\build.cmd                                          builds both release files into dist
    .venv\Scripts\python.exe tools\try_update.py 1.3 1.4         update button of the portable version, with real packed files

When you change how languages are recognised, check that plain English is still left alone (`tests/test_packs.py`). A wrong guess garbles a readable message, which is worse
than leaving a foreign one alone.
