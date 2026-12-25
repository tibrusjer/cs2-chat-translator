"""Replies, tray, starting with the game, language labels and muting."""
import subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import autostart
from cs2trans.chatlog import ChatMessage

def texts(w):
    out = [w.text()] if isinstance(w, (QLabel, QAbstractButton)) and w.text() else []
    for c in w.children():
        if isinstance(c, QWidget): out.extend(texts(c))
    return out

class AppTest(unittest.TestCase):
    def test_whole_app(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.multiple(A, SETTINGS_FILE=Path(d) / "s.json", UNKNOWN_FILE=Path(d) / "u.csv"), \
             mock.patch.object(A.autostart, "enabled", lambda: False), mock.patch.object(A.obs, "installed", lambda: False):
            log = Path(d) / "console.log"; log.write_text("")
            a = A.App(log)
            def until(check, seconds=40):
                end = time.time() + seconds
                while time.time() < end:
                    a.root.update()
                    if check(): return
                    time.sleep(0.02)
                self.fail(f"timed out; overlay: {a.overlay.message_texts()}")
            until(lambda: a.status.get().startswith("Ready"))
            until(lambda: a.tray and a.tray.ready)
            say = lambda n, t: a.incoming.put(ChatMessage("", "ALL", n, False, t))
            shown = lambda: " | ".join(a.overlay.message_texts())
            say("Ivan", "сзади тебя"); until(lambda: "(Russian):" in shown())
            say("Jan", "dziękuję bardzo"); until(lambda: "(Polish):" in shown())
            self.assertEqual(a.last_language, "Polish")
            before = A.clipboard_get()
            a.reply.open(); self.assertEqual(a.reply.language.get(), "Polish")
            a.reply.language.set("Russian"); a.reply.text.set("thanks"); a.reply._submit()
            until(lambda: "Copied:" in shown())
            self.assertRegex(A.clipboard_get(), "[а-я]"); self.assertEqual(a.reply.win.state(), "withdrawn")
            A.clipboard_set(before)
            a.mute_last(); self.assertNotIn("Jan (", shown().replace("[ALL] ", "")); self.assertIn("Muted Jan", shown())
            say("Jan", "nie wiem co robić"); say("Ivan", "спасибо большое"); until(lambda: "спасибо большое" in shown())
            self.assertNotIn("robić", shown()); self.assertEqual(A.load_settings()["muted"], ["Jan"])
            a.window.go("Text"); h = a.window.history; h.which.set("players"); h.refresh()
            self.assertIn("Jan", texts(h.player_area)); self.assertIn("Muted", texts(h.player_area))
            a.set_muted("Jan", False); self.assertNotIn("Muted", texts(h.player_area))
            say("Jan", "nie wiem co robić"); until(lambda: "robić" in shown())
            self.assertFalse(a.settings["to_tray"])
            a.settings["to_tray"] = True; a.settings["tray_explained"] = True; a.close(); self.assertEqual(a.root.state(), "withdrawn")
            self.assertTrue(A.show_running_app()); until(lambda: a.root.state() == "normal", 5)
            with mock.patch.object(A.autostart, "game_running", lambda: False): a.follow_game()
            self.assertTrue(a.closing); self.assertFalse(a.tray.ready)

    def test_close_quits_by_default(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(A, "SETTINGS_FILE", Path(d) / "s.json"):
            s = A.load_settings()
            self.assertFalse(s["to_tray"])
            m = mock.Mock(settings=s, tray=mock.Mock(ready=True))
            A.App.close(m)
            m.quit.assert_called_once()

class Autostart(unittest.TestCase):
    def test_sees_running_programs(self):
        self.assertTrue(autostart.game_running(Path(sys._base_executable).name.lower())); self.assertFalse(autostart.game_running("no-such.exe"))
    def test_watcher_starts_app_once_per_game(self):
        game, on, starts = iter([False, True, True, False, True]), iter([True] * 5 + [False]), []
        with mock.patch.multiple(autostart, WATCHER="CS2ChatTranslatorTestWatcher", STOP="CS2ChatTranslatorTestStop", game_running=lambda: next(game), enabled=lambda: next(on)):
            autostart.watch(lambda: starts.append(1), pause=0)
        self.assertEqual(len(starts), 2)
    def test_switch_on_and_off(self):
        with mock.patch.multiple(autostart, VALUE="CS2ChatTranslatorTest", WATCHER="CS2ChatTranslatorTestWatcher", STOP="CS2ChatTranslatorTestStop"), mock.patch.object(autostart, "launch") as go:
            try:
                autostart.set_enabled(True); self.assertTrue(autostart.enabled()); go.assert_called_once_with("--wait")
            finally: autostart.set_enabled(False)
            self.assertFalse(autostart.enabled())
    def test_watcher_command_runs(self):
        if autostart.enabled(): self.skipTest("in use")
        r = subprocess.run([sys.executable, autostart.START[1], "--wait"], cwd="C:/", capture_output=True, text=True, timeout=20)
        self.assertEqual((r.returncode, r.stderr), (0, ""))

unittest.main()
