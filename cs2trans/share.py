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
from pathlib import Path

from . import __version__

URL_FILE = Path(__file__).with_name("share_url.txt")  # empty: the feature is hidden
PERSONAL = re.compile(r"https?:|www\.|\b[\w-]+\.(com|net|org|gg|ru|me|io|tv|pl|de|link|xyz|pro|gift|shop|site)\b|\w@\w|(^|\s)@\w|\w#\d{4}|steam_|(\d[\s().+-]*){6}", re.I)


def share_url():
    try:
        url = URL_FILE.read_text("utf-8").strip().rstrip("/")
    except OSError:
        return ""
    return url if re.match(r"https://|http://127\.0\.0\.1[:/]", url) else ""


def safe_to_share(text, names=()):
    """False for long texts, and for links, addresses, long numbers and names of players in the match."""
    low = text.lower()
    if len(text) > 200 or PERSONAL.search(text):
        return False
    return not any(len(n) >= 3 and re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", low) for n in (n.strip().lower() for n in names))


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
