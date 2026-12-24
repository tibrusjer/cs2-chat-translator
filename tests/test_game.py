"""Finding CS2: automatic, manual, and falling back."""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cs2trans.app as A
from cs2trans.chatlog import GAME, find_game, game_from_choice, steam_name

def install(library, manifest=True):
    (library / GAME / "game" / "csgo").mkdir(parents=True)
    if manifest: (library / "steamapps" / "appmanifest_730.acf").write_text("x")
    return library / GAME

class Game(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
        self.steam = self.d / "Steam"; (self.steam / "steamapps").mkdir(parents=True)
    def test_name_on_steam(self):
        """Whoever is logged in; else who was last. Never the account name."""
        self.assertEqual(steam_name([self.steam, self.d], 5), ""); (self.steam / "config").mkdir(); f = self.steam / "config" / "loginusers.vdf"
        user = lambda n, name, auto, at: f'\t"{76561197960265728 + n}"\n\t{{\n\t\t"AccountName"\t\t"secret{n}"\n\t\t"PersonaName"\t\t"{name}"\n\t\t"AutoLogin"\t\t"{auto}"\n\t\t"timestamp"\t\t"{at}"\n\t}}\n'
        write = lambda *u: f.write_text('"users"\n{\n' + "".join(u) + "}\n", "utf-8")
        write(user(5, 'Ærlig } "\\"x\\" ', 0, 10).replace('} "', "} "), user(6, "Иван", 1, 20), user(7, "Newest", 0, 30))
        self.assertEqual([steam_name([self.d, self.steam], n) for n in (5, 6, 0, 99)], ['Ærlig } "x"', "Иван", "Иван", "Иван"]); write(user(6, "Old", 0, 20), user(7, "Newest", 0, 30)); self.assertEqual(steam_name([self.steam], 0), "Newest")
        write(user(6, "", 1, 20)); self.assertEqual(steam_name([self.steam], 0), ""); f.write_text("garbage"); self.assertEqual(steam_name([self.steam], 6), "")
    def test_moved_game_wins_over_leftover_folder(self):
        install(self.steam, manifest=False); other = install(self.d / "Lib Æ")
        path = str(self.d / "Lib Æ").replace("\\", "\\\\")
        (self.steam / "steamapps" / "libraryfolders.vdf").write_text(f'"1" {{ "path"  "{path}" }}', "utf-8")
        self.assertEqual(find_game([self.steam]), other)
    def test_nothing_found(self): self.assertIsNone(find_game([self.steam]))
    def test_any_sensible_choice_works(self):
        game = install(self.d / "Lib")
        for c in (game, game / "game", game / "game" / "csgo", self.d / "Lib", self.d / "Lib" / "steamapps", game.parent):
            self.assertEqual(game_from_choice(c), game, c)
        self.assertIsNone(game_from_choice(self.steam))
    def test_panel(self):
        auto, mine = install(self.d / "Auto"), install(self.d / "Mine")
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", find_game=lambda: auto,
                                 Translator=mock.Mock(side_effect=RuntimeError("not needed"))), mock.patch.object(A.App, "run_tray", lambda s: None):
            a = A.App(); a.window.go("Text"); a.root.update()
            self.assertIn("detected automatically", a.log_status.get()); self.assertTrue(a.log_missing); self.assertTrue(a.window.help_card.winfo_manager()); a.window.go("Settings")
            self.assertEqual(str(a.window.auto_button["state"]), "disabled")
            with mock.patch.object(A.filedialog, "askdirectory", return_value=str(mine / "game")): a.choose_game()
            self.assertEqual(a.follower.path.parents[2], mine); self.assertEqual(A.load_settings()["game_folder"], str(mine))
            with mock.patch.object(A.filedialog, "askdirectory", return_value=str(self.steam)), mock.patch.object(A.messagebox, "showwarning") as w: a.choose_game()
            w.assert_called_once(); self.assertEqual(a.settings["game_folder"], str(mine))
            a.settings["game_folder"] = str(self.d / "gone"); a.follow()
            self.assertIn("folder is gone", a.log_status.get()); self.assertEqual(a.follower.path.parents[2], auto)
            a.auto_game(); self.assertEqual(a.settings["game_folder"], "")
            with mock.patch.object(A, "find_game", lambda: None): a.follow()
            self.assertIn("Could not find", a.log_status.get()); a.window.go("Text"); self.assertTrue(a.window.lost_box.winfo_manager()); a.follow(); a.window.sync(); a.root.update(); a.quit()

unittest.main()
