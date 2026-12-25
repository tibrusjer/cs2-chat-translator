"""The problem report: what is remembered, and that it holds nothing private."""
import json, sys, tempfile, threading, unittest, urllib.parse
from pathlib import Path
from unittest import mock
from PySide6.QtCore import QTimer
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import problems
from cs2trans.widgets import ensure_app

SETTINGS = {"app_language": "ru", "language": "English"}

def fail(text="secret chat from Ivan C:\\Users\\someone", kind=ValueError):
    try: raise kind(text)
    except kind as e: return e

class Problems(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.file = Path(d.name) / "p.json"; problems.recent.clear(); self.addCleanup(problems.recent.clear)
        for o, n in ((problems, "_file"), (sys, "excepthook"), (threading, "excepthook")): self.addCleanup(setattr, o, n, getattr(o, n))
        sys.excepthook = threading.excepthook = lambda *a: None
        problems.watch(self.file)
    def test_nothing_private(self):
        problems.note(fail()); problems.note(fail(kind=KeyError)); text = problems.details(SETTINGS, "model ready"); link = problems.link(text)
        for secret in ("secret", "Ivan", "someone", "Users"): self.assertNotIn(secret, text + self.file.read_text() + link)
        self.assertIn("ValueError in test_problems.fail:", text); self.assertIn("App: " + A.__version__, text)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query); self.assertEqual((q["template"], q["details"]), (["problem.yml"], [text])); self.assertLess(len(link), 8000)
    def test_same_error_is_counted_and_few_are_kept(self):
        for _ in range(3): problems.note(fail())
        self.assertEqual([e["times"] for e in problems.recent], [3])
        for n in range(20): problems.note(type(f"E{n}", (Exception,), {})())
        self.assertEqual(len(problems.recent), problems.KEEP); self.assertIn("E19", problems.recent[-1]["what"])
    def test_everywhere_and_after_a_restart(self):
        th = threading.Thread(target=lambda: 1 / 0); th.start(); th.join(); e = fail(); sys.excepthook(ValueError, e, e.__traceback__)
        app = ensure_app()
        with mock.patch.object(sys, "stderr", None):
            QTimer.singleShot(1, lambda: {}["x"])
            QTimer.singleShot(30, app.quit)
            app.exec()
        kinds = [x["what"].split()[0] for x in problems.recent]; self.assertEqual(kinds, ["ZeroDivisionError", "ValueError", "KeyError"])
        saved = list(problems.recent); problems.recent.clear(); problems.watch(self.file); self.assertEqual(problems.recent, saved)
        for bad in ("", "[1]", '{"a": 1}', '[{"when": 1}]'): self.file.write_text(bad); problems.recent.clear(); problems.watch(self.file)
    def test_button_asks_first(self):
        app = mock.Mock(settings=SETTINGS, model_state="", game_found=True, log_missing=False)
        for yes in (False, True):
            with mock.patch.object(A.messagebox, "askokcancel", return_value=yes) as ask, mock.patch.object(A.os, "startfile") as go: A.App.report_problem(app)
            self.assertIn("App: ", ask.call_args[0][1]); self.assertEqual(go.called, yes)

unittest.main()
