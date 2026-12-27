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
    def test_who_came_in(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "console.log"; p.write_bytes(b""); came, said = [], []; f = LogFollower(p, lambda m: said.append(m.text), on_join=came.append)
            p.write_bytes("12/27 12:15:44 Тихий Кот connected\r\n12/27 12:15:44 [SteamNetSockets] [#1 pipe] connected\n12/27 12:15:45  [ALL] n\u200e: he connected\n".encode()); f.poll()
            self.assertEqual((came, said), (["Тихий Кот"], ["he connected"]))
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
    def test_language_of(self):
        """Also of what needs no translation. Not clear: None."""
        for text, language in (("Go to B, they are rushing!", "English"), ("Nice shot.", "English"), ("Привет, идём на Б.", "Russian"), ("Dziękuję bardzo, chodźmy na B", "Polish"), ("Ich glaube, sie kommen über die Mitte", "German"), ("...", None), ("zxqv brrf", None)):
            self.assertEqual(self.t.language_of(text), language, text)
    def test_told(self):
        """The user says which language it is: also for a message that was left alone, in Latin letters, and only for that message."""
        t = Translator(); self.assertIsNone(t.translate("ty gde")) if t.detect("ty gde")[0] is None else None
        t.tell("ty gde", "Russian"); self.assertIn("where", t.translate("ty gde").lower()); self.assertEqual(t.source, "Russian")
        self.assertIsNone(t.translate("nice shot")); t.tell("Dobra", "Polish"); self.assertTrue(t.translate("dobra")); self.assertEqual(t.source, "Polish")
        t.tell("nice shot", "English"); self.assertIsNone(t.translate("nice shot")); self.assertIsNone(t.doubt)

unittest.main()
