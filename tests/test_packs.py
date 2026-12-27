"""Slang packs: right language, right meaning, and English left alone."""
import json, re, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans.translator import LOOKALIKES, SLANG_DIR, WORD, Slang, Translator, fold, mashed, readable, sentences, slip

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
    def test_dialects(self):
        for text, code, plain in (("ka gjør du, kor e dåkker", "nob_Latn", "hva gjør du, hvor er dere"), ("me må venta, dei kjeme bak oss", "nob_Latn", None), ("æ veit itj ka dem gjør", "nob_Latn", "jeg vet ikke hva dem gjør"),
                                  ("a ved et hvor han er", "dan_Latn", "jeg ved ikke hvor han er"), ("ich ha kei gäld", "deu_Latn", "ich habe kein Geld"), ("i hob eam ned gsehn", "deu_Latn", None), ("nun ce sta nessuno", "ita_Latn", None),
                                  ("mie en tiiä missä hää on", "fin_Latn", "minä en tiedä missä hän on"), ("chu pas capable, y'est ben trop bon", "fra_Latn", None), ("jo niy wiym kaj som", "pol_Latn", "ja nie wiem gdzie są")):
            with self.subTest(text):
                self.assertEqual(self.t.detect(text)[0], code)
                if plain: self.assertEqual(self.t.packs[code].plain(text), plain)
        turkish, spanish = self.t.packs["tur_Latn"], self.t.packs["spa_Latn"]
        for pack, a, b in ((turkish, "bekle geliyom", "bekle geliyorum"), (turkish, "aksiyon milyon", "aksiyon milyon"), (spanish, "estoy cansao", "estoy cansado"), (spanish, "chao, que caos", "chao, que caos")):
            with self.subTest(a): self.assertEqual(pack.plain(a), b)
    def test_sayings_go_by_their_meaning(self):
        for text, want in {"вешаешь лапшу": "stop lying to me", "когда рак на горе свистнет": "that will never happen", "моя хата скраю": "not my problem", "nie mój cyrk": "not my problem", "ist mir wurst": "I don't care"}.items():
            with self.subTest(text): self.assertEqual(self.t.translate(text), want)
        self.assertIn("developers", self.t.translate("как связаться с разрабами").lower())
    def test_every_sentence_is_translated(self):
        for text, parts in {"я на б. где бомба? я не вижу врага": 3, "да. я иду": 1, "ок": 1, "жду 2.5 минуты": 1, "你好。我在这里。": 2}.items():
            with self.subTest(text): self.assertEqual(len(sentences(text)), parts)
        out = self.t.translate("انت بتعمل ايه؟ مش شايف حد").lower(); self.assertIn("doing", out); self.assertIn("see", out)
    def test_reported_by_users(self):
        for text in ("geez", "ohh shit", "trashkids", "cumback", "pewpew", "infuenza, no voice, sorry", "imma rush squeaqy, no nade please", "ghar cheater", "kick cheater ghar", "ghar reported", "yep ı am cihat", "#SomePeopleJustCantHandleGettingOwnedByAScout", "GO FUCKING PUSH TOGHETER", "Ur mum is a choritzo"):
            with self.subTest(text): self.assertIsNone(self.t.translate(text)); self.assertIsNone(self.t.doubt)
        for text in ("fpd clb", "gurbla frintok"):  # still asked about
            with self.subTest(text): self.assertIsNone(self.t.translate(text)); self.assertTrue(self.t.doubt)
        for text, want in {"alooo": "hello", "rampa gel": "come to ramp", "tygrysica": "tigress", "ti gandon": "you're a scumbag", "xuy sosi": "suck it", "HAYIRLI CUMALAR": "have a blessed Friday"}.items():
            with self.subTest(text): self.assertEqual(self.t.translate(text), want)
    def test_the_rest_of_europe(self):
        for text, language, want in (("къде си", "Bulgarian", None), ("от къде си", "Bulgarian", "where are you from?"), ("покрий ме", "Bulgarian", "cover me"), ("двама на б", "Bulgarian", "2 at B"), ("ела на мен ми трябва помощ сега", "Bulgarian", None),
                                     ("πάμε β", "Greek", "let's go B"), ("ante gamisou", "Greek", "fuck off"), ("зад тебе е", "Bulgarian", "behind you"), ("ја ставаат", "Macedonian", "they're planting"), ("бомбата е кај мене", "Macedonian", "I have the bomb"),
                                     ("калі ласка", "Belarusian", "please"), ("бомба ў мяне", "Belarusian", "I have the bomb"), ("за табой", "Belarusian", "behind you"), ("gremo na b", "Slovenian", "let's go B"), ("na pomoč", "Slovenian", "help"),
                                     ("eik nachui", "Lithuanian", "fuck off"), ("ejam uz b", "Latvian", "let's go B"), ("lähme b", "Estonian", "let's go B"), ("ta qifsha nanen", "Albanian", "fuck your mom"), ("მოიცადე", "Georgian", "wait"),
                                     ("sheni deda", "Georgian", "fuck your mom"), ("գնանք բ", "Armenian", "let's go B"), ("bombanı qoy", "Azerbaijani", "plant the bomb"), ("бомба менде", "Kazakh", "I have the bomb"), ("þegiðu", "Icelandic", "shut up"),
                                     ("vés a cagar", "Catalan", "fuck off"), ("goazen b", "Basque", "let's go B"), ("чувај леђа", "Serbian", "watch the flank"), ("иду с леђа", "Serbian", "they're flanking")):
            with self.subTest(text):
                got = self.t.translate(text); self.assertTrue(got); self.assertEqual(self.t.source, language)
                if want: self.assertEqual(got, want)
    def test_russian_stays_russian(self):
        for text in ("последний", "спокойно", "где бомба", "там один", "все вместе", "сам иди", "играй давай", "он с авп", "нас обходят", "да", "нет", "ладно", "это бар или магазин"):
            with self.subTest(text): self.assertEqual(self.t.detect(text)[0], "rus_Cyrl")
        for text in ("дякую", "Тут немає Адміністрації. Глянь обсуждения, они закрыты", "йдемо разом"):
            with self.subTest(text): self.assertEqual(self.t.detect(text)[0], "ukr_Cyrl")
    def test_calls_the_model_got_wrong(self):
        for text, want in {"он ваншотный": "he's one shot", "jest na strzała": "he's one shot", "obchodzą nas": "they're flanking", "não pica": "don't peek", "arkaya bak": "watch the flank", "sis at": "throw a smoke",
                           "der ist one": "he's one shot", "qui a le c4": "who has the bomb?", "está a un tiro": "he's one shot", "kellä on pommi": "who has the bomb?", "je na jednu ránu": "he's one shot"}.items():
            with self.subTest(text): self.assertEqual(self.t.translate(text), want)
        self.t.target = "German"
        try: self.assertEqual(self.t.translate("у кого бомба"), "wer hat die Bombe?")
        finally: self.t.target = "English"
    def test_typed_in_latin_letters(self):
        """Bulgarian and Greek, in their own letters before the model sees them. English words, places and weapons stay."""
        for text, code, native in (("trosha si nervite vsqka vecher", "bul_Cyrl", "троша си нервите всяка вечер"), ("nqma smisal da igraesh", "bul_Cyrl", "няма смисъл да играеш"), ("vsi4ki sa mnogo zle", "bul_Cyrl", "всички са много зле"),
                                   ("den mporo na paikso allo", "ell_Grek", "δεν μπορώ να παίξω άλλο"), ("8elw na paiksw me ak47 sto server", "ell_Grek", "θέλω να παίξω με ak47 στο server")):
            with self.subTest(text): self.assertEqual(self.t.detect(text), (code, native))
        for text, code in (("Les serveurs", "ell_Grek"), ("bello dai", "bul_Cyrl"), ("Rahat vie", "bul_Cyrl"), ("samo malo dobra igra", "bul_Cyrl"), ("me and pos on the file", "ell_Grek"), ("ela man", "ell_Grek")):
            with self.subTest(text): self.assertNotEqual(self.t.detect(text)[0], code)
    def test_icelandic_by_its_letter(self):
        self.assertEqual(self.t.detect("Það er ekkert edit þarna")[0], "isl_Latn"); self.assertEqual(self.t.detect("hvaða kjaftæði er þetta")[0], "isl_Latn")
        for s in ("nice one :Þ", ":þ", "gg :Þ wp"):
            with self.subTest(s): self.assertIsNone(self.t.translate(s))
    def test_from_real_reviews_and_forums(self):
        for a, b in {"Geiles spiel": "great game", "szar jatek": "shit game", "csak botok vannak": "only bots", "røv godt": "really good", "vitun konaa": "trash", "gamaei kai denei": "it's fucking awesome", "BASI TUPATA IGRA": "damn this stupid game",
                     "lleno de chiteros": "full of cheaters", "plin de codati": "full of cheaters", "Leglo čitera": "full of cheaters", "Kraanajuhid, lol": "AWP noobs", "погана гра": "shit game", "HİLE DOLU AQ": "full of cheaters", "igra je sranje": "shit game"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_slips_of_the_fingers(self):
        for typed, word, yes in (("sheise", "scheise", True), ("jatke", "jatek", False), ("jaetk", "jatek", True), ("speil", "spiel", True), ("compro", "compra", False), ("casa", "cosa", False), ("spielt", "spiel", False), ("game", "game", False)):
            with self.subTest(typed): self.assertEqual(slip(typed, word), yes)
        for s in ("nice speil", "super gaem", "tolles", "where is teh bomb", "good gmae", "taht was close", "definately cheater", "nvm", "srsly", "nvm bro", "stfu noob", "idk man"):
            with self.subTest(s): self.assertIsNone(self.t.translate(s))
        for a, b in {"geiles speil": "great game", "nagyon jó jaték": "great game", "zajebsita gra": "great game", "lleno de chtieros": "full of cheaters"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_short_forms_are_no_real_words(self):
        """"mais" is Portuguese for more and only sometimes a badly spelled "mas"."""
        for code, text in {"por_Latn": "mais um tu tão", "fra_Latn": "je te ta ces sa ce", "spa_Latn": "ban hace haber", "swe_Latn": "de så å", "lvs_Latn": "ja ne", "ita_Latn": "sta ce ora", "est_Latn": "nad sel", "ces_Latn": "si pod", "ron_Latn": "si va"}.items():
            with self.subTest(code): self.assertEqual(self.t.packs[code].plain(text), text)
    def test_seen_in_a_real_match(self):
        for a, b in {"лошки": "losers", "бля как тебе фартит сука": "you're so fucking lucky", "tus muertos": "fuck you", "comeme los c0j0nes": "fuck you", "se te cuelan morao": "they walk right past you", "y te escondes?": "and you hide?", "putos cheater......": "fucking cheaters"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
        self.assertIsNone(self.t.translate("вапзхвапзщзщвпазщпв"))
        for s in ("здравствуйте", "взбздыхнул", "контрстрайк", "всплеск", "бодрствовать"):
            with self.subTest(s): self.assertFalse(mashed(s))
    def test_keyboard_on_the_wrong_language(self):
        for a, b in {"njg": "nice one", "rhenfz buhf": "great game", "[eqyz": "bullshit", "yjhv": "I'm fine", "ujdyj": "shit", "pft,bcm": "fucking awesome"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b); self.assertEqual(self.t.source, "Russian")
        for s in ("ff", "gf", "qwerty", "asdf", "hjkl", "dfg", "gg", "re", "lf team", "ct [b]", "dc", "jr", "ghj", "wp", "gh gl", "tyt", "gwr", "gwr sry", "tot", "bkb", "100", "100 50"):
            with self.subTest(s): self.assertIsNone(self.t.translate(s))
    def test_what_players_write_most(self):
        for a, b in {"сек": "one sec", "вылетело": "I crashed", "polecam": "I recommend it", "mto bom": "really good", "buenardo": "really good", "sehr gut": "really good", "c bi1": "good", "prea multi codati": "too many cheaters", "suosittelen": "I recommend it",
                     "imádom": "I love it", "gamato": "awesome", "skit bra spel": "great game"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_match_chat(self):
        """Real lines from match chat that the model got wrong: "The village mouse", "Let it rain", "the Anlakis", "I got it"."""
        for a, b in {"мышка села": "the mouse battery is dead", "ливайте": "leave the game", "анлаки": "unlucky", "миссклик": "misclick", "не отжимайте": "don't unpause", "дудосят": "they're DDoSing us", "卡了": "I'm lagging", "改键": "rebinding a key",
                     "丢包": "packet loss", "estuvo parejo": "it was close", "foi jogao": "great match"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_slang_from_the_dictionary(self):
        for a, b in {"копиле": "bastard", "гаўно": "shit", "mldc": "good job", "sjitt": "shit", "nënëqirë": "motherfucker", "საღოლ": "bravo", "անասուն": "animal"}.items():
            with self.subTest(a): self.assertEqual(self.t.translate(a), b)
    def test_more_languages(self):
        for x, y in {"ㅅㅂ": "fuck", "한명 남았어": "one left", "ありがとう": "thanks", "最高": "awesome", "555": None, "ขอบคุณครับ": "thanks", "địt mẹ mày": "fuck your mom", "óc chó": "idiot", "tunggu bentar": "wait",
                     "putangina mo": "fuck your mom", "دمت گرم": "thanks", "خفه شو": "shut up", "כוס אמא שלך": "fuck your mom", "bhenchod": "fuck your sister", "kya kar raha hai": "what are you doing?",
                     "баярлалаа": "thanks", "билбейм": "I don't know", "asante sana": "thanks", "hou jou bek": "shut up", "ٹھیک ہے": "ok", "কোথায়": "where?"}.items():
            with self.subTest(x): self.assertEqual(self.t.translate(x), y)
    def test_said_to_someone(self):
        for x, y in {"ребята идем б": "guys, let's go B", "идем б ребята": "let's go B, guys", "bro идем б": "bro, let's go B", "братан дай дигл": "bro, drop me a Deagle please", "ребята го б": "guys, let's go B",
                     "kanka b ye gidelim": "bro, let's go B", "beyler b ye gidelim": "guys, let's go B"}.items():
            with self.subTest(x): self.assertEqual(self.t.translate(x), y)
        for x in ("bro nice shot", "guys go b", "bro no", "man he is low", "bro go b", "dude ez", "nice bro", "thx guys", "bro he hs me", "guys b", "gg guys", "sorry bro"):
            with self.subTest(x): self.assertIsNone(self.t.translate(x))
    def test_looked_right_but_was_wrong(self):
        """The model made "the goose is playing" and "three good games" of these."""
        for x, y in {"kozak gra": "awesome game", "leş oyun": "shitty game", "tres bon jeux": "really good game", "pas ouf": "not great", "geci jó": "damn good", "kjempe bra spill": "great game", "macht laune": "it's fun",
                     "muito massa": "damn good", "este tare": "awesome", "багато чітерів": "too many cheaters", "einai telio": "it's perfect", "staa": "it's okay"}.items():
            with self.subTest(x): self.assertEqual(self.t.translate(x), y)
        for x, y in {"baum": "tree", "hinterm baum": "behind the tree", "ecke": "corner", "brücke": "bridge", "graben": "ditch", "leiter": "ladder"}.items():  # one word was too little for the model: "wood", "Other vehicles"
            with self.subTest(x): self.assertEqual((self.t.translate(x), self.t.source), (y, "German"))
    def test_map_words(self):
        """One word on its own is too little for the model: "knife" for a corner, "motor vehicles" for a balcony. It must not need to know the player."""
        for x, y, language in (("köşe", "corner", "Turkish"), ("drabina", "ladder", "Polish"), ("albero", "tree", "Italian"), ("échelle", "ladder", "French"), ("tejado", "roof", "Spanish"), ("árvore", "tree", "Portuguese"),
                               ("μπαλκόνι", "balcony", "Greek"), ("драбина", "ladder", "Ukrainian"), ("ъгъл", "corner", "Bulgarian"), ("sarok", "corner", "Hungarian"), ("tikkaat", "ladder", "Finnish"), ("copac", "tree", "Romanian"),
                               ("лестница", "stairs", "Russian"), ("楼梯", "stairs", "Chinese"), ("계단", "stairs", "Korean"), ("屋根", "roof", "Japanese"), ("سطح", "roof", "Arabic"), ("บันได", "stairs", "Thai")):
            with self.subTest(x): self.assertEqual(self.t.translate(x), y); self.assertIn(language, self.t.source)
        for x in ("trap", "well", "auto", "links", "box", "stairs", "roof", "he is on roof", "sus", "aka", "colt", "mobil"):
            with self.subTest(x): self.assertIsNone(self.t.translate(x))
        self.assertNotEqual(self.t.translate("сходи"), "stairs")  # Russian "go"
        for x, y in {"गाड़ी": "car", "गांडू": "bastard", "ประตู": "door", "দরজা": "door"}.items():  # the vowels count
            with self.subTest(x): self.assertEqual(self.t.translate(x), y)
    def test_lets_go(self):
        for x, y in {"davai na b": "let's go B", "давай на б": "let's go B", "давай на миду": "let's go mid", "пойдем на а": "let's go A", "давай раш б": "rush B", "ходімо на б": "let's go B", "dawaj na b": "let's go B",
                     "poďme na b": "let's go B", "mergem la b": "let's go B", "hadi b ye": "let's go B", "vamos para b": "let's go B", "låt oss gå b": "let's go B", "davai uz b": "let's go B", "gyertek b": "come to B", "hai b": "let's go B",
                     "bora mid": "let's go mid", "bora meio": "let's go mid", "давай на мід": "let's go mid", "dawaj na banana": "let's go banana", "lass long gehen": "let's go long"}.items():  # its own names and those used everywhere
            with self.subTest(x): self.assertEqual(self.t.translate(x), y)
        for x in ("go b", "dale b", "los b", "come b", "lets go b", "dai long", "rush mid", "rush long", "awp mid", "2 mid", "one long", "smoke window"):  # the first and last ones say too little, or are English
            with self.subTest(x): self.assertIn(self.t.translate(x), (None, "let's go B", "let's go long"))
    def test_same_word_in_two_languages(self):
        for x, y, language in (("tür", "door", "German"), ("kút", "well", "Hungarian"), ("góc", "corner", "Vietnamese"), ("cửa", "door", "Vietnamese"), ("địt", "fuck", "Vietnamese"), ("çalı", "bush", "Turkish"),
                               ("dale b", "let's go B", "Spanish"), ("dale a mid", "let's go mid", "Spanish"), ("am auto", "at the car", "German")):  # the spelling says it
            with self.subTest(x): self.assertEqual((self.t.translate(x), self.t.source), (y, language))
        for x, spoken, y in (("koks", "Latvian", "tree"), ("aita", "Finnish", "fence"), ("hore", "Slovak", "up top"), ("bocs", "Welsh", "box"), ("kona", "Swahili", "corner"), ("хана", "Mongolian", "wall"), ("links", "German", "left"),
                             ("auto", "Spanish", "car"), ("sus", "Romanian", None), ("jos", "Romanian", "down below"), ("colt", "Romanian", "corner"), ("colt", "German", None), ("cut", "Vietnamese", None), ("ngon", "Vietnamese", "nice"), ("kya", "Hindi", "what?"), ("koks", "German", "cool"), ("links", "French", None), ("car", "Welsh", None),
                             ("nice", "Vietnamese", None), ("no hack", "Vietnamese", None), ("put", "Dutch", None)):  # the player says it
            with self.subTest(x, spoken=spoken): self.assertEqual(self.t.translate(x, (spoken,)), y)
        self.t.translate("koks", ("Latvian",)); self.assertTrue(self.t.guessed)
        for x in ("links", "auto", "sus", "kya", "scale", "logs", "ura"):
            with self.subTest(x): self.assertNotEqual(self.t.source if self.t.translate(x) else None, "German")
    def test_not_typed_russian(self):
        """A saying from another list that would also do as Russian in Latin letters."""
        for x, y, language in (("na dachu", "on the roof", "Polish"), ("kto dropnie", "who can drop me?", "Polish"), ("pasensya na", "sorry", "Tagalog"), ("na esquerda", "left", "Portuguese")):
            with self.subTest(x): self.assertEqual((self.t.translate(x), self.t.source), (y, language))
        for x in ("privet", "ya na b", "davai na b", "kto na mide"):
            with self.subTest(x): self.t.translate(x); self.assertEqual(self.t.source, "Russian")
    def test_no_conflicts(self):
        seen = {}
        for f in SLANG_DIR.glob("*.json"):
            if f.stem == "russian": continue
            for k, v in Slang(f).phrases.items():
                if LOOKALIKES.issuperset(k.split()): continue
                self.assertEqual(seen.setdefault(k, v), v, f"{k} in {f.stem}")

unittest.main()
