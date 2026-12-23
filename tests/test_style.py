"""Appearance: old settings, bad values, live changes in the game overlay, and what OBS receives."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import obs, style
from cs2trans.chatlog import ChatMessage

def labels(w):
    return ([w] if w.winfo_class() == "Label" else []) + [x for c in w.winfo_children() for x in labels(c)]

class Style(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
        for p in (mock.patch.object(obs, "PLUGIN", self.d / "cs2"), mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv",
                  Translator=mock.Mock(side_effect=RuntimeError("not needed"))), mock.patch.object(A.App, "run_tray", lambda s: None)):
            p.start(); self.addCleanup(p.stop)
    def sent(self): return json.loads((obs.PLUGIN / "data/messages.js").read_text()[5:-2])["style"]
    def test_settings_from_earlier_version(self):
        A.SETTINGS_FILE.write_text(json.dumps({"font_size": 20, "opacity": 60, "show_original": False}))
        s = A.load_settings(); self.assertEqual((s["style"]["size"], s["style"]["opacity"], s["style"]["show_original"], s["obs_style"]["size"]), (20, 60, False, 20))
    def test_bad_values(self):
        s = style.clean({"size": 9999, "text_color": "red;}", "align": "up", "font": 5, "bold": 1, "junk": 1})
        self.assertEqual(s, {**style.DEFAULT, "size": 48, "bold": True}); self.assertEqual(style.clean(None), style.DEFAULT)
    def test_live_changes(self):
        obs.install(); a = A.App(); a.root.update()
        def sent():
            w.draw_now()
            if a.restyle_timer: a.root.after_cancel(a.restyle_timer); a.restyle_done()
            return self.sent()
        a.shown(ChatMessage("", "CT", "Ivan", False, "привет"), "hi", "Russian")
        a.window.go("Overlay"); w = a.window.appearance; a.root.update()
        text = lambda: (a.window.appearance.draw_now(), next(l for l in labels(a.overlay.body) if l["text"] == "hi"))[1]
        w.game.vars["font"].set("Arial"); w.game.vars["size"].set("22"); w.game.vars["italic"].set(True); w.game._set("italic", True)
        p = w.game._pick("text_color"); p.code.set("#00ff0"); p.code.set("#00ff00"); self.assertEqual(text()["fg"], "#00ff00")  # live, before OK
        p.cancel(); self.assertEqual(text()["fg"], "#ffffff")
        p = w.game._pick("text_color"); p.values[0].set(0); p.values[1].set(1); p.values[2].set(1); p._slid(); p.destroy()
        p = w.game._pick("name_color"); p.code.set("#123456"); self.assertFalse(a.settings["style"]["team_colors"]); p.cancel(); self.assertTrue(a.settings["style"]["team_colors"])
        f = str(text()["font"]); self.assertIn("Arial", f); self.assertIn("22", f); self.assertIn("italic", f); self.assertEqual(text()["fg"], "#ff0000")
        self.assertEqual((sent()["font"], sent()["text_color"]), ("Arial", "#ff0000"))  # OBS follows
        live = lambda: [(w.preview.itemcget(i, "text"), w.preview.itemcget(i, "fill")) for i in w.preview.find_withtag("chat") if w.preview.type(i) == "text"]
        self.assertIn("thank you very much", [t for t, _ in live()]); w.game.vars["size"].set("48"); w.draw_now(); self.assertLess(w.preview.shown, 1)
        x0, y0, x1, y1 = w.preview.bbox("chat"); self.assertTrue(x0 >= 0 and y0 >= 0 and x1 <= w.preview.WIDTH and y1 <= w.preview.HEIGHT, (x0, y0, x1, y1)); w.game.vars["size"].set("22")
        # right edge stays put when aligned right
        w.game._set("align", "right"); w.draw_now(); a.root.update(); edge = a.overlay.win.winfo_x() + a.overlay.win.winfo_width()
        a.shown(ChatMessage("", "T", "Jan", False, "x"), "a much longer message than before", None); a.root.update()
        self.assertEqual(a.overlay.win.winfo_x() + a.overlay.win.winfo_width(), edge)
        # separate look for OBS
        a.window.go("Stream"); g, w = w, a.window.look; self.assertFalse(w.scroll.winfo_manager()); w.same.set(False); w.toggle_same(); self.assertTrue(w.scroll.winfo_manager()); w.stream.vars["font"].set("Verdana"); w.stream.vars["opacity"].set("0")
        self.assertEqual((sent()["font"], sent()["opacity"]), ("Verdana", 0)); self.assertIn("Arial", str(text()["font"]))
        sent(); saved = A.load_settings(); self.assertEqual((saved["style"]["font"], saved["obs_style"]["font"], saved["obs_same"]), ("Arial", "Verdana", False))
        g.game.load(style.DEFAULT, True); g.draw_now(); self.assertEqual(text()["fg"], "#ffffff"); self.assertEqual(sent()["font"], "Verdana")
        w.same.set(True); w.toggle_same(); self.assertEqual(sent()["font"], "Segoe UI")
        w.same.set(False); w.toggle_same(); self.assertEqual(sent()["font"], "Verdana")  # the OBS look was kept
        a.quit()

unittest.main()
