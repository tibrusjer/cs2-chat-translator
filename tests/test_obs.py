"""The OBS plugin files and the message feed, in a temporary folder."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans import obs
from cs2trans.chatlog import ChatMessage

class Obs(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
        for p in (mock.patch.object(obs, "PLUGIN", self.d / "plugins" / "cs2"), mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv",
                  Translator=mock.Mock(side_effect=RuntimeError("not needed"))), mock.patch.object(A.App, "run_tray", lambda s: None)):
            p.start(); self.addCleanup(p.stop)
    def feed(self):
        t = (obs.PLUGIN / "data" / "messages.js").read_text("ascii"); self.assertTrue(t.startswith("feed(") and t.endswith(");")); return json.loads(t[5:-2])
    def test_from_the_panel(self):
        a = A.App(); a.root.update()
        a.shown(ChatMessage("", "CT", "Ivan", False, "привет"), "hi", "Russian"); self.assertFalse(obs.PLUGIN.exists())  # not installed: writes nothing
        with mock.patch.object(A.messagebox, "askyesno", return_value=True), mock.patch.object(A.messagebox, "showinfo"):
            a.window.go("Stream"); a.obs_plugin(); self.assertTrue(obs.installed()); self.assertIn("Remove", a.window.obs_button["text"])
            a.shown(ChatMessage("", "T", "Jan", False, "</script>dzięki"), "thanks", "Polish")
            self.assertEqual([m["text"] for m in self.feed()["messages"]], ["hi", "thanks"])
            a.replied("hi", "привет", "Russian"); self.assertEqual(len(self.feed()["messages"]), 2)  # own notices stay off stream
            a.set_muted("Jan", True); self.assertEqual([m["name"] for m in self.feed()["messages"]], ["Ivan"])
            # text and voice: each can be left out, and voice can have its own layer
            say = lambda: [m["text"] for m in self.feed()["messages"]]; split = obs.PLUGIN / "data" / "split"; page = obs.PLUGIN / "data" / "voice.html"; w = a.window.look; done = lambda: (w.draw_now(), a.root.after_cancel(a.restyle_timer), a.restyle_done())
            a.shown(A.VoiceMessage("", "VOICE", "Teammate", False, "идём"), "let's go", "Russian"); self.assertEqual((say(), self.feed()["split"], split.exists(), page.exists()), (["hi", "let's go"], False, False, True))
            w.kinds["obs_text"].set(False); w.toggle_kinds(); done(); self.assertEqual(say(), ["let's go"]); w.kinds["obs_text"].set(True); w.kinds["obs_voice"].set(False); w.toggle_kinds(); done(); self.assertEqual(say(), ["hi"]); self.assertFalse(A.load_settings()["obs_voice"])
            w.kinds["obs_text"].set(False); w.toggle_kinds(); done(); self.assertEqual(say(), []); [v.set(True) for v in w.kinds.values()]; w.toggle_kinds(); page.write_text("old"); w.split.set(True); w.toggle_split(); done()
            self.assertEqual((say(), self.feed()["split"], split.exists(), page.read_bytes()), (["hi", "let's go"], True, True, (obs.SOURCE / "overlay.html").read_bytes()))  # brought up to date for it
            w.same.set(False); w.toggle_same(); w.pick_box("voice"); w.voice.vars["font"].set("Arial"); done(); f = self.feed(); self.assertEqual((f["voice_style"]["font"], f["style"]["font"]), ("Arial", "Segoe UI")); w.split.set(False); w.toggle_split(); done(); self.assertEqual((self.feed()["split"], split.exists()), (False, False))
            with mock.patch.object(w, "refresh", side_effect=PermissionError("in use")), mock.patch.object(A.messagebox, "showerror") as err: w.split.set(True); w.toggle_split()
            err.assert_called_once(); self.assertEqual((w.split.get(), a.settings["obs_split"]), (False, False)); done()  # OBS is open with an older plugin
            (obs.PLUGIN.parent / "other").mkdir()
            with open(obs.PLUGIN / "bin/64bit/cs2-chat-translator.dll", "rb"), mock.patch.object(A.messagebox, "showerror") as err: a.obs_plugin()
            err.assert_called_once(); self.assertTrue(obs.installed())  # in use: says so, removes nothing
            a.obs_plugin(); self.assertFalse(obs.PLUGIN.exists()); self.assertTrue((obs.PLUGIN.parent / "other").exists())
        a.quit()
    def test_upgrade_from_v14(self):
        (self.d / "s.json").write_text(json.dumps({"obs_same": False, "obs_style": {"size": 18}}), "utf-8")
        s = A.load_settings(); self.assertEqual(s["obs_voice_style"]["size"], 18)
        (obs.PLUGIN / "data").mkdir(parents=True)
        with mock.patch.object(obs, "installed", lambda: True):
            obs.Feed(s, 1080).clear()
            s["obs_voice_style"] = {}
            obs.Feed(s, 1080).clear()

unittest.main()
