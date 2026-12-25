"""Slang lists that keep themselves up to date. The project's repository has one small file, lists/news.json, with what was added or changed since the first version that
could read it (BASE in tools/news.py). The app fetches it once a day and lays it over the lists it came with. Only words and their meanings: nothing in it is ever run."""
import json
import os
import re
import urllib.error

from . import __version__, update
from .paths import DATA

FILE = DATA / "slang_news.json"
HOST = "https://raw.githubusercontent.com"
LIMIT = 4_000_000  # bytes
FORMAT = 1
_news = {}


def checked(raw):
    """What is in the file, or ValueError. A file made for an older version than this one counts as empty: the lists in the program are newer."""
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("version"), str) or not isinstance(data.get("slang"), dict):
        raise ValueError("not a list of news")
    for name, part in data["slang"].items():
        if not re.fullmatch(r"[a-z_]{2,40}", name) or not isinstance(part, dict) or set(part) - {"phrases", "words", "markers", "latin"}:
            raise ValueError("unknown part " + str(name)[:40])
        for kind in ("phrases", "words"):
            entries = part.get(kind, {})
            if not isinstance(entries, dict) or not all(_text(k) and (v in (None, "") or _text(v)) for k, v in entries.items()):
                raise ValueError("bad entry in " + name)
        for kind in ("markers", "latin"):
            if not isinstance(part.get(kind, []), list) or not all(map(_text, part.get(kind, []))):
                raise ValueError("bad entry in " + name)
    if not isinstance(data.get("english", []), list) or not all(map(_text, data.get("english", []))):
        raise ValueError("bad entry in english")
    return data if update.number(data["version"]) >= update.number(__version__) else {}


def _text(x):
    return isinstance(x, str) and 0 < len(x) <= 300 and x.strip() != "" and x.isprintable()


def use():
    """Reads the saved file. A damaged one is the same as none."""
    global _news
    try:
        _news = checked(FILE.read_bytes())
    except (OSError, ValueError, RecursionError):
        _news = {}


def forget():
    """The app goes on with the lists it came with."""
    global _news
    _news = {}


def fetch():
    """True if there was something new. Raises OSError or ValueError when it did not work; what was there stays."""
    if not update.repo():
        return False
    try:
        with update._open(f"{HOST}/{update.repo()}/main/lists/news.json") as r:
            raw = r.read(LIMIT + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:  # there is no such file yet
            return False
        raise
    if len(raw) > LIMIT:
        raise ValueError("too large")
    parsed = checked(raw)
    if not parsed and not FILE.exists():
        return False
    try:
        if FILE.read_bytes() == raw:
            return False
    except OSError:
        pass
    temp = FILE.with_suffix(".tmp")
    temp.write_bytes(raw)
    os.replace(temp, FILE)
    return True


def read(path):
    """A slang file of the app, with the news in it."""
    data = json.loads(path.read_text("utf-8"))
    part = _news.get("slang", {}).get(path.stem)
    if part:
        for kind in ("phrases", "words"):
            for k, v in part.get(kind, {}).items():
                if v is None:
                    data[kind].pop(k, None)
                else:
                    data[kind][k] = v
        for kind in ("markers", "latin"):
            if (kind == "markers" or kind in data) and part.get(kind):
                data[kind] = list(dict.fromkeys(data.get(kind, []) + part[kind]))
    return data


def english():
    """English words that were taken for another language."""
    return set(_news.get("english", []))


def count():
    return sum(len(part.get(kind, ())) for part in _news.get("slang", {}).values() for kind in ("phrases", "words")) + len(english())
