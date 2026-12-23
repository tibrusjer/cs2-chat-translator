"""Lists forum words missing from the slang dictionary that the model is likely to stumble on."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sentencepiece
from cs2trans.translator import MODEL_DIR, WORD, RussianSlang, fold

OUT = Path(__file__).resolve().parent.parent / "forum_data"
sys.stdout.reconfigure(encoding="utf-8")
least, pieces = int(sys.argv[1]), int(sys.argv[2])
sp, slang = sentencepiece.SentencePieceProcessor(model_file=str(MODEL_DIR / "sentencepiece.bpe.model")), RussianSlang()
count, where = Counter(), defaultdict(str)
for p in {json.loads(l)["url"]: json.loads(l) for l in open(OUT / "russian_posts.jsonl", encoding="utf-8")}.values():
    text = p["text"]
    if re.search("[іїєґў]", text.lower()):
        continue
    words = [w for w in WORD.findall(fold(text)) if re.search("[а-я]", w)]
    for w in set(words):  # once per post, so one spammer does not dominate
        count[w] += 1
        if not where[w]:
            i = words.index(w); where[w] = " ".join(words[max(0, i - 2):i + 3])
known = lambda w: w in slang.words or w in slang.phrases or any(w.startswith(k) for k, _ in slang.prefixes)
# Few pieces = common word the model knows. Many pieces = rare, so probably slang, a typo or a name.
rows = [(n, w) for w, n in count.most_common() if n >= least and not known(w) and len(sp.encode(w)) >= pieces]
print(len(count), "distinct words;", len(rows), "candidates")
print("  ".join(f"{w}:{n}" + (f"[{where[w]}]" if "-c" in sys.argv else "") for n, w in rows))
