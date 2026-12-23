# Working on CS2 Chat Translator

`console.log` -> chat lines -> language guess -> slang list -> NLLB-200 model on the processor -> overlay and OBS layer.

## Run from source

Needs Windows and Python 3.14.

    py -3.14 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt

Put `config.json`, `shared_vocabulary.txt`, `sentencepiece.bpe.model` and `model.bin` from
<https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8> in `models/nllb`. Then start `CS2 Chat Translator.bat`.

## Slang lists

The files in `cs2trans/slang` have these parts:

- `phrases` match a whole message.
- `words` replace slang inside a sentence before the model sees it.
- `markers` are words that give the language away.
- `latin` (Russian only) lists Russian words typed in Latin letters.

Phrases can be patterns: `"{n} на {p}": "{n} at {p}"` covers every number and place. `{n}` is a number, `{p}` a place and `{w}` a weapon. Names used in every
language are in `cs2trans/callouts.json`; each language can add its own under `places`, `weapons` and `numbers`.

Messages the app probably did not understand are saved in `unknown_phrases.csv`, most repeated first, without player names. The app only knows when it is
unsure, so a translation that is wrong but looks right is not in the list.

## Tests

Run each file in `tests`, for example:

    .venv\Scripts\python.exe tests\test_basics.py

`test_hotkeys.py` presses keys, so leave the keyboard alone for a few seconds. `tests\try_log.py` shows how your whole `console.log` would be translated.

## Folders

| | |
|---|---|
| `cs2trans` | The app |
| `obs-plugin` | The OBS plugin, with its build script |
| `installer` | Builds the installer and the portable version, see [RELEASING.md](../RELEASING.md) |
| `server` | Optional: receives unknown phrases from users who agree to send them. Not in use; the option is hidden until it is |
| `tools` | Used for making the slang lists |
