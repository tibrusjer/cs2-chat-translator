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
    def tell(self, text, language): self.told = {text: language}
    def translate(self, text, spoken=()):
        if text in getattr(self, "told", {}): self.source = self.told[text]; return f"{self.source}: {text}"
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
        self.errors = []
        old_hook = sys.excepthook; sys.excepthook = lambda *e: self.errors.append(e); self.addCleanup(setattr, sys, "excepthook", old_hook)
        self.a = A.App(d / "l"); self.addCleanup(lambda: self.assertEqual(self.errors, []))
    def say(self, text, name="Oleg", channel="T"):
        n = self.a.heard_count; self.a.incoming.put(ChatMessage("19:37:23", channel, name, False, text)); end = time.time() + 5
        while self.a.heard_count == n: self.assertLess(time.time(), end); self.a.root.update(); time.sleep(.005)
        self.a.root.update()
    def click(self, h, action, nth=1):
        """Triggers the nth link matching action prefix (edit/unsure/retry/rm) in current order."""
        if action in ("Wrong?", "Edit", "Translate"): prefix = "edit:"
        elif action == "Unsure": prefix = "unsure:"
        elif action == "Retry": prefix = "retry:"
        elif action == "Remove": prefix = "rm:"
        else: prefix = action + ":"
        key_name = h._order[nth - 1]
        h._click_href(prefix + key_name)
        self.a.root.update()
    def test_correct_and_remove(self):
        a = self.a; self.say("до страницы"); a.window.go("Text"); h = a.window.history; text = lambda: h.view.plain_text()
        self.assertIn("до страницы", text()); self.say("пожинай"); self.say("derp"); self.assertIn("not recognised", text()); self.assertLess(text().index("derp"), text().index("пожинай"))
        self.click(h, "Wrong?", 2); self.assertEqual((h.original.text(), h.text.get()), ("пожинай", "model: пожинай"))
        h.text.set("  take   that "); h.save()
        self.assertIn("take that", text()); self.assertIn("your translation", text()); self.assertEqual(h.tabs["mine"].text(), "My translations (1)"); self.assertTrue(h.editor.isHidden())
        self.say("Пожинай!!"); self.assertEqual(a.history[-1]["result"], "take that"); self.assertIn("take that", a.overlay.message_texts())
        self.assertEqual(UnknownLog(self.d / "u.csv").rows["пожинай"]["better_translation"], "take that")
        with mock.patch.object(report, "repo", lambda: "a/b"): _, body, _ = report.make(a.unknown.rows.values(), "English"); self.assertEqual(report.read(body)[0]["better_translation"] or report.read(body)[1]["better_translation"], "take that")
        self.click(h, "Translate", 2); h.text.set("silly"); h.save(); self.say("derp"); self.assertEqual(a.history[-1]["result"], "silly")
        self.click(h, "Edit", 2); h.close(); h.which.set("mine"); h.refresh(); self.assertIn("take that", text()); self.click(h, "Remove", 2)
        self.assertNotIn("take that", text()); self.assertNotIn("пожинай", a.unknown.rows); self.assertIn("derp", a.unknown.rows); h.which.set("chat"); h.refresh(); self.say("пожинай"); self.assertEqual(a.history[-1]["result"], "model: пожинай")
        self.assertIn("model: пожинай", text()); a.quit()
    def test_sending_corrections(self):
        a = self.a; a.sharer.url = "http://127.0.0.1:1"; self.say("пожинай"); a.window.go("Text"); h = a.window.history; self.click(h, "Wrong?", 1)
        self.assertFalse(h.send.isHidden()); self.assertNotIn("sent", h.hint.text()); h.text.set("take that"); h.save(); self.assertEqual(a.sharer.waiting, [])
        self.click(h, "Edit", 1)
        with mock.patch.object(A.messagebox, "askyesno", return_value=True) as ask: h.send.click()
        self.assertTrue(ask.called and a.settings["share"]); self.assertTrue(h.send.isHidden()); self.assertIn("sent to the developers", h.hint.text())
        h.text.set("take that!"); h.save(); self.assertEqual([(w["message"], w["why"]) for w in a.sharer.waiting], [("пожинай", "better: take that!")])
        self.click(h, "Edit", 1); h.text.set("Oleg said this"); h.save(); self.assertEqual(len(a.sharer.waiting), 1); a.quit()
    def test_retry(self):
        a = self.a; self.say("first"); self.say("derp"); self.say("last"); a.window.go("Text"); h = a.window.history; text = lambda: h.view.plain_text(); self.assertNotIn("Retry", text())
        a.window.go("Settings"); a.window.retry_switch.click(); a.window.go("Text"); a.root.update(); self.assertEqual(text().count("Retry"), 3); self.assertTrue(A.load_settings()["retry"])
        self.click(h, "Retry", 2); self.assertEqual((h.asked.text(), h.editor.isHidden()), ("derp", True)); self.assertFalse(h.chooser.isHidden()); h.close(); self.assertTrue(h.chooser.isHidden())
        self.click(h, "Retry", 2); h.retry("Polish"); end = time.time() + 5
        while "Polish: derp" not in text() and time.time() < end: a.root.update(); time.sleep(.005)
        self.assertIn("Polish: derp\nderp", text()); self.assertTrue(text().index("model: last") < text().index("Polish: derp") < text().index("model: first")); self.assertEqual(a.history[1]["language"], "Polish")
        self.say("ok then"); self.assertIn("Polish", Fake.last.heard[-1][1]); self.click(h, "Wrong?", 3); h.text.set("mine"); h.save(); self.assertEqual(text().count("Retry"), 3); a.window.retry_switch.click(); self.assertNotIn("Retry", text()); a.quit()
    def test_chat_window(self):
        a = self.a; self.assertIsNone(a.chat); self.say("before"); a.window.go("Settings"); a.window.chat_switch.click(); a.root.update(); c = a.chat; text = lambda: c.view.plain_text()
        self.assertIn("model: before\nbefore", text())
        self.say("after"); self.assertLess(text().index("after"), text().index("before"))
        a.hear_voice({"msg": A.VoiceMessage("", "VOICE", "Teammate", False, "идём"), "result": "let's go", "language": "Russian", "target": "English", "fixed": False, "why": ""})
        self.assertLess(text().index("let's go"), text().index("after"))
        a.settings["style"]["size"] = 30; a.restyled(); self.assertEqual(c.view.style_font[1], 30)
        c.win.set_geometry_str("500x400+60+70"); end = time.time() + 5
        while a.settings["chat_place"] != "500x400+60+70" and time.time() < end: a.root.update(); time.sleep(.01)
        self.assertEqual(A.load_settings()["chat_place"], "500x400+60+70")
        c.LINES = 40; [self.say(f"m{n}") for n in range(20)]; self.assertLess(len(c._entries_html), 14); self.assertIn("m19", text())
        c.closed(); self.assertIsNone(a.chat); a.root.update(); self.assertFalse(a.window.chat_switch.isChecked()); self.assertFalse(A.load_settings()["chat_window"])
        a.set_chat_window(True); a.root.update(); self.assertEqual(a.chat.win.geometry_str(), "500x400+60+70")
        a.set_chat_window(False); a.settings["chat_place"] = "500x400+90000+70"; a.set_chat_window(True); a.root.update(); self.assertLess(a.chat.win.x(), 20000)
        a.quit(); self.assertTrue(A.load_settings()["chat_window"])
    def test_remembers_languages(self):
        self.say("derp"); self.say("привет"); self.say("derp"); self.say("derp", "Jan"); self.assertEqual(Fake.last.heard, [("derp", []), ("привет", []), ("derp", ["Russian"]), ("derp", [])]); self.a.quit()
    def test_unsure(self):
        a = self.a; a.window.go("Text"); h = a.window.history; a.settings["log_unknown"] = False; text = lambda: h.view.plain_text(); saved = lambda: UnknownLog(self.d / "u.csv").rows
        for x in ("tygrysica", "derp", "Tygrysica", "привет"): self.say(x)
        self.assertEqual(a.unknown.rows, {}); self.click(h, "Unsure", 2); self.assertEqual(text().count("Unsure \u2713"), 2); self.assertIsNone(h.editing)
        self.assertEqual((list(saved()), saved()["tygrysica"]["why"]), (["tygrysica"], "marked as unsure by the user")); self.say("tygrysica"); self.assertEqual(text().count("Unsure \u2713"), 3)
        self.click(h, "Wrong?", 1); self.assertEqual(h.original.text(), "tygrysica"); h.close(); h.refresh(); self.assertEqual(text().count("Unsure \u2713"), 3)
        self.click(h, "Unsure", 1); self.assertNotIn("\u2713", text()); self.assertEqual(saved(), {})
        a.settings["log_unknown"] = True
        for _ in range(3): self.say("derp")
        self.say("ok then"); self.click(h, "Unsure", 1); self.assertEqual(list(saved()), ["ok then", "derp"]); self.click(h, "Unsure", 2); self.say("derp"); self.assertEqual((saved()["derp"]["why"], saved()["derp"]["times_seen"]), ("marked as unsure by the user", 4))
        with mock.patch.object(report, "repo", lambda: "a/b"): self.assertEqual(len(report.read(report.make(a.unknown.rows.values(), "English")[1])), 2)
        self.click(h, "Unsure", 1); self.assertEqual(saved()["derp"]["why"], "language not recognised"); a.quit()
    def test_test_message_is_not_a_player(self):
        a = self.a; a.window.go("Text"); a.settings["muted"].append("Test"); a.settings.update(ignore_name="Test", show_own=False); a.test(); end = time.time() + 5
        while len(a.overlay.items) < 2: self.assertLess(time.time(), end); a.root.update(); time.sleep(.005)
        for _ in range(20): a.root.update(); time.sleep(.005)
        self.assertEqual((dict(a.players), len(a.history), a.last_shown, a.unknown.rows), ({}, 0, None, {}))
        a.settings["muted"].clear(); a.settings["ignore_name"] = ""; self.say("привет", "Test"); self.assertIn("Test", a.players); self.assertEqual(a.last_shown, "Test"); a.quit()
    def test_own_messages(self):
        a = self.a; a.settings["ignore_name"] = "Me"; self.say("спасибо", "Me"); self.assertEqual((len(a.history), a.last_shown, a.last_language), (1, None, None)); self.say("привет", "Ivan"); self.assertEqual((a.last_shown, a.last_language), ("Ivan", "Russian"))
        a.settings["show_own"] = False; a.incoming.put(ChatMessage("", "ALL", "Me", False, "спасибо")); self.say("привет", "Oleg"); self.assertEqual([e["msg"].name for e in a.history], ["Me", "Ivan", "Oleg"]); a.quit()
        for saved, own in (({"ignore_name": "Me"}, False), ({"ignore_name": ""}, True), ({"ignore_name": "Me", "show_own": True}, True), ({}, True)): A.SETTINGS_FILE.write_text(json.dumps(saved)); self.assertEqual(A.load_settings()["show_own"], own)
    def test_new_ones_do_not_draw_the_list_again(self):
        """That costs a lot with 200 in it, and a game is running. It has to look the same as when all of it is drawn at once."""
        a = self.a; a.window.go("Text"); a.window.go("Voice"); a.set_chat_window(True); h, v, c = a.window.history, a.window.voices, a.chat
        new = lambda i, voice=False: {"msg": A.VoiceMessage("", "VOICE", "Teammate", False, f"идём {i}") if voice else ChatMessage("", "ALL", "P", False, f"раз {i}"), "result": f"line {i}" if i % 3 else None, "language": "Russian", "target": "English", "fixed": False, "why": "not shown: nothing to translate"}
        for i in range(195): a.read_chat(new(i)); a.hear_voice(new(i, True))
        with mock.patch.object(type(h.view), "setHtml", side_effect=AssertionError("drawn again")):
            for i in range(195, 215): a.read_chat(new(i)); a.hear_voice(new(i, True))
        for view, again in ((h.view, h.refresh), (v.view, lambda: v.show(False))):
            was = view.toPlainText(), view.document().size().height(); self.assertIn("line 214", was[0]); again(); self.assertEqual((view.toPlainText(), view.document().size().height()), was)
        was = c.view.toPlainText(); c.refresh(); self.assertIn("line 214", was); self.assertTrue(was.startswith(c.view.toPlainText()))  # this one keeps more than there is to draw again
        a.quit()
    def test_many_messages(self):
        a = self.a; a.window.go("Text"); h = a.window.history; T = []
        for i in range(260):
            e = {"msg": ChatMessage("", "ALL", f"P{i}", False, f"сообщение {i}"), "result": f"message number {i}", "language": "Russian", "target": "English", "fixed": False, "why": "translated"}
            t = time.perf_counter(); a.read_chat(e); T.append(time.perf_counter() - t)
            if i == 100: h.view.verticalScrollBar().setValue(h.view.verticalScrollBar().maximum() // 2); a.root.update(); top = h.view.verticalScrollBar().value()
            if i == 110: self.assertGreater(h.view.verticalScrollBar().value(), 0); h.view.verticalScrollBar().setValue(0)
        self.assertEqual((len(a.history), len(h.shown)), (200, 200)); text = h.view.plain_text()
        self.assertIn("message number 259\n", text); self.assertIn("message number 60\n", text); self.assertNotIn("message number 59\n", text)
        t = time.perf_counter(); h.refresh(); a.root.update(); print(f"new message: {sorted(T)[130] * 1000:.1f} ms, slowest {max(T) * 1000:.0f}; whole page: {(time.perf_counter() - t) * 1000:.0f} ms"); a.quit()

unittest.main()
