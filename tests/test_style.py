"""Appearance: old settings, bad values, live changes in the game overlay (including 0% background & outline), and what OBS receives."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import obs, style
from cs2trans.chatlog import ChatMessage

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
        msg_item = lambda: (w.draw_now(), a.overlay.items[0][1])[1]
        # 0% background + outline works in the game overlay now!
        w.game.vars["opacity"].set("0"); w.game.vars["outline"].set("3")
        self.assertEqual((a.settings["style"]["opacity"], a.settings["style"]["outline"], msg_item().outline), (0, 3, 3))
        w.game.vars["font"].set("Arial"); w.game.vars["size"].set("22"); w.game.vars["italic"].set(True); w.game._set("italic", True)
        p = w.game._pick("text_color"); p.code.setText("#00ff0"); p.code.setText("#00ff00"); self.assertEqual(msg_item().style_data["text_color"], "#00ff00")
        p.cancel(); self.assertEqual(msg_item().style_data["text_color"], "#ffffff")
        p = w.game._pick("text_color"); p.sliders[0].setValue(0); p.sliders[1].setValue(1000); p.sliders[2].setValue(1000); p.accept()
        p = w.game._pick("name_color"); p.code.setText("#123456"); self.assertFalse(a.settings["style"]["team_colors"]); p.cancel(); self.assertTrue(a.settings["style"]["team_colors"])
        sd = msg_item().style_data
        self.assertEqual((sd["font"], sd["size"], sd["italic"], sd["text_color"]), ("Arial", 22, True, "#ff0000"))
        self.assertEqual((sent()["font"], sent()["text_color"]), ("Arial", "#ff0000"))
        self.assertIn("thank you very much", [t for t, _ in w.preview.rendered])
        w.game.vars["size"].set("48"); w.draw_now(); self.assertLess(w.preview.shown, 1)
        r = w.preview.content_rect; self.assertTrue(r.left() >= 0 and r.top() >= 0 and r.right() <= w.preview.WIDTH and r.bottom() <= w.preview.HEIGHT)
        w.game.vars["size"].set("22")
        # right edge stays put when aligned right
        w.game._set("align", "right"); w.draw_now(); a.root.update(); edge = a.overlay.win.x() + a.overlay.win.width()
        a.shown(ChatMessage("", "T", "Jan", False, "x"), "a much longer message than before", None); a.root.update()
        self.assertEqual(a.overlay.win.x() + a.overlay.win.width(), edge)
        # separate look for OBS
        a.window.go("Stream"); g, w = w, a.window.look; self.assertTrue(w.scroll.isHidden()); w.same.set(False); w.toggle_same(); self.assertFalse(w.scroll.isHidden())
        w.stream.vars["font"].set("Verdana"); w.stream.vars["opacity"].set("0")
        self.assertEqual((sent()["font"], sent()["opacity"]), ("Verdana", 0)); self.assertEqual(msg_item().style_data["font"], "Arial")
        sent(); saved = A.load_settings(); self.assertEqual((saved["style"]["font"], saved["obs_style"]["font"], saved["obs_same"]), ("Arial", "Verdana", False))
        g.game.load(style.DEFAULT, True); g.draw_now(); self.assertEqual(msg_item().style_data["text_color"], "#ffffff"); self.assertEqual(sent()["font"], "Verdana")
        w.same.set(True); w.toggle_same(); self.assertEqual(sent()["font"], "Segoe UI")
        w.same.set(False); w.toggle_same(); self.assertEqual(sent()["font"], "Verdana")
        a.quit()

unittest.main()
