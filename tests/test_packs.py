"""Slang packs: right language, right meaning, and English left alone."""
import json, re, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans.translator import LOOKALIKES, SLANG_DIR, WORD, Slang, Translator, fold, readable

EXPECT = {"siktir git lan": "fuck off", "knk": "bro", "vlw": "thanks", "xiter": "cheater", "spierdalaj": "fuck off", "chitero": "cheater",
          "hurensohn": "son of a bitch", "ta gueule": "shut the fuck up", "ajde idemo na b": "let's go B", "jdeme na b kluci": "let's go B",
          "sta radis bre": "what are you doing", "håll käften": "shut up", "傻逼": "dumbass", "дякую": "thanks", "hvala": "thanks",
          "kurva anyád": "fuck your mom", "mulțumesc": "thanks", "hou je bek": "shut the fuck up", "turpa kiinni": "shut the fuck up", "هكر": "cheater"}
ENGLISH = """got|no|as|he|fan|later|man|rage|chance|idiot|loser|sus|go b|go go go|nice shot|he is lan player|mate|got him|no way|sorry man|thx man|
what a sale|was he low|hacker|report him|gut shot|one on long|he has awp|top mid|long a|con smoke|they rush b again|elo hell|nice fart|hs only|sit down|
im so bad|your aim is bad|stop crying|last one is ct|save this|bomb is down a|drop me please|you are trash|cs is dead game|where are you from|on my way|sup son|get rekt son|too easy son|2 on b|one b low|last one mid|he has 20 hp|rush a|no money|drop ak|3 long|bomb a|van|cat|he has awp mid|all b|minus 80|save awp|a main|1 left"""

class Packs(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.t = Translator()
    def test_expected(self):
        for a, b in EXPECT.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_english_untouched(self):
        for s in ENGLISH.replace("\n", "").split("|"):
            with self.subTest(s): self.assertIsNone(self.t.translate(s))
    def test_same_target_is_skipped(self):
        self.t.target = "Turkish"
        try: self.assertIsNone(self.t.translate("siktir git lan"))
        finally: self.t.target = "English"
    def test_slots_are_filled(self):
        for f in SLANG_DIR.glob("*.json"):
            for k, v in json.loads(f.read_text("utf-8"))["phrases"].items():
                for slot in re.findall(r"\{(\w)2?\}", v): self.assertIn("{" + slot + "}", k, f"{f.stem}: {k}")
                self.assertNotRegex(v, "\u200b")
    def test_callouts(self):
        for a, b in {"двое на банане": "2 at banana", "3 на б": "3 at B", "он лоу, 20 хп": "he's low, 20 HP", "скинь дигл пж": "drop me a Deagle please",
                     "нет кита": "no defuse kit", "идем б через мид": "let's go B through mid", "dois no b": "2 at B", "bana ak at": "drop me an AK please",
                     "dos en larga": "2 at long", "zwei auf b": "2 at B", "ostatni na longu": "last one is at long", "b点两个": "2 at B"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_short_messages_in_other_languages(self):
        for a, b in {"banimento por nada": "Portuguese", "Facas mais baratas": "Portuguese", "Suche festes Team": "German", "viel spaß und peace": "German", "ESTE JUEGO ES UNA M13RDA": "Spanish", "VAC BAN INJUSTO": "Spanish",
                     "zbieram na kosę": "Polish", "Yeter Artik": "Turkish"}.items():
            with self.subTest(a): self.assertTrue(self.t.translate(a)); self.assertEqual(self.t.source, b)
        for s in ("ok les go", "por favor drop awp", "mein bro is cracked", "team ban server game", "gg wp 5/7 b0t", "n1ce sh0t", "das it man", "por que no los dos bro nice one"):
            with self.subTest(s): self.assertIn(self.t.detect(s)[0], (None, "eng_Latn", "spa_Latn") if "por" in s else (None, "eng_Latn"))
    def test_hidden_letters(self):
        for a, b in {"бл*ть": "блять", "иди на х*й": "иди на хуй", "п****ц": "пиздец", "с*ка": "сука", "поxyu": "похуй", "заеб+++": "надоело", "кс:го": "ксго", "кс го": "ксго", "«го» — б 😀": '"го" - б',
                     "дай 5000$ бро": "дай 5000$ бро", "с 10 хп": "с 10 хп", "AWP на б": "AWP на б", "CS2 говно": "CS2 говно", "nice *drop*": "nice *drop*", "с + а": "с + а", "2+2": "2+2"}.items():
            with self.subTest(a): self.assertEqual(readable(a).strip(), b)
    def test_expressions_of_more_than_one_word(self):
        ru, tr = self.t.packs["rus_Cyrl"], self.t.packs["tur_Latn"]
        for pack, a, b in ((ru, "баны от вак лайф, да", "bans от VAC Live, да"), (ru, "вак, лайф", "VAC, лайф"), (tr, "2 kez BAN YEDİM lan", "2 kez ban aldım lan"), (ru, "вак", "VAC"), (ru, "", "")):
            with self.subTest(a): self.assertEqual(pack.plain(a), b)
        for a, b in {"все верно, это развод": "divorce", "вот почитайте админы как вы всех подряд баните": "bath", "galiba ikinci kez ban yiyince 7 gün veriyor": " eat"}.items():
            with self.subTest(a): self.assertNotIn(b, self.t.translate(a).lower())
    def test_no_conflicts(self):
        seen = {}
        for f in SLANG_DIR.glob("*.json"):
            if f.stem == "russian": continue
            for k, v in Slang(f).phrases.items():
                if LOOKALIKES.issuperset(k.split()): continue
                self.assertEqual(seen.setdefault(k, v), v, f"{k} in {f.stem}")

unittest.main()
