# Working on CS2 Chat Translator

`console.log` -> chat lines -> language guess -> slang list -> NLLB-200 model on the processor -> overlay and OBS layer.

## Run from source

Needs Windows and Python 3.14.

    py -3.14 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt

Start `CS2 Chat Translator.bat` and click **Download** to get the translation model (in `models/nllb`).

## Slang lists

The files in `cs2trans/slang` have these parts:

- `phrases` match a whole message.
- `words` replace slang inside a sentence before the model sees it.
- `markers` are words that give the language away.
- `words` with a space in them, like `вак лайф`, match a whole expression (up to four words). Sayings and dialect go here: write the ordinary word of the same language on the right.
- `words` that start with `*`, like `"*iyom": "*iyorum"`, change the ending of a word.
- The first phrase with a meaning is also what a reply in that language uses, so put a normal one first.
- `latin` (Russian only) lists Russian words typed in Latin letters.
- `typed` (Bulgarian and Greek) does the same for those: the Latin spelling and the real one, like `"nqma": "няма"`. Words that are not in it go letter by letter (`_TYPED` in `translator.py`).
- Short forms and common misspellings go in `words` (`"nzm": "ne znam"`). Accents do not count there, so leave out a short form that is also a real word without its accent: `jé` would change every French `je`.

Russian and Ukrainian typed with the keyboard on English (`njg` for `топ`) are turned back when every word is in a phrase of the list (`Translator._wrong_keys`).

A slip of the fingers in a known phrase (`geiles speil`) is repaired by `Slang.repaired`: two letters swapped, one missing or one too many, in words of five letters and up. It is only used to look
up whole phrases, never to change what the model gets.

Phrases can be patterns: `"{n} на {p}": "{n} at {p}"` covers every number and place. `{n}` is a number, `{p}` a place and `{w}` a weapon. Names used in every
language are in `cs2trans/callouts.json`; each language can add its own under `places`, `weapons` and `numbers`.

Messages the app probably did not understand are saved in `unknown_phrases.csv`, most repeated first, without player names. The app only knows when it is
unsure, so a translation that is wrong but looks right is not in the list.

Users can send that list as an issue. `tools\phrases.py issues` collects all open ones in `phrases_review.csv` (needs the GitHub CLI). Fill in the column
`your_translation` in English, or `-` to ignore a phrase (`better_translation` is what the user suggested, not always in English), and run `tools\phrases.py apply`.

`cs2trans/usual_words.json` has everyday words that give a language away in messages too short for the detector. Words that are also English are ignored.

`cs2trans/languages.bin` (used by `recognise.py`) says how common 1,000 words and 1,000 groups of three letters are in each of 202 languages. It helps where the detector gives up
or only knows a relative, like Bulgarian for Russian or Urdu for Persian. Languages that are rare in the game need more proof in a short message. `tools/languages.py` builds it
from news, everyday sentences, Wikipedia and the words of Steam reviews, which are closest to how players write.

The languages a player wrote in before (`spoken`) settle a close call (`Translator._settled`). They never overrule a message that is clear by itself and never turn English into something else.

Two more fields in a slang list are for words that are not clear by themselves. `after`: also means something else in another list or in English ("koks" is a tree in Latvian and "cool" in Polish). It counts only
from a player who wrote this language before, or when it is spelled with its accents ("tür"). `sure`: looks English, but nobody says it in English ("dale {p}").

`cs2trans/everyday.txt` has what people say in a few words ("wait", "come here") in about 160 languages, from Tatoeba. It is used for whole messages that no slang list knows. `tools/everyday.py` builds it.

## Tests

Run each file in `tests`, for example:

    .venv\Scripts\python.exe tests\test_basics.py

`tools\run_tests.py` runs all of them in the background, on a hidden desktop, without touching your keyboard or clipboard. It takes about half a minute.

`test_hotkeys.py` presses keys, so leave the keyboard alone for a few seconds. `tests\try_log.py` shows how your whole `console.log` would be translated.

## Folders

| | |
|---|---|
| `cs2trans` | The app |
| `obs-plugin` | The OBS plugin, with its build script |
| `installer` | Builds the installer and the portable version, see [RELEASING.md](../RELEASING.md) |
| `server` | Receives unknown phrases from users who agree to send them, see [its README](../server/README.md) |
| `tools` | Used for making the slang lists |

## What is kept out of shared phrases

`cs2trans/share.py` decides what may be sent, with the words in `cs2trans/sharing.json`. In every European language the model knows, that file has the words that accuse somebody (`accused`: an odd word next to one is taken
for a name), ordinary words that stand next to those (`beside`), and words no sentence ends with (`unfinished`: speech that does was cut off). Small languages use the lists of a neighbour (`same`).

## Slang that updates itself

`cs2trans/lists.py` fetches `lists/news.json` once a day and lays it over the lists that came with the app (`lists.read`). `tools/news.py` makes that file from the difference with the first version that could read it.
The file is checked entry by entry, and if anything in it does not fit, the app uses its own lists.
