"""Keeps a list of messages the app probably did not understand: unknown_phrases.csv. No player names are saved."""
import csv
import os
from datetime import datetime
from pathlib import Path

FIELDS = ["times_seen", "language", "message", "app_translation", "why", "better_translation", "last_seen"]


def _cell(text):
    """Players can type anything, so stop Excel from running a message as a formula."""
    text = " ".join(str(text).split())
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


class UnknownLog:
    LIMIT = 5000

    def __init__(self, path):
        self.path, self.rows, self.unsaved = Path(path), {}, False
        try:
            with open(self.path, encoding="utf-8-sig", newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("message"):
                        r["times_seen"] = int(r["times_seen"]) if str(r.get("times_seen")).isdigit() else 1
                        self.rows[r["message"].lower()] = {k: r.get(k) or "" for k in FIELDS}
        except OSError:
            pass

    def add(self, message, language, translation, why):
        message = _cell(message)
        row = self.rows.setdefault(message.lower(), {"times_seen": 0, "message": message})
        row.update(times_seen=row["times_seen"] + 1, language=language, app_translation=_cell(translation or ""), why=why,
                   last_seen=datetime.now().strftime("%Y-%m-%d %H:%M"))
        if len(self.rows) > self.LIMIT:
            del self.rows[min(self.rows, key=lambda k: (self.rows[k]["times_seen"], self.rows[k]["last_seen"]))]
        self.unsaved = True
        self.save()

    def suggest(self, message, language, translation, better):
        """The user corrected a translation. An empty better takes the suggestion back."""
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
        if not self.unsaved and self.path.exists():
            return
        temp = self.path.with_suffix(".tmp")
        try:
            with open(temp, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, FIELDS)
                w.writeheader()
                w.writerows(sorted(self.rows.values(), key=lambda r: -r["times_seen"]))
            os.replace(temp, self.path)
            self.unsaved = False
        except OSError:
            temp.unlink(missing_ok=True)
