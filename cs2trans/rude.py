"""Hides slurs and insults: in the overlay and the chat window ("filter"), and from the viewers of a stream ("obs_filter"). The Text and Voice pages show everything.

The words come from rude.json, and from the slang lists: a word that one of them translates with an English insult is one too. No list is complete, and the app says so."""
import json
import re
from functools import lru_cache
from pathlib import Path

from . import lists
from .languages import LANGUAGES
from .translator import LOOKALIKES, SLANG_DIR, fold

LEVELS = ("", "slurs", "all")
STARS = "***"
AUTO_MUTE = (0, 1, 3, 5)  # slurs in one match, before a player is muted
SWAP = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i", "€": "e"})
TOKEN = re.compile(r"[^\s,.;:?\"()\[\]/|~+=<>«»„“”-]+")
SPACED = re.compile(r"(?<!\w)\w(?:[ .\-_*]{1,2}\w){3,}(?!\w)")  # "i d i o t"


def _plain(word):
    """As it is meant: without accents and digits for letters, and no letter more than twice."""
    word = fold(word)
    if re.search(r"[^\W\d_]", word):
        word = word.rstrip("!").translate(SWAP)
    return re.sub(r"(.)\1{2,}", r"\1\1", word).strip("'’`_*!")


def _single(word):
    return re.sub(r"(.)\1+", r"\1", word)


class Words:
    def __init__(self):
        self.exact, self.starts, self.groups, self.inside, self.short = set(), [], set(), [], set()

    def add(self, item):
        if re.search(r"[\u4e00-\u9fff]", item):  # no spaces between words
            self.inside.append(item)
            return
        words = tuple(map(_plain, item.rstrip("*").split()))
        if len(words) > 1:
            self.groups.add(words)
        elif item.endswith("*"):
            self.start(words[0])
        elif words and words[0]:
            self.exact.add(words[0])

    def start(self, word):
        self.starts.append(word)
        if len(word) > 4:
            self.short.add(_single(word))  # "fagot", "idiiot"

    def has(self, word):
        if word in self.exact or word.startswith(tuple(self.starts)) or _single(word) in self.short:
            return True
        if re.search(r"\w[*#%_]+\w", word):  # "f*ck"
            like = re.compile("".join(rf"\w{{{len(c)}}}" if re.match("[*#%_]", c) else re.escape(c) for c in re.findall(r"[*#%_]+|.", word)))
            return any(like.fullmatch(w) for w in (*self.exact, *self.starts))
        return False


def _list(text):
    """"word word|a group|another group" -> its items."""
    first, *groups = text.split("|")
    return [*first.split(), *groups]


@lru_cache(maxsize=None)
def _own(level, language):
    """The words of rude.json."""
    words, data = Words(), json.loads(Path(__file__).with_name("rude.json").read_text("utf-8"))
    for kind in ("slurs", "insults")[:2 if level == "all" else 1]:
        for item in _list(data[kind].get(language, "")):
            words.add(item)
    return words


@lru_cache(maxsize=None)
def _slang(level, language):
    """What this language's slang list translates with an English insult."""
    words = Words()
    for file in SLANG_DIR.glob("*.json"):
        data = lists.read(file)
        if LANGUAGES.get(language) in data["codes"]:
            for kind in ("words", "phrases"):
                for item, meaning in data[kind].items():
                    if "{" not in item and fold(item.rstrip("*")) not in SAFE and _find(meaning, (_own(level, "English"),)):
                        words.add(item)
    return words


SAFE = set("skill teamkill son mom mama mother your you".split())


@lru_cache(maxsize=None)
def _unmistakable(level):
    """Of all languages, for a name or a message in an unknown one: only long words that are not English ones."""
    english, words = set(Path(__file__).with_name("english_words.txt").read_text("utf-8").split()) | LOOKALIKES, Words()
    for language in json.loads(Path(__file__).with_name("rude.json").read_text("utf-8"))["slurs"]:
        for source in (_own(level, language), _slang(level, language)) if language != "English" else ():
            words.exact |= {w for w in source.exact if len(w) > 4 and w not in english}
            for w in source.starts:
                if len(w) > 4 and not any(e.startswith(w) for e in english):
                    words.start(w)
            words.inside += source.inside
    return words


def _find(text, lists):
    """[(from, to)] of what has to go."""
    tokens = [(m.start(), m.end(), _plain(m[0])) for m in TOKEN.finditer(text)]
    found = [(a, b) for a, b, w in tokens if w and any(l.has(w) for l in lists)]
    for l in lists:
        for size in {len(g) for g in l.groups}:
            for i in range(len(tokens) - size + 1):
                if tuple(t[2] for t in tokens[i:i + size]) in l.groups:
                    found.append((tokens[i][0], tokens[i + size - 1][1]))
        found += [(m.start(), m.end()) for w in l.inside for m in re.finditer(re.escape(w), text)]
    for m in SPACED.finditer(text):
        word = _plain(re.sub(r"[ .\-_*]", "", m[0]))
        if any(l.has(word) for l in lists):
            found.append(m.span())
    return found


def slur(text, translation, language, target):
    """Whether someone wrote one, for muting. Not the name: that is not something they do again and again."""
    return clean("slurs", "", text, translation, language, target)[1:] != (text, translation)


def read_lists():
    """New slang came in."""
    for f in (_slang, _unmistakable, clean):
        f.cache_clear()


def _hide(text, found):
    out, at = [], 0
    for a, b in sorted(found):
        if b > at:
            out += [text[at:a], "" if a < at else STARS]
            at = b
    return "".join(out) + text[at:]


@lru_cache(maxsize=400)
def clean(level, name, text, translation, language, target):
    """(name, text, translation) as they are shown. language: what the text is in, or None when nobody knows. target: what it was translated to."""
    if not level:
        return name, text, translation
    english, all_of = _own(level, "English"), lambda l: (_own(level, l), _slang(level, l))
    unknown = (english, _unmistakable(level))
    name = _hide(name, _find(name, unknown))
    rude = _find(text, (*unknown, *all_of(language or target)))
    shown = _hide(text, rude)
    if translation is None:
        return name, shown, None
    bad = _find(translation, (*unknown, *all_of(target)))
    if bad and not rude:
        shown = STARS  # some word in there means it, but which one?
    if rude and not bad and target != "English":
        return name, shown, STARS  # it may be there in a word no list has
    return name, shown, _hide(translation, bad)
