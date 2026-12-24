"""Phrases sent in by users: "issues" (from GitHub) or "get" (from the server) makes phrases_review.csv, "apply" adds your translations to the slang lists,
"samples" fetches the chat that users sent for training."""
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
from cs2trans import report, update
from cs2trans.share import share_url
from cs2trans.unknown import _cell
sys.path.insert(0, str(ROOT / "tools"))
import news

REVIEW, SLANG = ROOT / "phrases_review.csv", ROOT / "cs2trans" / "slang"
FIELDS = ["times_seen", "language", "message", "app_translation", "why", "better_translation", "your_translation", "id"]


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


def check_review():
    if REVIEW.exists() and any(r["your_translation"].strip() for r in read()):
        sys.exit(f"{REVIEW.name} has translations that are not applied yet. Run apply first.")


def merge(issues):
    """The same phrase from several people becomes one row. Issues can contain anything, so only the expected columns are used."""
    rows = {}
    for issue in issues:
        for r in report.read(issue["body"] or ""):
            message, seen = r["message"].removeprefix("'"), str(r.get("times_seen") or "")
            row = rows.setdefault((r.get("language") or "", message.lower()), {"times_seen": 0, "your_translation": "", "id": "",
                                  **{k: _cell((r.get(k) or "").removeprefix("'")) for k in ("language", "message", "app_translation", "why", "better_translation")}})
            row["better_translation"] = row["better_translation"] or _cell((r.get("better_translation") or "").removeprefix("'"))
            row["times_seen"] += min(int(seen), 1000) if seen.isdigit() else 1
    return sorted(rows.values(), key=lambda r: -r["times_seen"])


def issues():
    check_review()
    found = json.loads(subprocess.run(["gh", "issue", "list", "--repo", update.repo(), "--state", "open", "--limit", "500", "--json", "number,body"],
                                      check=True, capture_output=True, text=True, encoding="utf-8").stdout)
    found = [i for i in found if report.read(i["body"] or "")]
    write(merge(found))
    print(f"{len(read())} phrases in {REVIEW}, from issues {', '.join(str(i['number']) for i in found) or '-'}. Close those when you have applied them.")


def better(why):
    """What a user typed as the right translation. The server keeps 120 characters of it, so one of that length may be cut off."""
    return _cell(why.removeprefix("better:").strip()) if why.startswith("better:") and len(why) < 120 else ""


def get():
    check_review()
    rows = [{"times_seen": p["seen"], "language": _cell(p["language"]), "message": _cell(p["message"]), "app_translation": _cell(p["translation"]),
             "why": _cell(p["why"]), "better_translation": better(p["why"]), "your_translation": "", "id": json.dumps(p["id"])} for p in call("/phrases")]
    write(rows)
    print(f"{len(rows)} phrases in {REVIEW}")


def samples():
    """The chat that users sent for training, all of it, into trainer/data. Written by strangers: look through it before it is used."""
    file, after, count = ROOT / "trainer" / "data" / "samples.jsonl", 0, 0
    file.parent.mkdir(parents=True, exist_ok=True)
    with open(file, "w", encoding="utf-8", newline="\n") as f:
        while part := call(f"/samples?after={after}"):
            after = part[-1]["n"]
            count += len(part)
            f.writelines(json.dumps({k: v for k, v in p.items() if k != "n"}, ensure_ascii=False) + "\n" for p in part)
    print(f"{count} messages in {file}")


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
    ids = [json.loads(r["id"]) for r in done if r["id"]]  # rows from GitHub have none
    for i in range(0, len(ids), 500):
        call("/done", {"ids": ids[i:i + 500]})
    write(left)
    if added:
        news.make()
        print("Push lists/news.json and the slang lists, and every user has them within a day.")
    print(f"Added {added}, ignored {len(done) - added}, still open {len(left)}.")


if __name__ == "__main__":
    if sys.argv[1:] == ["get"] and not share_url():
        sys.exit("cs2trans/share_url.txt is empty. See server/README.md.")
    {"issues": issues, "get": get, "apply": apply, "samples": samples}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit("Use: phrases.py issues | get | apply | samples"))()
