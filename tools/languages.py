"""Builds cs2trans/languages.bin, the table that tells about 200 languages apart (cs2trans/recognise.py).

    languages.py <folder>       the "dev" folder of FLORES-200 (https://github.com/facebookresearch/flores, CC BY-SA 4.0): one file of sentences per language

Only how common each group of three letters is goes into the table, no sentences. "devtest" is left for measuring."""
import collections, math, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from cs2trans.languages import LANGUAGES
from cs2trans.recognise import FILE, SCALE, ZERO, groups, number

KEEP = 800  # groups per language; 300 gets 5% fewer pieces of four words right


def build(folder):
    codes, rows = [], []
    for code in sorted(set(LANGUAGES.values())):
        file = Path(folder) / f"{code}.dev"
        if not file.exists():
            print("no sentences for", code)
            continue
        count = collections.Counter(g for line in file.read_text("utf-8").splitlines() for g in groups(line))
        total = sum(count.values())
        rows += [(number(g), len(codes), min(255, max(1, round((math.log(n / total) + ZERO) * SCALE)))) for g, n in count.most_common(KEEP)]
        codes.append(code)
    rows.sort()
    keys, langs, values = (np.array(c, t) for c, t in zip(zip(*rows), ("<u4", "u1", "u1")))
    names = " ".join(codes).encode()
    FILE.write_bytes(struct.pack("<II", len(names), len(rows)) + names + keys.tobytes() + langs.tobytes() + values.tobytes())
    print(len(codes), "languages,", len(rows), "groups,", FILE.stat().st_size, "bytes")


if __name__ == "__main__":
    build(sys.argv[1])
