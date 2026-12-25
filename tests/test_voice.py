"""Voice chat, the trial: what is shown, what never leaves the PC, and the helper process."""
import json, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import cs2trans.app as A
from cs2trans.heard import Learned, callouts, differences
from cs2trans import voice

class Fake:
    target, guessed = "English", False
    def __init__(self, *a, **k): self.source = self.doubt = None
    def translate(self, text, spoken=()):
        foreign = "привет" in text.lower(); self.source, self.doubt = ("Russian", ("Russian", "unfamiliar")) if foreign else (None, None); return "hello" if foreign else None
    def language_of(self, text): return "Russian" if "привет" in text.lower() else "English"

def until(true, s=8):
    end = time.time() + s
    while time.time() < end:
        if true(): return True
        time.sleep(.02)
    return False

class VoiceTest(unittest.TestCase):
    def test_misheard(self):
        self.assertEqual(differences("Wanna go be?", "Wanna go B?"), [("wanna go be", "Wanna go B")]); self.assertEqual(differences("lets go there", "lets go right there"), []); self.assertEqual(differences("Russia", "Rush A"), [])
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); f = Path(t.name) / "m.json"; m = Learned(f); m.learn("I think they rotate to be now", "I think they rotate to B now"); m.learn("Russia", "Rush A"); m.learn("он на бане сейчас", "он на банане сейчас")
        for a, b in (("Rotate to be, guys", "Rotate to B, guys"), ("they rotate to be", "they rotate to B"), ("I want to be rich", "I want to be rich"), ("russia!", "Rush A"), ("He is from Russia", "He is from Russia"), ("Он на бане", "Он на банане"), ("он на банере", "он на банере"), ("", "")): self.assertEqual(Learned(f).fix(a), b)
        m.learn("Russia", "Rush B"); self.assertEqual((len(m), m.fix("Russia")), (3, "Rush B")); m.remove(m.snapshot()[-1]); self.assertEqual(Learned(f).fix("Russia"), "Russia")
        f.write_text("{broken", "utf-8"); self.assertEqual(len(Learned(f)), 0); self.assertTrue(f.with_suffix(".damaged.json").is_file())
    def test_download(self):
        """Packages are checked, unpacked and removed; a stopped download goes on; a wrong file is refused."""
        import hashlib, http.server, io, tarfile, zipfile
        bz2 = io.BytesIO(); w = tarfile.open(fileobj=bz2, mode="w:bz2"); i = tarfile.TarInfo("omni-1/model.onnx"); i.size = 5; w.addfile(i, io.BytesIO(b"abcde")); w.close()
        z = io.BytesIO(); w = zipfile.ZipFile(z, "w"); w.writestr("pack-1/a.txt", "x" * 9000); w.close(); parts = {"/p.zip": z.getvalue(), "/m.bin": b"m" * 700_000, "/o.tar.bz2": bz2.getvalue()}
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                data = parts[self.path]; at = int((self.headers["Range"] or "bytes=0-")[6:-1]); self.send_response(206 if at else 200); self.end_headers(); self.wfile.write(data[at:]); seen.append(at)
            def log_message(self, *a): pass
        seen = []; s = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown); u = f"http://127.0.0.1:{s.server_port}"
        f = lambda n, x, folder="": voice.File(n, len(parts[x]), hashlib.sha256(parts[x]).hexdigest(), u + x, folder); t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name) / "Иван"
        with mock.patch.multiple(voice, FOLDER=d, BASIS=[f("p.zip", "/p.zip", "pack-1")], MODELS={"m": [f("m/m.bin", "/m.bin")], "o": [f("o.tar.bz2", "/o.tar.bz2", "omni-1")]}):
            got = []; n = voice.left("m"); self.assertRaises(voice.model.Stopped, voice.download, "m", lambda a, b: got.append(a), lambda: len(got) > 2); self.assertEqual([x.name for x in voice.missing("m")], ["m/m.bin"]); self.assertGreater((d / "m/m.bin.part").stat().st_size, 0)
            voice.download("m", lambda a, b: got.append((a, b)), lambda: False); self.assertEqual((voice.missing("m"), got[-1]), ([], (700_000, 700_000))); self.assertGreater(seen[-1], 0)
            self.assertEqual(sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()), ["m/m.bin", "pack-1/a.txt"])
            voice.download("o", lambda a, b: None, lambda: False); self.assertEqual((voice.folder_of("o"), (d / "omni-1/model.onnx").read_bytes(), voice.missing("o")), (d / "omni-1", b"abcde", [])); self.assertFalse(list(d.glob("*.new")) + list(d.glob("*.part")))
            (d / "m/m.bin").unlink(); parts["/m.bin"] = b"n" * 700_000; self.assertRaises(OSError, voice.download, "m", lambda a, b: None, lambda: False); self.assertFalse(list((d / "m").iterdir()))
    def test_game_voices(self):
        for x in ("(music playing)", "[Музыка]", "Продолжение следует...", "Thanks for watching!", "so we are going to see the children of the children of the children of the children", "Throwing smoke.", "Flashbang!", "Activating the bomb.", "Bomb has been planted.", "Counter-Terrorists win.", "Uh", "", ". "): self.assertIsNone(voice.spoken(x), x)
        for x in ("Привет, идём на Б.", "Let's go B now", "smoke mid please", "Kurwa!"): self.assertEqual(voice.spoken(x), x)
    def helper(self, code):
        """Voice with a stand-in for the helper."""
        states, texts = [], []; v = voice.Voice(lambda text, discord: texts.append(text + " (Discord)" * discord), lambda: states.append(v.state)); t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); f = Path(t.name) / "h.py"
        f.write_text("import sys,json,os\ndef tell(**w): print(json.dumps(w),flush=True)\n" + code)
        for p in (mock.patch.object(voice, "START", [sys.executable, str(f)]), mock.patch.object(voice, "game_pid", lambda: 77), mock.patch.object(voice, "missing", lambda name: [])): p.start(); self.addCleanup(p.stop)
        threading.Thread(target=v.run, daemon=True).start(); return v, states, texts
    def test_helper(self):
        v, states, texts = self.helper(f"assert sys.argv[1:]==['--voice','77',{str(voice.FOLDER / 'parakeet')!r}]\ntell(state='loading');tell(state='listening');tell(text='привет');sys.stdin.read()")
        time.sleep(.1); self.assertEqual((states, v.helper), ([], None)); v.set(True, "parakeet"); self.assertTrue(until(lambda: texts)); self.assertEqual((texts, states), (["привет"], ["waiting", "loading", "listening"]))
        h = v.helper; v.set(False, "parakeet"); self.assertIsNotNone(h.wait(5)); self.assertTrue(until(lambda: v.helper is None)); self.assertEqual(v.state, "")
    def test_discord(self):
        """Only asked for when it is switched on, which starts the helper again; its text says where it comes from."""
        v, _, texts = self.helper("tell(state='listening');tell(text=sys.argv[-1] if '--discord' in sys.argv else 'да',discord='--discord' in sys.argv);sys.stdin.read()"); v.set(True, "parakeet"); self.assertTrue(until(lambda: texts)); h = v.helper
        v.set(True, "parakeet", "vesktop.exe"); self.assertIsNotNone(h.wait(5)); self.assertTrue(until(lambda: len(texts) > 1)); self.assertEqual(texts, ["да", "vesktop.exe (Discord)"]); v.set(False, "parakeet", "vesktop.exe")
        from cs2trans import autostart; run = lambda *p: mock.patch.object(autostart, "_programs", lambda: iter(p))
        with run(("cs2.exe", 5, 1), ("discord.exe", 9, 8), ("discord.exe", 8, 3), ("discord.exe", 11, 8)): self.assertEqual((autostart.discord_pid(), autostart.game_pid()), (8, 5))  # the one that started the others
        with run(("vesktop.exe", 9, 8), ("vesktop.exe", 8, 3), ("firefox.exe", 6, 3)): self.assertEqual((autostart.discord_pid(), autostart.discord_pid("Firefox.exe"), autostart.discord_pid("other.exe")), (8, 6, 0))
        self.assertNotIn("explorer.exe", autostart.open_programs())
        with run(("explorer.exe", 3, 1)): self.assertEqual((autostart.discord_pid(), autostart.game_pid()), (0, 0))
    def test_two_sounds(self):
        """The helper with stand-ins: Discord comes, cannot be heard at first, and goes; the game is heard all the time."""
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); f = Path(t.name) / "h.py"
        f.write_text(f"import sys, time\ndef assert_auto(name): assert name == ''\nsys.path.insert(0, {str(ROOT)!r})\nfrom cs2trans import voice, gamesound\nbegan = time.monotonic(); tries = []; clock = time.monotonic; voice.time.monotonic = lambda: began + (clock() - began) * 10\n"
                     "voice.game_pid = lambda: 5 if clock() - began < 4 else 0; voice.discord_pid = lambda name: assert_auto(name) or 9 if clock() - began < 2.5 else 0\n"
                     "class Ears:\n    def __init__(self, folder, places): assert places == 2\n    def add(self, sound, place=0): return [(sound, .1)]\n"
                     "class Sound:\n    def __init__(self, pid):\n        self.pid = pid; tries.append(pid)\n        if tries == [5, 9]: raise OSError('not yet')\n    def read(self): return 'игра' if self.pid == 5 else 'дискорд'\n    def close(self): voice._tell(closed=self.pid)\n"
                     "voice.Ears = Ears; gamesound.GameSound = Sound; voice.listen(5, 'x', 'auto')\n", "utf-8")
        p = voice.subprocess.Popen([sys.executable, str(f)], stdin=-1, stdout=-1); self.addCleanup(p.kill); self.addCleanup(p.stdin.close); self.addCleanup(p.stdout.close); out = []; r = threading.Thread(target=lambda: out.extend(json.loads(x) for x in p.stdout), daemon=True); r.start()
        self.assertEqual(p.wait(12), 0); r.join(5); said = [(x["text"], x.get("discord", False)) for x in out if "text" in x]; self.assertEqual(set(said), {("игра", False), ("дискорд", True)}); self.assertIn({"closed": 9}, out); self.assertEqual(said[-1], ("игра", False)); self.assertFalse([x for x in out if "error" in x])
    def test_helper_fails(self):
        v, states, _ = self.helper("tell(state='loading');tell(error='no sound');sys.exit(1)"); v.set(True, "parakeet"); self.assertTrue(until(lambda: v.state == "failed")); self.assertEqual(v.error, "no sound"); v.set(False, "parakeet"); self.assertEqual((v.state, v.error), ("", ""))
    def test_ends_with_the_game(self):
        """The helper itself, with stand-ins for the model and the sound: it must be gone soon after the game, while the app still holds the line open."""
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); f = Path(t.name) / "h.py"
        f.write_text(f"import sys; sys.path.insert(0, {str(ROOT)!r})\nfrom unittest import mock; from cs2trans import voice, gamesound\nvoice.game_pid = lambda: 0; voice.Ears = lambda *a: mock.Mock(add=lambda *s: [('Привет', .1)]); gamesound.GameSound = mock.Mock()\nvoice.listen(5, 'x')\n", "utf-8")
        p = voice.subprocess.Popen([sys.executable, str(f)], stdin=-1, stdout=-1); self.addCleanup(p.kill); self.addCleanup(p.stdin.close); self.addCleanup(p.stdout.close); out = []; threading.Thread(target=lambda: out.extend(p.stdout), daemon=True).start()
        self.assertEqual(p.wait(12), 0); self.assertTrue(until(lambda: len(out) > 5)); self.assertEqual([json.loads(x) for x in out[:2]], [{"state": "loading"}, {"state": "listening"}]); self.assertEqual(json.loads(out[2])["text"], "Привет")
    def test_callouts(self):
        """What the models wrote for spoken callouts, and sentences that must stay as they are."""
        for said, meant in {"Wanna go be?": "Wanna go B?", "Go be. Go be.": "Go B. Go B.", "Gobi, gobi": "Go B, go B", "2 at be": "2 at B", "3 belong.": "3 B long.", "1b short.": "1 B short.", "He is B-side.": "He is B site.", "Smoke be main.": "Smoke B main.",
                            "Careful, be apps.": "Careful, B apps.", "Fake B. Go a.": "Fake B. Go A.", "A WP mid": "AWP mid", "2 in T-span.": "2 in T spawn.", "Echo round.": "Eco round.", "He's diffusing.": "He's defusing.", "Does two?": "Dust 2?", "chodźmy na be": "Chodźmy na B"}.items():
            for language in ("English", None): self.assertEqual(callouts(said, language), meant)
        for said in ("It's going to be fast.", "You have to be careful.", "Don't be long.", "They could be apps.", "He will be main.", "Let it be.", "That's a long way.", "Go away.", "What a sight!", "It does two damage.", "Do you hear an echo?", "It belongs to me.", "Go along with it.", "theory", "bomba at be", "hadi be"):
            self.assertEqual(callouts(said, "English"), said)
        self.assertEqual([callouts(*x) for x in (("идём на бэ", "Russian"), ("gehen wir auf be", "German"), ("vamos no bê", "Spanish"), ("vamos a be", "Spanish"), ("dos en be", "Spanish"), ("hadi be", "Turkish"), ("может быть", "Russian"))], ["Идём на Б", "Gehen wir auf B", "Vamos no B", "Vamos a B", "Dos en B", "hadi be", "может быть"])
    def test_app(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name); log = d / "console.log"; log.write_text("")
        for p in (mock.patch.multiple(A, SETTINGS_FILE=d / "s.json", UNKNOWN_FILE=d / "u.csv", SHARE_FILE=d / "w.json", Translator=Fake, ASK_AFTER=10**8), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch.object(A.obs, "installed", lambda: False),
                  mock.patch.object(A.update, "check", lambda: None), mock.patch.object(voice, "FOLDER", d / "voice"), mock.patch.object(voice, "game_pid", lambda: 0), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.App, "load_model", lambda s: Fake())): p.start(); self.addCleanup(p.stop)
        (d / "s.json").write_text(json.dumps({"guide_done": True, "share": True, "share_asked": True, "only_translated": False, "app_language": "en", "ignore_name": "Teammate"})); a = A.App(log); errors = []; a.root.report_callback_exception = lambda *e: errors.append(e)
        def go(n):
            end = time.time() + 5
            while len(a.voices) < n and time.time() < end: a.root.update(); time.sleep(.01)
            a.root.update()
        a.voice.heard("Привет"); go(1); a.voice.heard("hello there"); go(2)
        self.assertEqual([(e["msg"].name, e["result"]) for e in a.voices], [("Teammate", "hello"), ("Teammate", None)]); self.assertEqual(len(a.overlay.items), 2)  # the whole chat was asked for: English speech too
        a.settings["only_translated"] = True; a.voice.heard("hello again"); go(3); a.voice.heard("Привет"); go(4); self.assertEqual((len(a.overlay.items), a.voices[2]["why"]), (3, "not shown: nothing to translate")); a.settings["only_translated"] = False; a.voices.pop(); a.voices.pop()
        self.assertEqual((len(a.unknown), a.sharer.waiting, a.players, a.last_shown), (0, [], {}, None))
        self.assertEqual(len(a.history), 0); a.window.go("Voice"); a.root.update(); w = a.window; said = lambda: w.voices.view.get("1.0", "end"); self.assertIn("hello\nПривет", said()); self.assertLess(said().index("hello there"), said().index("Привет")); self.assertTrue(w.voice_models.winfo_manager())
        # languages to leave out: ticked in a list that stays open, checked before translating
        p = w.voice_hidden; p.open(); a.root.update(); p.search.set("engl"); self.assertEqual(p.found[0], "English"); p._take(); self.assertIsNotNone(p.win); self.assertIn("\u2713", p.list.get(0)); p.search.set("russian"); p._take(); self.assertEqual(A.load_settings()["voice_hidden"], ["English", "Russian"])
        p._take(); p.close(); self.assertEqual(a.settings["voice_hidden"], ["English"]); shown = len(a.overlay.items); a.voice.heard("hello there"); a.voice.heard("Привет"); go(3); self.assertEqual((len(a.voices), a.voices[-1]["msg"].text, len(a.overlay.items)), (3, "Привет", shown + 1))
        p.open(); self.assertEqual(p.options[0], "English"); p._mark(0); p._take(); p.close(); self.assertEqual(a.settings["voice_hidden"], []); a.voices.pop()
        a.voice.heard("Wanna go be?"); go(3); self.assertEqual(a.voices[-1]["msg"].text, "Wanna go B?"); a.voices.pop()  # callouts are put right first
        # the filter: the overlay hides it, the page does not
        w.go("Overlay"); w.go("Stream"); self.assertEqual((a.settings["filter"], a.settings["obs_filter"]), ("", "")); w.filter._use("all"); w.look.filter._use("slurs"); self.assertEqual((A.load_settings()["filter"], a.settings["obs_filter"]), ("all", "slurs")); w.go("Voice")
        a.set_chat_window(True); label = lambda x: [x["text"]] if x.winfo_class() == "Label" else sum(map(label, x.winfo_children()), []); a.voice.heard("Привет, you idiot"); go(3); self.assertIn("Привет, you ***", label(a.overlay.items[-1][1])); self.assertEqual(a.voices[-1]["msg"].text, "Привет, you idiot"); self.assertIn("you ***", a.chat.view.get("1.0", "end")); w.filter._use(""); self.assertIn("you idiot", a.chat.view.get("1.0", "end")); w.look.filter._use(""); a.set_chat_window(False); a.voices.pop()
        # Misheard: the line itself, and the same words from now on
        a.voice.heard("One heven low, привет"); go(3); w.go("Voice"); a.root.update(); v = w.voices; self.assertIn("Misheard", said()); v.edit(a.voices[-1]); self.assertEqual(v.text.get(), "One heven low, привет"); self.assertFalse(v.saved.winfo_manager()); v.text.set("One heaven low, привет"); v.save()
        end = time.time() + 5
        while "heaven" not in said() and time.time() < end: a.root.update(); time.sleep(.01)
        self.assertIn("hello\nOne heaven low, привет", said()); self.assertNotIn("heven", said()); a.voices.pop(); a.voice.heard("one heven dead"); go(3); self.assertEqual(a.voices[-1]["msg"].text, "one heaven dead"); a.voices.pop()
        self.assertTrue((d / A.MISHEARD_FILE).is_file()); self.assertEqual((len(a.unknown), a.sharer.waiting), (0, [])); v.show(True); self.assertIn("One heaven\none heven", said()); self.assertIn("Back to voice chat", said())
        name = next(n for n, r in v.shown.items() if r); at = v.view.bbox(v.view.tag_nextrange("link", v.view.tag_ranges(name)[0])[0]); at and v._click(mock.Mock(x=at[0] + 2, y=at[1] + 2)); at or a.misheard.remove(v.shown[name]); self.assertEqual(len(a.misheard), 0); v.show(False)
        # Discord: off until switched on, and named
        self.assertFalse(a.settings["voice_discord"]); w.discord_switch.invoke(); self.assertEqual((a.voice.discord, A.load_settings()["voice_discord"], w.discord_program.winfo_manager()), ("auto", True, "pack")); w.discord_program.open(); self.assertEqual(w.discord_program.options[0], ""); w.discord_program._use("vesktop.exe"); w.discord_program.close(); self.assertEqual((a.voice.discord, A.load_settings()["voice_program"]), ("vesktop.exe", "vesktop.exe")); w.discord_program.chosen(""); w.discord_switch.invoke(); self.assertEqual((a.voice.discord, w.discord_program.winfo_manager()), (None, ""))
        a.voice.heard("Привет там", True); go(3); self.assertEqual((a.voices[-1]["msg"].name, a.last_shown, a.players), ("Discord", None, {})); self.assertIn("Discord   Russian\tMisheard\nhello\nПривет там", said())
        # the switch warns first, and stays off if the answer is no
        with mock.patch.object(A.messagebox, "askyesno", return_value=False) as ask: w.voice_switch.invoke(); self.assertIn("performance", ask.call_args[0][1]); self.assertFalse(a.settings["voice"]); self.assertFalse(w.voice_switch.instate(["selected"]))
        with mock.patch.object(A.messagebox, "askyesno", return_value=True) as ask: w.voice_switch.invoke(); self.assertTrue(a.settings["voice"]); w.voice_switch.invoke(); self.assertFalse(a.settings["voice"]); self.assertEqual(ask.call_count, 1)
        a.set_voice(True); a.root.after(300, a.root.quit); a.root.mainloop(); self.assertEqual(a.voice.state, "missing"); self.assertTrue(json.loads((d / "s.json").read_text("utf-8"))["voice"])
        # picking a model that is not there downloads it, the others wait, and then it is used
        b = a.window.voice_buttons; self.assertIn("MB", b["Parakeet"]["text"]); size = b["Whisper"]["text"]; w.voice_versions["Whisper"].set("whisper-tiny"); w.sync(); self.assertNotEqual(b["Whisper"]["text"], size); go_on, stop = threading.Event(), []
        def load(name, progress, stopped):
            progress(5_000_000, 10_000_000); go_on.wait(5)
            if stopped(): raise A.model.Stopped
            for f in voice.missing(name): p = voice.FOLDER / (f.folder or f.name); p.mkdir(parents=True) if f.folder else (p.parent.mkdir(parents=True, exist_ok=True), p.open("wb").truncate(f.size))
        def wait(true):
            end = time.time() + 6
            while not true() and time.time() < end: a.root.update(); time.sleep(.01)
            self.assertTrue(true())
        with mock.patch.object(voice, "download", load):
            b["Whisper"].invoke(); wait(lambda: "50%" in a.voice_text["whisper-tiny"]); self.assertEqual((b["Whisper"]["text"], str(b["Parakeet"]["state"])), ("Stop", "disabled")); b["Whisper"].invoke(); go_on.set()
            wait(lambda: not a.voice_getting); self.assertEqual((a.settings["voice_model"], a.voice.state), ("parakeet", "missing")); self.assertIn("Stopped", a.voice_text["whisper-tiny"])
            b["Whisper"].invoke(); wait(lambda: a.voice.state == "waiting"); self.assertEqual((a.settings["voice_model"], b["Whisper"]["text"], str(b["Parakeet"]["state"])), ("whisper-tiny", "In use", "normal")); self.assertFalse(w.voice_models.winfo_manager()); w.voice_change.invoke(); self.assertTrue(w.voice_models.winfo_manager()); a.voice.heard("Привет ещё"); go(4); self.assertIn("Привет ещё", said())
            w.voice_versions["Vosk"].set("vosk-tr"); a.window.sync(); b["Vosk"].invoke(); wait(lambda: a.settings["voice_model"] == "vosk-tr"); self.assertEqual(b["Whisper"]["text"], "Use")
            # the user's own model: a wrong folder is refused, one that does not load is not used, a good one is
            own = d / "Мой"; own.mkdir(); pick = lambda: w.voice_own.invoke()
            with mock.patch.object(A.filedialog, "askdirectory", return_value=str(own)), mock.patch.object(voice, "check", side_effect=["bad file", ""]) as check:
                pick(); a.root.update(); self.assertIn("cannot use this folder", a.voice_text["own"]); check.assert_not_called(); self.assertEqual(a.settings["voice_folder"], "")
                (own / "tokens.txt").write_text("a 0"); [(own / f"{x}.onnx").write_bytes(b"x") for x in ("encoder", "decoder", "joiner")]
                pick(); wait(lambda: not a.voice_getting); self.assertIn("bad file", a.voice_text["own"]); self.assertEqual(a.settings["voice_model"], "vosk-tr"); self.assertEqual(str(b["own"]["state"]), "normal")
                b["own"].invoke(); wait(lambda: a.settings["voice_model"] == "own"); self.assertEqual((a.voice.model, a.voice.state, b["own"]["text"], A.load_settings()["voice_folder"]), (str(own), "waiting", "In use", str(own)))
            [x.unlink() for x in own.iterdir()]; a.set_voice(True); self.assertEqual(a.voice.state, "failed"); w.sync(); b["Parakeet"]["state"]
        a.set_voice(False); a.root.update(); self.assertEqual(errors, []); a.quit()
    def test_gamesound_timeout(self):
        from cs2trans import gamesound
        with mock.patch.object(gamesound.threading, "Thread", return_value=mock.Mock()), mock.patch.object(gamesound.threading.Event, "wait", return_value=False):
            with self.assertRaisesRegex(OSError, "no answer from Windows"):
                gamesound.GameSound(123)

if __name__ == "__main__": unittest.main()
