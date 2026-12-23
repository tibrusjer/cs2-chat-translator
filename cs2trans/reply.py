"""Reply window: type in your language, get the other player's language on the clipboard. You paste and send it yourself."""
import ctypes
import re
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk

from .lang import fold, name as language_name, names as language_names, t
from .widgets import CARD, dark_title

user32 = ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]

SAME_EVERYWHERE = set("gg wp ggwp gl hf glhf ez lol lmao xd ok".split())
SHORT = {"nt": "nice try", "ns": "nice shot", "n1": "nice shot", "ty": "thanks", "thx": "thanks", "tnx": "thanks", "pls": "please", "plz": "please",
         "u": "you", "ur": "your", "r": "are", "idk": "I don't know", "dont": "don't", "cant": "can't", "im": "I'm", "mb": "my bad", "sry": "sorry"}
QUICK = ["nice try", "well played", "thanks", "sorry", "rush B", "behind you", "one left", "save"]  # quick replies until the user writes their own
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
    """A slang pack read backwards: English -> what players of that language type. said, if there is one, knows the plainest way and goes first."""

    def __init__(self, pack, said=None):
        self.said, self.own_words = said, {}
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

        if self.said:
            plain = {k: v for k, v in self.said.phrases.items() if "{" not in k}
            self.exact.update({self._key(k): v for k, v in plain.items()})
            for k, v in plain.items():
                self.own_words.setdefault(self._key(v), k)
            self.patterns = [(self._compile(k), v) for k, v in self.said.phrases.items() if "{" in k and "{p2}" not in k] + self.patterns
        for english, said in BETTER.get(pack.codes[0], {}).items():
            self.exact[self._key(english)] = said

    def meanings(self, text):
        """A phrase from the user's own list, such as a ready-made quick reply, back to English."""
        found = self.own_words.get(self._key(text))
        return found and [(found, {})]

    def tell(self, meaning, slots):
        """A meaning from another language's slang file."""
        if self.said and (text := self.said.say(meaning, slots)):
            return text
        for slot, name in slots.items():
            meaning = meaning.replace("{" + slot + "}", name)
        return self.find(meaning)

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
                if self.said:
                    said = self.said.fill(said, {slot: value if slot == "n" else self.names[slot][value] for slot, value in m.groupdict().items() if "{at}" in said or "{to}" in said or slot != "p"})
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
    def __init__(self, root, send, last_language, settings, quick=list):
        """quick() gives the ready-made lines, for the keys F1 to F8."""
        self.send, self.last_language, self.settings, self.quick = send, last_language, settings, quick
        self.back_to, self.root, self.win = None, root, None
        self.build()

    def build(self):
        """Again after the language of the app was changed."""
        if self.win:
            self.win.destroy()
        self.codes = {language_name(n): n for n in language_names()}  # as shown -> English name
        self.win = tk.Toplevel(self.root, padx=18, pady=14, bg=CARD)
        self.win.withdraw()
        self.win.title(t("Reply"))
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.language, self.text = tk.StringVar(self.root), tk.StringVar(self.root)
        top = ttk.Frame(self.win, style="In.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text=t("Reply in"), style="Card.TLabel").pack(side="left")
        self.box = ttk.Combobox(top, textvariable=self.language, values=list(self.codes), width=28)
        self.box.pack(side="left", padx=8)
        self.entry = ttk.Entry(self.win, textvariable=self.text, width=52, font=("Segoe UI", 14))
        self.entry.pack(pady=8)
        self.hint = ttk.Label(self.win, style="Card.Muted.TLabel")
        self.hint.pack(anchor="w")
        self.ready = ttk.Frame(self.win, style="In.TFrame")
        self.ready.columnconfigure((0, 1), weight=1, uniform="half")
        for n in range(8):
            self.win.bind(f"<F{n + 1}>", lambda _, n=n: self._quick(n))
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
        self.language.set(language_name(self.last_language() or self.settings["reply_language"]))
        self.text.set("")
        self.hint["text"] = t("Enter: translate and copy     Tab: change language     Esc: cancel")
        for w in self.ready.winfo_children():
            w.destroy()
        lines = [(n, x) for n, x in enumerate(self.quick()) if x.strip()]
        for at, (n, x) in enumerate(lines):
            half = (len(lines) + 1) // 2
            ttk.Button(self.ready, text=f"F{n + 1}   {x if len(x) <= 32 else x[:31] + '…'}", style="Quick.TButton", takefocus=False, command=lambda n=n: self._quick(n)).grid(
                row=at % half, column=at // half, sticky="ew", padx=(0 if at < half else 8, 0), pady=(6, 0))
        self.ready.pack(fill="x", pady=(8, 0)) if lines else self.ready.pack_forget()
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
            typed = fold(self.language.get().strip())
            self.box["values"] = [n for n in self.codes if fold(n).startswith(typed)] or [n for n in self.codes if typed in fold(n)] or [n for n, english in self.codes.items() if typed in fold(english)] or list(self.codes)

    def _settle(self, _=None):
        if self.language.get() not in self.codes:
            options = self.box["values"]
            self.language.set(options[0] if self.language.get().strip() and len(options) < len(self.codes) else language_name(self.settings["reply_language"]))
        self.box["values"] = list(self.codes)
        self.entry.focus_set()

    def _quick(self, n):
        lines = self.quick()
        if n < len(lines) and lines[n].strip():
            self.text.set(lines[n])
            self._submit()

    def _submit(self, _=None):
        text = self.text.get().strip()
        self._settle()
        if text:
            self.hint["text"] = t("Translating…")
            self.send(text, self.codes[self.language.get()])
        else:
            self.close()

    def done(self, result):
        """Called with the translation, or None if it failed."""
        if not result:
            self.hint["text"] = t("Could not translate that. Try other words.")
            return
        self.win.clipboard_clear()
        self.win.clipboard_append(result)
        self.win.update_idletasks()
        self.close()
