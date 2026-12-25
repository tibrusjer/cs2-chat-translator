"""Slang lists that update themselves, against a local stand-in for GitHub."""
import http.server, json, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import cs2trans.app as A
import news
from cs2trans import lists, rude, update
from cs2trans.translator import Translator

class GitHub(http.server.BaseHTTPRequestHandler):
    body = None
    def log_message(self, *_): pass
    def do_GET(self):
        ok = self.body is not None and self.path == "/a/b/main/lists/news.json"
        self.send_response(200 if ok else 404); self.end_headers(); self.wfile.write(self.body if ok else b"")

def made(**more): return json.dumps({"format": 1, "version": "99", "slang": {}, **more}, ensure_ascii=False).encode()
NEWS = made(slang={"russian": {"phrases": {"фал": "the fall guy", "зюка": "what a shot", "зюка {p}": "smoke {p}", "привет": None}, "words": {"зюкнуть": "убить", "зюкан": "idiot"}, "latin": ["zyuka"]}, "polish": {"phrases": {"zjuka blarg": "nice one"}, "markers": ["blarg"]}}, english=["frintok"])

class Lists(unittest.TestCase):
    def setUp(self):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub); threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); GitHub.body = None
        for p in (mock.patch.object(lists, "HOST", f"http://127.0.0.1:{s.server_port}"), mock.patch.object(update, "repo", lambda: "a/b"), mock.patch.object(lists, "FILE", self.d / "news.json")): p.start(); self.addCleanup(p.stop)
        self.addCleanup(rude.read_lists); self.addCleanup(lists.forget); lists.forget()
    def test_translating(self):
        t = Translator(); self.assertIsNone(t.slang.phrase("зюка")); self.assertTrue(t.slang.phrase("привет")); t.translate("frintok gurbla"); self.assertTrue(t.doubt)
        self.assertFalse(lists.fetch()); GitHub.body = NEWS; self.assertTrue(lists.fetch()); self.assertFalse(lists.fetch()); t.read_lists(); rude.read_lists()
        for text, want in {"зюка": "what a shot", "ЗЮКА!": "what a shot", "зюка мид": "smoke mid", "фал": "the fall guy", "zjuka blarg": "nice one"}.items(): self.assertEqual(t.translate(text), want, text)
        self.assertIsNone(t.slang.phrase("привет")); self.assertIn("frintok", t.english); self.assertEqual(rude.clean("all", "", "ты зюкан", "you", "Russian", "English")[1], "ты ***"); self.assertEqual(lists.count(), 8)
        (self.d / "news.json").write_text("{broken"); t.read_lists(); self.assertIsNone(t.slang.phrase("зюка")); self.assertTrue(t.slang.phrase("привет"))  # back to what the app came with
    def test_refused(self):
        GitHub.body = NEWS; lists.fetch(); good = lists.FILE.read_bytes()
        for bad in (b"<html>", b"[]", b"\xff\xfe", b"[" * 100000, made(format=2), made(slang={"../x": {}}), made(slang={"russian": {"codes": ["x"]}}), made(slang={"russian": {"phrases": {"a": 5}}}), made(slang={"russian": {"phrases": {"a": "b" * 301}}}),
                    made(slang={"russian": {"words": {" ": "b"}}}), made(slang={"russian": {"words": {"a": "b\nc"}}}), made(slang={"russian": {"latin": "abc"}}), made(english=[1])):
            GitHub.body = bad
            with self.subTest(bad[:60]): self.assertRaises((ValueError, RecursionError), lists.fetch); self.assertEqual(lists.FILE.read_bytes(), good)
        with mock.patch.object(lists, "LIMIT", 50): GitHub.body = NEWS; self.assertRaises(ValueError, lists.fetch)
        self.assertEqual(lists.checked(made(version="1.0")), {}); self.assertEqual(lists.checked(made(version="nightly")), {})  # the app is newer
    def test_stale_news_and_missing_markers(self):
        self.assertFalse(lists.FILE.exists()); GitHub.body = made(version="1.0")
        self.assertFalse(lists.fetch()); self.assertFalse(lists.FILE.exists())
        (self.d / "russian.json").write_text(json.dumps({"phrases": {}, "words": {}}), "utf-8")
        lists._news = lists.checked(made(slang={"russian": {"markers": ["новыймаркер"]}}))
        self.assertEqual(lists.read(self.d / "russian.json")["markers"], ["новыймаркер"])
    def test_news_file(self):
        """The one in the repository, and that what the tool makes gives the present lists again on top of the older ones."""
        lists.checked((ROOT / "lists" / "news.json").read_bytes())
        for name in ("russian", "polish", "chinese"):
            new = json.loads((ROOT / f"cs2trans/slang/{name}.json").read_text("utf-8")); r = subprocess.run(["git", "show", f"v1.4:cs2trans/slang/{name}.json"], cwd=ROOT, capture_output=True)
            if r.returncode: self.skipTest("no older version here")
            old = json.loads(r.stdout); part = news.changes(old, new); lists._news = lists.checked(json.dumps({"format": 1, "version": "99", "slang": {name: part}})); (self.d / f"{name}.json").write_text(json.dumps(old), "utf-8")
            got = lists.read(self.d / f"{name}.json"); self.assertEqual((got["phrases"], got["words"]), (new["phrases"], new["words"]))
    def test_running_app(self):
        read = []
        class Fake:
            source = doubt = None; guessed = False
            def __init__(self, *_): pass
            def read_lists(self): read.append(1)
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(update, "check", lambda: None):
            a = A.App(self.d / "l"); GitHub.body = NEWS; a.settings["update_lists"] = False; a.look_for_slang(); time.sleep(.3); self.assertFalse(lists.FILE.exists())
            a.settings["update_lists"] = True; a.look_for_slang(); end = time.time() + 10
            while not read and time.time() < end: a.root.update(); time.sleep(.01)
            self.assertEqual(read, [1]); a.look_for_slang(); time.sleep(.3); self.assertEqual(read, [1]); a.quit()

if __name__ == "__main__":
    unittest.main()
