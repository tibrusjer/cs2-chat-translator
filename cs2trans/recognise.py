"""Tells about 200 languages apart by their common words and groups of three letters. The table comes from tools/languages.py."""
import re
import struct
from pathlib import Path
from zlib import crc32

FILE = Path(__file__).with_name("languages.bin")
SCALE, ZERO = 25, 11  # a value in the table is (log of how common the word or group is + ZERO) * SCALE
_WORD = re.compile(r"[^\W\d_]+(?:['-][^\W\d_]+)*")


def _split(text):
    return _WORD.findall(re.sub("[’ʼ`]", "'", text.lower()))


def words(text):
    return ["=" + w for w in _split(text)]


def groups(text):
    """"Moin du" -> " mo", "moi", "oin", "in ", " du", "du "."""
    return [f" {w} "[i:i + 3] for w in _split(text) for i in range(len(w))]


def number(group):
    return crc32(group.encode())


class Recogniser:
    def __init__(self, file=FILE):
        import numpy as np
        self.np, raw = np, file.read_bytes()
        names, n = struct.unpack_from("<II", raw)
        self.codes = raw[8:8 + names].decode().split()
        at = 8 + names
        self.keys = np.frombuffer(raw, "<u4", n, at)
        self.langs = np.frombuffer(raw, "u1", n, at + 4 * n)
        self.values = np.frombuffer(raw, "u1", n, at + 5 * n)

    def word(self, word):
        """{language code: how common this word is there}, for the languages where it is one of the 1,000 most common ones."""
        n = self.np.uint32(number("=" + word))
        a, b = self.np.searchsorted(self.keys, n), self.np.searchsorted(self.keys, n, "right")
        return {self.codes[i]: v / SCALE for i, v in zip(self.langs[a:b].tolist(), self.values[a:b].tolist())}

    def __call__(self, text):
        """{language code: 0 to about 5}, how well the text fits each language, only the ones it fits at all."""
        np, found = self.np, groups(text) + 2 * words(text)
        if not found:
            return {}
        numbers = np.array([number(g) for g in found], "<u4")
        first, last = np.searchsorted(self.keys, numbers), np.searchsorted(self.keys, numbers, "right")
        rows = np.concatenate([np.arange(a, b) for a, b in zip(first, last)]) if (last > first).any() else np.empty(0, int)
        total = np.bincount(self.langs[rows], self.values[rows], len(self.codes)) / SCALE / len(found)
        return {self.codes[i]: float(total[i]) for i in np.nonzero(total)[0]}
