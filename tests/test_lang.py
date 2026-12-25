"""The app in other languages: complete translation files, and switching while it runs."""
import ast, json, re, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget
from shiboken6 import isValid
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import cs2trans.app as A
from cs2trans import lang
from cs2trans.languages import LANGUAGES
from cs2trans.window import PAGES

def texts():
    """Every text in the code that goes through t() or mark()."""
    out = set()
    for p in (ROOT / "cs2trans").glob("*.py"):
        for n in ast.walk(ast.parse(p.read_text("utf-8"))):
            if p.name != "lang.py" and isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("t", "mark"):
                todo = [n.args[0]]
                while todo:
                    a = todo.pop()
                    if isinstance(a, ast.IfExp): todo += [a.body, a.orelse]
                    elif isinstance(a, ast.Constant): out.add(a.value)
    return out

def words(w):
    if not isValid(w): return []
    own = [w.text()] if isinstance(w, (QLabel, QAbstractButton)) and w.text() else []
    tip = [w.tip_text] if getattr(w, "tip_text", "") else []
    return own + tip + [x for c in w.children() if isinstance(c, QWidget) for x in words(c)]

class LangTest(unittest.TestCase):
    def tearDown(self): lang.use("en")
    def test_files_are_complete(self):
        need = texts(); self.assertGreater(len(need), 200); holes = lambda s: sorted(re.findall(r"\{\w+\}", s))
        self.assertEqual({p.stem for p in lang.FOLDER.glob("*.json")} | {"en"}, set(lang.APP_LANGUAGES))
        for code in set(lang.APP_LANGUAGES) - {"en"}:
            saved = json.loads((lang.FOLDER / f"{code}.json").read_text("utf-8")); got = saved["texts"]
            self.assertEqual((need - set(got), set(got) - need), (set(), set()), code); self.assertEqual(set(saved["languages"]), set(LANGUAGES)); self.assertEqual(len(set(saved["languages"].values())), len(LANGUAGES))
            for english, own in got.items(): self.assertEqual(holes(english), holes(own), (code, english)); self.assertTrue(own.strip()); self.assertEqual(english.count("\n"), own.count("\n"), (code, english))
    def test_choice(self):
        for number, code in ((0x419, "ru"), (0x807, "de"), (0x816, "pt"), (0x414, "en"), (0x409, "en")):
            with mock.patch.object(lang.ctypes.windll.kernel32, "GetUserDefaultUILanguage", lambda n=number: n): lang.use(""); self.assertEqual(lang.code(), code)
        lang.use("de"); self.assertEqual((lang.t("Send"), lang.t("not there"), lang.name("Russian"), lang.name(None)), ("Senden", "not there", "Russisch", None)); self.assertEqual(set(lang.names()), set(LANGUAGES))
        self.assertEqual(lang.t("Muted {player}", player="{x}"), "{x} stummgeschaltet"); lang.use("en"); self.assertEqual(lang.t("Muted {player}", player="{x}"), "Muted {x}")
    def test_switching(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name); log = d / "console.log"; log.write_text("")
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.update, "repo", lambda: "a/b"), mock.patch.object(A.update, "check", lambda: None),
                  mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.autostart, "enabled", lambda: False), mock.patch.object(A.App, "ask_share", lambda s: None)): p.start(); self.addCleanup(p.stop)
        (d / "s.json").write_text('{"app_language": "xx"}'); a = A.App(log); errors = []
        old_hook = sys.excepthook; sys.excepthook = lambda *e: errors.append(e); self.addCleanup(setattr, sys, "excepthook", old_hook)
        w = a.window
        self.assertEqual(a.settings["app_language"], ""); before = {p.stem: json.loads(p.read_text("utf-8"))["texts"] for p in lang.FOLDER.glob("*.json")}; english = texts()
        for code in ("de", "pl", "pt", "ru", "tr", "en"):
            w.go("Settings"); p = w.app_language; p.open(); a.root.update(); p.search.set(lang.APP_LANGUAGES[code][:4]); self.assertEqual(p.found[0], code); p._take()
            end = time.time() + 0.5
            while (lang.code() != code or w.current != "Settings") and time.time() < end: a.root.update(); time.sleep(.01)
            for _ in range(5): a.root.update(); time.sleep(.005)
            self.assertEqual((lang.code(), w.current, json.loads((d / "s.json").read_text("utf-8"))["app_language"]), (code, "Settings", code))
            for page, _ in PAGES: w.go(page); a.root.update()
            seen = [x for x in words(a.root) if x]; same = {k for k, v in before.get(code, {}).items() if k == v}
            if code != "en": self.assertEqual([x for x in seen if x in english - same and x not in before[code].values()], [], code); self.assertIn(before[code]["Translate to"], seen)
            self.assertEqual(a.log_status.get().split("  (")[1], lang.t("chosen at start") + ")"); self.assertEqual(a.menu()[0][0], lang.t("Open"))
            w.go("Text"); p = w.language; p.open(); a.root.update(); p.search.set(lang.name("Turkish")[:5].lower()); self.assertEqual(p.found[0], "Turkish"); p.search.set("turki"); self.assertIn("Turkish", p.found); p._take(); self.assertIn(a.settings["language"], ("Turkish", "Turkmen")); a.set("language", "English")
            a.last_language = "Polish"; a.reply.open(); self.assertEqual(a.reply.language.get(), lang.name("Polish")); sent = []; a.reply.send = lambda *x: sent.append(x); a.reply.text.set("hi"); a.reply._submit(); self.assertEqual(sent, [("hi", "Polish")]); a.reply.close()
            m = A.ChatMessage("", "T", "X", False, "x"); a.shown(m, "y", "Polish"); self.assertEqual(a.feed.messages[-1]["language"], lang.name("Polish")); a.overlay.toggle_move(); self.assertEqual(a.overlay.done.text(), lang.t("Done")); a.overlay.toggle_move()
        a.root.update(); self.assertEqual(errors, []); a.quit()

if __name__ == "__main__": unittest.main()
