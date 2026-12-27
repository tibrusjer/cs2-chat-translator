"""The filter for slurs and insults: what is hidden, what is not, and where."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans import obs, rude
from cs2trans.chatlog import ChatMessage

ROOT = Path(__file__).resolve().parent.parent / "cs2trans"

class Rude(unittest.TestCase):
    def test_levels(self):
        for level, expected in (("", ("Ivan", "иди нахуй пидор", "go fuck yourself faggot")), ("slurs", ("Ivan", "иди нахуй ***", "go fuck yourself ***")), ("all", ("Ivan", "*** ***", "go *** yourself ***"))):
            self.assertEqual(rude.clean(level, "Ivan", "иди нахуй пидор", "go fuck yourself faggot", "Russian", "English"), expected)
    def test_tricks(self):
        for text in ("ret4rd", "r e t a r d", "reeeetard", "RETARDED", "ret*rd", "kill yourself", "kys"):
            self.assertEqual(rude.clean("slurs", "x", text, None, None, "English")[1], "***", text)
        self.assertEqual(rude.clean("slurs", "ret4rd99", "gg", None, None, "English")[0], "***")
    def test_russian_in_latin_letters(self):
        for text in ("xuy sosi", "gandon", "suka", "сученыш", "лохом"): self.assertIn("***", rude.clean("all", "x", text, None, "Russian", "English")[1], text)
        self.assertEqual(rude.clean("all", "x", "russian garbages", None, None, "English")[1], "russian ***")
        for text in ("лохматый", "ebay", "скачайте симс"): self.assertEqual(rude.clean("all", "x", text, None, "Russian", "English")[1], text)
    def test_not_sure_which_word(self):
        """Only one of the two has a known word: the other one goes as a whole, unless it is English, where the list is best."""
        self.assertEqual(rude.clean("all", "x", "нечто странное", "you idiot", "Russian", "English"), ("x", "***", "you ***"))
        self.assertEqual(rude.clean("all", "x", "иди нахуй", "geh weg", "Russian", "German")[2], "***")
        self.assertEqual(rude.clean("all", "x", "сын шлюхи", "Hurensohn", "Russian", "German")[2], "***")
    def test_ordinary_words(self):
        """Callouts, everyday words and names of all languages stay."""
        for text in ("2 at B, 1 low", "Nigeria", "assassin class pass", "he is on top", "my skill rating", "2 1 3 4 5", "gg wp", "b a c k", "Scunthorpe", "last one is at long"):
            self.assertEqual(rude.clean("all", "Player 1", text, None, None, "English"), ("Player 1", text, None))
        self.assertEqual(rude.clean("all", "x", "am top", None, "German", "German")[1], "am top")
        codes = {v: k for k, v in rude.LANGUAGES.items()}
        for code, words in json.loads((ROOT / "usual_words.json").read_text("utf-8")).items():
            for w in words:
                self.assertEqual(rude.clean("slurs", "x", w, None, codes[code], "English")[1], w, code)
    def test_lists(self):
        data = json.loads((ROOT / "rude.json").read_text("utf-8"))
        for kind in ("slurs", "insults"):
            self.assertLessEqual(set(data[kind]), set(rude.LANGUAGES))
            for language in data[kind]:
                for item in rude._list(data[kind][language]):
                    self.assertTrue(rude._find(item.rstrip("*"), (rude._own("all", language),)), (language, item))
    def test_stream(self):
        """Also for messages that are there already, and a muted player is still found by the real name."""
        with tempfile.TemporaryDirectory() as t, mock.patch.object(obs, "PLUGIN", Path(t)), mock.patch.object(obs, "installed", lambda: True):
            (Path(t) / "data").mkdir(); import cs2trans.app as A
            with mock.patch.object(A, "SETTINGS_FILE", Path(t) / "none.json"): s = A.load_settings()
            s["language"] = "English"; self.assertEqual((s["filter"], s["obs_filter"]), ("", "")); feed = obs.Feed(s, 1080); feed.add(ChatMessage("", "CT", "ret4rd", False, "иди нахуй"), "go fuck yourself", "Russisch", "Russian")
            read = lambda: json.loads((Path(t) / "data/messages.js").read_text("utf-8")[5:-2])["messages"]
            self.assertEqual((read()[0]["name"], read()[0]["text"], read()[0]["language"]), ("ret4rd", "go fuck yourself", "Russisch")); s["filter"] = "all"; feed.write(); self.assertEqual(read()[0]["text"], "go fuck yourself")
            s["obs_filter"] = "all"; feed.write(); self.assertEqual((read()[0]["name"], read()[0]["text"], read()[0]["original"]), ("***", "go *** yourself", "***")); self.assertNotIn("spoken", read()[0])
            feed.drop("ret4rd"); self.assertEqual(read(), [])
            say = lambda: feed.add(ChatMessage("", "CT", "Ivan", False, "привет"), "hi", "Russisch", "Russian"); say(); feed.hide(True); self.assertEqual(read(), []); say(); self.assertEqual(read(), []); feed.hide(False); self.assertEqual(read(), []); say(); self.assertEqual(len(read()), 1)
    def test_mute(self):
        """After so many slurs in one match, not for swearing, and not again right after the user lets them back in."""
        self.assertTrue(rude.slur("you faggot", None, None, "English")); self.assertTrue(rude.slur("пидор", "x", "Russian", "English")); self.assertFalse(rude.slur("fuck this", None, None, "English")); self.assertFalse(rude.slur("rush b", None, None, "English"))
        import cs2trans.app as A
        a = mock.Mock(settings={"muted": [], "auto_mute": 3, "filter": "", "language": "English"}, slurs={}); a.set_muted = lambda n, on: A.App.set_muted(a, n, on); hit = lambda n: A.App.slur_by(a, n)
        hit("x"); hit("y"); hit("x"); self.assertEqual(a.settings["muted"], []); hit("x"); self.assertEqual(a.settings["muted"], ["x"]); a.feed.drop.assert_called_with("x"); a.set_muted("x", False); hit("x"); self.assertEqual(a.settings["muted"], [])
        a.settings["auto_mute"] = 0; [hit("y") for _ in range(9)]; self.assertEqual(a.settings["muted"], [])
    def test_panic(self):
        """The shortcut is only taken from other programs while the plugin is there."""
        import cs2trans.app as A
        a = mock.Mock(settings={"hotkeys": dict(A.hotkeys.DEFAULT)})
        for there in (True, False):
            with mock.patch.object(obs, "installed", lambda: there): self.assertEqual(len(A.App.wanted_keys(a)), 5 if there else 4)
    def test_mute_last_filters_and_gather_skips_auto_mute(self):
        import time, cs2trans.app as A
        a = mock.Mock(settings={"muted": [], "filter": "slurs", "language": "English"}, last_shown="ret4rd", slurs={})
        a.set_muted = lambda n, on: A.App.set_muted(a, n, on)
        A.App.mute_last(a)
        self.assertEqual(a.settings["muted"], ["ret4rd"])
        self.assertNotIn("ret4rd", a.overlay.notice.call_args[0][0]); self.assertIn("***", a.overlay.notice.call_args[0][0])
        class Fake:
            source, target, doubt, guessed = None, "English", None, False
            def __init__(self, *_): pass
            def language_of(self, text): return "English"
            def rest(self): pass
        with tempfile.TemporaryDirectory() as t, mock.patch.multiple(A, SETTINGS_FILE=Path(t) / "s.json", UNKNOWN_FILE=Path(t) / "u.csv", SHARE_FILE=Path(t) / "w.json", Translator=Fake, ASK_AFTER=10**8), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"):
            app = A.App(Path(t) / "none.log"); app.settings.update(gather_only=True, train=True, auto_mute=1)
            app.incoming.put(ChatMessage("", "ALL", "Toxic", False, "you faggot")); end = time.time() + 5
            while time.time() < end and not app.history: app.root.update(); time.sleep(.01)
            app.root.update(); self.assertEqual(app.settings["muted"], []); app.quit()

if __name__ == "__main__":
    unittest.main()
