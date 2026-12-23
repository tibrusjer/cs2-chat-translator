"""The History page and the user's own translations."""
import json, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import report
from cs2trans.chatlog import ChatMessage
from cs2trans.corrections import Corrections, key
from cs2trans.unknown import UnknownLog

class Fake:
    source, doubt, guessed = "Russian", None, False
    def __init__(self, *_): pass
    def translate(self, text, spoken=()):
        self.heard = getattr(self, "heard", []) + [(text, list(spoken))]; Fake.last = self
        self.doubt = ("?", "language not recognised") if text == "derp" else None; self.source = None if text == "derp" else "Russian"
        return None if text == "derp" else "model: " + text

class Own(unittest.TestCase):
    def test_same_message(self):
        for a, b in (("Пожинай!", "пожинай"), ("нууууб )))", "нуб"), ("ЁЖ  да.", "еж да")): self.assertEqual(key(a), key(b))
        self.assertNotEqual(key("ты где?"), key("ты где")); self.assertNotEqual(key("2 на б"), key("3 на б")); self.assertEqual(key("!!!"), "!!!")
    def test_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.json"; c = Corrections(p); c.set("Пожинай", "Russian", "eat this", "English"); c.set("пожинай!", "Russian", "take that", "English"); c = Corrections(p)
            self.assertEqual((len(c.rows), c.find("ПОЖИНАЙ", "English")["translation"], c.find("пожинай", "German")), (1, "take that", None))
            c.remove("пожинай", "English"); self.assertEqual(Corrections(p).rows, {})
            p.write_text("{broken"); self.assertEqual(Corrections(p).rows, {}); self.assertTrue((Path(d) / "m.damaged.json").exists())

class Page(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = d = Path(t.name)
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=Fake),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False)): p.start(); self.addCleanup(p.stop)
        self.a = A.App(d / "l"); self.errors = []; self.a.root.report_callback_exception = lambda *e: self.errors.append(e); self.addCleanup(lambda: self.assertEqual(self.errors, []))
    def say(self, text, name="Oleg", channel="T"):
        n = self.a.heard_count; self.a.incoming.put(ChatMessage("19:37:23", channel, name, False, text)); end = time.time() + 5
        while self.a.heard_count == n: self.assertLess(time.time(), end); self.a.root.update(); time.sleep(.005)
        self.a.root.update()
    def click(self, h, word, nth=1):
        """A real mouse click on the nth link with this text."""
        at = "1.0"
        for _ in range(nth): at = h.view.search(word, at + "+1c", "end"); self.assertTrue(at, word)
        h.view.see(at); self.a.root.update(); x, y, w, hh = h.view.bbox(at)
        for e in ("<Motion>", "<ButtonPress-1>", "<ButtonRelease-1>"): h.view.event_generate(e, x=x + 3, y=y + hh // 2)
        self.a.root.update()
    def test_correct_and_remove(self):
        a = self.a; self.say("до страницы"); a.window.go("Chat"); h = a.window.history; text = lambda: h.view.get("1.0", "end")
        self.assertIn("до страницы", text()); self.say("пожинай"); self.say("derp"); self.assertIn("not recognised", text()); self.assertLess(text().index("derp"), text().index("пожинай"))
        self.click(h, "Edit", 2); self.assertEqual((h.original["text"], h.text.get()), ("пожинай", "model: пожинай")); h.text.set("  take   that "); h.entry.event_generate("<Return>"); h.save() if h.editing else None
        self.assertIn("take that", text()); self.assertIn("your translation", text()); self.assertEqual(h.tabs["mine"]["text"], "My translations (1)"); self.assertFalse(h.editor.winfo_manager())
        self.say("Пожинай!!"); self.assertEqual(a.history[-1]["result"], "take that"); self.assertIn("take that", " ".join(str(l["text"]) for i in a.overlay.items for f in i[1].winfo_children() for l in (f, *f.winfo_children()) if l.winfo_class() == "Label"))
        self.assertEqual(UnknownLog(self.d / "u.csv").rows["пожинай"]["better_translation"], "take that")
        with mock.patch.object(report, "repo", lambda: "a/b"): _, body, _ = report.make(a.unknown.rows.values(), "English"); self.assertEqual(report.read(body)[0]["better_translation"] or report.read(body)[1]["better_translation"], "take that")
        self.click(h, "Edit", 2); h.text.set("silly"); h.save(); self.say("derp"); self.assertEqual(a.history[-1]["result"], "silly")
        self.click(h, "Edit", 2); h.close(); h.which.set("mine"); h.refresh(); self.assertIn("take that", text()); self.click(h, "Remove", 2)
        self.assertNotIn("take that", text()); self.assertNotIn("пожинай", a.unknown.rows); self.assertIn("derp", a.unknown.rows); h.which.set("chat"); h.refresh(); self.say("пожинай"); self.assertEqual(a.history[-1]["result"], "model: пожинай")
        self.assertIn("model: пожинай", text()); a.quit()
    def test_remembers_languages(self):
        self.say("derp"); self.say("привет"); self.say("derp"); self.say("derp", "Jan"); self.assertEqual(Fake.last.heard, [("derp", []), ("привет", []), ("derp", ["Russian"]), ("derp", [])]); self.a.quit()
    def test_unsure(self):
        a = self.a; a.window.go("Chat"); h = a.window.history; a.settings["log_unknown"] = False; text = lambda: h.view.get("1.0", "end"); saved = lambda: UnknownLog(self.d / "u.csv").rows
        for x in ("tygrysica", "derp", "Tygrysica", "привет"): self.say(x)
        self.assertEqual(a.unknown.rows, {}); lines = text().count("\n"); self.click(h, "Unsure", 2); self.assertEqual(text().count("Unsure \u2713"), 2); self.assertEqual(text().count("\n"), lines); self.assertIsNone(h.editing)
        self.assertEqual((list(saved()), saved()["tygrysica"]["why"]), (["tygrysica"], "marked as unsure by the user")); self.say("tygrysica"); self.assertEqual(text().count("Unsure \u2713"), 3)
        self.click(h, "Edit", 1); self.assertEqual(h.original["text"], "tygrysica"); h.close(); h.refresh(); self.assertEqual(text().count("Unsure \u2713"), 3)
        self.click(h, "Unsure", 1); self.assertNotIn("\u2713", text()); self.assertEqual(saved(), {})
        a.settings["log_unknown"] = True  # already in the list for another reason: the mark goes on top of it and comes off again
        for _ in range(3): self.say("derp")
        self.say("ok then"); self.click(h, "Unsure", 1); self.assertEqual(list(saved()), ["ok then", "derp"]); self.click(h, "Unsure", 2); self.say("derp"); self.assertEqual((saved()["derp"]["why"], saved()["derp"]["times_seen"]), ("marked as unsure by the user", 4))
        with mock.patch.object(report, "repo", lambda: "a/b"): self.assertEqual(len(report.read(report.make(a.unknown.rows.values(), "English")[1])), 2)
        self.click(h, "Unsure", 1); self.assertEqual(saved()["derp"]["why"], "language not recognised"); a.quit()
    def test_test_message_is_not_a_player(self):
        a = self.a; a.window.go("Chat"); a.settings["muted"].append("Test"); a.settings["ignore_name"] = "Test"; a.test(); end = time.time() + 5
        while len(a.overlay.items) < 2: self.assertLess(time.time(), end); a.root.update(); time.sleep(.005)
        for _ in range(20): a.root.update(); time.sleep(.005)
        self.assertEqual((dict(a.players), len(a.history), a.last_shown, a.unknown.rows), ({}, 0, None, {}))
        a.settings["muted"].clear(); a.settings["ignore_name"] = ""; self.say("привет", "Test"); self.assertIn("Test", a.players); self.assertEqual(a.last_shown, "Test"); a.quit()  # a real player with that name
    def test_many_messages(self):
        a = self.a; a.window.go("Chat"); h = a.window.history; T = []
        for i in range(260):
            e = {"msg": ChatMessage("", "ALL", f"P{i}", False, f"сообщение {i}"), "result": f"message number {i}", "language": "Russian", "target": "English", "fixed": False, "why": "translated"}
            t = time.perf_counter(); a.read_chat(e); a.root.update_idletasks(); T.append(time.perf_counter() - t)
            if i == 100: h.view.yview_moveto(.5); a.root.update(); top = h.view.get("@0,0 linestart", "@0,0 lineend")
            if i == 110: self.assertEqual(h.view.get("@0,0 linestart", "@0,0 lineend"), top); h.view.yview_moveto(0)  # reading further down is not disturbed
        self.assertEqual((len(a.history), len(h.shown)), (200, 200)); text = h.view.get("1.0", "end"); self.assertIn("message number 259\n", text); self.assertIn("message number 60\n", text); self.assertNotIn("message number 59\n", text)
        self.assertLess(len(h.view.tag_names()), 220); t = time.perf_counter(); h.refresh(); a.root.update(); print(f"new message: {sorted(T)[130] * 1000:.1f} ms, slowest {max(T) * 1000:.0f}; whole page: {(time.perf_counter() - t) * 1000:.0f} ms"); a.quit()

unittest.main()
