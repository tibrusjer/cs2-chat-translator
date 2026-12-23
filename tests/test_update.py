"""The update check and download, against a local stand-in for GitHub; and closing a running copy for the installer."""
import hashlib, http.server, json, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import autostart, update

FILE = b"MZ pretend installer" * 50000

class GitHub(http.server.BaseHTTPRequestHandler):
    release = {}
    def log_message(self, *_): pass
    def do_GET(self):
        body = FILE if self.path.endswith(".exe") else json.dumps(self.release).encode() if self.path == "/repos/a/b/releases/latest" else None
        self.send_response(200 if body else 404); self.end_headers(); self.wfile.write(body or b"")

class Update(unittest.TestCase):
    def setUp(self):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub); threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown); self.url = f"http://127.0.0.1:{s.server_port}"
        for p in (mock.patch.object(update, "API", self.url), mock.patch.object(update, "repo", lambda: "a/b")): p.start(); self.addCleanup(p.stop)
        self.offer("v1.10")
    def offer(self, tag, name="CS2-Chat-Translator-Setup-1.10.exe", sha=hashlib.sha256(FILE).hexdigest()):
        GitHub.release = {"tag_name": tag, "html_url": "page", "assets": [{"name": name, "digest": "sha256:" + sha, "size": len(FILE), "browser_download_url": self.url + "/x.exe"}]}
    def test_versions(self):
        with mock.patch.object(update, "__version__", "1.9"):
            self.assertEqual(update.check()["version"], "1.10")
            for tag in ("v1.9", "1.9.0", "v1.8", "nightly"): self.offer(tag); self.assertIsNone(update.check(), tag)
            self.offer("v2.0", name="other.zip"); self.assertIsNone(update.check())
        with mock.patch.object(update, "repo", lambda: ""): self.assertIsNone(update.check())
    def test_damaged_file_is_refused(self):
        self.assertEqual(update.download(update.check()).read_bytes(), FILE)
        self.offer("v2.0", sha="0" * 64); self.assertRaises(OSError, update.download, update.check())
    def test_button(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.multiple(A, SETTINGS_FILE=Path(d) / "s.json", UNKNOWN_FILE=Path(d) / "u.csv", SHARE_FILE=Path(d) / "w.json", INSTALLED=True,
                Translator=mock.Mock(side_effect=RuntimeError("no"))), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), \
             mock.patch.object(A.autostart, "game_running", lambda: False), mock.patch.object(update, "install") as install:
            a = A.App(Path(d) / "x.log"); a.window.go("Chat")
            def until(f):
                end = time.time() + 10
                while not f():
                    self.assertLess(time.time(), end); a.root.update(); time.sleep(.01)
            until(lambda: a.new_version and "1.10" in str(a.window.update_button["text"])); a.get_update(); until(lambda: install.called)
            self.assertEqual(install.call_args[0][0].read_bytes(), FILE); a.quit()

class CheckNow(Update):
    test_versions = test_damaged_file_is_refused = test_button = None
    def test_check_now(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.multiple(A, SETTINGS_FILE=Path(d) / "s.json", UNKNOWN_FILE=Path(d) / "u.csv", SHARE_FILE=Path(d) / "w.json", INSTALLED=True,
                Translator=mock.Mock(side_effect=RuntimeError("no"))), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), \
             mock.patch.object(A.App, "look_for_update", lambda s: None), mock.patch.object(A.App, "get_update") as get:
            a = A.App(Path(d) / "x.log"); a.settings["check_updates"] = False; a.window.go("Settings"); b = a.window.check_button
            words = lambda w: ([str(w["text"])] if w.winfo_class() == "TLabel" and w.winfo_manager() else []) + [t for c in w.winfo_children() for t in words(c)]
            def click(expect):
                b.invoke(); self.assertEqual((b["text"], str(b["state"])), ("Checking…", "disabled")); b.invoke(); end = time.time() + 10
                while b["text"] == "Checking…": self.assertLess(time.time(), end); a.root.update(); time.sleep(.01)
                self.assertTrue(any(expect in t for t in words(a.window.pages["Settings"])), expect)
            self.assertEqual(b["text"], "Check for updates")
            with mock.patch.object(update, "API", "http://127.0.0.1:9"): click("Could not reach GitHub")
            self.offer("v0.1"); click("newest version"); self.assertEqual(b["text"], "Check for updates")
            self.offer("v99.0"); click("99.0 is available"); self.assertEqual(b["text"], "Update to 99.0"); b.invoke(); get.assert_called_once(); a.quit()

class Quit(unittest.TestCase):
    def test_installer_can_close_the_watcher(self):
        with mock.patch.multiple(autostart, NAME="CS2TestQuit", WATCHER="CS2TestQuitWatcher", STOP="CS2TestQuitStop", enabled=lambda: True, game_running=lambda: False), mock.patch("cs2trans.tray.quit_running_app") as close:  # or it closes the app window of a test running alongside
            t = threading.Thread(target=autostart.watch, daemon=True); t.start(); time.sleep(.3); self.assertTrue(autostart._exists("CS2TestQuitWatcher"))
            with mock.patch.object(autostart, "launch") as go: autostart.ensure_watcher(); go.assert_not_called()  # one is enough
            autostart.stop_watcher(); t.join(2); self.assertFalse(t.is_alive()); self.assertFalse(autostart._exists("CS2TestQuitWatcher"))
            with mock.patch.object(autostart, "launch") as go: autostart.ensure_watcher(); go.assert_called_once_with("--wait")
            t = threading.Thread(target=autostart.watch, daemon=True); t.start(); time.sleep(.3)
            app = autostart.k32.CreateMutexW(None, False, "CS2TestQuit"); close.side_effect = lambda: autostart.k32.CloseHandle(app)  # the app is open until it is told to quit
            self.assertTrue(autostart.stop_all(3)); t.join(1); self.assertFalse(t.is_alive()); close.assert_called()

unittest.main()
