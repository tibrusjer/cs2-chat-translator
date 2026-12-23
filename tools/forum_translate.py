"""Translates forum_data/russian_posts.jsonl with the local model -> forum_data/translated.jsonl (resumable)."""
import json, re, sys, time
import ctranslate2
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.translator import MODEL_DIR, SCRIPTS, WORD, Translator, tidy

OUT = Path(__file__).resolve().parent.parent / "forum_data"
CYR = re.compile(r"[\u0400-\u04ff]")


def language(text):
    return next((c for p, c in SCRIPTS if c.endswith("Cyrl") and re.search(p, text)), "rus_Cyrl")


def pieces(text):
    """Sentences, with very long ones cut so the model never sees too much at once."""
    for line in text.split("\n"):
        for s in re.split(r"(?<=[.!?…])\s+", line):
            words = s.split()
            for i in range(0, len(words), 40):
                yield " ".join(words[i:i + 40])[:600]


def main(limit=None):
    sys.stdout.reconfigure(encoding="utf-8")
    t = Translator()
    # Few threads, so the PC stays usable meanwhile.
    t.model = ctranslate2.Translator(str(MODEL_DIR), device="cpu", compute_type="int8", inter_threads=1, intra_threads=3)
    posts = {p["url"]: p for p in map(json.loads, open(OUT / "russian_posts.jsonl", encoding="utf-8"))}
    out_file = OUT / "translated.jsonl"
    done = {json.loads(l)["url"] for l in open(out_file, encoding="utf-8")} if out_file.exists() else set()
    todo = [p for u, p in posts.items() if u not in done][:limit]
    began, cache = time.time(), {}
    print(f"{len(posts)} posts, {len(todo)} to translate", flush=True)
    for at in range(0, len(todo), 100):
        chunk = todo[at:at + 100]
        need = {}
        for p in chunk:
            p["lang"] = language(p["text"])
            for s in pieces(p["text"]):
                if CYR.search(s) and (s, p["lang"]) not in cache:
                    need[(s, p["lang"])] = None
        ask = []
        for s, lang in need:
            hit = t.slang.phrase(s) if len(WORD.findall(s)) == len(s.split()) else None
            if hit:
                cache[(s, lang)] = hit
            else:
                src = t.slang.plain(s) if lang == "rus_Cyrl" else s
                src = re.sub(r"([^\W\d_])\1{3,}", r"\1", src)
                ask.append(((s, lang), [lang] + t.sp.encode(src, out_type=str)[:250] + ["</s>"]))
        if ask:
            res = t.model.translate_batch([a[1] for a in ask], target_prefix=[["eng_Latn"]] * len(ask), beam_size=2,
                                          no_repeat_ngram_size=3, max_decoding_length=200, max_batch_size=1024, batch_type="tokens")
            for (key, _), r in zip(ask, res):
                cache[key] = tidy(t.sp.decode(r.hypotheses[0][1:]))
        with open(out_file, "a", encoding="utf-8") as f:
            for p in chunk:
                en = " ".join(cache.get((s, p["lang"]), s) for s in pieces(p["text"]))
                f.write(json.dumps({**p, "english": en}, ensure_ascii=False) + "\n")
        print(f"{at + len(chunk)}/{len(todo)}  {time.time() - began:.0f}s", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
