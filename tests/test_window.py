"""The window: every page opens, controls change the settings, tooltips and the searchable drop-down."""
import sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
from PySide6.QtWidgets import QFrame, QLabel, QLineEdit, QPushButton, QSlider, QWidget
from shiboken6 import isValid
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans.widgets import BACK, CARD, SIDE, Switch, Words
from cs2trans.window import PAGES

def all_of(w, cls):
    out = [w] if isinstance(w, cls) else []
    for c in w.children():
        if isinstance(c, QWidget):
            out.extend(all_of(c, cls))
    return out

class WindowTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name)
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.update, "repo", lambda: "a/b"),
                  mock.patch.object(A.update, "check", lambda: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.autostart, "enabled", lambda: False),
                  mock.patch.object(A, "steam_name", lambda: "Steamy"), mock.patch.object(A.App, "ask_share", lambda s: None)): p.start(); self.addCleanup(p.stop)
        self.log = d / "console.log"
        self.errors = []
        old_hook = sys.excepthook; sys.excepthook = lambda *e: self.errors.append(e); self.addCleanup(setattr, sys, "excepthook", old_hook)
    def test_menu_and_text_fit(self):
        a = A.App(self.log); w = a.window
        for name in ("Text", "Voice", "Settings", "Guide", "Stream"):
            w.go(name); a.root.update(); self.assertEqual([n for n, b in w.nav_buttons.items() if b.isChecked()], [name] if name != "Guide" else [])
        for code in ("de", "pl", "pt", "ru", "tr", "en"):
            a.set_app_language(code); w.go("Settings"); end = time.monotonic() + 0.3
            while time.monotonic() < end: a.root.update(); time.sleep(0.01)
            for l in w.subs.values(): self.assertLessEqual(l.fontMetrics().horizontalAdvance(l.text()), l.width(), (code, l.text()))
            cut = [(code, l.text()) for l in all_of(w.pages["Settings"], Words) if l.isVisible() and l.height() < l.heightForWidth(l.width())]; self.assertEqual(cut, [])
        a.quit(); self.assertEqual(self.errors, [])
    def test_pages_and_controls(self):
        a = A.App(self.log); w = a.window
        for name, _ in PAGES: w.go(name); a.root.update()
        for page in w.pages.values():
            for label in all_of(page, QLabel): self.assertNotIn("\n\n\n", label.text())
        self.assertGreater(sum(hasattr(l, "tip_text") for p in w.pages.values() for l in all_of(p, QLabel)), 30)
        w.go("Overlay"); b = next(b for b in all_of(w.appearance.game.parts["messages"], Switch)); b.click(); self.assertFalse(a.settings["only_translated"]); b.click(); self.assertTrue(a.settings["only_translated"])
        s = all_of(w.pages["Overlay"], QSlider); s[3].setValue(30); self.assertEqual(a.settings["seconds"], 30); s[4].setValue(3); self.assertEqual(a.settings["max_lines"], 3)
        e = all_of(w.pages["Settings"], QLineEdit)[0]; self.assertEqual((e.text(), a.settings["ignore_name"], a.settings["show_own"]), ("Steamy", "", True))
        e.setText("Me"); self.assertEqual((a.settings["ignore_name"], a.my_name()), ("Me", "Me"))
        e.setText(""); self.assertEqual(a.my_name(), "Steamy"); w.go("Text"); w.go("Settings"); a.root.update(); self.assertEqual((e.text(), a.settings["ignore_name"]), ("Steamy", ""))
        a.steam_name = "New"; w.sync(); self.assertEqual((e.text(), a.settings["ignore_name"]), ("New", ""))
        w.go("Settings"); f = w.shortcuts; self.assertTrue(f.box.isHidden()); f.head.click(); self.assertFalse(f.box.isHidden()); f.head.click(); self.assertTrue(f.box.isHidden())
        w.go("Text"); self.assertFalse(w.help_card.isHidden()); self.log.write_text(""); a.look_for_log(a.follower.path); self.assertTrue(w.help_card.isHidden())
        p = w.language; p.open(); a.root.update(); p.search.set("germ"); self.assertEqual(p.found[0], "German"); p._take(); self.assertEqual((a.settings["language"], p.win), ("German", None))
        p.open(); p.search.set("qqq"); p._take(); self.assertEqual(a.settings["language"], "German"); p.close(True)
        a.root.update(); self.assertEqual(self.errors, []); a.quit()
    def test_finding_a_setting(self):
        a = A.App(self.log); w = a.window; f = w.finder; a.root.resize(920, 620); a.root.deiconify(); a.root.update()
        t0 = time.perf_counter(); w.make_all(); t1 = time.perf_counter(); f.text.set("font"); t2 = time.perf_counter(); f.text.set("chat"); t3 = time.perf_counter()
        print(f"all pages: {(t1 - t0) * 1000:.0f} ms, search: {(t2 - t1) * 1000:.0f} and {(t3 - t2) * 1000:.0f} ms")
        first = lambda q: (f.text.set(q), (f.found[0][0], f.found[0][3]) if f.found else None)[1]
        for q, title, path in (("font", "Font", ["Overlay", "Look"]), ("hotkey", "Shortcuts", ["Settings"]), ("censor", "Hide slurs and insults", ["Overlay", "Messages"]), ("second monitor", "Chat in its own window", ["Settings", "Chat"]), ("autostart", "Start with CS2", ["Settings"]), ("discord", "Also listen to Discord", ["Voice"]),
                               ("COLOR", "Text colour", ["Overlay", "Colours"]), ("check for updates", None, ["Settings"]), ("mute the last", "Mute the last player", ["Settings", "Shortcuts"]), ("whisper", "Whisper", ["Voice", "Speech model"]), ("obs plugin", "OBS plugin", ["Stream"]), ("train the model", "Send chat and voice transcripts to train the model", ["Settings", "Improve the translations"])):
            got = first(q); self.assertTrue(got, q); self.assertEqual((title and got[0], got[1]), (title, path), q)
        self.assertIsNone(first("qqqq")); self.assertIn("Nothing found. Try another word.", [l.text() for l in all_of(f.page, QLabel)])
        page = w.pages[w.current]; f.text.set(""); self.assertFalse(page.isHidden()); self.assertIsNone(f.page)
        def shown(row, seconds=1.5):
            end = time.time() + seconds
            while time.time() < end and not (row.isVisible() and f_in(row)): a.root.update(); time.sleep(.005)
            return bool(row.isVisible() and f_in(row))
        def f_in(row):
            view = row
            while view is not None and not hasattr(view, "reveal"): view = view.parentWidget()
            box = view.viewport() if view else a.root
            top = row.mapTo(box, row.rect().topLeft()).y()
            return top >= -2 and top + min(row.height(), 30) <= box.height() + 2
        every = list(f.places()); self.assertGreater(len(every), 60)
        for title, *_, go, row in every[:-5]:
            f.found, f.at = [(title, "", "", [], go, row)], 0; f.open(); self.assertTrue(shown(row), title)
        f.text.set("retry"); f.open(); self.assertEqual((w.current, f.text.get(), f.page), ("Settings", "", None)); self.assertTrue(f.bar is not None and isValid(f.bar))
        f.text.set("chat"); f.mark(-1); self.assertEqual(f.at, len(f.lines) - 1); w.go("Voice"); self.assertEqual((f.text.get(), f.page, w.current), ("", None, "Voice")); a.root.update(); self.assertEqual(self.errors, []); a.quit()
    def test_opened_section_comes_into_view(self):
        a = A.App(self.log); w = a.window; w.go("Settings"); a.root.resize(920, 620); a.root.deiconify()
        def wait(s=.35):
            end = time.time() + s
            while time.time() < end: a.root.update(); time.sleep(.005)
        wait(.2); page = next(x for x in w.pages["Settings"].children() if hasattr(x, "reveal"))
        heads = [b for b in all_of(w.pages["Settings"], QPushButton) if b.property("kind") == "fold"]
        for head in heads:
            head.click(); wait(.3); part = head.parentWidget()
            top = part.mapTo(page.viewport(), part.rect().topLeft()).y(); room = page.viewport().height()
            self.assertGreaterEqual(top, -2, head.text())
            self.assertTrue(top + part.height() <= room + 2 or top <= 2, (head.text(), top, part.height(), room))
        before = page.verticalScrollBar().value(); heads[-1].click(); wait(.15); self.assertLessEqual(page.verticalScrollBar().value(), before); self.assertEqual(self.errors, []); a.quit()
    def test_started_with_game_builds_nothing(self):
        with mock.patch.object(A.autostart, "game_running", lambda: True):
            a = A.App(self.log, True); a.root.update(); self.assertEqual((a.window.current, a.root.state()), (None, "withdrawn"))
            a.shown(A.ChatMessage("", "T", "X", False, "x"), "y", "Polish"); a.heard(A.ChatMessage("", "T", "X", False, "x"), "Polish"); a.set_muted("X", True)
            a.show(); self.assertEqual((a.window.current, a.root.state()), ("Guide", "normal")); a.quit()
    def test_tooltip(self):
        a = A.App(self.log); tip = a.root.tip; tip._soon("More information"); end = time.time() + 2
        while time.time() < end and not (tip.win and tip.win.isVisible()): a.root.update(); time.sleep(.01)
        self.assertEqual((tip.label.text(), tip.win.isVisible()), ("More information", True)); tip.hide(); self.assertFalse(tip.win.isVisible())
        a.window.go("Text"); a.root.update(); label = next(l for l in all_of(a.window.pages["Text"], QLabel) if l.text() == "Translate to")
        tip._soon(label.tip_text, 10); end = time.time() + 1
        while time.time() < end and not tip.win.isVisible(): a.root.update(); time.sleep(.01)
        self.assertEqual((tip.label.text(), tip.win.isVisible()), (label.tip_text, True)); tip.hide()
        a.window.go("Settings"); a.root.update()
        row_label = next(l for l in all_of(a.window.pages["Settings"], QLabel) if l.text() == "Keep running when I close the window")
        self.assertFalse(hasattr(row_label, "tip_text"))
        mark = next(l for l in all_of(row_label.parentWidget(), QLabel) if l.text() == "\ue946")
        self.assertTrue(hasattr(mark, "tip_text")); a.quit()
    def test_players_unlisted_and_rows_pruned(self):
        a = A.App(self.log); w = a.window; w.make_all(); w.go("Text"); a.heard(A.ChatMessage("", "CT", "UniquePlayerName", False, "hi"), "Russian")
        w.history.which.set("players"); w.history.refresh(); a.root.update()
        places = list(w.finder.places())
        self.assertTrue(all("UniquePlayerName" not in p[0] and "UniquePlayerName" not in p[2] for p in places))
        from PySide6.QtCore import QCoreApplication, QEvent
        dead = QFrame(a.root); a.root.rows.append((dead, "Gone", "", "")); dead.deleteLater(); QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        list(w.finder.places()); self.assertNotIn(dead, [r[0] for r in a.root.rows if isValid(r[0])]); a.quit()
    def test_nav_hover_and_focus_colors(self):
        from PySide6.QtCore import Qt
        a = A.App(self.log); w = a.window; w.go("Text"); a.root.update()
        for name in ("Voice", "Overlay", "Stream"):
            b = w.nav_buttons[name]
            self.assertTrue(b.icon_label.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
            self.assertTrue(b.sub_label.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
            self.assertTrue(b.dot_label.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
        a.quit()
    def test_wheel_does_not_change_a_setting(self):
        from PySide6.QtCore import QPoint, QPointF, Qt
        from PySide6.QtGui import QWheelEvent
        from PySide6.QtWidgets import QApplication
        a = A.App(self.log); w = a.window; before = dict(a.settings["style"]), a.settings["seconds"]
        for name in ("Overlay", "Stream"):
            w.go(name); a.root.update(); sliders = all_of(w.pages[name], QSlider); self.assertTrue(sliders)
            for s in sliders:
                at, was = QPointF(5, 5), s.value()
                QApplication.sendEvent(s, QWheelEvent(at, s.mapToGlobal(at), QPoint(), QPoint(0, -120), Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)); self.assertEqual(s.value(), was)
        self.assertEqual((dict(a.settings["style"]), a.settings["seconds"]), before); a.quit(); self.assertEqual(self.errors, [])
    def test_dialog_on_the_screen_of_the_window(self):
        from PySide6.QtCore import QRect
        from cs2trans import dialogs
        a = A.App(self.log); a.root.move(2860, 100); a.root.update(); asked = []
        class Screen:
            def __init__(self, *r): self.r = QRect(*r)
            def availableGeometry(self): return self.r
        first, second = Screen(0, 0, 2560, 1440), Screen(2560, 0, 1920, 1080)
        class App(dialogs.QApplication):
            @staticmethod
            def screenAt(point): asked.append(point); return second if point.x() >= 2560 else first
        with mock.patch.object(dialogs, "QApplication", App): d = dialogs._DarkDialog("info", "x", "hello", [("OK", "ok", True)], 0, "ok", a.root)
        self.assertTrue(asked); self.assertGreaterEqual(d.x(), 2560); d.deleteLater(); a.quit()
    def test_dark_dialog(self):
        a = A.App(self.log); a.root.update(); seen = {}
        def pick(text=None):
            win = A.messagebox._current
            if not win:
                a.root.after(20, lambda: pick(text)); return
            seen.update(obj=win.objectName(), cards=sum(f.objectName() == "Card" for f in all_of(win, QFrame)), default=win.default_button.text())
            if text is None:
                win.default_button.click()
            else:
                next(b for b in all_of(win, QPushButton) if b.text() == text).click()
        msg = "Help?\n\n\u2022 One\n\u2022 Two"
        a.root.after(20, pick)
        self.assertFalse(A.messagebox.askyesno("Title", msg, default="no"))
        self.assertEqual((seen["obj"], seen["cards"], seen["default"]), ("DarkDialog", 1, "No"))
        a.root.after(20, lambda: pick("Yes"))
        self.assertTrue(A.messagebox.askyesno("Title", msg, default="no"))
        a.root.after(20, lambda: pick("OK"))
        self.assertEqual(A.messagebox.showinfo("Info", "Saved."), "ok")
        self.assertEqual(self.errors, []); a.quit()

unittest.main()
