"""Makes lists/news.json: everything in the slang lists that was added, changed or removed since BASE. The app of every user fetches it from the main branch once a day,
so a phrase you add reaches them as soon as this file is pushed, without a new version.

    .venv\\Scripts\\python.exe tools\\news.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans import __version__, lists

BASE = "v1.5.2"  # the first version that reads the file
FILE = ROOT / "lists" / "news.json"


def before(name):
    r = subprocess.run(["git", "show", f"{BASE}:{name}"], cwd=ROOT, capture_output=True)
    return r.stdout.decode("utf-8") if not r.returncode else None


def changes(old, new):
    """What to lay over old to get new."""
    part = {}
    for kind in ("phrases", "words"):
        diff = {k: v for k, v in new[kind].items() if old[kind].get(k) != v} | {k: None for k in old[kind] if k not in new[kind]}
        if diff:
            part[kind] = diff
    for kind in ("markers", "latin"):
        if more := [w for w in new.get(kind, []) if w not in old.get(kind, [])]:
            part[kind] = more
    return part


def make():
    news = {"format": lists.FORMAT, "version": __version__, "slang": {}, "english": []}
    if subprocess.run(["git", "rev-parse", "-q", "--verify", BASE + "^{commit}"], cwd=ROOT, capture_output=True).returncode:
        print(f"{BASE} is not published yet (no such tag), so there is no news.")
    else:
        for f in sorted((ROOT / "cs2trans" / "slang").glob("*.json")):
            old = before(f"cs2trans/slang/{f.name}")
            if old is None:
                print(f"{f.name} is new since {BASE}: it comes with the next version only.")
            elif part := changes(json.loads(old), json.loads(f.read_text("utf-8"))):
                news["slang"][f.stem] = part
        name = "cs2trans/english_words.txt"
        news["english"] = sorted(set((ROOT / name).read_text("utf-8").split()) - set(before(name).split()))
    text = json.dumps(news, ensure_ascii=False, indent=1) + "\n"
    lists.checked(text)
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(text, "utf-8", newline="\n")
    print(f"{FILE.relative_to(ROOT)}: {sum(len(p.get(k, ())) for p in news['slang'].values() for k in ('phrases', 'words')) + len(news['english'])} entries")


if __name__ == "__main__":
    make()
