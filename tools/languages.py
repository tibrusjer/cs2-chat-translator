"""Builds cs2trans/languages.bin, the table that tells about 200 languages apart (cs2trans/recognise.py).

    languages.py <folder> [<folder> ...]       each folder is one kind of text and has a file of sentences per language, like "swh_Latn.txt"

Made from FLORES-200 "dev" (news), Tatoeba (everyday sentences, which matter most for chat), Wikipedia and NLLB-Seed. Every kind of text counts the same, a small file less.
Only how common words and groups of three letters are goes into the table, no sentences. FLORES "devtest" is left for measuring."""
import collections, math, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from cs2trans.languages import LANGUAGES
from cs2trans.recognise import FILE, SCALE, ZERO, groups, number, words

WORDS = GROUPS = 1000  # per language. Twice as many words get less than 1% more messages right


def shares(files, parts):
    """{part: how common it is}, the average over the files."""
    mix, all_weight = collections.Counter(), 0
    for lines in files:
        count = collections.Counter(p for line in lines for p in parts(line))
        total = sum(count.values())
        weight = min(1, total / 15000) ** 0.5
        all_weight += weight
        for part, n in count.items():
            mix[part] += weight * n / total
    return {part: n / all_weight for part, n in mix.items()}


def build(folders):
    codes, rows = [], []
    for code in sorted(set(LANGUAGES.values())):
        files = [f.read_text("utf-8").splitlines() for folder in folders for f in Path(folder).glob(code + ".*")]
        if not files:
            print("no sentences for", code)
            continue
        for parts, keep in ((words, WORDS), (groups, GROUPS)):
            for part, n in sorted(shares(files, parts).items(), key=lambda x: (-x[1], x[0]))[:keep]:
                value = round((math.log(n) + ZERO) * SCALE)
                if value > 0:
                    rows.append((number(part), len(codes), min(255, value)))
        codes.append(code)
    rows.sort()
    keys, langs, values = (np.array(c, t) for c, t in zip(zip(*rows), ("<u4", "u1", "u1")))
    names = " ".join(codes).encode()
    names += b" " * (-len(names) % 4)
    FILE.write_bytes(struct.pack("<II", len(names), len(rows)) + names + keys.tobytes() + langs.tobytes() + values.tobytes())
    print(len(codes), "languages,", len(rows), "entries,", FILE.stat().st_size, "bytes")


if __name__ == "__main__":
    build(sys.argv[1:])
