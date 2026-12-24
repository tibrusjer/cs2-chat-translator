"""The first start, quick replies, and slang in languages other than English."""
import json, re, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import cs2trans.app as A
from cs2trans import lang, said
from cs2trans.reply import QUICK, Phrasebook
from cs2trans.translator import SLANG_DIR, RussianSlang, Slang, Translator, in_english

class StartTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = d = Path(t.name); self.log = d / "console.log"
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.update, "check", lambda: None), mock.patch.object(A.App, "load_model", lambda s: A.threading.Event().wait()),
                  mock.patch.object(A.autostart, "enabled", lambda: False), mock.patch.object(A.App, "ask_share", lambda s: None)): p.start(); self.addCleanup(p.stop)
        self.addCleanup(lang.use, "en")
    def test_chat_language(self):
        for own, chat, answer in (("ru", "Russian", "English"), ("de", "German", "Russian"), ("en", "English", "Russian")):
            with mock.patch.object(lang, "windows", lambda: own): s = A.load_settings(); self.assertEqual((s["language"], s["reply_language"], s["guide_done"]), (chat, answer, False))
        (self.d / "s.json").write_text('{"language": "English"}')  # from an earlier version: nothing changes
        with mock.patch.object(lang, "windows", lambda: "ru"): s = A.load_settings(); self.assertEqual((s["language"], s["guide_done"], s["quick"]), ("English", True, None))
        (self.d / "s.json").write_text('{"quick": "x"}'); self.assertIsNone(A.load_settings()["quick"]); (self.d / "s.json").write_text(json.dumps({"quick": ["a"] * 20})); self.assertEqual(len(A.load_settings()["quick"]), 8)
    def test_settings_file(self):
        """Made by the app at the first start, and left alone by later ones."""
        a = A.App(self.log); a.quit(); f = self.d / "s.json"; self.assertFalse(json.loads(f.read_text("utf-8"))["guide_done"])
        f.write_text('{"seconds": 17, "from_a_later_version": 1}'); before = f.read_bytes(); a = A.App(self.log); self.assertEqual(a.settings["seconds"], 17); self.assertEqual(f.read_bytes(), before); a.quit()
    def test_guide(self):
        a = A.App(self.log); w = a.window; errors = []; a.root.report_callback_exception = lambda *e: errors.append(e); a.root.update(); self.assertEqual(w.current, "Guide")
        self.assertTrue(w.guide_log.winfo_manager()); self.assertEqual(str(w.guide_test["state"]), "disabled")
        a.model_is("missing"); self.assertTrue(w.guide_model.winfo_manager()); a.model_is("downloading", "5%"); self.assertEqual(w.guide_model["text"], "Stop"); a.model_is(""); self.assertFalse(w.guide_model.winfo_manager())
        self.log.write_text(""); a.look_for_log(a.follower.path); self.assertFalse(w.guide_log.winfo_manager()); a.say("Ready - waiting for chat"); self.assertEqual(str(w.guide_test["state"]), "normal")
        p = w.guide_language; p.open(); a.root.update(); p.search.set("germ"); p._take(); self.assertEqual(a.settings["language"], "German"); w.guide_test.invoke(); self.assertEqual(a.incoming.qsize(), 2)
        asked = []; a.ask_share = lambda: asked.append(1); a.sharer.url = "http://127.0.0.1:9"; a.ask_share_once(); self.assertEqual(asked, [1]); a.settings["share_asked"] = True; a.ask_share_once(); self.assertEqual(asked, [1])
        w.guide_finish.invoke(); self.assertEqual(w.current, "Text"); self.assertTrue(json.loads((self.d / "s.json").read_text("utf-8"))["guide_done"]); self.assertIn("German", w.language["text"])
        a.set("language", "Russian"); self.assertEqual(a.settings["reply_language"], "English"); a.set("language", "English"); self.assertEqual(a.settings["reply_language"], "Russian")
        w.go("Guide"); a.set("language", "Polish"); w.go("Text"); self.assertIn("Polish", w.language["text"]); a.root.update(); self.assertEqual(errors, []); a.quit()
        b = A.App(self.log); self.assertEqual(b.window.current, "Text"); b.quit()
    def test_guide_sets_up_everything(self):
        with mock.patch.object(A, "steam_name", lambda: "Steamy"), mock.patch.object(A.App, "set_autostart", lambda s, on: on):
            a = A.App(self.log); w = a.window; a.root.update(); self.assertEqual(w.guide_name.get(), "Steamy"); opened = []
            with mock.patch("cs2trans.window.os.startfile", opened.append): w.guide_log.invoke()
            self.assertEqual((opened, a.root.clipboard_get()), (["steam://gameproperties/730"], "-condebug")); w.guide_move.invoke(); self.assertTrue(a.overlay.moving); w.guide_move.invoke(); self.assertTrue(a.overlay.moving); a.overlay.toggle_move(); a.quit()
    def test_tray_switches(self):
        """What the menu next to the clock shows and does. It never leads into a question behind the game: the window opens first."""
        from cs2trans.tray import look
        ticks, usable = 8, 1; there = []; asked = []
        with mock.patch.object(A.voice, "missing", lambda name: [] if name in there else [1]), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.messagebox, "askyesno", lambda *x, **k: asked.append(a.root.state()) or True):
            a = A.App(self.log); a.voice.set = lambda *x: None; a.settings["guide_done"] = True; m = {i[0]: i for i in a.menu() if i}; a.root.update(); self.assertEqual([i and i[0] for i in a.menu()], ["Open", "Reply\u2026", None, "Switched on", "Show the overlay", "Translate voice chat", "Only gather data", None, "Quit"])
            state = lambda: tuple(look(m[n]) for n in ("Show the overlay", "Translate voice chat", "Only gather data")); self.assertEqual((look(None), look(m["Quit"]), state()), (0x800, 0, (ticks, 0, 0)))
            def click(n):
                m[n][1](); end = time.time() + .1
                while time.time() < end: a.root.update()
            click("Show the overlay"); self.assertEqual(state(), (0, 0, 0)); click("Show the overlay"); self.assertEqual(state(), (ticks, 0, 0))
            a.root.withdraw(); click("Translate voice chat"); self.assertEqual((a.settings["voice"], a.window.current, a.root.state()), (False, "Voice", "normal"))  # nothing downloaded yet
            there.append(a.settings["voice_model"]); a.root.withdraw(); click("Translate voice chat"); self.assertEqual((state(), asked), ((ticks, ticks, 0), ["normal"])); click("Translate voice chat"); a.root.withdraw(); click("Translate voice chat"); self.assertEqual((state()[1], len(asked), a.root.state()), (ticks, 1, "withdrawn"))
            click("Only gather data"); self.assertEqual((state(), len(asked), a.settings["train"]), ((usable, ticks, ticks), 2, True)); a.root.withdraw(); click("Only gather data"); click("Only gather data"); self.assertEqual((state()[2], len(asked), a.root.state()), (ticks, 2, "withdrawn"))
            on = lambda: look(m["Switched on"]); self.assertEqual(on(), ticks); click("Switched on"); self.assertEqual((on(), state()[0], state()[2], A.load_settings()["on"]), (0, usable, 0, False)); click("Only gather data"); self.assertEqual((on(), state()[2]), (ticks, ticks)); a.quit()
    def test_quick_replies(self):
        a = A.App(self.log); w = a.window; r = a.reply; sent = []; r.send = lambda *x: sent.append(x)
        self.assertEqual(a.quick(), QUICK); r.open(); a.root.update(); self.assertEqual([b["text"][:2] for b in r.ready.winfo_children()], [f"F{n}" for n in range(1, 9)]); r.entry.focus_force(); a.root.update()
        r._quick(0); self.assertEqual(sent[-1][0], "nice try"); r.done("x"); self.assertEqual(r.win.state(), "withdrawn")
        w.go("Settings"); self.assertFalse(w.reset_quick.winfo_manager()); w.quick[1].set("hold B, I flank"); self.assertEqual(a.settings["quick"][:2], ["nice try", "hold B, I flank"]); self.assertTrue(w.reset_quick.winfo_manager())
        for v in w.quick[2:]: v.set("")
        r.open(); a.root.update(); self.assertEqual(len(r.ready.winfo_children()), 2); before = len(sent); r._quick(5); self.assertEqual(len(sent), before); r._quick(1); self.assertEqual(sent[-1][0], "hold B, I flank"); r.close()
        w.reset_quick.invoke(); self.assertEqual((a.settings["quick"], w.quick[1].get()), (None, "well played"))
        a.set("language", "Russian"); w.sync(); self.assertEqual(w.quick[0].get(), "хорошая попытка"); self.assertIsNone(a.settings["quick"]); self.assertEqual(a.quick()[4], "раш Б"); a.quit()
        for book in said.load().values(): self.assertTrue(all(book.say("rush {p}" if q == "rush B" else q, {"p": "B"}) for q in QUICK))

class SaidTest(unittest.TestCase):
    def setUp(self):
        self.books = said.load(); self.packs = {c: p for p in [RussianSlang(), *(Slang(f) for f in SLANG_DIR.glob("*.json") if f.name != "russian.json")] for c in p.codes}
        t = self.t = Translator.__new__(Translator); t.said, t.packs, t.phrasebooks, t.target = self.books, self.packs, {}, "English"; t._model = lambda text, src, dst: f"<{text}>"
    def test_files(self):
        self.assertEqual(set(self.books), {"deu_Latn", "pol_Latn", "por_Latn", "rus_Cyrl", "tur_Latn"}); known = {v.lower() for p in self.packs.values() for v in p.source.values()}; first = self.books["deu_Latn"]
        slots = lambda s: {"p" if x in ("at", "to") else x for x in re.findall(r"\{(\w+)\}", s)}
        for b in self.books.values():
            self.assertEqual(set(b.phrases), set(first.phrases)); self.assertLessEqual(set(b.phrases), known); self.assertEqual(set(b.places), set(first.places))
            for k, v in b.phrases.items(): self.assertEqual(slots(k), slots(v), k)
        self.assertLessEqual({e for p in self.packs.values() for e in p.slots["p"].values()}, set(first.places))
    def test_reading(self):
        for text, src, dst, want in (("arkanda", "tur_Latn", "rus_Cyrl", "сзади тебя"), ("скинь авп", "rus_Cyrl", "deu_Latn", "drop mir eine AWP"), ("он на миде", "rus_Cyrl", "pol_Latn", "jest na midzie"), ("zostało 2", "pol_Latn", "rus_Cyrl", "осталось 2"),
                                     ("двое на а, один лоу", "rus_Cyrl", "tur_Latn", "A'da 2 kişi, 1 kişinin canı az"), ("идем на б", "rus_Cyrl", "eng_Latn", "let's go B"), ("идем на б", "rus_Cyrl", "nob_Latn", "<let's go B>")):
            self.assertEqual(self.t._say(self.packs[src].meanings(text), dst), want)
        self.assertEqual(self.t._say([("thanks", {}), ("not in the file", {})], "rus_Cyrl"), "спасибо, <not in the file>")
    def test_replying(self):
        for own, text, to, want in (("English", "nice try", "Russian", "хорошая попытка"), ("English", "2 at mid", "Polish", "2 na midzie"), ("English", "drop me an awp please", "Russian", "скинь АВП пожалуйста"), ("Russian", "сзади тебя", "Polish", "za tobą"), ("Russian", "хорошая попытка", "German", "guter Versuch"),
                                    ("Polish", "dobra próba", "English", "nice try"), ("Norwegian", "nice try", "Turkish", "iyi denemeydi"), ("Norwegian", "hei på deg", "Turkish", "<hei på deg>"), ("Russian", "сзади тебя", "Estonian", "<behind you>"), ("English", "behind you", "Norwegian", "bak deg"), ("English", "relax", "Russian", "расслабься"), ("English", "gg", "Russian", "gg")):
            self.t.target = own; self.assertEqual(self.t.reply(text, to), want, (own, text, to))

if __name__ == "__main__": unittest.main()
