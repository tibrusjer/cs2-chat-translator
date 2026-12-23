"""Phrases sent in by users: "get" makes phrases_review.csv, "apply" adds your translations to the slang packs. See server/README.md."""
import csv
import getpass
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans.languages import LANGUAGES
from cs2trans.share import share_url
from cs2trans.unknown import _cell

REVIEW, SLANG = ROOT / "phrases_review.csv", ROOT / "cs2trans" / "slang"
FIELDS = ["times_seen", "language", "message", "app_translation", "why", "your_translation", "id"]


def call(path, data=None):
    token = os.environ.get("CS2_ADMIN_TOKEN") or getpass.getpass("Admin password: ")
    os.environ["CS2_ADMIN_TOKEN"] = token  # for the rest of this run
    request = urllib.request.Request(share_url() + path, None if data is None else json.dumps(data).encode(),
                                     {"Authorization": "Bearer " + token, "Content-Type": "application/json", "User-Agent": "CS2ChatTranslator-tools"})
    with urllib.request.urlopen(request, timeout=30) as r:
        return json.load(r)


def read():
    with open(REVIEW, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(rows):
    with open(REVIEW, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)


def get():
    if REVIEW.exists() and any(r["your_translation"].strip() for r in read()):
        sys.exit(f"{REVIEW.name} has translations that are not applied yet. Run apply first.")
    rows = [{"times_seen": p["seen"], "language": _cell(p["language"]), "message": _cell(p["message"]), "app_translation": _cell(p["translation"]),
             "why": _cell(p["why"]), "your_translation": "", "id": json.dumps(p["id"])} for p in call("/phrases")]
    write(rows)
    print(f"{len(rows)} phrases in {REVIEW}")


def apply():
    files = {f: json.loads(f.read_text("utf-8")) for f in SLANG.glob("*.json")}
    before = {f: f.read_bytes() for f in files}
    pack_of = {code: f for f, d in files.items() for code in d["codes"]}
    done, left, changed, added = [], [], set(), 0
    for row in read():
        english, message = row["your_translation"].strip(), row["message"].removeprefix("'").lower().strip(" .,!?")
        pack = pack_of.get(LANGUAGES.get(row["language"].strip()))
        if english == "-":
            done.append(row)
        elif english and pack:
            files[pack]["phrases"][message] = english
            changed.add(pack)
            added += 1
            done.append(row)
        else:
            if english:
                print(f'Not added, no slang list for language "{row["language"]}": {message}')
            left.append(row)
    for f in changed:
        f.write_text(json.dumps(files[f], ensure_ascii=False, indent=1) + ("\n" if before[f].endswith(b"\n") else ""), "utf-8", newline="\n")
    if changed:
        print("Checking the slang lists…")
        test = subprocess.run([sys.executable, str(ROOT / "tests" / "test_packs.py")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if test.returncode:
            for f in changed:
                f.write_bytes(before[f])
            sys.exit(test.stderr[-2500:] + "\nNothing was changed: a new phrase breaks a check (see above). Correct it in the review file and try again.")
    for i in range(0, len(done), 500):
        call("/done", {"ids": [json.loads(r["id"]) for r in done[i:i + 500]]})
    write(left)
    print(f"Added {added}, ignored {len(done) - added}, still open {len(left)}.")


if __name__ == "__main__":
    if not share_url():
        sys.exit("cs2trans/share_url.txt is empty. See server/README.md.")
    {"get": get, "apply": apply}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit("Use: phrases.py get | apply"))()
