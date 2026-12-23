"""How players say it in languages other than English. The slang files turn a message into an English meaning, such as "let's go {p}" with p = A;
the files in slang/said turn that meaning into German, Polish, Portuguese, Russian or Turkish, without the detour through the model."""
import json
from pathlib import Path

FOLDER = Path(__file__).with_name("slang") / "said"


class Said:
    def __init__(self, path):
        data = json.loads(Path(path).read_text("utf-8"))
        self.code, self.places, self.weapons = data["code"], data["places"], data["weapons"]
        self.phrases = {k.lower(): v for k, v in data["phrases"].items()}

    def say(self, meaning, slots):
        """slots: n is a number, w a weapon, p and p2 places, all in English. None if this meaning is not in the file."""
        text = self.phrases.get(meaning.lower())
        return text and self.fill(text, slots)

    def fill(self, text, slots):
        """A place comes in three forms: {p} is only its name, {at} where someone is, {to} where someone goes."""
        for slot, value in slots.items():
            if slot == "p":
                name, at, to = self.places.get(value) or (value, value, value)
                text = text.replace("{p}", name).replace("{at}", at).replace("{to}", to)
            else:
                text = text.replace("{" + slot + "}", self.places.get(value, [value])[0] if slot == "p2" else self.weapons.get(value, value))
        return text


def load():
    return {book.code: book for book in map(Said, sorted(FOLDER.glob("*.json")))}
