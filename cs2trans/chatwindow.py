"""The chat in a normal Qt window of its own, for a second screen. Off until the user switches it on."""
import html
import re

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import QVBoxLayout, QWidget
from shiboken6 import isValid

from . import rude
from .history import chat_text
from .lang import name as language_name, t
from .overlay import screen_at
from .style import TEAMS
from .widgets import MUTED, dark_title


class _ChatWin(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setObjectName("ChatWindow")

    def closeEvent(self, event):
        if self.owner._force_close:
            event.accept()
            return
        event.ignore()
        self.owner.closed()

    def moveEvent(self, event):
        super().moveEvent(event)
        self.owner._moved()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.owner._moved()

    def geometry_str(self):
        g = self.geometry()
        return f"{g.width()}x{g.height()}+{g.x()}+{g.y()}"

    def set_geometry_str(self, spec):
        m = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(spec))
        if m:
            w, h, x, y = map(int, m.groups())
            self.setGeometry(x, y, w, h)


class ChatWindow:
    LINES = 1500

    def __init__(self, root, settings, entries, moved, closed):
        self.settings, self.entries, self.moved, self.closed = settings, entries, moved, closed
        self.timer = None
        self._force_close = False
        self._entries_html = []
        self._empty = True

        self.win = _ChatWin(self)
        root.own(self.win)
        lay = QVBoxLayout(self.win)
        lay.setContentsMargins(8, 8, 8, 8)
        self.view = chat_text(self.win)
        lay.addWidget(self.view)

        self.win.setMinimumSize(260, 160)
        self.win.set_geometry_str(self._place())
        self.apply()
        dark_title(self.win)
        self.win.show()

    def _place(self):
        saved = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(self.settings["chat_place"]))
        if saved:
            w, h, x, y = map(int, saved.groups())
            left, top, right, bottom = screen_at(x + w // 2, y + 10)
            if left <= x + w // 2 < right and top <= y + 10 < bottom:
                return saved[0]
        screen = QGuiApplication.primaryScreen()
        wide = screen.geometry().width() if screen else 1920
        high = screen.geometry().height() if screen else 1080
        screens = [screen_at(x, y) for x, y in ((wide + 1, high // 2), (-2, high // 2), (wide // 2, -2), (wide // 2, high + 1))]
        left, top, right, bottom = next((s for s in screens if s[:2] != (0, 0)), (0, 0, wide, high))
        w, h = 460, 560
        return f"{w}x{h}+{left + (right - left - w) // 2}+{top + (bottom - top - h) // 2}"

    def _moved(self):
        if self.win.isVisible() and not self.win.isMinimized() and not self._force_close:
            if self.timer is not None:
                self.timer.stop()
            else:
                self.timer = QTimer(self.win)
                self.timer.setSingleShot(True)
                self.timer.timeout.connect(self._save)
            self.timer.start(500)

    def _save(self):
        if self.timer is not None:
            self.timer.stop()
            self.timer.deleteLater()
            self.timer = None
        spec = self.win.geometry_str()
        if self.settings["chat_place"] != spec:
            self.settings["chat_place"] = spec
            self.moved()

    def apply(self):
        font = self.settings["style"]["font"]
        size = self.settings["style"]["size"]
        self.win.setWindowTitle(t("CS2 chat"))
        self.view.setFont(QFont(font, size))
        self.view.style_font = (font, size)
        self.refresh()

    def _render_entry(self, entry):
        msg = entry["msg"]
        font = self.settings["style"]["font"]
        size = self.settings["style"]["size"]
        small_pt = max(8, round(size * 0.72))
        name, text, result = rude.clean(self.settings["filter"], msg.name, msg.text, entry["result"], entry["language"], entry["target"])
        team_col = TEAMS.get(msg.channel, MUTED)
        lang_lbl = language_name(entry["language"]) or "" if result else ""
        head = (
            f"<div style='margin-top:8px; font-family:\"{html.escape(font)}\"; font-size:{small_pt}pt; color:{MUTED};'>"
            f"{html.escape(entry['time'])}&nbsp;&nbsp;"
            f"<b style='color:{team_col};'>{html.escape(name)}</b>"
            f"&nbsp;&nbsp;&nbsp;{html.escape(lang_lbl)}</div>"
        )
        body = (
            f"<div style='font-family:\"{html.escape(font)}\"; font-size:{size}pt; color:#f1f3f6;'>"
            f"{html.escape(result or text)}</div>"
        )
        orig = (
            f"<div style='font-family:\"{html.escape(font)}\"; font-size:{small_pt}pt; color:{MUTED};'>"
            f"{html.escape(text)}</div>"
            if result else ""
        )
        return head + body + orig

    def refresh(self):
        entries = self.entries()
        self._empty = not entries
        if self._empty:
            self._entries_html = []
            self.view.setHtml(
                f"<div style='color:{MUTED}; font-size:{max(8, round(self.settings['style']['size'] * 0.72))}pt;'>"
                f"{html.escape(t('No chat yet. Messages show up here as soon as someone writes in the game.'))}</div>"
            )
            return
        self._entries_html = [self._render_entry(e) for e in reversed(entries)]
        self.view.setHtml("".join(self._entries_html))
        self.view.verticalScrollBar().setValue(0)

    def added(self, entry):
        if self._empty:
            self.refresh()
            return
        bar = self.view.verticalScrollBar()
        old_val = bar.value()
        old_max = bar.maximum()
        at_top = old_val <= 0
        self._entries_html.insert(0, self._render_entry(entry))
        max_entries = max(2, self.LINES // 3)
        if len(self._entries_html) > max_entries:
            self._entries_html = self._entries_html[:max_entries // 2]
        self.view.setHtml("".join(self._entries_html))
        if at_top:
            bar.setValue(0)
        else:
            delta = bar.maximum() - old_max
            bar.setValue(max(0, old_val + delta))

    def close(self):
        self._force_close = True
        if self.timer is not None:
            self.timer.stop()
            self._save()
        if isValid(self.win):
            self.win.close()
            self.win.deleteLater()
