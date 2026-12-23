"""The language of the app itself. The English texts in the code are the keys; ui/<code>.json has the translations. Anything missing there stays English.

t("Some text") translates; values go in by name: t("Version {version}", version="1.2"). mark("Some text") only tells tests/test_lang.py that a text is translated later."""
import ctypes
import json
from pathlib import Path

from .languages import LANGUAGES

APP_LANGUAGES = {"en": "English", "de": "Deutsch", "pl": "Polski", "pt": "Português (Brasil)", "ru": "Русский", "tr": "Türkçe"}
WINDOWS = {0x07: "de", 0x15: "pl", 0x16: "pt", 0x19: "ru", 0x1F: "tr"}  # primary language numbers
CHAT = {"de": "German", "pl": "Polish", "pt": "Portuguese", "ru": "Russian", "tr": "Turkish"}  # the same, as a language to translate to
FOLDER = Path(__file__).with_name("ui")
_texts, _names, _code = {}, {}, "en"


def windows():
    """The language Windows is shown in, or English if the app does not have it."""
    return WINDOWS.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")


def use(code=""):
    """"" is the same as Windows."""
    global _texts, _names, _code
    _code = code if code in APP_LANGUAGES else windows()
    _texts, _names = {}, {}
    if _code != "en":
        try:
            saved = json.loads((FOLDER / f"{_code}.json").read_text("utf-8"))
            _texts, _names = saved["texts"], saved["languages"]
        except (OSError, ValueError, KeyError):
            _code = "en"


def code():
    return _code


def t(text, /, **values):
    text = _texts.get(text, text)
    return text.format(**values) if values else text


def mark(text):
    return text


def name(language):
    """What a chat language is called in the language of the app. Settings and files always keep the English name."""
    return _names.get(language, language)


def names():
    """All chat languages by their English names, in the order of the app's language."""
    return [*(n for n in _names if n in LANGUAGES), *(n for n in LANGUAGES if n not in _names)]


def fold(text):
    """For searching: capitals do not matter, nor the dots of the Turkish i."""
    return text.lower().replace("\u0307", "").replace("ı", "i")
