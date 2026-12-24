"""Changing shortcuts: which keys are refused, the control on the Home page, and Windows itself (with F21-F24, which no keyboard has)."""
import ctypes, json, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import hotkeys as H
user32 = ctypes.windll.user32

def press(*codes):
    for c in codes: user32.keybd_event(c, 0, 0, 0)
    for c in reversed(codes): user32.keybd_event(c, 0, 2, 0)

class Rules(unittest.TestCase):
    def test_rules(self):
        bad = lambda t: H.problem(*H.parse(t))
        for t in ("Ctrl+Alt+F7", "F6", "Shift+F6", "Alt+K", "Ctrl+Shift+M", "Insert", "Ctrl+Num 5"): self.assertEqual(bad(t), "", t); self.assertEqual(H.name(*H.parse(t)), t)
        for t in ("W", "Shift+W", "Space", "5", "Num 5", "Up", "F12", "Ctrl+V", "Ctrl+C", "Alt+F4"): self.assertTrue(bad(t), t)
        for t in ("", "Ctrl", "Ctrl+Ctrl+F7", "Foo+F7", "Ctrl+?", None): self.assertIsNone(H.parse(t), t)
        with mock.patch.object(H, "typed", lambda m, c: "@"): self.assertIn("@", bad("Ctrl+Alt+Q"))
    def test_settings_file(self):
        self.assertEqual(H.clean({}), H.DEFAULT); self.assertEqual(H.clean([1]), H.DEFAULT)
        self.assertEqual(H.clean({"mute": "", "reply": "W", "overlay": "Alt+K", "move": "Alt+K"}), {"mute": "", "reply": "Ctrl+Alt+F8", "overlay": "Alt+K", "move": "", "panic": "Ctrl+Alt+F11"})

class InApp(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = d = Path(t.name)
        keys = {"mute": "Ctrl+Alt+F21", "reply": "Ctrl+Alt+F22", "overlay": "Ctrl+Alt+F23", "move": ""}
        (d / "s.json").write_text(json.dumps({"hotkeys": keys}))
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", ASK_AFTER=10**8, Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.obs, "installed", lambda: False), mock.patch("cs2trans.tray.WINDOW", "CS2TestTray" + self.id())): p.start(); self.addCleanup(p.stop)
        self.hits = []
        for n, f in (("mute", "mute_last"),):
            p = mock.patch.object(A.App, f, lambda s: self.hits.append("mute")); p.start(); self.addCleanup(p.stop)
        self.a = A.App(d / "l"); self.errors = []; self.a.root.report_callback_exception = lambda *e: self.errors.append(e)
        self.a.window.go("Settings"); self.a.window.shortcuts.toggle(); self.b = self.a.window.keys["mute"]; self.run_for(lambda: self.a.tray and self.a.tray.active)
    def tearDown(self):
        self.a.quit(); end = time.time() + 3
        while self.a.tray.active and time.time() < end: time.sleep(.01)
        self.assertEqual((self.errors, self.a.tray.active), ([], []))
    def run_for(self, until, n=3):
        end = time.time() + n
        while time.time() < end and not until(): self.a.root.update(); time.sleep(.01)
        return bool(until())
    def key(self, code, state, up=True):
        e = mock.Mock(keycode=code, state=state); self.b._pressed(e); up and self.b._released(e); self.run_for(lambda: False, .15)
    def saved(self): return json.loads((self.d / "s.json").read_text())["hotkeys"]
    def test_change(self):
        a, b = self.a, self.b; press(0x11, 0x12, 0x84); self.assertTrue(self.run_for(lambda: self.hits)); self.hits.clear()
        b.listen(); self.assertTrue(self.run_for(lambda: a.tray.active == [])); press(0x11, 0x12, 0x84); self.run_for(lambda: False, .3); self.assertEqual(self.hits, [])  # paused
        if b.listening: b.stop()
        b.listen(); self.key(0x57, 0); self.assertIn("Add Ctrl", b.note["text"]); self.key(0x85, 0x20004); self.assertIn("Write a reply", b.note["text"]); self.assertTrue(b.listening)
        self.key(0x87, 0x20004); self.assertFalse(b.listening); self.assertEqual((b["text"], self.saved()["mute"]), ("Ctrl + Alt + F24", "Ctrl+Alt+F24"))
        self.run_for(lambda: a.tray.active); press(0x11, 0x12, 0x84); self.run_for(lambda: False, .3); self.assertEqual(self.hits, [])
        press(0x11, 0x12, 0x87); self.assertTrue(self.run_for(lambda: self.hits)); self.assertTrue(a.window.reset_keys.winfo_manager())
        b.listen(); self.key(0x1B, 0); self.assertEqual(self.saved()["mute"], "Ctrl+Alt+F24")
        b.listen(); self.key(8, 0); self.assertEqual((b["text"], self.saved()["mute"]), ("Off", ""))
    def test_other_program_has_it(self):
        a, b = self.a, self.b; self.assertTrue(user32.RegisterHotKey(None, 77, 3, 0x87))
        try:
            b.listen(); self.key(0x87, 0x20004); self.assertTrue(self.run_for(lambda: "another program" in b.note["text"])); self.assertEqual((b["text"], self.saved()["mute"]), ("Ctrl + Alt + F21", "Ctrl+Alt+F21"))
            self.assertTrue(self.run_for(lambda: not a.taken and len(a.tray.active) == 3)); press(0x11, 0x12, 0x84); self.assertTrue(self.run_for(lambda: self.hits))
        finally: user32.UnregisterHotKey(None, 77)
    def test_real_keyboard(self):
        """Keys as Windows delivers them, if the test window may come to the front."""
        a, b = self.a, self.b; a.root.attributes("-topmost", True); a.root.focus_force(); b.listen(); self.run_for(lambda: a.root.focus_get() is b and a.tray.active == [], 1)
        if user32.GetForegroundWindow() != int(a.root.wm_frame(), 16): self.skipTest("the window did not get the keyboard")
        press(0x11, 0x12, 0x87); self.run_for(lambda: not b.listening); self.assertEqual(self.saved()["mute"], "Ctrl+Alt+F24")

unittest.main()
