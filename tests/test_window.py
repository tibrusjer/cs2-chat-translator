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
    def test_finding_a_setting(self):
        """By its name, its explanation, or what people call it; Enter leads there and shows which one it is. Every setting in the app can be found."""
        a = A.App(self.log); w = a.window; f = w.finder; errors = []; a.root.report_callback_exception = lambda *e: errors.append(e); a.root.geometry("920x620"); a.root.deiconify(); a.root.update()
        t0 = time.perf_counter(); w.make_all(); t1 = time.perf_counter(); f.text.set("font"); t2 = time.perf_counter(); f.text.set("chat"); t3 = time.perf_counter(); print(f"all pages: {(t1 - t0) * 1000:.0f} ms, search: {(t2 - t1) * 1000:.0f} and {(t3 - t2) * 1000:.0f} ms")
        first = lambda q: (f.text.set(q), (f.found[0][0], f.found[0][3]) if f.found else None)[1]
        for q, title, path in (("font", "Font", ["Overlay", "Look"]), ("hotkey", "Shortcuts", ["Settings"]), ("censor", "Hide slurs and insults", ["Overlay", "Messages"]), ("second monitor", "Chat in its own window", ["Settings", "Chat"]), ("autostart", "Start with CS2", ["Settings"]), ("discord", "Also listen to Discord", ["Voice"]),
                               ("COLOR", "Text colour", ["Overlay", "Colours"]), ("check for updates", None, ["Settings"]), ("mute the last", "Mute the last player", ["Settings", "Shortcuts"]), ("whisper", "Whisper", ["Voice", "Speech model"]), ("obs plugin", "OBS plugin", ["Stream"]), ("train the model", "Send chat and voice transcripts to train the model", ["Settings", "Improve the translations"])):
            got = first(q); self.assertTrue(got, q); self.assertEqual((title and got[0], got[1]), (title, path), q)
        self.assertIsNone(first("qqqq")); self.assertIn("Nothing found. Try another word.", [str(l["text"]) for l in all_of(f.page, "TLabel")]); page = w.pages[w.current]; f.text.set(""); self.assertTrue(page.winfo_manager()); self.assertIsNone(f.page)
        def shown(row, seconds=1.5):
            end = time.time() + seconds
            while time.time() < end and not (row.winfo_ismapped() and f_in(row)): a.root.update(); time.sleep(.005)
            return bool(row.winfo_ismapped() and f_in(row))
        def f_in(row):
            view = row
            while view is not None and not hasattr(view, "reveal"): view = view.master
            box = view.view if view else a.root; top = row.winfo_rooty() - box.winfo_rooty(); return top >= -2 and top + min(row.winfo_height(), 30) <= box.winfo_height() + 2
        every = list(f.places()); self.assertGreater(len(every), 60)
        for title, *_, go, row in every[:-5]:
            f.found, f.at = [(title, "", "", [], go, row)], 0; f.open(); self.assertTrue(shown(row), title)
        f.text.set("retry"); f.entry.event_generate("<Return>") if a.root.focus_get() is f.entry else f.open(); self.assertEqual((w.current, f.text.get(), f.page), ("Settings", "", None)); self.assertTrue(f.bar.winfo_exists())
        f.text.set("chat"); f.mark(-1); self.assertEqual(f.at, len(f.lines) - 1); w.go("Voice"); self.assertEqual((f.text.get(), f.page, w.current), ("", None, "Voice")); a.root.update(); self.assertEqual(errors, []); a.quit()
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
        self.assertEqual((t.label["text"], t.win.state()), (label.tip_text, "normal")); label.event_generate("<Leave>"); self.assertEqual(t.win.state(), "withdrawn")
        a.window.go("Settings"); a.root.update()
        row_label = next(l for l in all_of(a.window.pages["Settings"], "TLabel") if l["text"] == "Keep running when I close the window")
        self.assertFalse(hasattr(row_label, "tip_text"))
        mark = next(l for l in all_of(row_label.master, "TLabel") if l["text"] == "\ue946")
        self.assertTrue(hasattr(mark, "tip_text"))
        mark.event_generate("<Enter>"); end = time.time() + 2
        while time.time() < end and t.win.state() != "normal": a.root.update(); time.sleep(.01)
        self.assertEqual((t.label["text"], t.win.state()), (mark.tip_text, "normal"))
        mark.event_generate("<Leave>"); self.assertEqual(t.win.state(), "withdrawn"); a.quit()
    def test_players_unlisted_and_rows_pruned(self):
        a = A.App(self.log); w = a.window; w.make_all(); w.go("Text"); a.heard(A.ChatMessage("", "CT", "UniquePlayerName", False, "hi"), "Russian")
        w.history.which.set("players"); w.history.refresh(); a.root.update()
        places = list(w.finder.places())
        self.assertTrue(all("UniquePlayerName" not in p[0] and "UniquePlayerName" not in p[2] for p in places))
        dead = ttk.Frame(a.root); a.root.rows.append((dead, "Gone", "", "")); dead.destroy()
        list(w.finder.places()); self.assertNotIn(dead, [r[0] for r in a.root.rows]); a.quit()
    def test_nav_hover_and_focus_colors(self):
        from cs2trans.widgets import CARD, SIDE
        a = A.App(self.log); w = a.window; w.go("Text"); a.root.update()
        voice_b = w.icons["Voice"].master
        voice_b.state(["focus"]); voice_b.event_generate("<FocusIn>"); a.root.update()
        self.assertEqual((w.icons["Voice"]["bg"], w.subs["Voice"]["bg"], w.dots["Voice"]["bg"]), (CARD, CARD, CARD))
        voice_b.state(["!focus"]); voice_b.event_generate("<FocusOut>"); a.root.update()
        self.assertEqual((w.icons["Voice"]["bg"], w.subs["Voice"]["bg"], w.dots["Voice"]["bg"]), (SIDE, SIDE, SIDE))
        stream_b = w.icons["Stream"].master
        w.subs["Stream"].event_generate("<Enter>"); a.root.update()
        self.assertTrue(stream_b.instate(["active"]))
        self.assertEqual((w.icons["Stream"]["bg"], w.subs["Stream"]["bg"], w.dots["Stream"]["bg"]), (CARD, CARD, CARD))
        stream_b.event_generate("<Enter>"); stream_b.event_generate("<Leave>"); w.subs["Stream"].event_generate("<Enter>"); a.root.update()
        self.assertTrue(stream_b.instate(["active"])); self.assertEqual(w.subs["Stream"]["bg"], CARD)
        w.subs["Stream"].event_generate("<Leave>"); a.root.update()
        self.assertFalse(stream_b.instate(["active"])); self.assertEqual(w.subs["Stream"]["bg"], SIDE); a.quit()
    def test_dark_dialog(self):
        from cs2trans.widgets import BACK
        a = A.App(self.log); errors = []; a.root.report_callback_exception = lambda *e: errors.append(e); a.root.update(); seen = {}
        def pick(text=None):
            win = A.messagebox._current
            if not win:
                a.root.after(20, lambda: pick(text)); return
            try:
                seen.update(bg=win["bg"], cards=sum(str(f["style"]) == "Card.TFrame" for f in all_of(win, "TFrame")), default=win.default_button["text"])
                if text is None:
                    win.event_generate("<Return>")
                else:
                    next(b for b in all_of(win, "TButton") if b["text"] == text).invoke()
            finally:
                if win.winfo_exists(): win.destroy()
        msg = "Help?\n\n\u2022 One\n\u2022 Two"
        a.root.after(20, pick)
        self.assertFalse(A.messagebox.askyesno("Title", msg, default="no"))
        self.assertEqual((seen["bg"], seen["cards"], seen["default"]), (BACK, 1, "No"))
        a.root.after(20, lambda: pick("Yes"))
        self.assertTrue(A.messagebox.askyesno("Title", msg, default="no"))
        a.root.after(20, lambda: pick("OK"))
        self.assertEqual(A.messagebox.showinfo("Info", "Saved."), "ok")
        self.assertEqual(errors, []); a.quit()

unittest.main()
