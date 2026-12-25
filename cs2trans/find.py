"""The search field in the sidebar: finds every setting by name, description, or synonym and takes you there."""
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from .history import EDGE
from .lang import fold, mark, t
from .widgets import ACCENT, CARD, FONT, HOVER, ICONS, MUTED, TEXT, Card, Scroll, Var

MOST = 8
ALSO = {
    "Shortcuts": mark("hotkeys, keybinds, keys"),
    "Hide slurs and insults": mark("censor, profanity, swear words, toxic"),
    "Background": mark("transparent, opacity, see-through"),
    "Chat in its own window": mark("second monitor, separate window"),
    "Start with CS2": mark("autostart, startup, launch"),
    "Text colour": mark("color, colors"),
}


def texts(w):
    if not isValid(w):
        return []
    own = [w.text()] if isinstance(w, (QLabel, QAbstractButton)) and w.text() else []
    for c in w.children():
        if isinstance(c, QWidget):
            own.extend(texts(c))
    return own


class Finder:
    def __init__(self, window, side_layout):
        self.window = window
        self.root = window.root
        self.text = Var("")
        self.found = []
        self.at = 0
        self.page = None
        self.lines = []
        self.bar = None
        self.pointed = None
        self._pointed_prev_style = ""
        self.timer = None

        self.entry = QLineEdit(window.side)
        self.entry.setObjectName("SideEntry")
        self.entry.setPlaceholderText(t("Find a setting"))
        self.entry.installEventFilter(window.root)

        icon = QLabel("\ue721", self.entry)
        icon.setFont(QFont(ICONS, 9))
        icon.setObjectName("Muted")
        icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        icon.move(11, 8)
        icon.resize(16, 16)

        side_layout.addWidget(self.entry)
        self.text.on_change(self._on_var)
        self.entry.textChanged.connect(lambda txt: self.text.set(txt))
        self.entry.returnPressed.connect(self.open)
        self.entry.installEventFilter(_FinderKeyFilter(self))

    def _on_var(self, val):
        if isValid(self.entry) and self.entry.text() != val:
            self.entry.setText(val)
        self.search()

    def prepare(self):
        if self.window.make_all(1) and isValid(self.entry):
            self.root.after(20, self.prepare)

    def places(self):
        w = self.window
        self.root.rows[:] = [r for r in self.root.rows if isValid(r[0])]
        for row, title, about, tip in list(self.root.rows):
            steps = [(None, row.opens)] if hasattr(row, "opens") else []
            part = row
            page = None
            unlisted = False
            while part is not None:
                if getattr(part, "unlisted", None) and part.unlisted():
                    unlisted = True
                    break
                if getattr(part, "where", None) and part is not row:
                    steps.insert(0, part.where)
                page = next((name for name, p in w.pages.items() if p is part), None)
                if page:
                    break
                part = part.parentWidget()
            if not unlisted and page and page != "Guide":
                words = " ".join([about, tip, *texts(row), *(t(syn) for name, syn in ALSO.items() if t(name) == title)])
                yield title, about.strip(), words, [t(page), *(name for name, _ in steps if name)], self._way(page, [do for _, do in steps]), row

        def tab(value):
            w.history.which.set(value)
            w.history.refresh()

        chat = [t("Text")]
        yield t("Translate to"), "", t("Your language"), chat, self._way("Text", []), w.language
        yield t("Players"), t("Mute a player, or undo it."), "", chat, self._way("Text", [lambda: tab("players")]), w.history.tabs["players"]
        yield t("Correct a translation"), t("Click {link} next to a message.", link=t("Wrong?")), "", chat, self._way("Text", [lambda: tab("chat")]), w.history.tabs["chat"]
        yield t("My translations"), t("What you corrected yourself."), "", chat, self._way("Text", [lambda: tab("mine")]), w.history.tabs["mine"]
        yield t("Translate voice chat"), "", "", [t("Voice")], self._way("Voice", []), w.voice_switch

    def _way(self, page, steps):
        def go():
            self.window.go(page)
            for do in steps:
                do()
        return go

    def search(self):
        words = fold(self.text.get()).split()
        if not words:
            self.close()
            return
        self.window.make_all()
        hits = {}
        for n, place in enumerate(self.places()):
            title, about, rest = fold(place[0]), fold(place[1]), fold(place[2])
            if all(x in title or x in about or x in rest for x in words):
                rank = (
                    0 if title.startswith(words[0]) and all(x in title for x in words)
                    else 1 if all(x in title for x in words)
                    else 2 if all(x in title or x in about for x in words)
                    else 3
                )
                hits.setdefault((place[0], tuple(place[3])), (rank, n, place))
        self.found = [place for *_, place in sorted(hits.values(), key=lambda h: h[:2])][:MOST]
        self.draw()

    def draw(self):
        w = self.window
        if self.page is not None and isValid(self.page):
            w.area_layout.removeWidget(self.page)
            self.page.deleteLater()
        elif w.current and w.current in w.pages:
            w.pages[w.current].hide()
        self.root.tip.hide()

        self.page = QWidget(w.area)
        self.page.setObjectName("Page")
        lay = QVBoxLayout(self.page)
        lay.setContentsMargins(0, 0, EDGE, 0)
        lay.setSpacing(0)
        title_lbl = QLabel(t("Search"), self.page)
        title_lbl.setObjectName("Title")
        title_lbl.setContentsMargins(0, 0, 0, 8)
        lay.addWidget(title_lbl)

        card = Card(self.page)
        self.lines = []
        if not self.found:
            empty = QLabel(t("Nothing found. Try another word."), card.box)
            empty.setObjectName("Muted")
            empty.setContentsMargins(0, 10, 0, 10)
            card.box_layout.addWidget(empty)
        for n, (title, about, _, path, *_) in enumerate(self.found):
            line = QWidget(card.box)
            line.setCursor(Qt.CursorShape.PointingHandCursor)
            line_lay = QVBoxLayout(line)
            line_lay.setContentsMargins(10, 6, 10, 6)
            line_lay.setSpacing(1)
            top = QHBoxLayout()
            t_lbl = QLabel(title, line)
            p_lbl = QLabel("  \u203a  ".join(path), line)
            p_lbl.setStyleSheet(f"color: {ACCENT}; font-size: 9pt; background: transparent;")
            top.addWidget(t_lbl)
            top.addStretch(1)
            top.addWidget(p_lbl)
            line_lay.addLayout(top)
            if about:
                a_lbl = QLabel(about if len(about) < 86 else about[:84].rstrip() + "\u2026", line)
                a_lbl.setObjectName("Muted")
                line_lay.addWidget(a_lbl)
            line.installEventFilter(_ResultFilter(self, n))
            card.box_layout.addWidget(line)
            self.lines.append(line)
        lay.addStretch(1)
        w.area_layout.addWidget(self.page)
        self.page.show()
        self.mark(0)

    def mark(self, n):
        if self.lines:
            self.at = n % len(self.lines)
            for i, line in enumerate(self.lines):
                if isValid(line):
                    bg = HOVER if i == self.at else CARD
                    line.setStyleSheet(f"background-color: {bg}; border-radius: 6px;")

    def close(self, restore=True):
        if self.page is not None:
            page = self.page
            self.page = None
            self.lines = []
            self.found = []
            if isValid(page):
                self.window.area_layout.removeWidget(page)
                page.hide()
                page.deleteLater()
            if restore and self.window.current and self.window.current in self.window.pages:
                self.window.pages[self.window.current].show()

    def open(self, n=None):
        if not self.found:
            return
        idx = self.at if n is None else n
        *_, go, widget = self.found[idx]
        go()
        QApplication.processEvents()
        part = widget
        while part is not None and not isinstance(part, Scroll):
            part = part.parentWidget()
        if part is not None:
            part.reveal(widget)
        self.point(widget)

    def point(self, widget):
        self.unpoint()
        self.root.setFocus()
        if hasattr(widget, "head") and isValid(widget.head):
            widget.head.setFocus()
            return
        if isinstance(widget, QAbstractButton):
            widget.setFocus()
            return
        if not isValid(widget):
            return
        bar = self.bar = QFrame(widget)
        bar.setStyleSheet(f"background-color: {ACCENT}; border-radius: 1px;")
        bar.setGeometry(0, int(widget.height() * 0.15), 3, max(12, int(widget.height() * 0.7)))
        bar.show()
        bar.raise_()
        if hasattr(widget, "title_label") and isValid(widget.title_label):
            self.pointed = widget.title_label
            self._pointed_prev_style = self.pointed.styleSheet()
            self.pointed.setStyleSheet(f"color: {ACCENT}; background: transparent;")
        self.timer = self.root.after(3000, self.unpoint)

    def unpoint(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.bar is not None and isValid(self.bar):
            self.bar.hide()
            self.bar.deleteLater()
        self.bar = None
        if self.pointed is not None and isValid(self.pointed):
            self.pointed.setStyleSheet(self._pointed_prev_style)
        self.pointed = None


class _FinderKeyFilter:
    """Installed as a Qt eventFilter helper."""

    def __new__(cls, finder):
        from PySide6.QtCore import QObject

        class _Filter(QObject):
            def eventFilter(self, _obj, event):
                t_ev = event.type()
                if t_ev == QEvent.Type.FocusIn:
                    finder.prepare()
                elif t_ev == QEvent.Type.KeyPress:
                    if event.key() == Qt.Key.Key_Down:
                        finder.mark(finder.at + 1)
                        return True
                    if event.key() == Qt.Key.Key_Up:
                        finder.mark(finder.at - 1)
                        return True
                    if event.key() == Qt.Key.Key_Escape:
                        finder.text.set("")
                        return True
                return False

        return _Filter(finder.entry)


class _ResultFilter:
    def __new__(cls, finder, index):
        from PySide6.QtCore import QObject

        class _Filter(QObject):
            def eventFilter(self, _obj, event):
                if event.type() == QEvent.Type.Enter:
                    finder.mark(index)
                elif event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                    finder.open(index)
                    return True
                return False

        return _Filter(finder.page)
