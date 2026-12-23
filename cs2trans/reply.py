"""Reply window: type in your language, get the other player's language on the clipboard. You paste and send it yourself."""
import ctypes
import re
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk

from .languages import LANGUAGES
from .widgets import CARD, dark_title

user32 = ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]

SAME_EVERYWHERE = set("gg wp ggwp gl hf glhf ez lol lmao xd ok".split())
SHORT = {"nt": "nice try", "ns": "nice shot", "n1": "nice shot", "ty": "thanks", "thx": "thanks", "tnx": "thanks", "pls": "please", "plz": "please",
         "u": "you", "ur": "your", "r": "are", "idk": "I don't know", "dont": "don't", "cant": "can't", "im": "I'm", "mb": "my bad", "sry": "sorry"}
# Ways to say it in English -> how the phrasebook puts it.
REWORD = [(r"\b(on|in)\b", "at"), (r"^(go|lets go|let us go|we go)\b", "let's go"), (r"^(\S+) (\S+)$", r"\1 at \2"), (r"^(drop|give) (me )?(an? )?(\S+?)( please)?$", r"drop me an \4 please"),
          (r"^(one|1) left$", "one left"), (r"^(i have|i got|ive got) (the )?bomb$", "i have bomb"), (r"^(watch|check) (the |our )?flank$", "watch flank"),
          (r"^don't\b", "dont"), (r"^(last|one|1)( one)? (?=\S+$)", "1 at "), (r"^(he is|hes)\b", "he's"), (r"^(\d+) hp$", r"he has \1 HP"), (r"^low$", "he's low"), (r"^eco$", "eco round"), (r"^no kit$", "no defuse kit")]

# Where several phrases share one English meaning and the first is not the plainest.
BETTER = {
    "spa_Latn": {"he's low": "esta low", "well played": "bien jugado", "one left": "queda uno", "stack b": "todos b", "fake a go b": "fake a y vamos b"},
    "rus_Cyrl": {"hello": "привет", "flash": "флеш", "smoke": "смок", "one left": "остался один", "last one": "последний", "good job": "молодец", "be quiet": "тише",
                 "i have bomb": "бомба у меня", "watch flank": "смотри фланг", "stack b": "все на б", "stack a": "все на а", "fake a go b": "фейк а, идем б", "fake b go a": "фейк б, идем а"},
    "ukr_Cyrl": {"flash": "флеш", "smoke": "смок", "one left": "залишився один", "last one": "останній", "good job": "молодець", "be quiet": "тихіше",
                 "i have bomb": "бомба у мене", "watch flank": "дивись фланг", "stack b": "всі на б", "stack a": "всі на а", "fake a go b": "фейк а, йдемо б", "fake b go a": "фейк б, йдемо а"},
    "pol_Latn": {"yes": "tak", "flash": "flash", "smoke": "smoke", "one left": "został jeden", "last one": "ostatni", "no money": "nie mam kasy", "dont push": "nie pushuj",
                 "watch flank": "pilnuj flanki", "stack b": "wszyscy na b", "stack a": "wszyscy na a", "fake a go b": "fake a, idziemy b", "fake b go a": "fake b, idziemy a"},
}
FILLER = re.compile(r" (wey|mano)$")


class Phrasebook:
    """A slang pack read backwards: English -> what players of that language type."""

    def __init__(self, pack):
        self.exact, self.patterns = {}, []
        self.own = {slot: {} for slot in "npw"}
        for slot, names in pack.slots.items():
            for said, english in names.items():
                self.own[slot].setdefault(english, said)
        self.names = {slot: {**{e.lower(): e for e in self.own[slot]}, **{s: e for s, e in pack.slots[slot].items() if s.isascii()}} for slot in "pw"}
        for said, english in pack.source.items():
            said = FILLER.sub("", said)
            if "{" not in english and "{" not in said:
                self.exact.setdefault(self._key(english), said)
            elif sorted(re.findall(r"\{\w\}", said)) == sorted(set(re.findall(r"\{\w\}", english))):
                self.patterns.append((self._compile(english), said))

        for english, said in BETTER.get(pack.codes[0], {}).items():
            self.exact[self._key(english)] = said

    @staticmethod
    def _key(text):
        return " ".join(re.findall(r"[\w'{}-]+", text.lower().replace("’", "'")))

    def _compile(self, english):
        out = re.escape(self._key(english)).replace(r"\{", "{").replace(r"\}", "}").replace(r"\ ", " ")
        out = out.replace("an {w}", "an? {w}").replace("{n}", r"(?P<n>\d+)")
        for slot in "pw":
            names = sorted(self.names[slot], key=len, reverse=True)
            out = out.replace("{" + slot + "}", f"(?P<{slot}>" + "|".join(map(re.escape, names)) + ")")
        return re.compile(out)

    def _one(self, key):
        if key in self.exact:
            return self.exact[key]
        for regex, said in self.patterns:
            m = regex.fullmatch(key)
            if m:
                for slot, value in m.groupdict().items():
                    if slot != "n":
                        value = self.own[slot][self.names[slot][value]]
                    said = said.replace("{" + slot + "}", value)
                return said
        return None

    def find(self, text):
        key = self._key(text)
        tries = [key]
        for pattern, better in REWORD:
            for t in list(tries):
                new = re.sub(pattern, better, t).lower()
                if new not in tries:
                    tries.append(new)
        return next((hit for hit in map(self._one, tries) if hit), None)


class ReplyWindow:
    def __init__(self, root, send, last_language, settings):
        self.send, self.last_language, self.settings = send, last_language, settings
        self.back_to = None
        self.win = tk.Toplevel(root, padx=18, pady=14, bg=CARD)
        self.win.withdraw()
        self.win.title("Reply")
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.language, self.text = tk.StringVar(), tk.StringVar()
        top = ttk.Frame(self.win, style="In.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Reply in", style="Card.TLabel").pack(side="left")
        self.box = ttk.Combobox(top, textvariable=self.language, values=list(LANGUAGES), width=24)
        self.box.pack(side="left", padx=8)
        self.entry = ttk.Entry(self.win, textvariable=self.text, width=52, font=("Segoe UI", 14))
        self.entry.pack(pady=8)
        self.hint = ttk.Label(self.win, style="Card.Muted.TLabel")
        self.hint.pack(anchor="w")
        self.box.bind("<KeyRelease>", self._narrow)
        self.box.bind("<Return>", self._settle)
        self.box.bind("<<ComboboxSelected>>", self._settle)
        self.entry.bind("<Return>", self._submit)
        self.win.bind("<Escape>", lambda _: self.close())
        dark_title(self.win)

    def open(self):
        if self.win.state() != "withdrawn":
            self.entry.focus_force()
            return
        self.back_to = user32.GetForegroundWindow()
        self.language.set(self.last_language() or self.settings["reply_language"])
        self.text.set("")
        self.hint["text"] = "Enter: translate and copy     Tab: change language     Esc: cancel"
        self.win.update_idletasks()
        x = (self.win.winfo_screenwidth() - self.win.winfo_reqwidth()) // 2
        self.win.geometry(f"+{x}+{int(self.win.winfo_screenheight() * 0.62)}")
        self.win.deiconify()
        self.win.lift()
        self.entry.focus_force()

    def close(self):
        self.win.withdraw()
        if self.back_to:
            user32.SetForegroundWindow(self.back_to)  # back to the game

    def _narrow(self, event):
        if event.keysym not in ("Up", "Down", "Return", "Tab"):
            typed = self.language.get().strip().lower()
            self.box["values"] = [n for n in LANGUAGES if n.lower().startswith(typed)] or [n for n in LANGUAGES if typed in n.lower()] or list(LANGUAGES)

    def _settle(self, _=None):
        if self.language.get() not in LANGUAGES:
            options = self.box["values"]
            self.language.set(options[0] if self.language.get().strip() and len(options) < len(LANGUAGES) else self.settings["reply_language"])
        self.box["values"] = list(LANGUAGES)
        self.entry.focus_set()

    def _submit(self, _=None):
        text = self.text.get().strip()
        self._settle()
        if text:
            self.hint["text"] = "Translating…"
            self.send(text, self.language.get())
        else:
            self.close()

    def done(self, result):
        """Called with the translation, or None if it failed."""
        if not result:
            self.hint["text"] = "Could not translate that. Try other words."
            return
        self.win.clipboard_clear()
        self.win.clipboard_append(result)
        self.win.update_idletasks()
        self.close()
