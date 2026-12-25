"""Dark-themed modal dialogs matching the app window, plus folder picker."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from .lang import t
from .widgets import ACCENT, BACK, BAD, CARD, FONT, ICONS, INFO, LINE, MUTED, TEXT, dark_title, ensure_app, set_kind

_ICONS = {
    "question": ("\ue897", ACCENT),
    "info": ("\ue946", INFO),
    "warning": ("\ue7ba", ACCENT),
    "error": ("\ue783", BAD),
}
_current = None


class _DarkDialog(QDialog):
    def __init__(self, kind, title, message, buttons, default_index, cancel_value, parent=None):
        ensure_app()
        super().__init__(parent)
        self.setObjectName("DarkDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        if parent is None or not parent.isVisible():
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        self._cancel_value = cancel_value
        self.result_value = cancel_value
        self._buttons = []
        self._default_index = default_index

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QWidget(self)
        body.setStyleSheet(f"background-color: {BACK};")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(22, 20, 22, 20)
        body_layout.setSpacing(12)
        body.setMinimumWidth(424)

        parts = [p for p in str(message).split("\n\n") if p.strip()] or [""]
        glyph, color = _ICONS[kind]

        head = QHBoxLayout()
        head.setSpacing(14)
        icon_lbl = QLabel(glyph, body)
        icon_lbl.setFont(QFont(ICONS, 16))
        icon_lbl.setStyleSheet(f"color: {color}; background: transparent;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        head.addWidget(icon_lbl)

        lead = QLabel(parts[0], body)
        lead.setWordWrap(True)
        lead.setMaximumWidth(400)
        lead.setFont(QFont(FONT, 11 if len(parts) > 1 else 10, QFont.Weight.Bold if len(parts) > 1 else QFont.Weight.Normal))
        head.addWidget(lead, 1)
        body_layout.addLayout(head)

        for para in parts[1:]:
            lines = [line.strip() for line in para.splitlines() if line.strip()]
            if lines and all(line.startswith("\u2022 ") for line in lines):
                card = QFrame(body)
                card.setObjectName("Card")
                card_layout = QVBoxLayout(card)
                card_layout.setContentsMargins(14, 10, 14, 10)
                card_layout.setSpacing(6)
                for line in lines:
                    row = QHBoxLayout()
                    row.setSpacing(8)
                    bullet = QLabel("\u2022", card)
                    bullet.setFont(QFont(FONT, 10, QFont.Weight.Bold))
                    bullet.setStyleSheet(f"color: {ACCENT}; background: transparent;")
                    bullet.setAlignment(Qt.AlignmentFlag.AlignTop)
                    row.addWidget(bullet)
                    txt = QLabel(line[2:], card)
                    txt.setWordWrap(True)
                    txt.setMaximumWidth(385)
                    row.addWidget(txt, 1)
                    card_layout.addLayout(row)
                body_layout.addWidget(card)
            else:
                note = QLabel(para, body)
                note.setObjectName("Muted")
                note.setWordWrap(True)
                note.setMaximumWidth(430)
                body_layout.addWidget(note)

        outer.addWidget(body)

        divider = QFrame(self)
        divider.setObjectName("Line")
        divider.setFixedHeight(1)
        outer.addWidget(divider)

        foot = QWidget(self)
        foot.setStyleSheet(f"background-color: {CARD};")
        foot_layout = QHBoxLayout(foot)
        foot_layout.setContentsMargins(20, 12, 20, 12)
        foot_layout.setSpacing(8)
        foot_layout.addStretch(1)

        for label, value, accent in buttons:
            b = QPushButton(label, foot)
            b.setMinimumWidth(86)
            set_kind(b, "accent" if accent else "default")
            b.clicked.connect(lambda _=False, v=value: self._choose(v))
            foot_layout.addWidget(b)
            self._buttons.append(b)

        self.default_button = self._buttons[default_index]
        self.default_button.setDefault(True)
        outer.addWidget(foot)

        self.adjustSize()
        self.setFixedSize(self.sizeHint())
        if parent is not None and parent.isVisible():
            geo = parent.frameGeometry()
            x = geo.center().x() - self.width() // 2
            y = geo.center().y() - self.height() // 2
        else:
            screen = QApplication.primaryScreen()
            geo = screen.availableGeometry() if screen else self.geometry()
            x = geo.center().x() - self.width() // 2
            y = geo.center().y() - self.height() // 2
        screen = QApplication.screenAt(self.rect().center()) or QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            x = max(g.left(), min(x, g.right() - self.width()))
            y = max(g.top(), min(y, g.bottom() - self.height()))
        self.move(x, y)
        dark_title(self)
        QTimer.singleShot(0, lambda: isValid(self) and isValid(self.default_button) and self.default_button.setFocus())

    def _choose(self, value):
        self.result_value = value
        self.accept()

    def reject(self):
        self.result_value = self._cancel_value
        super().reject()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            focused = self.focusWidget()
            target = focused if focused in self._buttons else self.default_button
            target.click()
            return
        if key == Qt.Key.Key_Escape:
            self.reject()
            return
        if len(self._buttons) == 2 and key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self._buttons[0 if key == Qt.Key.Key_Left else 1].setFocus()
            return
        super().keyPressEvent(event)


def _show(kind, title, message, buttons, default_index, cancel_value, parent=None):
    global _current
    owner = parent if isinstance(parent, QWidget) else None
    if owner is None:
        app = QApplication.instance()
        if app is not None:
            owner = next((w for w in app.topLevelWidgets() if w.objectName() == "RootWindow" and w.isVisible()), None)
    dlg = _DarkDialog(kind, title, message, buttons, default_index, cancel_value, owner)
    prev = _current
    _current = dlg
    try:
        dlg.exec()
    finally:
        _current = prev
        if isValid(dlg):
            dlg.deleteLater()
    return dlg.result_value


def askyesno(title, message, default="yes", parent=None, yes=None, no=None, icon="question"):
    kind = icon if icon in _ICONS else "question"
    return _show(kind, title, message, [(yes or t("Yes"), True, default != "no"), (no or t("No"), False, False)], 1 if default == "no" else 0, False, parent)


def askokcancel(title, message, default="ok", parent=None):
    return _show("question", title, message, [(t("OK"), True, True), (t("Cancel"), False, False)], 1 if default == "cancel" else 0, False, parent)


def showinfo(title, message, parent=None):
    return _show("info", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)


def showwarning(title, message, parent=None):
    return _show("warning", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)


def showerror(title, message, parent=None):
    return _show("error", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)


def askdirectory(parent=None, title="", initialdir="", mustexist=True):
    ensure_app()
    opts = QFileDialog.Option.ShowDirsOnly
    return QFileDialog.getExistingDirectory(parent if isinstance(parent, QWidget) else None, title or "", str(initialdir or ""), opts) or ""
