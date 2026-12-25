"""Reply window: type in your language, get the other player's language on the clipboard. You paste and send it yourself."""
import ctypes
import re
from ctypes import wintypes

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from shiboken6 import isValid

from .lang import fold, name as language_name, names as language_names, t
from .widgets import Var, _clear_layout, clipboard_set, dark_title, ensure_app, set_kind

user32 = ctypes.WinDLL("user32")
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]

SAME_EVERYWHERE = set("gg wp ggwp gl hf glhf ez lol lmao xd ok".split())
SHORT = {"nt": "nice try", "ns": "nice shot", "n1": "nice shot", "ty": "thanks", "thx": "thanks", "tnx": "thanks", "pls": "please", "plz": "please",
         "u": "you", "ur": "your", "r": "are", "idk": "I don't know", "dont": "don't", "cant": "can't", "im": "I'm", "mb": "my bad", "sry": "sorry"}
QUICK = ["nice try", "well played", "thanks", "sorry", "rush B", "behind you", "one left", "save"]
REWORD = [(r"\b(on|in)\b", "at"), (r"^(go|lets go|let us go|we go)\b", "let's go"), (r"^(\S+) (\S+)$", r"\1 at \2"), (r"^(drop|give) (me )?(an? )?(\S+?)( please)?$", r"drop me an \4 please"),
          (r"^(one|1) left$", "one left"), (r"^(i have|i got|ive got) (the )?bomb$", "i have bomb"), (r"^(watch|check) (the |our )?flank$", "watch flank"),
          (r"^don't\b", "dont"), (r"^(last|one|1)( one)? (?=\S+$)", "1 at "), (r"^(he is|hes)\b", "he's"), (r"^(\d+) hp$", r"he has \1 HP"), (r"^low$", "he's low"), (r"^eco$", "eco round"), (r"^no kit$", "no defuse kit")]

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

    def __init__(self, pack, said=None):
        self.said, self.own_words = said, {}
        self.exact, self.patterns = {}, []
        self.own = {slot: {} for slot in "npw"}
        for slot, names in pack.slots.items():
            for s, english in names.items():
                self.own[slot].setdefault(english, s)
        self.names = {slot: {**{e.lower(): e for e in self.own[slot]}, **{s: e for s, e in pack.slots[slot].items() if s.isascii()}} for slot in "pw"}
        for s, english in pack.source.items():
            s = FILLER.sub("", s)
            if "{" not in english and "{" not in s:
                self.exact.setdefault(self._key(english), s)
            elif sorted(re.findall(r"\{\w\}", s)) == sorted(set(re.findall(r"\{\w\}", english))):
                self.patterns.append((self._compile(english), s))

        if self.said:
            plain = {k: v for k, v in self.said.phrases.items() if "{" not in k}
            self.exact.update({self._key(k): v for k, v in plain.items()})
            for k, v in plain.items():
                self.own_words.setdefault(self._key(v), k)
            self.patterns = [(self._compile(k), v) for k, v in self.said.phrases.items() if "{" in k and "{p2}" not in k] + self.patterns
        for english, s in BETTER.get(pack.codes[0], {}).items():
            self.exact[self._key(english)] = s

    def meanings(self, text):
        found = self.own_words.get(self._key(text))
        return found and [(found, {})]

    def tell(self, meaning, slots):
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
        for regex, s in self.patterns:
            m = regex.fullmatch(key)
            if m:
                if self.said:
                    s = self.said.fill(s, {slot: value if slot == "n" else self.names[slot][value] for slot, value in m.groupdict().items() if "{at}" in s or "{to}" in s or slot != "p"})
                for slot, value in m.groupdict().items():
                    if slot != "n":
                        value = self.own[slot][self.names[slot][value]]
                    s = s.replace("{" + slot + "}", value)
                return s
        return None

    def find(self, text):
        key = self._key(text)
        tries = [key]
        for pattern, better in REWORD:
            for tr in list(tries):
                new = re.sub(pattern, better, tr).lower()
                if new not in tries:
                    tries.append(new)
        return next((hit for hit in map(self._one, tries) if hit), None)


class _ReplyWin(QWidget):
    def __init__(self, owner):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        self.owner = owner
        self.setObjectName("ReplyWindow")

    def closeEvent(self, event):
        event.ignore()
        self.owner.close()

    def state(self):
        return "normal" if self.isVisible() else "withdrawn"

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.owner.close()
            return
        super().keyPressEvent(event)


class ReplyWindow:
    def __init__(self, root, send, last_language, settings, quick=list):
        self.send, self.last_language, self.settings, self.quick = send, last_language, settings, quick
        self.back_to = None
        self.root = root
        self.win = None
        self.build()

    def build(self):
        ensure_app()
        if self.win is not None and isValid(self.win):
            self.win.hide()
            self.win.deleteLater()
        self.codes = {language_name(n): n for n in language_names()}
        self.win = _ReplyWin(self)
        self.root.own(self.win)
        self.win.setWindowTitle(t("Reply"))

        lay = QVBoxLayout(self.win)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(8)

        self.language = Var("")
        self.text = Var("")

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(QLabel(t("Reply in"), self.win))
        self.box = QComboBox(self.win)
        self.box.setEditable(True)
        self.box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.box.setMinimumWidth(240)
        self.box.addItems(list(self.codes))
        self.box.lineEdit().textEdited.connect(self._narrow)
        self.box.lineEdit().returnPressed.connect(self._settle)
        self.box.activated.connect(lambda _idx: self._settle())
        self.language.on_change(lambda val: self.box.currentText() != val and self.box.setCurrentText(val))
        self.box.editTextChanged.connect(lambda txt: self.language.set(txt))
        top.addWidget(self.box)
        top.addStretch(1)
        lay.addLayout(top)

        self.entry = QLineEdit(self.win)
        self.entry.setFont(QFont("Segoe UI", 14))
        self.entry.setMinimumWidth(520)
        self.text.on_change(lambda val: self.entry.text() != val and self.entry.setText(val))
        self.entry.textChanged.connect(lambda txt: self.text.set(txt))
        self.entry.returnPressed.connect(self._submit)
        lay.addWidget(self.entry)

        self.hint = QLabel(self.win)
        self.hint.setObjectName("Muted")
        lay.addWidget(self.hint)

        self.ready = QWidget(self.win)
        self._ready_grid = QGridLayout(self.ready)
        self._ready_grid.setContentsMargins(0, 4, 0, 0)
        self._ready_grid.setHorizontalSpacing(8)
        self._ready_grid.setVerticalSpacing(6)
        self._ready_grid.setColumnStretch(0, 1)
        self._ready_grid.setColumnStretch(1, 1)
        lay.addWidget(self.ready)

        self._shortcuts = []
        for n in range(8):
            sc = QShortcut(QKeySequence(f"F{n + 1}"), self.win)
            sc.activated.connect(lambda n=n: self._quick(n))
            self._shortcuts.append(sc)
        esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self.win)
        esc.activated.connect(self.close)
        self._shortcuts.append(esc)

        dark_title(self.win)

    def open(self):
        if self.win.isVisible():
            self.entry.setFocus()
            self.win.activateWindow()
            return
        self.back_to = user32.GetForegroundWindow()
        self.language.set(language_name(self.last_language() or self.settings["reply_language"]))
        self.text.set("")
        self.hint.setText(t("Enter: translate and copy     Tab: change language     Esc: cancel"))
        _clear_layout(self._ready_grid)
        lines = [(n, x) for n, x in enumerate(self.quick()) if x.strip()]
        if lines:
            half = (len(lines) + 1) // 2
            for at, (n, x) in enumerate(lines):
                label = f"F{n + 1}   {x if len(x) <= 32 else x[:31] + '…'}"
                b = QPushButton(label, self.ready)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                set_kind(b, "quick")
                b.clicked.connect(lambda _=False, n=n: self._quick(n))
                self._ready_grid.addWidget(b, at % half, at // half)
            self.ready.show()
        else:
            self.ready.hide()

        self.win.adjustSize()
        self.win.setFixedSize(self.win.sizeHint())
        screen = QGuiApplication.primaryScreen()
        geo = screen.geometry() if screen else self.win.geometry()
        x = geo.left() + (geo.width() - self.win.width()) // 2
        y = geo.top() + int(geo.height() * 0.62)
        self.win.move(x, y)
        self.win.show()
        self.win.raise_()
        self.win.activateWindow()
        self.entry.setFocus()

    def close(self):
        self.win.hide()
        if self.back_to:
            user32.SetForegroundWindow(self.back_to)

    def _narrow(self, raw_text):
        typed = fold(raw_text.strip())
        matches = (
            [n for n in self.codes if fold(n).startswith(typed)]
            or [n for n in self.codes if typed in fold(n)]
            or [n for n, english in self.codes.items() if typed in fold(english)]
            or list(self.codes)
        )
        cur = self.box.currentText()
        self.box.blockSignals(True)
        self.box.clear()
        self.box.addItems(matches)
        self.box.setEditText(cur)
        self.box.blockSignals(False)

    def _settle(self):
        cur = self.language.get()
        if cur not in self.codes:
            options = [self.box.itemText(i) for i in range(self.box.count())]
            if cur.strip() and len(options) < len(self.codes) and options:
                chosen = options[0]
            else:
                chosen = language_name(self.settings["reply_language"])
            self.language.set(chosen)
        cur = self.language.get()
        self.box.blockSignals(True)
        self.box.clear()
        self.box.addItems(list(self.codes))
        self.box.setCurrentText(cur)
        self.box.blockSignals(False)
        self.entry.setFocus()

    def _quick(self, n):
        lines = self.quick()
        if n < len(lines) and lines[n].strip():
            self.text.set(lines[n])
            self._submit()

    def _submit(self):
        text = self.text.get().strip()
        self._settle()
        if text:
            self.hint.setText(t("Translating…"))
            self.send(text, self.codes[self.language.get()])
        else:
            self.close()

    def done(self, result):
        if not result:
            self.hint.setText(t("Could not translate that. Try other words."))
            return
        clipboard_set(result)
        self.close()
