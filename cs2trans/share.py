"""Opt-in: sends messages the app probably misunderstood to the developers, so the slang lists can be improved.

Sent: the message, the guessed language, the app's own translation, why it was unsure, the target language and the app version.
Never sent: who wrote it, who you are, when, or in which match. Messages that seem to contain personal details are left out.
If the user corrected a translation, their version is sent too.

A second Sharer sends what was written and said to the collection the project's own translation model is trained on (/samples), after a separate yes. It goes through
the same filter, and in random order, so that nobody can put a conversation together again.
"""
import hashlib
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path

from . import __version__

URL_FILE = Path(__file__).with_name("share_url.txt")  # empty: the feature is hidden
PERSONAL = re.compile(r"https?:|www\.|\b[\w-]+\.(com|net|org|gg|ru|me|io|tv|pl|de|link|xyz|pro|gift|shop|site|store|club|info|eu|uk|br|tr|ua|cz|fr|nl|cc|dk|hu|bg|sk|lt|lv|gr|ch|pt|рф|укр|бел)\b|\b[\w-]+\.(es|it|se|no|fi|be|at|is|ie|si|hr|rs|ro|ee|al|mk|ba|by|am|az|ge|mt|lu|md|cat)/\w|\b\d{1,3}(\.\d{1,3}){3}\b|\w@\w|(^|\s)@\w|\w#\d{4}|steam_|(\d[\s().+-]*){6}", re.I)

BINDS = re.compile(r"[♡♥].*[♡♥]|[◄►⏯]|[\u1d00-\u1d2b]")  # "♡ Good Game ♡", music players and small capitals: ready-made texts on a key
CUT_OFF = re.compile(r"\b(?!(?:b|ct|t|m|gg|hp|wp|gl|hf)$)[bcdfghjklmnpqrstvwxz]{1,2}$", re.I)  # half a word
ENDINGS = tuple("""a u y i e o s n t em om im am ie ui owi ovi ej ou es en in un ya ye yi yu da de dan den ta te la le lla lle lta sta ssa ra re nak nek ban ben hoz hez nal nel val vel
а у ы и е і ї й я ю ом ем ой ей ою ею ам ові еві ου ο α η""".split())  # what names get in languages with cases: "kickt Mirka", "кикните Сашу". Not "ov": Ivanov is somebody else


def share_url():
    try:
        url = URL_FILE.read_text("utf-8").strip().rstrip("/")
    except OSError:
        return ""
    return url if re.match(r"https://|http://127\.0\.0\.1[:/]", url) else ""


def _plain(text):
    from .translator import fold  # here, because the tools that only need the address must not load Qt
    return fold(text)


def _here(name):
    return Path(__file__).with_name(name).read_text("utf-8")


@lru_cache(maxsize=1)
def _lists():
    """sharing.json: (words that accuse, how such words begin, ordinary words next to them, {language: words no sentence ends with})."""
    data = json.loads(_here("sharing.json"))
    accused = {_plain(w) for words in data["accused"].values() for w in words.split()}
    unfinished = {language: frozenset(map(_plain, words.split())) for language, words in data["unfinished"].items()}
    unfinished.update({small: unfinished[big] for small, big in data["same"].items()})
    return (frozenset(w for w in accused if w[-1] != "*"), tuple(w[:-1] for w in accused if w[-1] == "*"),
            frozenset(_plain(w) for words in data["beside"].values() for w in words.split()), unfinished)


def _accuses(word):
    exact, starts, *_ = _lists()
    return word in exact or word.startswith(starts)


@lru_cache(maxsize=1)
def _english():
    return frozenset(_here("english_words.txt").split())


@lru_cache(maxsize=1)
def _known():
    """Words of any language that are no names. Only read when somebody is accused."""
    words = set(_lists()[2])
    texts = [_here("russian_words.txt"), *(w for part in json.loads(_here("usual_words.json")).values() for w in part)]
    for file in Path(__file__).with_name("slang").glob("*.json"):
        data = json.loads(file.read_text("utf-8"))
        texts += [*data["phrases"], *data["words"]]
    for text in texts:
        words.update(re.findall(r"[^\W_]+", _plain(text)))
    return frozenset(words)


def _odd(word):
    """Not an English word, so it may be somebody's name."""
    return len(word) > 3 and not word.isdigit() and not _accuses(word) and not {word, word.removesuffix("s"), word.removesuffix("ed"), word.removesuffix("ing")} & _english()


@lru_cache(maxsize=500)
def _stems(name):
    """What the parts of a name begin with in every case: "marek" and "mark" for Marek (Marka), "саша" and "саш" for Саша (Сашу)."""
    found = set()
    for part in filter(_odd, re.findall(r"[^\W_]+", _plain(name))):
        found |= {part, re.sub(r"(?:[aeiouy]s?|[аеиоуыйяю]|[αειουηω]ς?)$", "", part), re.sub(r"(?<=[^\Waeiouyаеиоуыяю])[eео](?=[klcrкцлр]$)", "", part)}
    return frozenset(s for s in found if len(s) > 2)


def _named(words, names):
    """Whether one of the words is a part of one of the names, with or without an ending."""
    may_be = {w for w in words if _odd(w)}
    may_be |= {w[:-len(e)] for w in may_be for e in ENDINGS if w.endswith(e)}
    return bool(may_be) and any(not may_be.isdisjoint(_stems(n)) for n in names)


def safe_to_share(text, names=()):
    """False for long texts, and for links, addresses, long numbers and names of players in the match, also a part of one: "chris" for "Chris | skins"."""
    low = text.lower()
    if len(text) > 200 or PERSONAL.search(text):
        return False
    words = set(re.findall(r"[^\W_]+", _plain(text)))
    if len(words) < 4 and any(map(_accuses, words)) and any(_odd(w) and w not in _known() for w in words):
        return False  # "kick ghar", "кик Гена"
    if _named(words, names):
        return False
    return not any(len(n) >= 3 and re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", low) for n in (n.strip().lower() for n in names))


def _cut_off(text, language):
    """Speech that stops in the middle: "I'm the", "idę do". Every language has its own words for that: "to" ends no English sentence, but many Polish ones."""
    last = re.search(r"[^\W\d_]+(?:['’][^\W\d_]+)*$", text)
    return bool(last) and (_plain(last[0]).replace("’", "'") in _lists()[3].get(language or "English", ()) or bool(CUT_OFF.search(text)))


def teaches(text, voice=False, language=None):
    """Whether a message is of any use for training: not one word ("gg", "okay, okay"), not a text on a key, and not speech that was cut off ("Send your")."""
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]{3}", text):  # no spaces between words
        return True
    return len(set(re.findall(r"[^\W\d_]+", text.lower()))) > 1 and not BINDS.search(text) and not (voice and _cut_off(text, language))


class Sharer:
    BATCH, WAIT = 50, 60  # phrases in one go; seconds between looks
    QUIET = 1200  # seconds without new phrases that also count as the end of a match

    def __init__(self, path, url=None, route="/report"):
        self.route, self.shuffle = route, route == "/samples"
        self.path, self.url = Path(path), share_url() if url is None else url
        self.last, self.due = 0, True  # what is left from last time goes out at once
        self.lock, self.wake = threading.Lock(), threading.Event()
        try:
            saved = json.loads(self.path.read_text("utf-8"))
            self.waiting, self.sent = list(saved["waiting"]), list(saved["sent"])
        except (OSError, ValueError, KeyError, TypeError):
            self.waiting, self.sent = [], []

    @staticmethod
    def _mark(item):
        return hashlib.sha256(f"{item['target']}\n{item['message'].lower()}".encode()).hexdigest()[:16]

    def add(self, message, language, translation, why, target, names=()):
        message = " ".join(message.split())
        if not self.url or not safe_to_share(message, names):
            return
        item = {"message": message, "language": language, "translation": (translation or "")[:400], "why": why[:120], "target": target}
        with self.lock:
            if self._mark(item) not in self.sent and all(self._mark(w) != self._mark(item) for w in self.waiting):
                self.waiting = self.waiting[-999:] + [item]
                self.last, self.due = time.monotonic(), False
                self._save()

    def drop(self, message, why):
        """Takes back a phrase that was added for this reason, if it has not been sent yet."""
        message = " ".join(message.split())
        with self.lock:
            self.waiting = [w for w in self.waiting if (w["message"], w["why"]) != (message, why)]
            self._save()

    def match_over(self, names=()):
        """Now everyone who played is known, so messages with their names in it can be taken out before the rest is sent."""
        with self.lock:
            self.waiting = [w for w in self.waiting if safe_to_share(w["message"], names) and (not w["translation"] or safe_to_share(w["translation"], names))]
            self._save()
            self.due = True
        self.wake.set()

    def correct(self, message, language, translation, why, target, names=()):
        """Replaces a waiting item with the user's correction, if both message and correction are safe."""
        message = " ".join(message.split())
        if not self.url or not translation or not safe_to_share(message, names) or not safe_to_share(translation, names):
            return
        item = {"message": message, "language": language, "translation": translation[:400], "why": why[:120], "target": target}
        mark = self._mark(item)
        with self.lock:
            self.waiting = [w for w in self.waiting if self._mark(w) != mark][-999:] + [item]
            self.last, self.due = time.monotonic(), False
            self._save()

    def forget(self):
        """Sharing was turned off: nothing that is still waiting goes out."""
        with self.lock:
            self.waiting = []
            self._save()

    def _save(self):
        temp = self.path.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps({"waiting": self.waiting, "sent": self.sent[-5000:]}, ensure_ascii=False, indent=1), "utf-8")
            os.replace(temp, self.path)
        except OSError:
            pass

    def send(self):
        """Sends one batch. True if more is waiting."""
        with self.lock:
            batch = random.sample(self.waiting, min(self.BATCH, len(self.waiting))) if self.shuffle else self.waiting[:self.BATCH]
        if not batch or not self.url:
            return False
        request = urllib.request.Request(self.url + self.route, json.dumps({"version": __version__, "items": batch}).encode(),
                                         {"Content-Type": "application/json", "User-Agent": f"CS2ChatTranslator/{__version__}"})
        try:
            urllib.request.urlopen(request, timeout=15).close()
        except urllib.error.HTTPError as e:
            if e.code not in (400, 413):  # those would be refused every time, so they are dropped
                return False
        except OSError:
            return False  # offline; next time
        with self.lock:
            self.waiting = [w for w in self.waiting if w not in batch]
            self.sent += map(self._mark, batch)
            self._save()
            return bool(self.waiting)

    def run(self, allowed):
        """Thread: sends after each session (back in the main menu, or QUIET), while allowed()."""
        while True:
            while allowed() and (self.due or time.monotonic() - self.last > self.QUIET) and self.send():
                pass
            self.wake.wait(self.WAIT)
            self.wake.clear()
