"""Builds cs2trans/everyday.txt: what people say in few words ("wait", "come here"), in every language that has it in Tatoeba (https://tatoeba.org, CC BY 2.0 FR).

    everyday.py <folder with pairs> <meanings file> [<folder with sentences>]

A pairs file per language ("kab_Latn.tsv") has a sentence, its English translation and the number of links. A line of the meanings file is "wait=wait a moment|hold on".
The sentences (as for languages.py) are for leaving out words that are ordinary words with another meaning in a common language."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.recognise import words
from cs2trans.translator import LOOKALIKES, UNIVERSAL, SLANG_DIR, fold, said_key

FILE = Path(__file__).resolve().parent.parent / "cs2trans" / "everyday.txt"
COMMON = "por spa deu fra ita pol tur swe dan nob fin nld ces ron hun hrv slk slv lit lvs est als ind vie tgl eng".split()


def main(pairs, meanings, *sentences):
    means = {e: line.split("=")[0] for line in Path(meanings).read_text("utf-8").splitlines() for e in line.split("=")[1].split("|")}
    english = set((FILE.parent / "english_words.txt").read_text("utf-8").split()) | LOOKALIKES | UNIVERSAL
    russian = set(json.loads((SLANG_DIR / "russian.json").read_text("utf-8"))["latin"])
    usual = {}
    for folder in sentences:
        for code in COMMON:
            for file in Path(folder).glob(code + "_Latn.txt"):
                count = collections.Counter(fold(w[1:]) for line in file.read_text("utf-8").splitlines() for w in words(line))
                usual.setdefault(code, set()).update(w for w, _ in count.most_common(1500))
    table = {}
    for file in sorted(Path(pairs).glob("*.tsv")):
        code, found = file.stem, collections.defaultdict(collections.Counter)
        for line in file.read_text("utf-8").splitlines():
            text, meaning, n = line.split("\t")
            found[said_key(text)][means.get(meaning.lower().strip(" .!?"), "")] += int(n)
        for key, votes in found.items():
            meaning, n = votes.most_common(1)[0]
            if meaning and key and n * 2 >= votes.total():
                table.setdefault(key, {})[code] = meaning
    for key in ("psst", "ha ha", "pee pee", "wag", "no no"):  # the same everywhere, or a joke in English
        table.pop(key, None)
    lines, per = [], collections.Counter()
    for key, codes in sorted(table.items()):
        parts = key.split()
        if key.isascii() and (set(parts) <= english or len(key) < 4 or len(parts) == 1 and (key in russian or any(key in w and c + "_Latn" not in codes for c, w in usual.items()))):
            continue
        lines.append(key + "".join(f"\t{code}={meaning}" for code, meaning in codes.items()))
        per.update(codes.keys())
    FILE.write_text("\n" + "\n".join(lines) + "\n", "utf-8", newline="\n")
    print(len(per), "languages,", per.total(), "phrases,", FILE.stat().st_size, "bytes; fewest:", per.most_common()[:-25:-1])


if __name__ == "__main__":
    main(*sys.argv[1:])
