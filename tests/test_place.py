"""Where the overlay goes, on one or two monitors; sending phrases through GitHub; and waiting for the end of a match."""
import sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import cs2trans.app as A
import phrases
from cs2trans import overlay as O, report
from cs2trans.chatlog import LogFollower
from cs2trans.share import Sharer
from cs2trans.style import samples

SCREENS = [(0, 0, 2560, 1440), (2560, 0, 4480, 1080), (0, -1080, 1920, 0)]
def screens(x, y): return min(SCREENS, key=lambda s: max(s[0] - x, x - s[2] + 1, 0) + max(s[1] - y, y - s[3] + 1, 0))

class Place(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name)
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=mock.Mock(side_effect=RuntimeError("not needed"))),
                  mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(O, "screen_at", screens)): p.start(); self.addCleanup(p.stop)
        self.errors = []
        old_hook = sys.excepthook; sys.excepthook = lambda *e: self.errors.append(e); self.addCleanup(setattr, sys, "excepthook", old_hook)
        self.a = A.App(d / "l"); self.a.window.go("Text"); self.o = self.a.overlay
        self.addCleanup(lambda: self.assertEqual(self.errors, []))
    def box(self):
        self.a.root.update(); w = self.o.win; g = w.geometry()
        return g.x(), g.y(), g.x() + g.width(), g.y() + g.height()
    def drag(self, x, y):
        o = self.o; bx, by, *_ = self.box(); e = lambda X, Y: mock.Mock(x_root=X, y_root=Y, widget=o.example)
        bar = 0 if o.settings["grow_down"] else o.bar.sizeHint().height()
        o._grab(e(bx + 30, by + bar + 5)); o._drag(e(bx + 60, by)); o._layout(); o._drag(e(x + 30, y + 5)); o._drop(e(x + 30, y + 5)); self.a.root.update()
    def test_everywhere(self):
        o, a = self.o, self.a; o.toggle_move(); self.a.root.update(); self.assertTrue(o.win.isVisible())
        h = o.example.sizeHint().height()
        for x, y, down in ((50, 40, True), (1500, 1300, False), (2600, 10, True), (3900, 900, False), (100, -1000, True), (200, -300, False)):
            with self.subTest((x, y)):
                if not o.moving: o.toggle_move()
                self.drag(x, y); self.assertEqual(o.settings["grow_down"], down)
                o.toggle_move(); a.shown(*samples()[0]); one = self.box(); a.shown(*samples()[1]); two = self.box()
                sx, sy, ex, ey = screens(x, y); self.assertTrue(sx <= two[0] and two[2] <= ex and sy <= two[1] and two[3] <= ey, (two, (x, y)))
                self.assertEqual(one[1 if down else 3], two[1 if down else 3])
                if y + h < ey: self.assertLessEqual(abs(two[1 if down else 3] - (y if down else y + h)), 16)
                o.clear()
        self.assertEqual(A.load_settings()["bottom"], a.settings["bottom"]); a.quit()
    def test_monitor_gone_done_and_reset(self):
        o, a = self.o, self.a; a.settings.update(x=3900, right=4400, bottom=900, top=800); a.shown(*samples()[0])
        with mock.patch.object(O, "screen_at", lambda x, y: SCREENS[0]): o._layout(); b = self.box(); self.assertLessEqual(b[2], 2560)
        o.toggle_move(); a.settings["style"]["size"] = 20; o.apply(); self.assertTrue(o.moving); o.done.click(); self.assertFalse(o.moving)
        o.reset(); self.assertTrue(o.moving); self.assertEqual((a.settings["x"], a.settings["grow_down"]), (20, False)); o.toggle_move(); a.quit()
    def test_voice_apart(self):
        a, o = self.a, self.o
        say = lambda x: a.shown(A.VoiceMessage("", "VOICE", "Teammate", False, "Идём"), x, "Russian")
        say("together"); self.assertIn("together", o.message_texts()); self.assertIsNone(a.voice_overlay)
        a.window.go("Overlay"); page = a.window.appearance
        shown = lambda: [txt for txt, _ in page.preview.rendered]
        self.assertIn("[VOICE] Teammate ", shown()); self.assertIn("[CT] Ivan ", shown())
        page.apart.set(True); page.toggle_apart(); v = a.voice_overlay; self.assertTrue(a.settings["voice_apart"])
        say("apart"); self.assertIn("apart", v.message_texts()); self.assertNotIn("apart", o.message_texts())
        a.shown(*samples()[0]); self.assertEqual(len(v.items), 1)
        self.assertIn("[VOICE] Teammate ", shown()); page.pick_box("voice"); self.assertEqual((page.page_now.get(), page.part.get()), ("look", "voice"))
        page.voice.vars["size"].set("30"); page.draw_now(); self.assertEqual((a.settings["voice_style"]["size"], a.settings["style"]["size"]), (30, 14))
        self.assertLess(page.preview.shown, 1); r = page.preview.content_rect
        self.assertTrue(r.left() >= 0 and r.top() >= 0 and r.right() <= page.preview.WIDTH and r.bottom() <= page.preview.HEIGHT)
        self.assertEqual(v.items[0][1].style_data["size"], 30)
        o.toggle_move(); self.assertTrue(v.moving); text = a.settings["x"], a.settings["bottom"]
        e = lambda X, Y: mock.Mock(x_root=X, y_root=Y, widget=v.example); a.root.update(); x, y = v.win.x(), v.win.y()
        v._grab(e(x + 9, y + 60)); v._drag(e(700, 700)); v._drop(e(700, 700)); a.root.update()
        self.assertEqual(a.settings["voice_place"]["x"], 691); self.assertEqual((a.settings["x"], a.settings["bottom"]), text)
        v.done.click(); self.assertEqual((o.moving, v.moving), (False, False))
        a.toggle_overlay(); self.assertFalse(v.win.isVisible()); a.toggle_overlay(); v._layout(); self.assertTrue(True)
        a.save(); s = A.load_settings(); self.assertEqual((s["voice_place"]["x"], s["voice_apart"], s["voice_style"]["size"]), (691, True, 30))
        o.reset(); self.assertTrue(v.moving); self.assertNotEqual(a.settings["voice_place"]["x"], 691); o.toggle_move()
        page.apart.set(False); page.toggle_apart(); self.assertEqual((v.items, v.win.isVisible(), o.partner), ([], False, None))
        say("again"); self.assertIn("again", o.message_texts()); a.quit()
    def test_says_what_it_does(self):
        a, o = self.a, self.o
        a.game_state("PAUSEMENU", "INGAME"); self.assertEqual(o.items, [])
        a.game_state("LOADINGSCREEN", "INGAME"); self.assertIn("CS2 Chat Translator is on", o.message_texts()); self.box(); self.assertTrue(o.win.isVisible())
        a.toggle_overlay(); self.assertIn("Overlay off", o.message_texts()); self.assertTrue(o.win.isVisible()); self.assertFalse(a.window.hidden_box.isHidden())
        o.flash = 0; o._layout(); self.assertFalse(o.win.isVisible())
        a.game_state("LOADINGSCREEN", "INGAME"); self.assertFalse(o.win.isVisible())
        a.test(); self.assertTrue(o.visible); self.assertTrue(o.win.isVisible()); self.assertTrue(a.window.hidden_box.isHidden()); a.quit()
    def test_send_button(self):
        a = self.a
        with mock.patch.object(A.report, "repo", lambda: "a/b"), mock.patch("cs2trans.update.repo", lambda: "a/b"), mock.patch.object(A.os, "startfile") as start:
            a.window.go("Settings"); a.window.send_button.click(); start.assert_not_called(); self.assertIn("Nothing", a.window.send_button.text())
            a.unknown.add("симпл ебашит", "Russian", "simple", "why"); a.unknown.add("Ivan где", "Russian", "x", "why"); a.players["Ivan"] = True
            a.window.send_button.click()
            q = parse_qs(urlparse(start.call_args[0][0]).query); self.assertIn("симпл ебашит", q["body"][0]); self.assertNotIn("Ivan", q["body"][0])
            self.assertEqual(A.clipboard_get(), q["body"][0])
        a.quit()

class Scaling(unittest.TestCase):
    PLACE = {"x": 20, "right": 1500, "bottom": 864, "top": 700}
    def test_places_of_earlier_versions(self):
        s = {**self.PLACE, "voice_place": {**self.PLACE, "x": 1690}, "chat_place": "690x840+2700+300"}
        O.from_pixels(s, [(0, 0, 1707, 960, 1.5), (2560, 0, 1920, 1080, 1.0)])
        self.assertEqual([s[k] for k in ("x", "right", "bottom", "top")], [13, 1000, 576, 467]); self.assertEqual(s["voice_place"]["x"], 1127)
        self.assertEqual(s["chat_place"], "690x840+2700+300")
        same = {**self.PLACE, "voice_place": {}, "chat_place": ""}; O.from_pixels(same, [(0, 0, 2560, 1440, 1.0)]); self.assertEqual(same["bottom"], 864)
    def test_nearest_screen(self):
        self.assertEqual([O._nearest(x, y, SCREENS) for x, y in ((5, 5), (4000, 1300), (100, -5000), (9999, 10))], [SCREENS[0], SCREENS[1], SCREENS[2], SCREENS[1]])
    def test_emoji_in_a_long_word(self):
        from cs2trans.widgets import ensure_app
        ensure_app(); word = "a\U0001f600" * 60; font = O._make_font({"font": "Segoe UI", "bold": False, "italic": False}, 14)
        lines = O._layout_runs([(word, font, None)], 200); self.assertGreater(len(lines), 2); self.assertEqual("".join(seg[1] for _, _, segs in lines for seg in segs), word)

class Sending(unittest.TestCase):
    def test_list_and_back(self):
        rows = [{"times_seen": n, "language": "Russian", "message": f'слово ``` "{n}", да', "app_translation": "x,y", "why": "w"} for n in range(1, 400)] + [{"times_seen": 999, "language": "?", "message": "www.site.ru", "app_translation": "", "why": ""}]
        n, text, link = report.make(rows, "English"); self.assertEqual(n, 300); self.assertLess(len(link), report.LINK); self.assertLess(len(text), 65000); self.assertNotIn("site.ru", text)
        back = report.read(text.replace("\n", "\r\n")); self.assertEqual((len(back), back[0]["times_seen"], back[0]["message"]), (300, "399", 'слово \'\'\' "399", да'))
        self.assertEqual(report.read("hello"), []); self.assertEqual(report.make([], "English")[0], 0)
        m = phrases.merge([{"body": text}, {"body": text}, {"body": None}, {"body": '```csv\nmessage,times_seen\n=1+1,x\n```'}]); self.assertEqual((len(m), m[0]["times_seen"]), (301, 798)); self.assertIn("'=1+1", [r["message"] for r in m])
    def test_after_the_match(self):
        with tempfile.TemporaryDirectory() as t:
            log = Path(t) / "l"; log.write_bytes(b""); menu, said = [], []; f = LogFollower(log, said.append, on_state=lambda *s: menu.append(s))
            log.write_text("12/23 19:30:16 ChangeGameUIState: CSGO_GAME_UI_STATE_LOADINGSCREEN -> CSGO_GAME_UI_STATE_INGAME\n12/23 20:00:00  [ALL] X\u200e: ChangeGameUIState: A -> CSGO_GAME_UI_STATE_MAINMENU\n", "utf-8"); f.poll(); self.assertEqual((menu, len(said)), ([("LOADINGSCREEN", "INGAME")], 1))
            with open(log, "a") as g: g.write("12/23 20:01:00 ChangeGameUIState: CSGO_GAME_UI_STATE_INGAME -> CSGO_GAME_UI_STATE_MAINMENU\n")
            f.poll(); self.assertEqual(menu[1:], [("INGAME", "MAINMENU")])
            s = Sharer(Path(t) / "w", "http://127.0.0.1:9"); s.add("раз два", "Russian", "x", "y", "English"); s.add("oleg лох", "Russian", "x", "y", "English"); self.assertFalse(s.due)
            s.match_over(["Oleg"]); self.assertTrue(s.due); self.assertEqual([w["message"] for w in s.waiting], ["раз два"])

unittest.main()
