"""The list of messages the app did not understand."""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.translator import Translator
from cs2trans.unknown import UnknownLog

class Unknown(unittest.TestCase):
    def test_count_reload_and_formula(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "u.csv"; log = UnknownLog(p)
            log.add("симпл", "Russian", "x", "why"); log.add("Симпл", "Russian", "x", "why"); log.add('=HYPERLINK("x")', "?", None, "why")
            again = UnknownLog(p)
            self.assertEqual(again.rows["симпл"]["times_seen"], 2)
            self.assertIn("'=HYPERLINK", p.read_text("utf-8-sig"))
            self.assertEqual(again.rows["'=hyperlink(\"x\")"]["app_translation"], "")
            again.add('=HYPERLINK("x")', "?", None, "why"); self.assertEqual(len(again.rows), 2)
    def test_locked_file_keeps_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "u.csv"; log = UnknownLog(p); log.add("a", "?", None, "w")
            with mock.patch("cs2trans.unknown.os.replace", side_effect=PermissionError): log.add("b", "?", None, "w")
            self.assertNotIn("b", UnknownLog(p).rows); log.add("c", "?", None, "w")
            self.assertEqual(set(UnknownLog(p).rows), {"a", "b", "c"})
    def test_doubt(self):
        t = Translator()
        for s in ("пожинай говно", "zxqmo vrelka"):
            t.translate(s); self.assertTrue(t.doubt, s)
            t.translate("привет"); self.assertIsNone(t.doubt)
            t.translate(s); self.assertTrue(t.doubt, "cached: " + s)
        for s in ("gg wp", "good game everyone", "у вас читер в команде", "siktir git", "13-0", "))))"):
            t.translate(s); self.assertIsNone(t.doubt, s)

unittest.main()
