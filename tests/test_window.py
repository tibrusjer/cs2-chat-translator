"""The window: every page opens, controls change the settings, tooltips and the searchable drop-down."""
import sys, tempfile, time, unittest
from pathlib import Path
from tkinter import ttk
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans.window import PAGES

def all_of(w, kind): return ([w] if w.winfo_class() == kind else []) + [x for c in w.winfo_children() for x in all_of(c, kind)]

class WindowTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name)
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.update, "repo", lambda: "a/b"),
                  mock.patch.object(A.update, "check", lambda: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.autostart, "enabled", lambda: False),
                  mock.patch.object(A, "steam_name", lambda: "Steamy"), mock.patch.object(A.App, "ask_share", lambda s: None)): p.start(); self.addCleanup(p.stop)
        self.log = d / "console.log"
    def test_pages_and_controls(self):
        a = A.App(self.log); w = a.window; errors = []; a.root.report_callback_exception = lambda *e: errors.append(e)
        for name, _ in PAGES: w.go(name); a.root.update()
        for page in w.pages.values():
            for label in all_of(page, "TLabel"): self.assertNotIn("\n\n\n", str(label["text"]))
        self.assertGreater(sum(hasattr(l, "tip_text") for p in w.pages.values() for l in all_of(p, "TLabel")), 30)
        w.go("Overlay"); b = next(b for b in all_of(w.pages["Overlay"], "TCheckbutton") if hasattr(b, "variable")); b.invoke(); self.assertFalse(a.settings["only_translated"]); b.invoke(); self.assertTrue(a.settings["only_translated"])
        s = all_of(w.pages["Overlay"], "TScale"); s[2].set(30); self.assertEqual(a.settings["seconds"], 30); s[3].set(3); self.assertEqual(a.settings["max_lines"], 3)
        e = all_of(w.pages["Settings"], "TEntry")[0]; self.assertEqual((e.get(), a.settings["ignore_name"], a.settings["show_own"]), ("Steamy", "", True)); e.delete(0, "end"); e.insert(0, "Me"); self.assertEqual((a.settings["ignore_name"], a.my_name()), ("Me", "Me"))
        e.delete(0, "end"); self.assertEqual(a.my_name(), "Steamy"); w.go("Text"); w.go("Settings"); a.root.update(); self.assertEqual((e.get(), a.settings["ignore_name"]), ("Steamy", "")); a.steam_name = "New"; w.sync(); self.assertEqual((e.get(), a.settings["ignore_name"]), ("New", ""))
        # set-up help goes away once the log is there
        w.go("Settings"); f = w.shortcuts; self.assertFalse(f.box.winfo_manager()); f.head.invoke(); self.assertTrue(f.box.winfo_manager()); f.head.invoke(); self.assertFalse(f.box.winfo_manager())
        w.go("Text"); self.assertTrue(w.help_card.winfo_manager()); self.log.write_text(""); a.look_for_log(a.follower.path); self.assertFalse(w.help_card.winfo_manager())
        # drop-down: search, arrows, Esc
        p = w.language; p.open(); a.root.update(); p.search.set("germ"); self.assertEqual(p.found[0], "German"); p._take(); self.assertEqual((a.settings["language"], p.win), ("German", None))
        p.open(); p.search.set("qqq"); p._take(); self.assertEqual(a.settings["language"], "German"); p.close(True)
        a.root.update(); self.assertEqual(errors, []); a.quit()
    def test_opened_section_comes_into_view(self):
        a = A.App(self.log); w = a.window; w.go("Settings"); a.root.geometry("920x620"); a.root.deiconify(); errors = []; a.root.report_callback_exception = lambda *e: errors.append(e)
        def wait(s=.6):
            end = time.time() + s
            while time.time() < end: a.root.update(); time.sleep(.005)
        wait(.3); page = next(x for x in w.pages["Settings"].winfo_children() if hasattr(x, "reveal"))
        for head in [b for b in all_of(w.pages["Settings"], "TButton") if str(b["style"]) == "Fold.TButton"]:
            head.invoke(); wait(); part = head.master; top = part.winfo_rooty() - page.view.winfo_rooty(); room = page.view.winfo_height()
            self.assertGreaterEqual(top, 0, head["text"]); self.assertLessEqual(min(top + part.winfo_height(), room), room)
            self.assertTrue(top + part.winfo_height() <= room or top <= 2, (head["text"], top, part.winfo_height(), room))
        before = page.view.canvasy(0); head.invoke(); wait(.2); self.assertLessEqual(page.view.canvasy(0), before); self.assertEqual(errors, []); a.quit()  # closing does not jump down
    def test_started_with_game_builds_nothing(self):
        with mock.patch.object(A.autostart, "game_running", lambda: True):
            a = A.App(self.log, True); a.root.update(); self.assertEqual((a.window.current, a.root.state()), (None, "withdrawn"))
            a.shown(A.ChatMessage("", "T", "X", False, "x"), "y", "Polish"); a.heard(A.ChatMessage("", "T", "X", False, "x"), "Polish"); a.set_muted("X", True)
            a.show(); self.assertEqual((a.window.current, a.root.state()), ("Guide", "normal")); a.quit()
    def test_tooltip(self):
        a = A.App(self.log); t = a.root.tip; t._soon("More information"); end = time.time() + 2
        while time.time() < end and not (t.win and t.win.state() == "normal"): a.root.update(); time.sleep(.01)
        self.assertEqual((t.label["text"], t.win.state()), ("More information", "normal")); t.hide(); self.assertEqual(t.win.state(), "withdrawn")
        a.window.go("Text"); a.root.update(); label = next(l for l in all_of(a.window.pages["Text"], "TLabel") if l["text"] == "Translate to"); label.event_generate("<Enter>"); end = time.time() + 2
        while time.time() < end and t.win.state() != "normal": a.root.update(); time.sleep(.01)
        self.assertEqual((t.label["text"], t.win.state()), (label.tip_text, "normal")); label.event_generate("<Leave>"); self.assertEqual(t.win.state(), "withdrawn"); a.quit()

unittest.main()
