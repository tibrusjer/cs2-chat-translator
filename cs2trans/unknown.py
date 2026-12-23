"""Keeps a list of messages the app probably did not understand: unknown_phrases.csv. No player names are saved."""
import csv
import os
import threading
from datetime import datetime
from pathlib import Path

FIELDS = ["times_seen", "language", "message", "app_translation", "why", "better_translation", "last_seen"]
MARKED = "marked as unsure by the user"


def first(row):
    """Sort key: what the user marked goes first, then what is seen most."""
    return row["why"] != MARKED, -int(row["times_seen"])


def _cell(text):
    """Players can type anything, so stop Excel from running a message as a formula."""
    text = " ".join(str(text).split())
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


class UnknownLog:
    LIMIT = 5000

    def __init__(self, path):
        self.path, self.rows, self.unsaved = Path(path), {}, False
        self.before, self.lock = {}, threading.RLock()  # why a message was in the list before the user marked it
        try:
            with open(self.path, encoding="utf-8-sig", newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("message"):
                        r["times_seen"] = int(r["times_seen"]) if str(r.get("times_seen")).isdigit() else 1
                        self.rows[r["message"].lower()] = {k: r.get(k) or "" for k in FIELDS}
        except OSError:
            pass

    def __len__(self):
        with self.lock:
            return len(self.rows)

    def snapshot(self):
        with self.lock:
            return [dict(r) for r in self.rows.values()]

    def add(self, message, language, translation, why):
        with self.lock:
            message = _cell(message)
            row = self.rows.setdefault(message.lower(), {"times_seen": 0, "message": message})
            row.update(times_seen=row["times_seen"] + 1, language=language, app_translation=_cell(translation or ""), why=MARKED if row.get("why") == MARKED else why,
                       last_seen=datetime.now().strftime("%Y-%m-%d %H:%M"))
            if len(self.rows) > self.LIMIT:
                del self.rows[min(self.rows, key=lambda k: (self.rows[k]["why"] == MARKED, self.rows[k]["times_seen"], self.rows[k]["last_seen"]))]
            self.unsaved = True
            self.save()

    def marked(self, message):
        with self.lock:
            return self.rows.get(_cell(message).lower(), {}).get("why") == MARKED

    def mark(self, message, language, translation, on):
        """The user is not sure about a translation, or takes that back."""
        with self.lock:
            k = _cell(message).lower()
            if on == self.marked(message):
                return
            if on and k in self.rows:
                self.before[k], self.rows[k]["why"] = self.rows[k]["why"], MARKED
            elif on:
                self.add(message, language, translation, MARKED)
                return
            elif k in self.before or self.rows[k].get("better_translation"):
                self.rows[k]["why"] = self.before.pop(k, "wrong translation")
            else:  # it was only there for the mark
                del self.rows[k]
            self.unsaved = True
            self.save()

    def suggest(self, message, language, translation, better):
        """The user corrected a translation. An empty better takes the suggestion back."""
        with self.lock:
            row = self.rows.get(_cell(message).lower())
            if better and not row:
                self.add(message, language, translation, "wrong translation")
                row = self.rows[_cell(message).lower()]
            if row:
                row["better_translation"] = _cell(better)
                if not better and row["why"] == "wrong translation":  # it was only there for the suggestion
                    del self.rows[_cell(message).lower()]
                self.unsaved = True
                self.save()

    def save(self):
        """If the file is open in Excel it is locked; the rows stay in memory and go out with the next save."""
        with self.lock:
            if not self.unsaved and self.path.exists():
                return
            temp = self.path.with_suffix(".tmp")
            try:
                with open(temp, "w", encoding="utf-8-sig", newline="") as f:
                    w = csv.DictWriter(f, FIELDS)
                    w.writeheader()
                    w.writerows(sorted(self.rows.values(), key=first))
                os.replace(temp, self.path)
                self.unsaved = False
            except OSError:
                temp.unlink(missing_ok=True)
