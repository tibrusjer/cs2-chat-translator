"""Sending phrases: consent, the privacy filter, the server, and adding translations to the slang lists."""
import csv, json, os, shutil, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import cs2trans.app as A
import phrases
from cs2trans.chatlog import ChatMessage
from cs2trans import share
from cs2trans.languages import LANGUAGES
from cs2trans.share import Sharer, safe_to_share, teaches

class Share(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
    def server(self):
        p = subprocess.Popen(["node", "--no-warnings", str(ROOT / "tests/worker_local.mjs")], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.stdout.close); self.addCleanup(p.wait); self.addCleanup(p.kill)
        return f"http://127.0.0.1:{int(p.stdout.readline())}"
    def post(self, url, body, token=None):
        try: return urllib.request.urlopen(urllib.request.Request(url, body, {"Authorization": f"Bearer {token}"} if token else {})).status
        except urllib.error.HTTPError as e: e.close(); return e.code
    def test_filter(self):
        for s in ("го на www.site.ru", "free skins steamgift.com", "мой номер +7 912 345-67-89", "a@b.pl", "add me nick#1234", "@durov пиши", "Ivan ты где", "x" * 201):
            self.assertFalse(safe_to_share(s, ["Ivan", "me"]), s)
        for s in ("пожинай говно", "2 на б 20 хп", "ez 13-0", "ivanov где", "ну че там. го б"): self.assertTrue(safe_to_share(s, ["Ivan", "", "я"]), s)
    def test_names_and_addresses(self):
        """Also a part of a name, a name next to an accusation, and players who never write."""
        names = ["Vexor | skins.gg", "★ mirko_99 ★", "Yellow Duck", "Саша Белый"]
        for s in ("do i do everything myself vexor?", "MIRKO you are a bot", "саша иди на б", "grubnak wh", "kick grubnak", "join 10.20.3.4", "server.eu is better"): self.assertFalse(safe_to_share(s, names), s)
        for s in ("yellow, wake up", "kick him pls", "report the cheater", "off wh", "mid.it was easy", "вексор где", "he is cheating on long again"): self.assertTrue(safe_to_share(s, names), s)
    def test_what_teaches(self):
        for s in ("gg", "Okay, okay.", "♡ Good Game & Have a Nice Day ♡", "now ᴘʟᴀʏɪɴɢ: Who asked ◄◄ ►►"): self.assertFalse(teaches(s), s)
        for s in ("Send your", "I'm the", "No sc", "Grenade h", "Monster to"): self.assertFalse(teaches(s, True), s)
        for s in ("Two long, one B", "last one ct", "Can you cover mid for me?", "иди на базу", "Rush B"): self.assertTrue(teaches(s, True), s)
        self.assertTrue(teaches("what is that for")); self.assertTrue(teaches("你在干什么"))
    def test_names_in_every_language(self):
        """An odd word next to an accusation, and names with the endings that languages with cases give them."""
        for s in ("wyrzućcie grubnaka", "кик Гена", "meldet grubnak", "echen a grubnak", "signalez grubnak", "prijavi grubnaka", "grubnak csal", "διώξτε grubnak", "potkikaa grubnak", "anmäl grubnak", "grubnak hileci", "nahlaste grubnaka", "скаржтесь Грубнак", "segnalate grubnak", "praneškit grubnak"):
            self.assertFalse(safe_to_share(s), s)
        for s in ("zgłoście go proszę", "кикните его пожалуйста", "meldet den bitte", "echen a este", "signalez le svp", "prijavite ga molim", "csaló ez", "διώξτε τον παρακαλώ", "potkikaa se pois", "anmäl honom snälla", "atın şunu lütfen", "nahlaste ho prosím"):
            self.assertTrue(safe_to_share(s), s)
        names = ["Marek", "Саша", "Γιώργος", "Pekka", "Jonas", "Mehmet"]
        for s in ("daj broń Markowi szybko tam", "отдай авик Саше на базе", "πες στον Γιώργο να έρθει εδώ", "anna ase Pekalle nyt heti", "pasakyk Jonui kad eitų ten", "mehmete silah verin hemen orada"):
            self.assertEqual(safe_to_share(s, names), "Pekalle" in s, s)  # Pekka, Pekalle: letters that change inside a name are not followed
        self.assertFalse(safe_to_share("anna ase Pekkalle nyt heti", names))
    def test_every_language_of_europe(self):
        data = json.loads((ROOT / "cs2trans/sharing.json").read_text("utf-8")); languages = set(data["unfinished"]) | set(data["same"]); self.assertLessEqual(languages, set(LANGUAGES))
        codes = """als ast azj bak bel bos bul cat ces crh cym dan deu ell eng est eus fao fin fra fur gla gle glg hrv hun hye isl ita kat kaz lij lim lit lmo ltg ltz lvs mkd mlt nld nno nob oci pol por ron rus scn
                   slk slv spa srd srp swe szl tat tur ukr vec ydd""".split()
        self.assertEqual({LANGUAGES[l][:3] for l in languages}, set(codes))
        self.assertEqual(set(data["accused"]) - {"everywhere"}, set(data["unfinished"])); self.assertEqual(set(data["beside"]) | {"English"}, set(data["unfinished"])); self.assertLessEqual(set(data["same"].values()), set(data["unfinished"]))
        for language, words in data["beside"].items():
            for w in words.split(): self.assertFalse(share._accuses(share._plain(w)), (language, w))
        own = {w for language, words in data["accused"].items() if language not in ("English", "everywhere") for w in map(share._plain, words.split())} - {share._plain(w) for w in (data["accused"]["English"] + " " + data["accused"]["everywhere"]).split()}
        for w in own:  # an ordinary English word must not count as an accusation
            for e in share._english(): self.assertFalse((e.startswith(w[:-1]) if w[-1] == "*" else e == w) and not e.startswith(("report", "cheat", "hack", "kick", "ban")), (w, e))
        for file in (ROOT / "cs2trans/slang").glob("*.json"):
            for phrase in json.loads(file.read_text("utf-8"))["phrases"]:
                if "{" not in phrase and not share.PERSONAL.search(phrase): self.assertTrue(safe_to_share(phrase), (file.stem, phrase))
    def test_cut_off_in_every_language(self):
        for language, words in json.loads((ROOT / "cs2trans/sharing.json").read_text("utf-8"))["unfinished"].items():
            for w in words.split(): self.assertFalse(teaches("grubnak " + w, True, language), (language, w)); self.assertTrue(teaches("grubnak " + w, False, language))
        for s, language in (("idziemy na", "Polish"), ("wir gehen zum", "German"), ("on est dans", "French"), ("идём на", "Russian"), ("είναι στο", "Greek"), ("jdeme przez", "Silesian")): self.assertFalse(teaches(s, True, language), s)
        for s, language in (("zrób to", "Polish"), ("fang an", "German"), ("de er to", "Danish"), ("falta um", "Portuguese"), ("kommer du eller", "Swedish"), ("двое на б", "Russian"), ("dos en a", "Spanish"), ("jdou na A", "Czech")): self.assertTrue(teaches(s, True, language), s)
    def test_offline_keeps_and_no_repeat(self):
        s = Sharer(self.d / "w.json", "http://127.0.0.1:9"); s.add("абв", "Russian", None, "w", "English"); s.add("АБВ", "Russian", None, "w", "English")
        self.assertFalse(s.send()); self.assertEqual(len(Sharer(self.d / "w.json", "x").waiting), 1)
        Sharer(self.d / "n.json", "").add("абв", "Russian", None, "w", "English"); self.assertFalse((self.d / "n.json").exists())
    def test_app_asks_first(self):
        class Fake:
            source, target, doubt, guessed = "Russian", "English", ("Russian", "unsure"), False
            def __init__(self, *_): pass
            def translate(self, text, spoken=()): return "x"
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake, ASK_AFTER=10**8), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"):
            a = A.App(self.d / "none.log")
            def say(n, t):
                a.incoming.put(ChatMessage("", "ALL", n, False, t)); end = time.time() + 5
                while time.time() < end and n not in a.players: a.root.update(); time.sleep(.01)
            say("Oleg", "раз два"); self.assertEqual(a.sharer.waiting, [])  # nothing before consent
            with mock.patch.object(A.messagebox, "askyesno", return_value=True): a.ask_share()
            a.has_joined("Тихий"); say("Petr", "три четыре"); say("Anna", "oleg лох"); say("Anna", "тихий ты где"); self.assertNotIn("Тихий", a.known_players())
            self.assertEqual([w["message"] for w in a.sharer.waiting], ["три четыре"]); self.assertNotIn("Petr", (self.d / "w.json").read_text("utf-8"))
            a.set_share(False); self.assertEqual(a.sharer.waiting, []); self.assertTrue(A.load_settings()["share_asked"]); a.quit()
    def test_training_needs_a_yes(self):
        """Off by default; the switch explains and asks. Never from Discord, never with a name, and gone when it is switched off."""
        class Fake:
            source, target, doubt, guessed = "Russian", "English", None, False
            def __init__(self, *_): pass
            def translate(self, text, spoken=()): return "x"
            def language_of(self, text): return "Russian"
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake, ASK_AFTER=10**8), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"):
            a = A.App(self.d / "none.log"); a.window.go("Settings"); self.assertFalse(a.settings["train"]); shown = []; a.hear_voice = lambda e: shown.append(1); a.read_chat = lambda e: shown.append(1)
            def say(msg):
                n = len(shown); a.incoming.put(msg); end = time.time() + 5
                while time.time() < end and len(shown) == n: a.root.update(); time.sleep(.01)
            chat = lambda n, t: say(ChatMessage("", "ALL", n, False, t)); voice = lambda n, t: say(A.VoiceMessage("", "VOICE", n, False, t))
            chat("Oleg", "раз два"); self.assertEqual(a.samples.waiting, [])
            with mock.patch.object(A.messagebox, "askyesno", return_value=False) as ask: a.window.train.click()
            self.assertIn("train a custom model for translation and localization", ask.call_args[0][1]); self.assertFalse(a.settings["train"]); self.assertFalse(a.window.train.variable.get()); chat("Oleg", "раз три"); self.assertEqual(a.samples.waiting, [])
            with mock.patch.object(A.messagebox, "askyesno", return_value=True): a.window.train.click()
            self.assertTrue(A.load_settings()["train"]); self.assertFalse(a.settings["share"])
            chat("Petr", "три четыре"); chat("Anna", "oleg лох"); chat("Anna", "gg"); chat("Anna", "пиши на www.site.ru мне"); voice("Teammate", "иди на базу"); voice("Discord", "это частный разговор")
            self.assertEqual([(w["message"], w["why"], w["translation"]) for w in a.samples.waiting], [("три четыре", "chat", ""), ("иди на базу", "voice", "")]); self.assertEqual(a.sharer.waiting, [])
            text = (self.d / "training_waiting.json").read_text("utf-8"); self.assertNotIn("Petr", text); self.assertNotIn("частный", text)
            a.window.train.click(); self.assertEqual((a.samples.waiting, a.settings["train"]), ([], False)); chat("Petr", "пять шесть"); self.assertEqual(a.samples.waiting, []); a.quit()
    def test_only_gathering(self):
        """Nothing on screen or on the stream and no translating, but the chat is collected. Ends when the user takes back their yes."""
        did = []
        class Fake:
            source, target, doubt, guessed = "Russian", "English", None, False
            def __init__(self, *_): pass
            def translate(self, text, spoken=()): did.append(text); return "x"
            def language_of(self, text): return "Russian"
            def rest(self): did.append("rest")
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake, ASK_AFTER=10**8), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.voice, "missing", lambda name: [1]):
            a = A.App(self.d / "none.log"); w = a.window; w.go("Settings"); a.set_voice_apart(True); fed = []; a.feed.add = lambda *x: fed.append(x)
            def say(msg):
                n = len(a.history) + len(a.voices); a.incoming.put(msg); end = time.time() + 5
                while time.time() < end and len(a.history) + len(a.voices) == n: a.root.update(); time.sleep(.01)
                a.root.update()
            chat = lambda t: say(ChatMessage("", "ALL", "Petr", False, t)); chat("раз два"); self.assertEqual((len(a.overlay.items), len(fed)), (1, 1))
            a.settings["gather_only"] = True; chat("два три"); self.assertEqual(len(a.overlay.items), 2); a.settings["gather_only"] = False  # means nothing without the yes
            with mock.patch.object(A.messagebox, "askyesno", return_value=False): w.gather.click()
            self.assertEqual((a.settings["gather_only"], a.settings["train"], w.gather.variable.get()), (False, False, False))
            with mock.patch.object(A.messagebox, "askyesno", return_value=True): w.gather.click()
            self.assertEqual((a.settings["train"], w.gather.variable.get(), w.train.variable.get(), a.settings["voice"]), (True, True, True, False)); self.assertTrue(A.load_settings()["gather_only"]); self.assertEqual(a.overlay.items, []); did.clear()
            chat("три четыре"); say(A.VoiceMessage("", "VOICE", "Teammate", False, "иди на базу")); a.overlay.notice("x"); a.toggle_overlay(); a.test(True)
            self.assertEqual((a.overlay.items, a.overlay.partner.items, len(fed), a.overlay.visible), ([], [], 2, True)); self.assertNotIn("три четыре", did); self.assertEqual(w.current, "Text")
            self.assertEqual([x["message"] for x in a.samples.waiting], ["три четыре", "иди на базу"]); self.assertEqual((a.history[-1]["language"], a.history[-1]["result"]), ("Russian", None)); self.assertFalse(w.gather_box.isHidden()); self.assertTrue(a.said[0].startswith("Gathering"))
            w.go("Settings"); w.train.click(); self.assertFalse(a.settings["gather_only"]); self.assertTrue(a.said[0].startswith("Ready")); chat("пять шесть"); self.assertEqual((len(a.overlay.items), did[-1]), (1, "пять шесть")); w.go("Text"); self.assertTrue(w.gather_box.isHidden()); a.quit()
    def test_switched_off(self):
        """Nothing is read, translated, shown, listened to or collected, also after a restart. The menu shows it in colour."""
        did, voices = [], []
        class Fake:
            source, target, doubt, guessed = "Russian", "English", None, False
            def __init__(self, *_): pass
            def translate(self, text, spoken=()): did.append(text); return "x"
            def language_of(self, text): return "Russian"
            def rest(self): did.append("rest")
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake, ASK_AFTER=10**8), mock.patch.object(A.Voice, "set", lambda s, on, *x: voices.append(on)), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.voice, "missing", lambda name: [1]):
            def start():
                a = A.App(self.d / "none.log"); a.window.go("Text"); wait(a, lambda: a.said[0].startswith(("Ready", "Off"))); return a
            def wait(a, done, s=5):
                end = time.time() + s
                while time.time() < end and not done(): a.root.update(); time.sleep(.01)
                a.root.update()
            a = start(); w = a.window; look = lambda: (w.power.text(), w.power.mode == "translating" or w.power.isChecked(), w.power.mode == "gathering", w.power.mode == "waiting", not w.off_box.isHidden())
            say = lambda text: a.incoming.put(ChatMessage("", "ALL", "Petr", False, text)); self.assertEqual(look(), ("Translating", True, False, False, False)); a.settings["voice"] = a.settings["train"] = True; say("раз два"); wait(a, lambda: a.overlay.items); self.assertEqual(len(a.overlay.items), 1)
            w.power.click(); self.assertEqual((look(), a.overlay.items, voices[-1]), (("Off", False, False, False, True), [], False)); wait(a, lambda: did[-1] == "rest"); a.samples.waiting.clear(); say("два три"); a.incoming.put(A.VoiceMessage("", "VOICE", "Teammate", False, "иди")); a.test(); wait(a, lambda: False, .3)
            self.assertEqual((did[-1], a.overlay.items, len(a.history), len(a.voices), a.samples.waiting), ("rest", [], 1, 0, [])); a.quit()
            a = start(); w = a.window; self.assertEqual((look()[0], a.said[0][:3], voices[-1]), ("Off", "Off", False)); w.power.click(); self.assertEqual((look(), voices[-1]), (("Translating", True, False, False, False), True))
            a.gather(True); self.assertEqual(look(), ("Gathering", True, True, False, False)); a.say("Loading the translation model…"); self.assertEqual(look()[:4], ("Loading…", True, False, True)); a.say("Ready - waiting for chat"); w.power.click(); a.gather(True); self.assertEqual(look()[0], "Gathering"); a.quit()
    def test_gathering_turns_on_voice(self):
        """Only with a speech model, and only until gathering ends, unless the user had it on or decides about it."""
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", ASK_AFTER=10**8), mock.patch.object(A.App, "work", lambda s: None), mock.patch.object(A.App, "run_tray", lambda s: None), \
             mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"), mock.patch.object(A.messagebox, "askyesno", return_value=True), mock.patch.object(A.voice, "missing", lambda name: [] if name in there else [1]):
            there = []; a = A.App(self.d / "none.log"); a.voice.set = lambda *x: None; s = a.settings; now = lambda: (s["voice"], s["voice_model"]); first = s["voice_model"]; other = next(m for m in A.voice.MODELS if m != first)
            a.gather(True); self.assertEqual(now(), (False, first)); a.gather(False)
            there.append(first); a.gather(True); self.assertEqual(now(), (True, first)); a.gather(False); self.assertFalse(s["voice"])
            a.set_voice(True); a.gather(True); a.gather(False); self.assertTrue(s["voice"]); a.set_voice(False)          # was on before
            a.gather(True); a.ask_voice(False); self.assertFalse(s["voice"]); a.ask_voice(True); a.gather(False); self.assertTrue(s["voice"]); a.set_voice(False)  # the user's own choice
            a.gather(True); a.set_train(False); self.assertEqual((s["voice"], s["gather_only"]), (False, False))
            there[:] = [other]; a.gather(True); self.assertEqual(now(), (True, other)); a.quit()
    def test_samples_on_the_server(self):
        url = self.server(); s = Sharer(self.d / "1.json", url, "/samples")
        for n in range(30): s.add(f"слово номер {n}", "?" if n == 3 else "Russian", "", "chat", "English")
        s.send(); self.assertEqual(s.waiting, []); again = Sharer(self.d / "2.json", url, "/samples"); again.add("слово номер 3", "Russian", "word three", "chat corrected", "English"); again.send()
        self.assertEqual(self.post(url + "/samples", b"nonsense"), 400); self.assertRaises(urllib.error.HTTPError, urllib.request.urlopen, url + "/samples")
        with mock.patch.multiple(phrases, ROOT=self.d, share_url=lambda: url), mock.patch.dict(os.environ, CS2_ADMIN_TOKEN="test-only"): phrases.samples(); self.assertEqual(phrases.call("/phrases"), [])
        got = [json.loads(l) for l in (self.d / "trainer/data/samples.jsonl").read_text("utf-8").splitlines()]
        self.assertEqual(len(got), 30); self.assertNotEqual([g["message"] for g in got], sorted((g["message"] for g in got), key=lambda m: int(m.split()[-1]))); self.assertIn(("слово номер 3", "Russian", "word three", "chat corrected", 2), [(g["message"], g["language"], g["translation"], g["why"], g["seen"]) for g in got]); self.assertNotIn("version", got[0])
    def test_training_corrections_and_target_lang(self):
        class Fake:
            source, target, doubt, guessed = None, "English", None, False
            def __init__(self, *_): pass
            def translate(self, text, spoken=()):
                self.source = "Russian" if "привет" in text else None
                return "hi there" if self.source else None
            def language_of(self, text): return "Russian" if "привет" in text else "English"
        with mock.patch.multiple(A, SETTINGS_FILE=self.d / "s.json", UNKNOWN_FILE=self.d / "u.csv", SHARE_FILE=self.d / "w.json", Translator=Fake, ASK_AFTER=10**8), \
             mock.patch.object(A.obs, "installed", lambda: False), mock.patch.object(A.App, "run_tray", lambda s: None), mock.patch("cs2trans.share.share_url", lambda: "http://127.0.0.1:9"):
            a = A.App(self.d / "none.log"); a.settings["train"] = True
            def say(n, t):
                k = len(a.history); a.incoming.put(ChatMessage("", "ALL", n, False, t)); end = time.time() + 5
                while time.time() < end and len(a.history) == k: a.root.update(); time.sleep(.01)
                a.root.update()
            say("Petr", "go B rush mid")
            self.assertEqual([(w["message"], w["language"]) for w in a.samples.waiting], [("go B rush mid", "English")])
            say("Oleg", "привет друг")
            entry = a.history[-1]
            a.correct(entry, "hello friend")
            self.assertEqual([(w["translation"], w["why"]) for w in a.samples.waiting if w["message"] == "привет друг"], [("hello friend", "chat corrected")])
            a.correct(entry, "Oleg is here")
            self.assertEqual([(w["translation"], w["why"]) for w in a.samples.waiting if w["message"] == "привет друг"], [("hello friend", "chat corrected")])
            unsafe = {"msg": ChatMessage("", "ALL", "Petr", False, "ещё фраза"), "result": "Oleg said hi", "language": "Russian", "target": "English", "fixed": True, "why": ""}
            a.sample(unsafe["msg"], unsafe, "me")
            self.assertEqual([(w["translation"], w["why"]) for w in a.samples.waiting if w["message"] == "ещё фраза"], [("", "chat")])
            a.samples.correct("новая фраза", "Russian", "hi LateName", "chat corrected", "English")
            a.samples.match_over(["LateName"])
            self.assertNotIn("новая фраза", [w["message"] for w in a.samples.waiting]); a.quit()
    def test_whole_loop(self):
        url = self.server(); one, two = Sharer(self.d / "1.json", url), Sharer(self.d / "2.json", url)
        for s in (one, two): s.add("Зюзюка бамбука!", "Russian", "?", "unfamiliar", "English"); s.send(); self.assertEqual(s.waiting, [])
        one.add("Зюзюка бамбука!", "Russian", "?", "unfamiliar", "English"); self.assertEqual(one.waiting, [])  # already sent
        for t, l in (("=cmd()", "Polish"), ("spam spam", "Polish"), ("tere kuradi", "Estonian")): one.add(t, l, None, "w", "English")
        one.send()
        self.assertEqual(self.post(url + "/report", b"nonsense"), 400); self.assertEqual(self.post(url + "/report", b'{"items":[{"message":5}]}'), 200)
        self.assertEqual(self.post(url + "/done", b'{"ids":[]}', "wrong"), 401); self.assertEqual(self.post(url + "/phrases", b""), 404)
        slang = self.d / "slang"; shutil.copytree(phrases.SLANG, slang)
        ok = mock.Mock(returncode=0)
        with mock.patch.multiple(phrases, REVIEW=self.d / "r.csv", SLANG=slang, share_url=lambda: url), mock.patch.dict(os.environ, CS2_ADMIN_TOKEN="test-only"):
            phrases.get(); rows = phrases.read(); self.assertEqual((rows[0]["message"], rows[0]["times_seen"], len(rows)), ("Зюзюка бамбука!", "2", 4))
            fill = {"Зюзюка бамбука!": "silly bamboo", "'=cmd()": "-", "tere kuradi": "hello devil"}
            for r in rows: r["your_translation"] = fill.get(r["message"], "")
            phrases.write(rows); self.assertRaises(SystemExit, phrases.get)  # does not overwrite unfinished work
            with mock.patch.object(phrases.subprocess, "run", return_value=mock.Mock(returncode=1, stderr="bad")): self.assertRaises(SystemExit, phrases.apply)
            self.assertEqual((slang / "russian.json").read_bytes(), (phrases.ROOT / "cs2trans/slang/russian.json").read_bytes())
            with mock.patch.object(phrases.subprocess, "run", return_value=ok), mock.patch.object(phrases.news, "make") as make: phrases.apply()
            self.assertTrue(make.called)
            self.assertEqual({r["message"] for r in phrases.read()}, {"spam spam", "tere kuradi"})
            self.assertEqual(len(phrases.call("/phrases")), 2)
        new, old = json.loads((slang / "russian.json").read_text("utf-8")), json.loads((phrases.ROOT / "cs2trans/slang/russian.json").read_text("utf-8"))
        self.assertEqual(new["phrases"].pop("зюзюка бамбука"), "silly bamboo"); self.assertEqual(new, old)
        a, b = (slang / "russian.json").read_text("utf-8").splitlines(), (phrases.ROOT / "cs2trans/slang/russian.json").read_text("utf-8").splitlines(); self.assertLessEqual(len(set(a) ^ set(b)), 3)
        self.assertIn(429, [self.post(url + "/report", b'{"items":[]}') for _ in range(12)])

unittest.main()
