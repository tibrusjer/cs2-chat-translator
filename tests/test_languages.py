"""Languages the detector does not know: every alphabet, near relatives, and English left alone."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans.languages import LANGUAGES
from cs2trans.translator import NAMES, Translator

SPOKEN = {  # everyday sentences, none of them from the sentences the table was made from
    "ਤੁਸੀਂ ਕਿੱਥੇ ਹੋ": "Punjabi", "તમે ક્યાં છો": "Gujarati", "మీరు ఎక్కడ ఉన్నారు": "Telugu", "ನೀವು ಎಲ್ಲಿದ್ದೀರಿ": "Kannada", "നിങ്ങൾ എവിടെയാണ്": "Malayalam",
    "ඔබ කොහෙද ඉන්නේ": "Sinhala", "ທ່ານຢູ່ໃສ": "Lao", "ខ្ញុំមិនដឹងទេ": "Khmer", "မင်းဘယ်မှာလဲ": "Burmese", "ଆପଣ କେଉଁଠାରେ ଅଛନ୍ତି": "Odia", "তুমি কোথায় আছো": "Bengali",
    "آپ کہاں ہیں اور کیا کر رہے ہیں": "Urdu", "شما کجا هستید": "Persian", "איפה אתה עכשיו": "Hebrew", "อยู่ที่ไหน": "Thai",
    "Би чамайг хаана байгааг мэдэхгүй байна": "Mongolian", "Мен сенин кайда экениңди билбейм": "Kyrgyz", "Не знам къде са останалите играчи от отбора": "Bulgarian",
    "Men sizning qayerda ekanligingizni bilmayman": "Uzbek", "Ez nizanim tu li ku yî lê ez ê werim": "Kurdish (Northern)",
    "Sijui uko wapi lakini nitakuja kesho asubuhi": "Swahili", "Ma garanayo halka aad joogto laakiin waan imanayaa": "Somali",
    "Mi ne scias kie vi estas sed mi venos morgaŭ": "Esperanto"}
ENGLISH = """he is behind you in the smoke|they always rush b on eco rounds|can someone drop me an awp please|my internet is so bad today sorry guys|bro you baited me again wtf man
why do you always go alone bro|dis guy is so gud lol|u r trash at dis gaem m8|im gonna afk for a min brb|teh bomb iz on teh ground|yall suck fr fr no cap|nah he aint cheatin hes just good
watch out he got a deag|bruh moment fr ong|plz dont flash me agen|noice shotz m8 keep goin|wat r u doin over dere"""


class Languages(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.t = Translator()
    def test_recognised(self):
        for text, name in SPOKEN.items():
            with self.subTest(text): self.assertEqual(NAMES.get(self.t.detect(text)[0]), name)
    def test_english_untouched(self):
        for text in ENGLISH.replace("\n", "|").split("|"):
            with self.subTest(text): self.assertIn(self.t.detect(text)[0], (None, "eng_Latn"))
    def test_russian_stays_russian(self):
        for text in ("ребята давайте зайдем на б через мид", "ты где сейчас вообще", "у них один остался на длине", "купите мне авп пожалуйста"):
            with self.subTest(text): self.assertEqual(self.t.detect(text)[0], "rus_Cyrl")
    def test_short_messages(self):
        for text, name, meaning in (("lo se", "Spanish", "I know"), ("atendu momenton", "Esperanto", "wait"), ("tulungan mo ako", "Tagalog", "help me"), ("ⴰⵣⵣⵍ", "Tamazight", "run!"), ("kom herhen", "Danish", "come here"),
                                    ("дапамажыце", "Belarusian", "help"), ("pomozi mi", "Croatian", "help me"), ("도망가", "Korean", "run!")):
            with self.subTest(text): self.assertEqual((self.t.translate(text), self.t.source), (meaning, name))
    def test_two_and_three_words(self):
        for text, name in {"cel mai bun": "Romanian", "Bardzo dobra gra": "Polish", "Muito bom": "Portuguese", "Ur ẓriɣ ara": "Kabyle", "Madainn mhath": "Scottish Gaelic", "Nem bilong mi": "Tok Pisin", "Tha e a' dol a thighinn a-màireach": "Scottish Gaelic"}.items():
            with self.subTest(text): self.assertEqual(NAMES.get(self.t.detect(text)[0]), name)
        for text in ("ha ha", "ge ge", "gwr gwr", "nice bro", "bad lag", "wat da hell", "noob team", "gl hf", "my bad", "smh fr", "cya l8r", "pog champ", "deja vu lol", "P E R F E C T I O N", "R.I.P. DE4D GAM3", "t h e  b o m b"):
            with self.subTest(text): self.assertIn(self.t.detect(text)[0], (None, "eng_Latn"))
    def test_table(self):
        self.assertGreater(len(self.t.recognise.codes), 200)
        self.assertLessEqual(set(self.t.recognise.codes), set(LANGUAGES.values()))
        self.assertEqual(self.t.recognise("123 ..."), {})
    def test_translated(self):
        for text in ("తెలుగు చాలా అందమైన భాష", "ਮੈਨੂੰ ਨਹੀਂ ਪਤਾ ਤੁਸੀਂ ਕਿੱਥੇ ਹੋ", "Sijui uko wapi lakini nitakuja kesho asubuhi"):
            with self.subTest(text): self.assertTrue((self.t.translate(text) or "").isascii()); self.assertTrue(self.t.translate(text))


unittest.main()
