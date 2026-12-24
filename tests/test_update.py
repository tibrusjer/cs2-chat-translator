"""The update check and download, against a local stand-in for GitHub; and closing a running copy for the installer."""
import email.message, hashlib, http.server, io, json, os, subprocess, sys, tempfile, threading, time, unittest, urllib.error, zipfile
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
    def test_refused(self):
        """GitHub's limit is not a lost connection: the button says when to try again."""
        def error(code, **headers):
            m = email.message.Message(); [m.add_header(k.replace("_", "-"), v) for k, v in headers.items()]; return urllib.error.HTTPError("u", code, "no", m, None)
        at = int(time.time()) + 1200; clock = time.strftime("%H:%M", time.localtime(at + 60)); limit = error(403, X_RateLimit_Remaining="0", X_RateLimit_Reset=str(at))
        self.assertEqual(update.try_again(limit), clock); self.assertTrue(update.try_again(error(429, Retry_After="60")))
        for other in (error(403), error(500), error(403, X_RateLimit_Remaining="0", X_RateLimit_Reset="soon"), error(403, X_RateLimit_Remaining="0"), OSError("offline")): self.assertEqual(update.try_again(other), "")
        for e, state in ((limit, "limit"), (error(500), "error"), (OSError(), "failed")):
            a = mock.Mock(update_check="", update_again=""); a.ui.put = lambda f: f()
            with mock.patch.object(update, "check", side_effect=e), mock.patch.object(A.threading, "Thread", lambda target, daemon: mock.Mock(start=target)): A.App.check_now(a)
            self.assertEqual((a.update_check, a.update_again), (state, clock if state == "limit" else ""))
    def test_versions(self):
        with mock.patch.object(update, "__version__", "1.9"):
            self.assertEqual(update.check()["version"], "1.10")
            for tag in ("v1.9", "1.9.0", "v1.8", "nightly"): self.offer(tag); self.assertIsNone(update.check(), tag)
            self.offer("v2.0", name="other.zip"); self.assertIsNone(update.check())
        with mock.patch.object(update, "repo", lambda: ""): self.assertIsNone(update.check())
    def test_damaged_file_is_refused(self):
        self.assertEqual(update.download(update.check()).read_bytes(), FILE)
        self.offer("v2.0", sha="0" * 64); self.assertRaises(OSError, update.download, update.check())
        self.assertRaises(OSError, update._open, "file:///C:/Windows/System32/calc.exe")
        self.assertRaises(OSError, update._open, "http://example.com/x.exe")
    def test_button(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.multiple(A, SETTINGS_FILE=Path(d) / "s.json", UNKNOWN_FILE=Path(d) / "u.csv", SHARE_FILE=Path(d) / "w.json", INSTALLED=True,
                Translator=mock.Mock(side_effect=RuntimeError("no"))), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), \
             mock.patch.object(A.autostart, "game_running", lambda: False), mock.patch.object(update, "install") as install:
            a = A.App(Path(d) / "x.log"); a.window.go("Text")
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

class Portable(unittest.TestCase):
    """The portable version replaces itself."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.d = Path(d.name); self.p = self.d / "my app"
        self.put(self.p, {update.EXE: "old", "portable.txt": "old", "_internal/a.dll": "old", "_internal/gone.dll": "old", "licenses/x": "old", "data/settings.json": "mine", "data/models/m": "mine", "my notes.txt": "mine"})
        self.zip = self.make({update.EXE: "new", "portable.txt": "new", "_internal/a.dll": "new", "_internal/b/c.dll": "new", "licenses/x": "new"})
    def put(self, folder, files):
        for n, x in files.items(): (folder / n).parent.mkdir(parents=True, exist_ok=True); (folder / n).write_text(x)
    def make(self, files):
        f = Path(tempfile.mkdtemp(dir=self.d)) / "new.zip"
        with zipfile.ZipFile(f, "w") as z:
            for n, x in files.items(): z.writestr("CS2 Chat Translator Portable/" + n, x)
        return f
    def now(self): return {str(f.relative_to(self.p)).replace(os.sep, "/"): f.read_text() for f in self.p.rglob("*") if f.is_file() and update.NEW not in f.parts and update.OLD not in f.parts}
    def test_swap(self):
        new = update.unpack(self.zip, self.p); self.assertFalse(self.zip.exists()); self.put(new, {"data/settings.json": "made by the helper"}); update.swap(new, self.p)
        self.assertEqual(self.now(), {update.EXE: "new", "portable.txt": "new", "_internal/a.dll": "new", "_internal/b/c.dll": "new", "licenses/x": "new", "data/settings.json": "mine", "data/models/m": "mine", "my notes.txt": "mine"})
        with mock.patch.multiple(update, PORTABLE=True, PROGRAM=self.p): update.clean_up()
        self.assertFalse((self.p / update.NEW).exists() or (self.p / update.OLD).exists()); self.assertEqual(self.now()["data/settings.json"], "mine")
    def test_failure_puts_the_old_one_back(self):
        before = self.now(); copy, copytree, n = update.shutil.copy2, update.shutil.copytree, [0]
        for stop in (1, 2, 3, 4):
            new = update.unpack(self.make({update.EXE: "new", "portable.txt": "new", "_internal/a.dll": "new", "licenses/x": "new"}), self.p); n[0] = 0
            def limited(do):
                def go(a, b, **k):
                    n[0] += not k  # copytree calls copy2 itself with keywords or not; the count only has to reach the limit
                    if n[0] >= stop: Path(b).with_name(Path(b).name).exists(); raise OSError("disk full")
                    return do(a, b, **k)
                return go
            with mock.patch.object(update.shutil, "copy2", limited(copy)), mock.patch.object(update.shutil, "copytree", limited(copytree)): self.assertRaises(OSError, update.swap, new, self.p, 1)
            self.assertEqual(self.now(), before, stop)
        with open(self.p / "_internal/a.dll"): self.assertRaises(OSError, update.swap, update.unpack(self.make({update.EXE: "new", "portable.txt": "new", "_internal/a.dll": "new"}), self.p), self.p, 1)  # still in use
        self.assertEqual(self.now(), before)
    def test_bad_downloads(self):
        before = self.now(); f = self.make({}); f.write_bytes(b"not a zip")
        for z in (f, self.make({update.EXE: "new"}), self.make({"../../../evil.txt": "x", "portable.txt": "x"})): self.assertRaises(OSError, update.unpack, z, self.p)
        self.assertEqual(self.now(), before); self.assertFalse((self.d.parent / "evil.txt").exists())
    def test_picks_the_right_file(self):
        assets = [{"name": n, "digest": "sha256:" + "0" * 64, "size": 1, "browser_download_url": "u/" + n} for n in ("CS2-Chat-Translator-Setup-99.0.exe", "CS2-Chat-Translator-Portable-99.0.zip")]
        for portable, end in ((True, ".zip"), (False, ".exe")):
            with mock.patch.object(update, "PORTABLE", portable), mock.patch.object(update, "repo", lambda: "a/b"), mock.patch.object(update, "_open", lambda url: io.BytesIO(json.dumps({"tag_name": "v99.0", "html_url": "p", "assets": assets}).encode())): self.assertTrue(update.check()["url"].endswith(end))
    def test_install(self):
        with mock.patch.multiple(update, PORTABLE=True, PROGRAM=self.p), mock.patch.object(update, "_start") as go: update.install(self.zip)
        exe, *rest = go.call_args[0]; self.assertEqual((exe.read_text(), rest), ("new", ["--replace", self.p]))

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
