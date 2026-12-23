import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.chatlog import LogFollower, parse_line
from cs2trans.translator import Slang, Translator

class Parse(unittest.TestCase):
    def test_formats(self):
        m = parse_line("12/23 02:51:30  [ALL] A | B\u200e [DEAD]: да: ну \r\n")
        self.assertEqual((m.channel, m.name, m.dead, m.text), ("ALL", "A | B", True, "да: ну"))
        m = parse_line("12/23 03:27:15  [CT] P\u200e\ufe6bCT Start: 1/10 nice call")
        self.assertEqual((m.channel, m.name, m.dead, m.text), ("CT", "P", False, "1/10 nice call"))
        self.assertIsNone(parse_line("12/23 02:21:50 [RenderSystem] Creating device: x"))

class Follow(unittest.TestCase):
    def test_append_split_and_truncate(self):
        got, line = [], "12/23 02:00:00  [ALL] n\u200e: привет\n".encode()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "console.log"; p.write_bytes(line * 3)
            f = LogFollower(p, lambda m: got.append(m.text)); f.poll(); self.assertEqual(got, [])
            cut = line.index("п".encode()) + 1  # in the middle of a UTF-8 character
            with open(p, "ab") as h: h.write(line[:cut])
            f.poll(); self.assertEqual(got, [])
            with open(p, "ab") as h: h.write(line[cut:])
            f.poll(); self.assertEqual(got, ["привет"])
            p.write_bytes(line); f.poll(); self.assertEqual(len(got), 2)
            with open(p, "ab") as h: h.write(b"[Net] tick\n" * 300_000 + line)  # huge console burst skips ahead cleanly
            f.poll(); self.assertEqual(got[-1], "привет")
            os.remove(p); f.poll()

class Translate(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.t = Translator()
    def test_slang(self):
        for a, b in {"иди нахуй": "go fuck yourself", "idi nahui": "go fuck yourself", "aga)": "yeah", "ПРИВЕТ!!": "hi", "zemlyak": "fellow countryman"}.items():
            self.assertEqual(self.t.translate(a), b)
    def test_english_untouched(self):
        for s in ["gg wp", "go mid on b", "my net is lagging", "report if you want, idc, but check replay", "13-0", "))))", "you have shift in youre keyboard?"]:
            self.assertIsNone(self.t.translate(s), s)
    def test_model(self):
        self.assertIn("cheater", self.t.translate("у вас читер в команде").lower())
        self.assertIn("awp", self.t.translate("скинь авп пожалуйста").lower())

unittest.main()
