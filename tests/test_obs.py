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
            (obs.PLUGIN.parent / "other").mkdir()
            with open(obs.PLUGIN / "bin/64bit/cs2-chat-translator.dll", "rb"), mock.patch.object(A.messagebox, "showerror") as err: a.obs_plugin()
            err.assert_called_once(); self.assertTrue(obs.installed())  # in use: says so, removes nothing
            a.obs_plugin(); self.assertFalse(obs.PLUGIN.exists()); self.assertTrue((obs.PLUGIN.parent / "other").exists())
        a.quit()

unittest.main()
