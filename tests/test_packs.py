"""Slang packs: right language, right meaning, and English left alone."""
import json, re, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans.translator import LOOKALIKES, SLANG_DIR, WORD, Slang, Translator, fold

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
    def test_no_conflicts(self):
        seen = {}
        for f in SLANG_DIR.glob("*.json"):
            if f.stem == "russian": continue
            for k, v in Slang(f).phrases.items():
                if LOOKALIKES.issuperset(k.split()): continue
                self.assertEqual(seen.setdefault(k, v), v, f"{k} in {f.stem}")

unittest.main()
