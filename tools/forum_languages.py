"""Sorts forum_data/all_posts.jsonl by language -> forum_data/by_language.json, and prints each language's own words."""
import json, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.translator import SCRIPTS, WORD, LatinDetector, fold

OUT = Path(__file__).resolve().parent.parent / "forum_data"
sys.stdout.reconfigure(encoding="utf-8")
began = time.time()
texts = list({json.loads(l)["url"]: json.loads(l)["text"] for l in open(OUT / "all_posts.jsonl", encoding="utf-8")}.values())
groups, latin = defaultdict(list), []
for t in texts:
    t = re.sub(r"https?\S+|♥+", " ", t)
    code = next((c for p, c in SCRIPTS if len(re.findall(p, t)) > 1), None)
    if code:
        groups[code].append(t)
    elif len(WORD.findall(t)) > 1:
        latin.append(t)
det = LatinDetector()
for at in range(0, len(latin), 500):
    part = latin[at:at + 500]
    for t, values in zip(part, det.detector.compute_language_confidence_values_in_parallel([x[:160].lower() for x in part])):
        groups[det.codes[values[0].language] if values and values[0].value > 0.5 else "?"].append(t)
(OUT / "by_language.json").write_text(json.dumps(groups, ensure_ascii=False), "utf-8")
print(f"{len(texts)} posts, {time.time() - began:.0f}s")
print(sorted(((len(v), k) for k, v in groups.items()), reverse=True))
english = Counter(w for t in groups["eng_Latn"] for w in set(WORD.findall(fold(t))))
for code, posts in sorted(groups.items(), key=lambda g: -len(g[1])):
    if code in ("eng_Latn", "rus_Cyrl", "?") or len(posts) < 8:
        continue
    c = Counter(w for t in posts for w in set(WORD.findall(fold(t))) if len(w) > 1)
    print(f"\n== {code} {len(posts)}:", " ".join(f"{w}:{n}" for w, n in c.most_common(420) if n > 1 and english[w] < 4)[:3300])
