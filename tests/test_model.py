"""Downloading the translation model, from a local stand-in for the server."""
import hashlib, http.server, io, re, sys, tempfile, threading, time, unittest, zipfile
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import model

DATA = {"config.json": b"{}", "model.bin": bytes(range(256)) * 8000}

class Server(http.server.BaseHTTPRequestHandler):
    asked, cut, ranges = [], None, True
    def log_message(self, *_): pass
    def do_GET(self):
        body, start = DATA[self.path[1:]], self.headers.get("Range"); Server.asked.append((self.path[1:], start))
        at = int(re.search(r"\d+", start)[0]) if start and self.ranges else 0
        self.send_response(206 if at else 200); self.end_headers(); self.wfile.write(body[at:self.cut])

class Model(unittest.TestCase):
    def setUp(self):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server); threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); self.m = self.d / "models" / "nllb"; Server.asked, Server.cut, Server.ranges = [], None, True
        p = mock.patch.multiple(model, URL=f"http://127.0.0.1:{s.server_port}/", MODEL_DIR=self.m, FILES={n: (len(b), hashlib.sha256(b).hexdigest()) for n, b in DATA.items()}); p.start(); self.addCleanup(p.stop)
    def get(self, **k): seen = []; model.download(seen.append, k.pop("stopped", lambda: False), **k); return seen
    def test_same_files_as_installer(self):
        iss = (Path(__file__).parent.parent / "installer/setup.iss").read_text("utf-8"); src = (Path(__file__).parent.parent / "cs2trans/model.py").read_text("utf-8")
        self.assertEqual(iss.count("ExternalSize"), 5)
        for name, size, sha in [x for x in re.findall(r'DestName: "([^"]+)"; ExternalSize: (\d+); Hash: "(\w+)"', iss) if x[0] != model.WHEEL]: self.assertIn(f'"{name}": ({size}, "{sha}")', src)
        self.assertEqual(iss.count(model.WHEEL_URL), 1); self.assertIn(model.WHEEL, iss); self.assertIn(str(model.LIBRARY[1]), iss); self.assertIn("3423749db1861937443141e1871a726b8d70dc6e7fe4f6584c477eef5b87fc38", src)
        self.assertIn(re.search(r'#define Model "([^"]+)"', iss)[1], src)
    def test_all_then_nothing(self):
        self.assertEqual(model.missing(), list(DATA)); self.assertEqual(self.get()[-1], model.size()); self.assertEqual(model.missing(), []); self.assertEqual((self.m / "model.bin").read_bytes(), DATA["model.bin"])
        n = len(Server.asked); self.get(); self.assertEqual(len(Server.asked), n); self.assertEqual(len(list(self.m.iterdir())), 2)
    def test_goes_on_where_it_stopped(self):
        for ranges in (True, False):
            Server.ranges, Server.cut = ranges, 1000000; self.assertRaisesRegex(OSError, "connection was lost", self.get); Server.cut = None; self.get()
            self.assertEqual(Server.asked[-1], ("model.bin", "bytes=1000000-")); self.assertEqual(model.missing(), []); (self.m / "model.bin").unlink()
        self.assertRaises(model.Stopped, self.get, stopped=lambda: True)
    def test_detector(self):
        lib, b = b"library" * 1000, io.BytesIO()
        with zipfile.ZipFile(b, "w") as z: z.writestr(model.LIBRARY[0], lib); z.writestr("lingua/__init__.py", ""); z.writestr("x.dist-info/licenses/LICENSE", "x"); z.writestr("other/evil.py", "x")
        b = b.getvalue(); sha = lambda x: hashlib.sha256(x).hexdigest(); folder = self.d / "models" / model.LINGUA; path = []
        with mock.patch.dict(DATA, {model.WHEEL: b}), mock.patch.dict(model.FILES, {model.WHEEL: (len(b), sha(b))}), mock.patch.multiple(model, WHEEL_URL=model.URL + model.WHEEL, LIBRARY=(model.LIBRARY[0], len(lib), sha(lib)), INSTALLED=True), mock.patch.object(model.sys, "path", path):
            self.assertEqual(self.get()[-1], model.size()); self.assertEqual((model.missing(), model.left()), ([], 0)); self.assertEqual(model.library().read_bytes(), lib)
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["lingua", "x.dist-info"]); self.assertFalse((self.m / model.WHEEL).exists()); model.use(); model.use(); self.assertEqual(path, [str(folder)])
            model.library().write_bytes(b"y" * len(lib)); self.get(check=True); self.assertEqual(model.library().read_bytes(), lib)  # damaged
            model.shutil.rmtree(folder); self.assertEqual((model.missing(), model.left()), ([model.WHEEL], len(b))); (self.m / model.WHEEL).write_bytes(b); model.use(); self.assertEqual(model.missing(), [])  # put there by the installer
            model.shutil.rmtree(folder); (self.m / model.WHEEL).write_bytes(b"z" + b[1:]); model.use(); self.assertEqual(model.missing(), [model.WHEEL]); self.assertFalse(folder.exists())  # not the right one
    def test_damaged(self):
        self.get(); f = self.m / "model.bin"; f.write_bytes(b"x" * len(DATA["model.bin"])); self.get(); self.assertEqual(f.read_bytes()[:1], b"x"); self.get(check=True); self.assertEqual(f.read_bytes(), DATA["model.bin"])
        f.unlink(); (self.m / "model.bin.part").write_bytes(b"x" * len(DATA["model.bin"])); self.assertRaisesRegex(OSError, "damaged", self.get); self.get(); self.assertEqual(model.missing(), [])
        f.unlink()
        with mock.patch.object(model.shutil, "disk_usage", lambda p: mock.Mock(free=0)): self.assertRaisesRegex(OSError, "free space", self.get)
    def test_button(self):
        class T:
            source, doubt = "Russian", None
            def __init__(s, *_): assert not model.missing()
            guessed = False
            def translate(s, t, spoken=()): return "tr " + t
        d = self.d
        with mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=T), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False):
            a = A.App(d / "l"); w = a.window; w.go("Text"); errors = []
            old_hook = sys.excepthook; sys.excepthook = lambda *e: errors.append(e); self.addCleanup(setattr, sys, "excepthook", old_hook)
            def until(f):
                end = time.time() + 8
                while not f(): self.assertLess(time.time(), end, (a.model_state, a.model_text, a.status.get())); a.root.update(); time.sleep(.005)
            until(lambda: a.model_state == "missing"); self.assertFalse(w.model_box.isHidden()); self.assertIn("Download (", w.model_button.text()); a.test()
            with mock.patch.object(model, "URL", "http://127.0.0.1:9/"): w.model_button.click(); self.assertEqual(w.model_button.text(), "Stop"); until(lambda: a.model_state == "missing"); self.assertIn("internet", a.model_text)
            w.model_button.click(); until(lambda: a.status.get().startswith("Ready")); self.assertTrue(w.model_box.isHidden())
            a.test(); until(lambda: len(a.overlay.items) == 2); self.assertEqual(errors, []); a.quit()

unittest.main()
