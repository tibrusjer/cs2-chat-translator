"""Makes a list for a native speaker to check, one file for each language of the app: outreach/check_<language>.csv (opens in Excel)."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {"de": "german", "pl": "polish", "pt": "portuguese", "ru": "russian", "tr": "turkish"}
OUT = ROOT / "outreach"
OUT.mkdir(exist_ok=True)
RUDE = json.loads((ROOT / "cs2trans/rude.json").read_text("utf-8"))
for code, name in FILES.items():
    said = json.loads((ROOT / "cs2trans/slang/said" / f"{name}.json").read_text("utf-8"))["phrases"]
    texts = json.loads((ROOT / "cs2trans/ui" / f"{code}.json").read_text("utf-8"))["texts"]
    with open(OUT / f"check_{name}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")  # what Excel expects in most of Europe
        w.writerow(["Part", "English", "Now in the app", "Better (leave empty if it is fine)"])
        for part, rows in (("1: how players say it", said), ("2: buttons and texts", dict(sorted(texts.items(), key=lambda x: len(x[0]))))):
            for english, now in rows.items():
                now = " / ".join(now) if isinstance(now, list) else str(now)
                w.writerow([part, english.replace("\n", " "), now.replace("\n", " "), ""])
        for kind, about in (("slurs", "slur"), ("insults", "insult or swearing")):
            words, *groups = RUDE[kind].get(name.capitalize(), "").split("|")
            for word in (*words.split(), *groups):
                w.writerow(["3: words the filter hides", about, word.strip(), ""])
    print(f"outreach/check_{name}.csv: {len(said)} phrases, {len(texts)} texts")
