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
    def test_flags_what_stays_untranslated(self):
        """Foreign messages that get no translation go to the list; English, game words and laughter do not."""
        t = Translator()
        for s in ("fpd clb", "tygrysica", "gün", "ça", "lo se", "go murt"): t.translate(s); self.assertTrue(t.doubt, s)
        for s in ("boys)", "ahahahaha", "hahaha", "kkkk", "ı can t play", "ramp", "they camped long", "rushing b", "give me temukau", "buy temukau", "nice shots", "xdd", "faceit?", "whatever u want ı will do it"):
            self.assertIsNone(t.translate(s), s); self.assertIsNone(t.doubt, s)
        self.assertEqual(t.translate("rampa gel"), "come to ramp"); self.assertIn("AK", t.translate("temuaku ile ak değişek"))
        with mock.patch.object(t, "_model", lambda text, *_: text): t.score = 0; t.translate("wo ist denn der schlüssel geblieben"); self.assertEqual(t.doubt, ("German", "left untranslated"))
    def test_languages_of_a_player(self):
        """What a player wrote before helps with short messages, and never decides over what the message itself shows."""
        t = Translator()
        for s, spoken, language in (("tygrysica", (), None), ("tygrysica", ("Polish",), "Polish"), ("tygrysica", ("Turkish", "Russian"), None), ("spierdzielaj", ("Turkish", "Polish"), "Polish"),  # speaks both
                                    ("muito obrigado", ("Polish",), "Portuguese"), ("siktir git", ("Polish",), "Turkish"), ("привет", ("Polish",), "Russian"), ("where are you from", ("Polish",), None), ("nice shot bro", ("Polish",), None), ("gg", ("Polish",), None), ("tygrysica", (), None)):
            result = t.translate(s, spoken); self.assertEqual((t.source, bool(result)), (language, language is not None), (s, spoken))
        t.translate("tygrysica", ("Polish",)); self.assertTrue(t.guessed); t.translate("привет", ("Polish",)); self.assertFalse(t.guessed); t.translate("tygrysica", ("Polish",)); self.assertTrue(t.guessed)
        t.target = "Polish"; self.assertIsNone(t.translate("tygrysica", ("Polish",)))

unittest.main()
