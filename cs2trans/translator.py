"""Offline chat translation: language guess -> slang dictionary -> local NLLB model."""
import json
import os
import re
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path

from . import lists, said
from .languages import LANGUAGES
from .paths import MODEL_DIR
from .recognise import Recogniser
from .reply import QUICK, SAME_EVERYWHERE, SHORT, Phrasebook

SLANG_DIR = Path(__file__).with_name("slang")

SCRIPTS = [  # order matters: kana before Han so Japanese is not taken for Chinese
    (r"[\u3040-\u30ff]", "jpn_Jpan"), (r"[\uac00-\ud7af]", "kor_Hang"), (r"[\u4e00-\u9fff]", "zho_Hans"),
    (r"[\u067e\u0686\u0698\u06af\u06cc]", "pes_Arab"), (r"[\u0600-\u06ff]", "arb_Arab"), (r"[\u0590-\u05ff]", "heb_Hebr"), (r"[\u0370-\u03ff]", "ell_Grek"),
    (r"[\u0e00-\u0e7f]", "tha_Thai"), (r"[\u10a0-\u10ff]", "kat_Geor"), (r"[\u0530-\u058f]", "hye_Armn"), (r"[\u0900-\u0963\u0966-\u097f]", "hin_Deva"),  # not "।", the full stop of half of India
    (r"[\u0980-\u09ff]", "ben_Beng"), (r"[\u0b80-\u0bff]", "tam_Taml"), (r"[әғқңұһӘҒҚҢҰҺ]", "kaz_Cyrl"), (r"[ѓќѕЃЌЅ]", "mkd_Cyrl"),
    (r"[іїєґІЇЄҐ]", "ukr_Cyrl"), (r"[ўЎ]", "bel_Cyrl"), (r"[ђћљњџјЂЋЉЊЏЈ]", "srp_Cyrl"), (r"[\u0400-\u04ff]", "rus_Cyrl"),
    (r"[\u0a00-\u0a7f]", "pan_Guru"), (r"[\u0a80-\u0aff]", "guj_Gujr"), (r"[\u0b00-\u0b7f]", "ory_Orya"), (r"[\u0c00-\u0c7f]", "tel_Telu"), (r"[\u0c80-\u0cff]", "kan_Knda"),
    (r"[\u0d00-\u0d7f]", "mal_Mlym"), (r"[\u0d80-\u0dff]", "sin_Sinh"), (r"[\u0e80-\u0eff]", "lao_Laoo"), (r"[\u0f00-\u0fff]", "bod_Tibt"), (r"[\u1000-\u109f]", "mya_Mymr"),
    (r"[\u1200-\u139f]", "amh_Ethi"), (r"[\u1780-\u17ff]", "khm_Khmr"), (r"[\u2d30-\u2d7f]", "tzm_Tfng"), (r"[\u1c50-\u1c7f]", "sat_Beng"),
    (r"(?i)þ[a-zæöáéíóúý]", "isl_Latn"),  # no other language of today has this letter; next to another one, because :Þ is a smiley
]
# Understood everywhere, or too short to guess a language from.
UNIVERSAL = set("""gg ggs wp glhf gl hf ez ezz lol lmao xd wtf omg afk brb ns nt n1 nice ty thx pls plz ok okay kk k go rush
temukau molo molly faceit vac steam valve noob bot cheater hack hacks report reported lucky sry sorry bro hi hello hey yo yes no wh aim smoke awp ak eco stop cry bye rip pew bang""".split())
# Slang entries that are also English words or CS shorthand ("fan", "got", "no"): they never decide the language.
LOOKALIKES = UNIVERSAL | set("""idiot loser later man thx sorry ja en con non chance rage hs gut elo ta e ai s ss si ms na nae sg oc pic got lan sa
as he at sus kb cus kk ty was nicht sale hacker cheater hacks fan mate mal mist fart git tag dale mula fut gate on ass kit bond pass morda
minus van est eco full force save rush low hp rot kom hey hello hi tach dik lul kut bot no cool top pro mid long short a b c n d m x trap""".split())
ABOUT_PLAYERS = set("cheater cheaters cheating kick report reported ban banned votekick mute".split())  # next to these an odd word is a name
LAUGHTER = re.compile(r"a?(?:h+[aeiu]+){2,}h*|(?:ja|je|ha|ah|xa|ks|sj){2,}[ahjks]?|k{2,}|x+d+|lo+l+|lmf?ao+")
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")

_LATIN_MULTI = [("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("ch", "ч"), ("sh", "ш"), ("ts", "ц"),
                ("ya", "я"), ("ia", "я"), ("yu", "ю"), ("yo", "ё"), ("ye", "е"), ("iy", "ий"), ("ij", "ий"), ("yy", "ый")]
_LATIN_ONE = dict(zip("abcdefghijklmnopqrstuvwxyz", "абкдефгхийклмнопкрстуввхыз"))
_LATIN_WORDS = {  # spellings the letter table gets wrong
    "pj": "пж",
    "cyka": "сука", "blat": "блять", "blyat": "блять", "bliat": "блять", "blyad": "блять", "nahui": "нахуй", "nahuy": "нахуй",
    "naxui": "нахуй", "naxuy": "нахуй", "nahuj": "нахуй", "hui": "хуй", "huy": "хуй", "ti": "ты", "davai": "давай", "davaj": "давай",
    "mat": "мать", "tvoyu": "твою", "sasat": "сосать", "sosat": "сосать", "ebat": "ебать", "igrat": "играть", "bil": "был", "bilo": "было",
    "poshol": "пошел", "pacani": "пацаны", "skolko": "сколько", "tolko": "только", "eto": "это", "zatknis": "заткнись",
    "igraesh": "играешь", "pohuy": "похуй", "xuy": "хуй", "xui": "хуй", "skin": "скинь", "huesos": "хуесос", "xuesos": "хуесос", "pizdec": "пиздец",
}


# Russian and Ukrainian with the keyboard still on English: "njg" is "топ", "[eqyz" is "хуйня".
_NOT_KEYS = {"gwr", "tot", "bkb", "ult", "ven", "uje", "fen", "gei"}  # real chat, on the keys of "пцк", "еще", "или", "где", "мут", "гоу", "аут", "пуш"
_KEYS = str.maketrans("qwertyuiop[]asdfghjkl;'zxcvbnm,.`", "йцукенгшщзхъфывапролджэячсмитьбюё")
# Bulgarian and Greek are often typed in Latin letters too. The "typed" words of their slang files come first, these letters are for the rest.
_TYPED = {
    "bul_Cyrl": ([("6t", "щ"), ("sht", "щ"), ("zh", "ж"), ("ch", "ч"), ("sh", "ш"), ("ts", "ц"), ("ya", "я"), ("yu", "ю"), ("4", "ч"), ("6", "ш")],
                 dict(zip("abcdefghijklmnopqrstuvwxyz", "абцдефгхийклмнопярстувwхъз")) | {"w": "в"}),
    "ell_Grek": ([("th", "θ"), ("ps", "ψ"), ("ks", "ξ"), ("ch", "χ"), ("ph", "φ"), ("8", "θ"), ("3", "ξ")],
                 dict(zip("abcdefghijklmnopqrstuvwxyz", "αβκδεφγηιζκλμνοπκρστυβωχυζ"))),
}
_TYPED_WORD = re.compile(r"(?<![a-z0-9])(?:[a-z]|(?=[0-9]*[a-z][0-9]*[a-z])[a-z3468]+)(?![a-z0-9])")  # "vsi4ki", "6te", but not "a4", "ak47" or "10hp"
_PLAIN = str.maketrans("ıłđøß", "ildos")


def fold(text):
    """Lower case without accents, because players type 'cok' for 'çok'. Cyrillic only loses ё."""
    text = text.lower().replace("ё", "е")
    if re.search(r"[а-я]", text):
        return text
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).translate(_PLAIN)


def latin_to_cyrillic(word):
    w = word.lower()
    if w in _LATIN_WORDS:
        return _LATIN_WORDS[w]
    for a, b in _LATIN_MULTI:
        w = w.replace(a, b)
    return "".join(_LATIN_ONE.get(c, c) for c in w)


TOKEN = re.compile(WORD.pattern + r"|\d+")
CALLOUTS = json.loads(Path(__file__).with_name("callouts.json").read_text("utf-8"))  # place and weapon names used in every language



def tokens(text):
    """The words of a message as the slang lists compare them. In Hindi, Bengali or Thai the vowels are signs that fold() takes for accents: without them "car" is "bastard"."""
    if re.search(r"[\u0900-\u109f]", text):
        text = re.sub("[\u093c\u09bc]", "", unicodedata.normalize("NFC", text.lower())).replace("\u0901", "\u0902")  # dots that players leave out
        return re.findall(r"(?:[^\W\d_]|[\u0900-\u0963\u0970-\u109f])+|\d+", text)
    return TOKEN.findall(fold(text))


def plainly(text):
    """A message as it is spelled, accents included, without capitals and punctuation around it."""
    return unicodedata.normalize("NFC", text.lower()).strip(" .,!?")


def said_key(text):
    """How everyday.txt spells a message: no capitals, accents or punctuation."""
    return " ".join(TOKEN.findall(fold(text.replace("’", "'"))))


class Everyday:
    """What people say in a few words in any game, in about 160 languages. Searched as it is in the file: a dictionary takes 6 MB, this half a megabyte."""

    def __init__(self):
        self.lines = Path(__file__).with_name("everyday.txt").read_bytes()

    def __call__(self, text):
        """{language code: what the message means}"""
        key = said_key(text)
        at = self.lines.find(f"\n{key}\t".encode()) if key and len(key) < 50 else -1
        if at < 0:
            return {}
        line = self.lines[at + 1:self.lines.index(b"\n", at + 1)].decode()
        return dict(entry.split("=", 1) for entry in line.split("\t")[1:])


def load_usual(english):
    """{language code: everyday words that give it away in a message too short for the detector}. Words that are also English do not count."""
    return {code: {fold(w) for w in words} - english - LOOKALIKES for code, words in json.loads(Path(__file__).with_name("usual_words.json").read_text("utf-8")).items()}


LETTERS = str.maketrans("aeopcxykmhtbuAEOPCXYKMHTB", "аеорсхукмнтвйАЕОРСХУКМНТВ")  # Latin letters that stand in for Cyrillic ones
HIDE = r"[*+@#$%_]+"  # letters of a swear word made unreadable
CENSORED = [(re.compile(rf"(?<!\w){p}(?!\w)", re.I), plain) for p, plain in (
    (rf"[зe]а[её]б{HIDE}", "надоело"), (rf"[ао]?х?у?[её]б{HIDE}", "ебать"), (rf"бл{HIDE}(?:т?ь|д?ь)?|б{HIDE}т?ь", "блять"), (rf"на?{HIDE}х{HIDE}й?|нах{HIDE}й?", "нахуй"),
    (rf"ху?{HIDE}й?", "хуй"), (rf"пи?з?{HIDE}(?:ец|ц)", "пиздец"), (rf"с{HIDE}к?а|су{HIDE}а?", "сука"))]
NEUTRAL = {"ban", "bans", "team", "game", "cheat", "cheats", "anti", "server", "skins", "premier", "rank"}  # English words every player uses


def slip(typed, word):
    """Is typed the word with one slip of the fingers inside it: two letters swapped, one missing or one too many? The first and the last letter have to be right, because
    another ending is often another meaning ("compro", "compra"), and so has every letter that is there: "casa" is not "cosa"."""
    if typed == word or typed[0] != word[0] or typed[-1] != word[-1] or abs(len(typed) - len(word)) > 1:
        return False
    if len(typed) == len(word):
        wrong = [i for i, (a, b) in enumerate(zip(typed, word)) if a != b]
        return len(wrong) == 2 and wrong[1] == wrong[0] + 1 and typed[wrong[0]] == word[wrong[1]] and typed[wrong[1]] == word[wrong[0]]
    long, short = sorted((typed, word), key=len, reverse=True)
    return any(long[:i] + long[i + 1:] == short for i in range(1, len(long) - 1))


_MASH = re.compile(r"(?=\w{9})\w*?[бвгджзйклмнпрстфхцчшщ]{7}\w*")


def mashed(text):
    """Only hits on the keyboard ("вапзхвапзщзщвпазщпв")? The model makes up a sentence for those."""
    words = WORD.findall(text.lower())
    return bool(words) and all(_MASH.fullmatch(w) for w in words)


def readable(text):
    """Undoes the tricks people use against word filters, and signs the model cannot read."""
    if re.search(r"[а-яё]", text, re.I):
        text = re.sub(r"[^\W\d_]+", lambda m: m[0].translate(LETTERS) if re.search(r"[а-яё]", m[0], re.I) and re.search(r"[a-z]", m[0], re.I) else m[0], text)
        text = re.sub(r"\bкс\s?:?\s?го\b", "ксго", text, flags=re.I)
        for pattern, plain in CENSORED:
            text = pattern.sub(plain, text)
    text = re.sub(r"\bm[1i]?[3e]rda\b", lambda m: "mierda" if len(m[0]) > 5 else "merda", text, flags=re.I)
    text = "".join(" " if unicodedata.category(c) in ("So", "Cs", "Co") else c for c in text)  # emoji
    return re.sub(r"[«»„“”]", '"', re.sub(r"[–—]", "-", text))


def in_english(meaning, slots):
    for slot, name in slots.items():
        meaning = meaning.replace("{" + slot + "}", name)
    return re.sub(r"\ban (?=[DSGFPksB])", "a ", meaning) if slots else meaning  # "an AWP" but "a Deagle"


class Slang:
    """One language's slang file (cs2trans/slang/*.json)."""

    def __init__(self, path):
        data = lists.read(Path(path))
        self.codes = data["codes"]
        self.source = data["phrases"]
        self.substring = data.get("substring", False)  # Chinese has no spaces between words
        self.slots = {}
        for slot, own in (("p", "places"), ("w", "weapons"), ("n", "numbers")):
            names = [*CALLOUTS.get(own, {}).items(), *data.get(own, {}).items()]  # the names used everywhere and its own: players say "meio" and "mid"
            self.slots[slot] = {self._key(variant): english for english, variants in names for variant in variants.split("/")}
        self.phrases, self.patterns = {}, []
        for k, v in data["phrases"].items():
            if "{" in k:
                self.patterns.append((self._compile(k), v))
            else:
                self.phrases[self._key(k)] = v
        self.after_source = data.get("after", {})
        self.after = {self._key(k): v for k, v in self.after_source.items()}  # also means something else in another list or in English: only from who writes this language, or with its accents
        self.sure = [self._compile(k) for k in data.get("sure", [])]  # "dale {p}": looks English, but nobody says it in English
        self.vocabulary = {w for k in [*self.phrases, *(self._key(re.sub(r"\{\w\}", " ", k)) for k in data["phrases"] if "{" in k)] for w in k.split()}
        self.words = {fold(k): v for k, v in data["words"].items() if "*" not in k}
        self.endings = sorted(((fold(k[1:]), v[1:]) for k, v in data["words"].items() if k[0] == "*"), key=lambda x: -len(x[0]))  # "geliyom" -> "geliyorum"
        self.groups = {} if self.substring else {tuple(fold(k).split()): v for k, v in data["words"].items() if " " in k}  # expressions of more than one word
        self.prefixes = [(fold(k[:-1]), v) for k, v in data["words"].items() if k.endswith("*")]
        self.markers = {fold(w) for w in data.get("markers", [])}
        self.address = {**{w: w for w in ("bro", "guys")}, **{k: v for k, v in self.phrases.items() if v in ("bro", "dude", "guys")}}
        self.typed = data.get("typed", {})  # how players write this language in Latin letters -> how it is spelled

    def _key(self, text):
        return ("" if self.substring else " ").join(tokens(text))

    def _compile(self, pattern):
        """'{n} на {p}' -> regex. {n} is a number, {p} a place, {w} a weapon."""
        out = []
        for part in re.split(r"(\{[npw]\})", pattern):
            if part in ("{n}", "{p}", "{w}"):
                slot = part[1]
                names = sorted(self.slots[slot], key=len, reverse=True)
                seen = f"(?P<{slot}>" in "".join(out)
                out.append(f"(?P<{slot}{2 if seen else ''}>" + "|".join(([r"\d+"] if slot == "n" else []) + [re.escape(n) for n in names]) + ")")
            elif self._key(part):
                out.append(re.escape(self._key(part)))
        return re.compile(("" if self.substring else " ").join(out))

    def is_sure(self, text):
        return bool(self.sure) and any(p.fullmatch(self._key(text)) for p in self.sure)

    def _whole(self, text):
        """(English meaning, what is in its slots), or None."""
        key = self._key(text)
        if key in self.phrases:
            return self.phrases[key], {}
        for regex, english in self.patterns:
            m = regex.fullmatch(key)
            if m:
                return english, {slot: self.slots[slot[0]].get(name, name) for slot, name in m.groupdict().items()}  # "p2" is a second place
        return None

    def phrase(self, text):
        """English for a message made up entirely of known phrases, else None."""
        found = self.meanings(text)
        return found and ", ".join(in_english(*m) for m in found)

    def meanings(self, text):
        """The same as a list of what _whole gives."""
        whole = self._whole(text)
        if whole:
            return [whole]
        parts = [p for p in re.split(r"[,;.!?，。！？]+", text) if TOKEN.search(p)]
        if len(parts) > 1:
            done = [self._whole(p) for p in parts]
            if all(done):
                return done
        return self._addressed(self._key(text)) or (self._run_together(self._key(text).split()) if not self.substring else None)

    def _addressed(self, key):
        """"ребята идем б" and "идем б бро": to whom it is said, and a known phrase."""
        gap = "" if self.substring else " "
        for who in sorted(self.address, key=len, reverse=True):
            first = key.startswith(who + gap)
            if first or key.endswith(gap + who):
                rest = key[len(who + gap):] if first else key[:-len(gap + who)]
                if rest and rest not in self.address and (found := self._whole(rest)):
                    return [(self.address[who], {}), found] if first else [found, (self.address[who], {})]
        return None

    def repaired(self, text, right):
        """The text with slips of the fingers taken out of the words that the phrases use, or None if there are none. right(word): is it a word as it stands?"""
        if self.substring:
            return None
        tokens, fixed = self._key(text).split(), []
        if len(tokens) > 12:
            return None
        for w in tokens:
            if len(w) > 4 and w not in self.vocabulary and w not in self.words and not right(w):
                near = [v for v in self.vocabulary if len(v) > 4 and slip(w, v)]
                w = near[0] if len(near) == 1 else w
            fixed.append(w)
        return " ".join(fixed) if fixed != tokens else None

    AND = set("и та e y und et i ve och en es ja si ve".split())

    def _run_together(self, tokens):
        """Callouts typed without commas ("two at A one low"), split only if every part of 2+ words is known."""
        n = len(tokens)
        if not 4 <= n <= 14:
            return None
        best = {0: []}  # position -> the callouts that reach it
        for start in range(n - 1):
            if start not in best:
                continue
            if start and tokens[start] in self.AND:
                best.setdefault(start + 1, best[start])
            for end in range(min(n, start + 7), start + 1, -1):
                found = self._whole(" ".join(tokens[start:end]))
                if found and (end not in best or len(best[end]) > len(best[start]) + 1):
                    best[end] = best[start] + [found]
        return best[n] if n in best else None

    def plain(self, text):
        if self.substring:
            for k in sorted(self.words, key=len, reverse=True):
                text = text.replace(k, f" {self.words[k]} ")
            return text
        def swap(m):
            w = fold(m[0])
            if w in self.words:
                return self.words[w]
            for end, better in self.endings:
                if w.endswith(end) and len(w) == len(m[0]) > len(end) + 1:
                    return m[0][:-len(end)] + better
            return next((v for p, v in self.prefixes if w.startswith(p)), m[0])
        if not self.groups:
            return WORD.sub(swap, text)
        found, out, at, i = list(WORD.finditer(text)), [], 0, 0
        folded = [fold(m[0]) for m in found]
        while i < len(found):
            n = next((n for n in (4, 3, 2) if tuple(folded[i:i + n]) in self.groups and len(folded[i:i + n]) == n
                      and not re.search(r"[^\s]", "".join(text[found[j].end():found[j + 1].start()] for j in range(i, i + n - 1)))), 1)
            out += [text[at:found[i].start()], self.groups[tuple(folded[i:i + n])] if n > 1 else swap(found[i])]
            at = found[i + n - 1].end()
            i += n
        return "".join(out) + text[at:]

    def marked(self, words):
        """Share of words that give this language away."""
        return sum(w in self.markers for w in words) / len(words) if words else 0


class RussianSlang(Slang):
    # These are also ordinary words in English or other languages, so they never decide on their own.
    WEAK = set("ty ti on my da ne net nu tak tam tut mat brat ya che kak idi skin igra poka vas nas ona oni vse mne hui huy blat lox poh tebe eto".split())

    def __init__(self, path=SLANG_DIR / "russian.json"):
        super().__init__(path)
        self.latin = {w.lower() for w in lists.read(Path(path))["latin"]}

    def from_latin(self, text):
        """Cyrillic version of Russian typed in Latin letters, or None."""
        words = [w.lower() for w in WORD.findall(text)]
        hits = [w for w in words if w in self.latin]
        if len(hits) * 2 < len(words) or not set(hits) - self.WEAK:
            return None
        return WORD.sub(lambda m: latin_to_cyrillic(m[0]), text)


class LatinDetector:
    """Conservative: a wrong guess mangles readable English, so doubt means 'leave it alone'."""

    def __init__(self):
        from lingua import Language as L, LanguageDetectorBuilder
        self.codes = {
            L.ENGLISH: "eng_Latn", L.PORTUGUESE: "por_Latn", L.SPANISH: "spa_Latn", L.GERMAN: "deu_Latn", L.FRENCH: "fra_Latn",
            L.ITALIAN: "ita_Latn", L.POLISH: "pol_Latn", L.TURKISH: "tur_Latn", L.SWEDISH: "swe_Latn", L.DANISH: "dan_Latn",
            L.BOKMAL: "nob_Latn", L.FINNISH: "fin_Latn", L.DUTCH: "nld_Latn", L.CZECH: "ces_Latn", L.ROMANIAN: "ron_Latn",
            L.HUNGARIAN: "hun_Latn", L.CROATIAN: "hrv_Latn", L.SLOVAK: "slk_Latn", L.SLOVENE: "slv_Latn", L.LITHUANIAN: "lit_Latn",
            L.LATVIAN: "lvs_Latn", L.ESTONIAN: "est_Latn", L.ALBANIAN: "als_Latn", L.INDONESIAN: "ind_Latn", L.VIETNAMESE: "vie_Latn",
            L.TAGALOG: "tgl_Latn", L.AZERBAIJANI: "azj_Latn",
        }
        self.english = L.ENGLISH
        # Doubt between near-identical languages is fine: the model copes with either.
        self.relatives = [{L.CROATIAN, L.SLOVENE}, {L.CZECH, L.SLOVAK}, {L.SWEDISH, L.DANISH, L.BOKMAL}, {L.SPANISH, L.PORTUGUESE}]
        self.detector = LanguageDetectorBuilder.from_languages(*self.codes).build()

    def __call__(self, text):
        words = [w for w in WORD.findall(text.lower()) if w not in UNIVERSAL]
        if len(words) < 2 or sum(map(len, words)) < 7:
            return None
        values = {c.language: c.value for c in self.detector.compute_language_confidence_values(" ".join(words))}
        best = max(values, key=values.get)
        family = next((f for f in self.relatives if best in f), {best})
        if best != self.english and (sum(values[x] for x in family) < 0.45 or values[self.english] > 0.06):
            return None
        return self.codes[best]

    def among(self, text, codes, english=True):
        """Which of these languages a short text is in, or None. A language has to be a real candidate by itself: being the best of a bad lot is not enough.
        english=False: none of the words is English, so a near tie with English goes to the other one."""
        words = " ".join(WORD.findall(text.lower()))
        values = {self.codes[c.language]: c.value for c in self.detector.compute_language_confidence_values(words)} if len(words) > 3 else {}
        best = max((c for c in codes if c in values), key=values.get, default=None)
        if best and values[best] >= max(0.08, 0.35 * max(values.values())) and values[best] > values["eng_Latn"] * (1 if english else 0.7):
            return best
        return None


NAMES = {code: name for name, code in LANGUAGES.items()}
_SHARED = {"Hans": ["jpn_Jpan"], "Arab": ["arb_Arab", "pes_Arab", "urd_Arab"], "Cyrl": ["khk_Cyrl", "kir_Cyrl", "uzn_Latn"]}  # letters of more than one language with a slang list
ARABIC = {"arz_Arab", "apc_Arab", "ajp_Arab", "acm_Arab", "ary_Arab", "ars_Arab", "acq_Arab", "aeb_Arab"}  # one slang list and one way of writing: the model copes with any of them as "Arabic"
RARE = {"als_Latn", "azj_Latn", "est_Latn", "lit_Latn", "lvs_Latn"}  # the detector often sees these in English with a typing error
_SERBIAN = {**dict(zip("абвгдђежзијклмнопрстћуфхцчш", "abvgdđežzijklmnoprstćufhcčš")), "љ": "lj", "њ": "nj", "џ": "dž"}


def serbian_to_latin(text):
    """Serbian is written in both alphabets, letter for letter. The slang list is in Latin letters."""
    return "".join(_SERBIAN.get(c) or _SERBIAN.get(c.lower(), c).capitalize() for c in text)


def tidy(text):
    text = re.sub(r"\s+([.,!?;:])", r"\1", text)
    text = re.sub("[♪♫]", "", text)  # the model has read many subtitles
    text = re.sub(r"\s+'\s?(s|m|re|ve|ll|d|t)\b", r"'\1", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text):
    """The sentences of a message. A single word stays with what follows it: alone it says too little."""
    short = lambda part: len(WORD.findall(part)) < 2 and not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]{2}", part)
    out = []
    for part in re.split(r"(?<=[.!?؟…])\s+(?=[^\W\d])|(?<=[。！？])", text):
        if out and short(out[-1]):
            out[-1] += " " + part
        elif part.strip():
            out.append(part)
    if len(out) > 1 and short(out[-1]):
        out[-2:] = [" ".join(out[-2:])]
    return out[:7] + [" ".join(out[7:])] if len(out) > 8 else out or [text]


class Translator:
    def __init__(self, target="English", threads=None, model_dir=MODEL_DIR):
        # The game comes first. Intel's library is a bit faster, but makes the app reserve 2.5 GB instead of 0.7.
        os.environ.setdefault("CT2_USE_MKL", "0")
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # numpy, which only comes along
        import ctranslate2
        import sentencepiece
        self.target = target
        self.said = said.load()
        self.detect_latin = LatinDetector()
        self.recognise = Recogniser()
        self.everyday = Everyday()
        self.sp = sentencepiece.SentencePieceProcessor(model_file=str(Path(model_dir) / "sentencepiece.bpe.model"))
        # one thread: a second one saves 0.04 s for a normal message, and slows the frames of the game twice as much
        self.model = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8", intra_threads=threads or 1, inter_threads=1)
        self.cache = OrderedDict()
        self.source = None  # after translate(): name of the language the message was in, if it was foreign
        self.doubt = None  # after translate(): (language name, why) if the message was probably not understood
        self.told = {}  # message: name of the language it is in, as the user said
        self.guessed = False  # after translate(): the language comes from what this player wrote before
        self.score = 0.0
        self.common = set(Path(__file__).with_name("russian_words.txt").read_text("utf-8").split())
        self.read_lists()

    def rest(self):
        """Takes the model out of memory. It comes back by itself when there is something to translate."""
        self.model.unload_model()

    def read_lists(self):
        """At the start, and again when new slang came in. If the news does not fit, the lists that came with the app do."""
        lists.use()
        try:
            self._read_lists()
        except Exception:
            lists.forget()
            self._read_lists()

    def _read_lists(self):
        slang = RussianSlang()
        latin = [Slang(f) for f in sorted(SLANG_DIR.glob("*.json")) if f.name != "russian.json"]
        self.slang, self.latin_packs = slang, latin
        self.packs = {code: pack for pack in [slang, *latin] for code in pack.codes}
        self.phrasebooks = {}
        self.spelled = {}  # "tür" -> German: with its accents a word is in one language, without them ("tur") in several
        for texts in ([(p, p.source) for p in latin], [(p, p.after_source) for p in latin]):
            for pack, sayings in texts:
                for k in sayings:
                    if re.search("[\u00df-\u024f\u1e00-\u1eff]", k.lower()) and "{" not in k:
                        self.spelled.setdefault(plainly(k), pack.codes[0])
        self.english = set(Path(__file__).with_name("english_words.txt").read_text("utf-8").split()) | lists.english() | {w for names in CALLOUTS["places"].values() for w in re.split("[ /]", names)}
        self.usual = load_usual(self.english)
        self.shared = self.english.union(LOOKALIKES, slang.latin, *self.usual.values(), *(p.markers for p in latin))
        for pack in latin:  # what other languages use too says nothing about Bulgarian or Greek in Latin letters
            pack.telling = {w for w in pack.typed if len(w) > 2}.difference(self.shared, *(p.vocabulary for p in latin if p is not pack)) if pack.typed else set()
        self.cache.clear()

    def _model(self, text, src, dst):
        """One sentence at a time, because the model likes to leave out the second one."""
        if not self.model.model_is_loaded:
            self.model.load_model()
        tokens = [[src] + self.sp.encode(part, out_type=str)[:200] + ["</s>"] for part in sentences(text)]
        done = self.model.translate_batch(tokens, target_prefix=[[dst]] * len(tokens), beam_size=2, no_repeat_ngram_size=3,
                                          max_decoding_length=min(200, 20 + 2 * max(map(len, tokens))),
                                          return_scores=True)
        self.score = min(r.scores[0] for r in done)
        return tidy(" ".join(self.sp.decode(r.hypotheses[0][1:]) for r in done))

    def _not_russian(self, text, code):
        """The language of a message in Cyrillic letters that every language there has, like "дякую" and "къде си", or the code it came with."""
        serbian, latin = self.packs.get("srp_Latn"), serbian_to_latin(text)
        if self.slang.phrase(text) or code == "srp_Cyrl" and serbian and serbian.phrase(latin):
            return code
        words = WORD.findall(fold(text))
        near = [c for c in ("ukr_Cyrl", "bul_Cyrl", "mkd_Cyrl", "bel_Cyrl", "kaz_Cyrl") if c in self.packs]
        for c in sorted(near, key=lambda c: c != code):
            if self.packs[c].phrase(text) and (c in (code, "ukr_Cyrl") or not self.common.issuperset(words)):
                return c
        best = max(near, key=lambda c: (self.packs[c].marked(words), c == code), default=None)
        if best and self.packs[best].marked(words) >= 0.3:
            return best
        if code == "ukr_Cyrl":
            return "bel_Cyrl" if re.search("[ыэ]", text.lower()) and not re.search("[иїєґщ]", text.lower()) else code  # letters only one of the two has
        if code != "srp_Cyrl" and serbian and not self.common.intersection(words) and (serbian.phrase(latin) or serbian.marked(WORD.findall(fold(latin))) >= 0.5):
            return "srp_Cyrl"
        return code

    def detect(self, text):
        """(language code or None, text to translate)."""
        for pattern, code in SCRIPTS:
            if re.search(pattern, text):
                if code == "ell_Grek" and len(re.findall("[a-z]", text.lower())) > 2 * len(re.findall(pattern, text)):  # African languages borrow ε and ɔ
                    continue
                return self._closer(text, self._not_russian(text, code) if code in ("rus_Cyrl", "ukr_Cyrl", "srp_Cyrl") else code), text
        if spelled := self.spelled.get(plainly(text)):
            return spelled, text
        cyrillic = self.slang.from_latin(text)
        if cyrillic and (self.slang.phrase(cyrillic) or not any(pack.phrase(text) for pack in self.latin_packs)):  # "na pomoč" and "na dachu" are no Russian
            words = _TYPED_WORD.findall(text.lower())
            for pack in self.latin_packs:  # "nqma smisal da igraesh": half of it is Russian too, but Bulgarian has all of it
                if pack.typed and sum(w in pack.typed for w in words) > sum(w in self.slang.latin for w in words) and (native := self._native(text, pack)):
                    return pack.codes[0], native
            return "rus_Cyrl", cyrillic
        if wrong := self._wrong_keys(text):
            return wrong
        for pack in self.latin_packs:  # a whole known phrase settles it, however short
            if pack.phrase(text) and (pack.is_sure(text) or not (LOOKALIKES | self.english).issuperset(WORD.findall(fold(text)))):
                return pack.codes[0], text
        for pack in self.latin_packs:
            if pack.typed and (native := self._native(text, pack)):
                return pack.codes[0], native
        if code := self._everyday(text):
            return code, text
        words = [w for w in WORD.findall(fold(text)) if len(w) > 1 and w not in LOOKALIKES]
        best = max(self.latin_packs, key=lambda p: p.marked(words), default=None)
        if best and best.marked(words) >= 0.4:
            return best.codes[0], text
        code = self.detect_latin(text)
        if best and not code and best.marked(words) >= 0.25 and len({w for w in words if w in best.markers}) > 1 and sum(map(self._is_english, words)) < 2:
            return best.codes[0], text  # a dialect the detector does not know
        if code and code != "eng_Latn" and (code in RARE or code not in self.packs):  # languages that are rare in the game: one odd word next to an English one proves nothing
            words = [w for w in WORD.findall(fold(text)) if len(w) > 2]
            if sum(not self._is_english(w) for w in words) < 2 and any(w in self.english for w in words):
                code = None
        return (self._any_latin(text, code) if code else self._by_usual_words(text) or self._any_latin(text, None)) or self._by_repair(text), text

    def _closer(self, text, code):
        """The language that fits better among those with the same letters: Urdu for Persian, Bulgarian for Russian, Marathi for Hindi. Doubt means the one it came with."""
        script, pack = code[-4:], self.packs.get(code)
        if script in _SHARED and not (pack and pack.phrase(text)):  # "最高" is Japanese, "خفه شو" Persian
            for c in _SHARED[script]:
                if c != code and c in self.packs and self.packs[c].phrase(text):
                    return c
        if not (pack and pack.phrase(text)) and code not in ("rus_Cyrl", "ukr_Cyrl") and (same := self._everyday(text, code)):
            return same
        words = WORD.findall(fold(text))
        if len(words) < 2 or pack and pack.phrase(text) or script == "Latn":
            return code
        fits = {c: v for c, v in self.recognise(text).items() if c[-4:] == script and c not in ARABIC and (c == code or c != "rus_Cyrl")}
        best = max(fits, key=fits.get, default=code)
        lead = {"Cyrl": 0.7, "Arab": 0.5}.get(script, 0.3) * min(1, 5 / len(words))  # the longer the text, the surer the table
        if len(words) == 2:
            lead += 0.5
        if code in ("ukr_Cyrl", "arb_Arab") or code == "rus_Cyrl" and 2 * sum(w in self.common for w in words) >= len(words):
            lead += 0.4
        if code == "rus_Cyrl" and best != code:  # "много забавна игра": one word that Russian does not have, and none that only Russian has
            said = [(w in self.common or code in c, best in c) for w in words if len(w) > 2 for c in [self.recognise.word(w)]]
            if (False, True) in said and (True, False) not in said:
                lead = 0.2
        return best if best != code and fits[best] >= 1.6 and fits[best] - fits.get(code, 0) >= lead else code

    CLOSE = 0.25  # how much worse a language may fit and still be taken because the writer has used it before

    def _settled(self, text, code, spoken):
        """The language of a close call: "tudo bem" is from Portugal or Spain, and this player wrote Portuguese before. Many players write in more than
        one language, so it never overrules a message that is clear by itself, and never turns English into something else."""
        spoken = [c for c in spoken if c[-4:] == code[-4:] and c != "eng_Latn"]
        if not spoken or code == "eng_Latn" or code in spoken:
            return code
        for c in spoken:  # the same words are a saying in both
            if c in self.packs and self.packs[c].phrase(text):
                return c
        words = WORD.findall(fold(text))
        if code in self.packs and self.packs[code].phrase(text) or len(words) > 8:
            return code
        fits = self.recognise(text)
        best = max(spoken, key=lambda c: fits.get(c, 0))
        return best if fits.get(best, 0) >= 1.6 and fits[best] >= fits.get(code, 0) - self.CLOSE * min(1, 4 / max(1, len(words))) else code

    def _everyday(self, text, code=None):
        """The language of a whole message like "azul fell-awen", or None. code: the language it seems to be in."""
        hits = {c: m for c, m in self.everyday(text).items() if not code or c[-4:] == code[-4:]}
        if len(hits) < 2 or code in hits:
            return code if code in hits else next(iter(hits), None)
        known = [c for c in hits if c in self.detect_latin.codes.values()]
        if len(set(hits.values())) == 1:  # it means the same in all of them
            return (known or list(hits))[0]
        fits = self.recognise(text)
        return max(known or hits, key=lambda c: fits.get(c, 0))

    def _any_latin(self, text, code):
        """The detector knows 27 languages in Latin letters and needs some text, the table knows about 130 and also common words. It has to beat English and the detector's own choice clearly."""
        words = [w for w in WORD.findall(fold(text)) if w not in UNIVERSAL]
        n, english = len(words), sum(len(w) > 2 and self._is_english(w) for w in words)  # "a", "an" and "am" are Gaelic too
        if LAUGHTER.fullmatch("".join(words)) or len(set(words)) < 2 and n > 1:  # "ha ha", "gy gy"
            return code
        foreign = any(c.isalpha() and not c.isascii() for c in text)  # letters English does not have
        real = [w for w in words if len(w) > 2 and not self._is_english(w)]
        if not foreign and (sum(len(w) > 2 for w in words) * 2 < n - 1 or not real or re.search(r"[a-z]\d+[a-z]", text.lower())):  # "p e r f e c t", "r.i.p. de4d gam3"
            return code
        if n < 2 or sum(map(len, words)) < 5:
            return code
        known = self.detect_latin.codes.values()  # what players mostly write; in a few words any other language needs more proof
        fits = {c: v - (0 if c in known else 1 if c in self.packs else 2) / n for c, v in self.recognise(text).items() if c[-4:] == "Latn"}
        best = max(fits, key=fits.get, default=code)
        if best == code or not best:
            return code
        if english * 3 > n or code == "eng_Latn" and english:  # "die grafik ist ganz gut": more words that are far more common there than in English
            common = [self.recognise.word(w) for w in WORD.findall(text.lower())]
            own = sum(c.get(best, 0) > c.get("eng_Latn", 0) + 1 for c in common)
            if own < 2 or own <= sum(c.get("eng_Latn", 0) > c.get(best, 0) for c in common) or best not in known:
                return code
        fit, lead = (1.8, 0.9) if foreign or n > 3 or n == 3 and best in known else (2.2, 1.2) if n == 3 else (2.5, 1.5)
        if code == "eng_Latn":
            fit, lead = (2, 1.1) if foreign or n > 5 else (2.5, 1.5)
        if fits[best] < fit or fits[best] - fits.get("eng_Latn", 0) < lead or code and code != "eng_Latn" and fits[best] - fits.get(code, 0) < 0.6 * min(1, 5 / n):
            return code
        return best

    def _by_repair(self, text):
        """For "geiles speil": a known phrase of one language with a slip of the fingers in it. A word that is right and not English has to say so too."""
        words = WORD.findall(fold(text))
        if not 1 < len(words) <= 6 or all(map(self._is_english, words)):
            return None
        found = {pack.codes[0] for pack in self.latin_packs if any(w in pack.vocabulary and w not in self.english and w not in LOOKALIKES for w in words)
                 and (repaired := pack.repaired(text, lambda w: w in self.shared or w in self.common)) and pack.phrase(repaired)}
        return found.pop() if len(found) == 1 else None

    def _wrong_keys(self, text):
        """(language, "крутая игра") for "rhenfz buhf", or None. Every word has to be one the list knows, and none may mean something as it stands."""
        tokens = text.lower().split()
        if not text.isascii() or not any(len(w) > 2 and not w.isdigit() for w in tokens) or not _NOT_KEYS.isdisjoint(tokens) or any(w in self.shared or self._is_english(w) for w in WORD.findall(fold(text))):
            return None
        turned = [w.translate(_KEYS) for w in tokens]
        for code in ("rus_Cyrl", "ukr_Cyrl"):
            pack = self.packs[code]
            if all(w in pack.vocabulary or w in self.slang.vocabulary for w in turned) and not any(p.phrase(text) for p in self.latin_packs):
                return code, " ".join(turned)
        return None

    def _native(self, text, pack, sure=False):
        """"den mporo" -> "δεν μπορώ": a message typed in Latin letters in the letters of its language, or None if it is not clearly in that language."""
        words = _TYPED_WORD.findall(text.lower())
        if not sure:
            hits = [w for w in words if w in pack.typed]
            telling = pack.telling.intersection(hits)
            if not text.isascii() or len(hits) * 2 < len(words) or len(telling) < (1 if len(words) < 5 else 2):
                return None
        pairs, letters = _TYPED[pack.codes[0]]
        def convert(m):
            word = m[0].lower()
            if word in pack.typed:
                return pack.typed[word]
            if len(word) > 2 and self._is_english(word) or word in pack.slots["p"] or word in pack.slots["w"] or m[0].isupper() and len(word) < 4 and not text.isupper():  # "server", "VAC"
                return m[0]
            for a, b in pairs:
                word = word.replace(a, b)
            return re.sub(r"σ$", "ς", "".join(letters.get(c, c) for c in word))
        return re.sub(_TYPED_WORD.pattern, convert, text, flags=re.I)

    def _by_usual_words(self, text):
        """For "banimento por nada" and "Suche festes Team": too short for the detector, but full of everyday words of one language."""
        words = WORD.findall(fold(text).replace("’", "'"))
        hits = {code: {w for w in words if w in usual} for code, usual in self.usual.items()}
        order = sorted(hits, key=lambda c: -len(hits[c]))
        best, second = order[:2]
        close = {"por_Latn", "spa_Latn"}  # the model copes with either
        rival = next((c for c in order[1:] if {c, best} != close), second)
        english = sum(w in self.english and w not in LOOKALIKES | NEUTRAL | hits[best] for w in words)
        enough = len(hits[best]) > 1 or any(len(w) > 3 for w in hits[best]) or len(words) < 4 and any(len(w) > 2 for w in hits[best])
        if not (enough and len(hits[best]) > len(hits[rival]) and len(hits[best]) > english):
            return None
        if len(hits[best]) == 1 and len(words) > 1:  # "det var bra": one Turkish word, but all of it is Swedish
            fits = self.recognise(text)
            fitting = max(self.detect_latin.codes.values(), key=lambda c: fits.get(c, 0))
            if fitting != "eng_Latn" and fits.get(fitting, 0) >= fits.get(best, 0) + 1.5:
                return fitting
        return best

    def translate(self, text, spoken=()):
        """Translation, or None when the message needs none. spoken: names of the languages its writer has used before. They only count when
        the message itself does not tell or it is a close call, because many players write in more than one."""
        told = self.told.get(text.lower())
        key = (self.target, text, told or tuple(spoken))
        if key in self.cache:
            self.cache.move_to_end(key)
            result, self.doubt, self.source, self.guessed = self.cache[key]
            return result
        self.doubt = self.source = None
        self.guessed = False
        result = self._translate(text, [LANGUAGES[n] for n in spoken], told and LANGUAGES[told])
        self.cache[key] = result, self.doubt, self.source, self.guessed
        if len(self.cache) > 1000:
            self.cache.popitem(last=False)
        return result

    def language_of(self, text):
        """Name of the language of something that was said, also when it needs no translation, or None when it is not clear. It does not use the model."""
        text = readable(text).strip()
        if not WORD.search(text):
            return None
        code = self.detect(text)[0]
        return NAMES.get(code) if code else None if self._unrecognised(text) else "English"

    def tell(self, text, language):
        """The user knows which language a message is in. That counts for the same message until the app is closed."""
        self.told[text.lower()] = language
        if len(self.told) > 500:
            del self.told[next(iter(self.told))]

    def _translate(self, text, spoken=(), told=None):
        dst = LANGUAGES[self.target]
        text = re.sub(r"([^\W\d_])\1{2,}", r"\1", text)      # "нууууб" -> "нуб"
        text = readable(re.sub(r"[()]{2,}|(?<=\w)\s*[()]+\s*$", " ", text)).strip()  # Russian smileys: ))) (((
        if not WORD.search(text) or mashed(text):
            return None
        if told:
            src = told
            if src == "rus_Cyrl" and not re.search(r"[\u0400-\u04ff]", text):  # typed in Latin letters
                text = WORD.sub(lambda m: latin_to_cyrillic(m[0]), text)
            elif src in _TYPED and text.isascii() and src in self.packs and not self.packs[src].phrase(text):
                text = self._native(text, self.packs[src], sure=True)
        else:
            for c in spoken:
                pack = self.packs.get(c)
                if not pack or pack.phrase(text):
                    break
                if pack._key(text) in pack.after and (plainly(text) in map(plainly, pack.after_source) or not (LOOKALIKES | self.english).issuperset(WORD.findall(fold(text)))):
                    # "koks" from a Latvian is a tree, not "cool"; but "no hack" is English, not "nó hack"
                    self.guessed = True
                    return self._after(pack, c, text, dst)
            written = text
            src, text = self.detect(text)
            if src and spoken and text == written and (settled := self._settled(text, src, spoken)) != src:
                src, self.guessed = settled, True
        if src is None:
            self.doubt = self._unrecognised(text)
            src = self.doubt and spoken and self.detect_latin.among(text, spoken, english=not self.english.isdisjoint(WORD.findall(fold(text))))
            if not src:
                return None
            self.guessed, self.doubt = True, None
        if src == dst:
            return None
        self.source = NAMES.get(src)
        original = text
        if src == "srp_Cyrl" and dst not in self.packs["srp_Latn"].codes:
            src, text = "hrv_Latn", serbian_to_latin(text)
        pack = self.packs.get(src)
        if pack:
            if dst in pack.codes:
                self.source = None
                return None
            if self.spelled.get(plainly(text)) == src and not pack.phrase(text):
                return self._after(pack, src, text, dst)
            found = pack.meanings(text)
            if not found and (repaired := pack.repaired(text, lambda w: w in self.shared or w in self.common)):
                found = pack.meanings(repaired)
            if found:
                return self._say(found, dst)
            parts = sentences(text)
            known = [pack.meanings(p) for p in parts] if len(parts) > 1 else []
            if any(known):  # "вешаешь лапшу. я видел его на миде": the saying from the list, the rest by the model
                score, done = 0.0, []
                for part, meaning in zip(parts, known):
                    words = self._say(meaning, dst) if meaning else self._model(pack.plain(part), src, dst)
                    done.append(words[:1].upper() + words[1:])
                    score = score if meaning else min(score, self.score)
                self.score = score
                result = " ".join(d if d[-1:] in ".!?" else d + "." for d in done if d)
                self.doubt = self._unsure(original, src, dst, result)
                return result
        if meaning := self.everyday(text).get(src):
            return self._say([(meaning, {})], dst)
        if pack:
            text = pack.plain(text)
        result = self._model(text, src, dst) or None
        self.doubt = self._unsure(original, src, dst, result)
        return result

    def _after(self, pack, code, text, dst):
        self.source = None if dst in pack.codes else NAMES.get(code)
        return self._say([(pack.after[pack._key(text)], {})], dst) if self.source else None

    def _say(self, meanings, dst):
        """Known phrases in the reader's language: from its own list, and by the model for what is not in there."""
        english, book = [in_english(*m) for m in meanings], self.said.get(dst)
        if dst == "eng_Latn":
            return ", ".join(english)
        if not book:
            return self._model(", ".join(english), "eng_Latn", dst)
        return ", ".join(book.say(*m) or self._model(e, "eng_Latn", dst) for m, e in zip(meanings, english))

    def _book(self, code):
        if code not in self.phrasebooks:
            self.phrasebooks[code] = Phrasebook(self.packs[code], self.said.get(code)) if code in self.packs else None
        return self.phrasebooks[code]

    def reply(self, text, language):
        """The user's own message, in another player's language."""
        src, dst = LANGUAGES[self.target], LANGUAGES[language]
        words = re.findall(r"[\w']+", text.lower())
        if src == dst or (words and SAME_EVERYWHERE.issuperset(words)):
            return text
        if text in QUICK:  # the ready-made quick replies are English until the user writes their own
            src = "eng_Latn"
        if src == "eng_Latn":
            text = re.sub(r"[\w']+", lambda m: SHORT.get(m[0].lower(), m[0]), text)
            book, parts = self._book(dst), [p for p in re.split(r"[,.!]+", text) if p.strip()]
            found = [book and book.find(p) for p in parts]
        else:  # known slang goes by its meaning
            meanings = self._book(src) and (self.phrasebooks[src].meanings(text) or self.packs[src].meanings(text)) or []
            if dst == "eng_Latn" or not self._book(dst):
                found = [in_english(*m) for m in meanings]
                if found and dst != "eng_Latn":
                    return self._model(", ".join(found), "eng_Latn", dst)
            else:
                found = [self.phrasebooks[dst].tell(*m) for m in meanings]
        if found and all(found):
            return ", ".join(found)
        return self._model(text, src, dst) or None

    def _is_english(self, word):
        """Also "boys", "camped" and "rushing", and laughter, which is the same everywhere."""
        return word in self.english or word in UNIVERSAL or bool(LAUGHTER.fullmatch(word)) or any(
            word.endswith(end) and {word[:-len(end)], word[:-len(end)] + "e"} & (self.english | UNIVERSAL) for end in ("s", "ed", "d", "ing", "er"))

    def _like_english(self, word):
        """Also "ohh" and "trashkids"."""
        return self._is_english(word) or self._is_english(re.sub(r"(.)\1+", r"\1", word)) or any(
            self._is_english(word[:i]) and self._is_english(word[i:]) for i in range(3, len(word) - 2))

    def _unrecognised(self, text):
        """Latin text in no known language and not plain English either."""
        everything = WORD.findall(fold(re.sub(r"#\w+", " ", text)).replace("ı", "i"))  # Turkish keyboards also write English with ı
        words = [w for w in everything if len(w) > 2 and w not in LOOKALIKES]
        strange = [w for w in words if not self._like_english(w) and not re.search(r"[bcdfghjklmnpqrstvwxz]{5}", w)]
        plain = [w for w in everything if w not in strange and (w in UNIVERSAL or w in ABOUT_PLAYERS or self._is_english(w))]
        if len(strange) == 1 and (len(plain) > 1 or ABOUT_PLAYERS.intersection(everything)) and text.replace("ı", "i").isascii():
            return None  # a typing mistake in English, or the name of a player: "kick cheater ghar"
        foreign = any(not w.isascii() for w in WORD.findall(text.lower().replace("ı", "i").replace("’", "'")))  # "gün", "ça"
        short = len(everything) > 1 and not any(self._like_english(w) or w in LOOKALIKES for w in everything)  # "lo se"
        if (strange and len(strange) * 2 >= len(words)) or foreign or short:
            return "?", "language not recognised"
        return None

    def _unsure(self, text, src, dst, result):
        """The model's own confidence is a weak signal, so it is combined with words it has to spell out in pieces."""
        name = next((n for n, c in LANGUAGES.items() if c == src), src)
        pack = self.packs.get(src)
        known = lambda w: w in self.common or (pack and (w in pack.words or w in pack.phrases or any(w in g for g in pack.groups) or any(w.startswith(p) for p, _ in pack.prefixes)))
        rare = [w for w in WORD.findall(fold(text)) if len(w) > 3 and not known(w) and len(self.sp.encode(w)) >= 3]
        if rare and self.score < -0.5:
            return name, "unfamiliar: " + ", ".join(rare[:4])
        if result and fold(result).strip(" .!?") == fold(text).strip(" .!?") and not all(map(self._is_english, WORD.findall(fold(text)))):
            return name, "left untranslated"
        if self.score < -0.95:
            return name, "model was unsure"
        if not result or (src[-4:] != dst[-4:] and re.search(r"[\u0400-\u04ff\u4e00-\u9fff\u0600-\u06ff]", result) and dst.endswith("Latn")):
            return name, "left untranslated"
        return None
