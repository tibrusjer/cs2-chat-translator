"""The look of the app: a dark Qt Widgets theme (zero GPU), plus tooltips, cards, switches, smooth scroll and a searchable drop-down."""
import ctypes

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import QColor, QCursor, QFont, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from .lang import fold, t
from .paths import ROOT

BACK, SIDE, CARD, LINE, FIELD, HOVER = "#0e1014", "#090a0d", "#16191f", "#272b34", "#1f232c", "#2a2f3a"
TEXT, MUTED, ACCENT, ACCENT_HOVER, GOOD, BAD, INFO = "#f1f3f6", "#98a1b0", "#f5a524", "#ffb94a", "#4cc38a", "#f2665e", "#62aef5"
FONT, ICONS = "Segoe UI", "Segoe MDL2 Assets"

_styled = False
_dpi_set = False

THEME_QSS = f"""
QWidget {{
    color: {TEXT};
}}
QWidget#RootWindow, QDialog#DarkDialog, QWidget#ChatWindow, QWidget#Page, QWidget#Area, QWidget#ScrollContent, QScrollArea {{
    background-color: {BACK};
}}
QWidget#Sidebar {{
    background-color: {SIDE};
}}
QFrame#Card {{
    background-color: {CARD};
    border: 1px solid {LINE};
    border-radius: 8px;
}}
QFrame#Line {{
    background-color: {LINE};
    border: none;
    min-height: 1px;
    max-height: 1px;
}}
QFrame#PickPopup {{
    background-color: {CARD};
    border: 1px solid {LINE};
    border-radius: 6px;
}}
QWidget#Row, QWidget#RowIn {{
    background: transparent;
}}
QLabel {{
    background: transparent;
    color: {TEXT};
}}
QLabel#Muted {{
    color: {MUTED};
    font-size: 9pt;
}}
QLabel#Title {{
    font-size: 18pt;
    font-weight: 700;
}}
QLabel#Head {{
    color: {ACCENT};
    font-size: 10pt;
    font-weight: 700;
}}
QLabel#Big {{
    font-size: 13pt;
    font-weight: 700;
}}
QLabel#SideTitle {{
    color: {TEXT};
    font-size: 14pt;
    font-weight: 700;
}}
QLabel#TipLabel {{
    background-color: #20242d;
    color: {TEXT};
    border: 1px solid {ACCENT};
    padding: 9px 12px;
    font-size: 9pt;
}}
QPushButton {{
    background-color: {FIELD};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 7px 16px;
}}
QPushButton:hover {{
    background-color: {HOVER};
}}
QPushButton:pressed {{
    background-color: {LINE};
}}
QPushButton:focus {{
    border-color: {ACCENT};
    background-color: {HOVER};
}}
QPushButton:disabled {{
    background-color: {CARD};
    border-color: {LINE};
    color: #5d6573;
}}
QPushButton[kind="accent"], QPushButton[kind="page-accent"] {{
    background-color: {ACCENT};
    color: #17120a;
    border: 1px solid {ACCENT};
}}
QPushButton[kind="accent"]:hover, QPushButton[kind="page-accent"]:hover {{
    background-color: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
}}
QPushButton[kind="accent"]:focus, QPushButton[kind="page-accent"]:focus {{
    background-color: {ACCENT_HOVER};
    border: 1px solid {TEXT};
}}
QPushButton[kind="accent"]:pressed, QPushButton[kind="page-accent"]:pressed {{
    background-color: {LINE};
    color: {TEXT};
    border-color: {LINE};
}}
QPushButton[kind="accent"]:disabled, QPushButton[kind="page-accent"]:disabled {{
    background-color: {CARD};
    border-color: {LINE};
    color: #5d6573;
}}
QPushButton[kind="go"] {{
    background-color: {GOOD};
    color: #0b1a12;
    border: 1px solid {GOOD};
}}
QPushButton[kind="go"]:hover {{
    background-color: #6fd6a3;
    border-color: #6fd6a3;
}}
QPushButton[kind="go"]:pressed {{
    background-color: {LINE};
    color: {TEXT};
    border-color: {LINE};
}}
QPushButton[kind="quick"] {{
    background-color: {FIELD};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 5px 12px;
    text-align: left;
}}
QPushButton[kind="quick"]:hover {{
    background-color: {HOVER};
}}
QPushButton[kind="choice"], QPushButton[kind="page-choice"] {{
    background-color: {FIELD};
    color: {MUTED};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 7px 18px;
}}
QPushButton[kind="choice"]:hover, QPushButton[kind="page-choice"]:hover {{
    background-color: {HOVER};
    color: {TEXT};
}}
QPushButton[kind="choice"]:focus, QPushButton[kind="page-choice"]:focus {{
    border-color: {ACCENT};
    color: {TEXT};
}}
QPushButton[kind="choice"]:checked, QPushButton[kind="page-choice"]:checked {{
    background-color: #2b2110;
    border-color: {ACCENT};
    color: {ACCENT};
}}
QPushButton[kind="fold"] {{
    background: transparent;
    color: {TEXT};
    border: none;
    border-radius: 0px;
    padding: 9px 0px;
    text-align: left;
}}
QPushButton[kind="fold"]:hover, QPushButton[kind="fold"]:focus {{
    color: {ACCENT};
    background: transparent;
}}
QLineEdit {{
    background-color: {FIELD};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {ACCENT};
    selection-color: #000000;
}}
QLineEdit:focus {{
    border-color: {ACCENT};
}}
QLineEdit#SideEntry {{
    background-color: {SIDE};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 8px 6px 32px;
    font-size: 9.5pt;
}}
QLineEdit#SideEntry:focus {{
    border-color: {ACCENT};
}}
QComboBox {{
    background-color: {FIELD};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 26px 6px 10px;
}}
QComboBox:focus {{
    border-color: {ACCENT};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid {ACCENT};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {FIELD};
    color: {TEXT};
    border: 1px solid {LINE};
    selection-background-color: {ACCENT};
    selection-color: #17120a;
    outline: 0;
}}
QListWidget#PickList {{
    background-color: {CARD};
    color: {TEXT};
    border: none;
    outline: 0;
}}
QListWidget#PickList::item {{
    padding: 4px 6px;
    border-radius: 4px;
}}
QListWidget#PickList::item:selected {{
    background-color: {ACCENT};
    color: #17120a;
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: #363c49;
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    height: 4px;
    background: {ACCENT};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background: {ACCENT};
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT_HOVER};
}}
QSlider::handle:horizontal:pressed {{
    background: {TEXT};
}}
QScrollBar:vertical {{
    background: {BACK};
    width: 8px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: #363c49;
    min-height: 28px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {MUTED};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
    height: 0;
}}
QTextBrowser#ChatView {{
    background-color: {BACK};
    color: {TEXT};
    border: none;
    selection-background-color: {LINE};
    selection-color: {TEXT};
}}
QDialog#ReplyWindow {{
    background-color: {CARD};
}}
QWidget#ReplyWindow {{
    background-color: {CARD};
}}
QWidget#ColorPicker {{
    background-color: {CARD};
}}
"""


def ensure_app():
    global _styled, _dpi_set
    app = QApplication.instance()
    if app is None:
        if not _dpi_set:
            QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
            _dpi_set = True
        app = QApplication([])
        app.setQuitOnLastWindowClosed(False)
    if not _styled:
        app.setFont(QFont(FONT, 10))
        app.setStyleSheet(THEME_QSS)
        icon_file = ROOT / "cs2trans" / "icon.ico"
        if icon_file.is_file():
            app.setWindowIcon(QIcon(str(icon_file)))
        _styled = True
    return app


def clipboard_set(text):
    ensure_app().clipboard().setText(str(text))


def clipboard_get():
    return ensure_app().clipboard().text()


def dark_title(win):
    """Asks Windows for a dark title bar (Windows 10 2004 and newer; ignored elsewhere)."""
    try:
        hwnd = int(win.winId())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 20, ctypes.byref(ctypes.c_int(1)), 4)
    except Exception:
        pass


def set_kind(widget, kind):
    widget.setProperty("kind", kind)
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def _root_of(widget):
    w = widget
    while w is not None:
        if isinstance(w, RootWindow):
            return w
        w = w.parentWidget()
    return None


def _clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())


class Var:
    """Small observable value container for UI state bindings."""

    def __init__(self, value=None):
        self._value = value
        self._callbacks = []

    def get(self):
        return self._value

    def set(self, value):
        if value == self._value:
            return
        self._value = value
        for cb in list(self._callbacks):
            cb(value)

    def on_change(self, cb):
        if cb not in self._callbacks:
            self._callbacks.append(cb)
        return cb

    def remove(self, cb):
        if cb in self._callbacks:
            self._callbacks.remove(cb)


class RootWindow(QWidget):
    """Main application window with Qt-backed helpers shared by pages and tests."""

    def __init__(self):
        ensure_app()
        super().__init__()
        self.setObjectName("RootWindow")
        self.k = 1.0
        self.rows = []
        self.tip = Tooltip(self)
        self._on_close = None
        self._owned = []
        self._timers = []
        self._quitting = False

    def own(self, window):
        if window not in self._owned:
            self._owned.append(window)

    def set_close_handler(self, fn):
        self._on_close = fn

    def closeEvent(self, event):
        if self._quitting or self._on_close is None:
            event.accept()
            return
        event.ignore()
        self._on_close()

    def after(self, ms, fn, *args):
        timer = QTimer(self)
        timer.setSingleShot(True)

        def fire():
            if timer in self._timers:
                self._timers.remove(timer)
            timer.deleteLater()
            if not self._quitting:
                fn(*args)

        timer.timeout.connect(fire)
        self._timers.append(timer)
        timer.start(max(0, int(ms)))
        return timer

    def after_cancel(self, timer):
        if timer is None:
            return
        if isinstance(timer, QTimer):
            if timer in self._timers:
                self._timers.remove(timer)
            if isValid(timer):
                timer.stop()
                timer.deleteLater()

    def after_idle(self, fn, *args):
        return self.after(0, fn, *args)

    def update(self):
        QApplication.processEvents()

    def update_idletasks(self):
        QApplication.processEvents()

    def state(self):
        return "normal" if self.isVisible() and not self.isMinimized() else "withdrawn"

    def withdraw(self):
        self.hide()

    def deiconify(self):
        self.showNormal()

    def lift(self):
        self.raise_()

    def focus_force(self):
        self.activateWindow()
        self.raise_()

    def mainloop(self):
        ensure_app().exec()

    def quit_loop(self):
        ensure_app().exit(0)

    def destroy(self):
        self._quitting = True
        for timer in list(self._timers):
            if isValid(timer):
                timer.stop()
                timer.deleteLater()
        self._timers.clear()
        self.tip.hide()
        for win in list(self._owned):
            if isValid(win):
                try:
                    win.close()
                except Exception:
                    pass
                win.deleteLater()
        self._owned.clear()
        if isValid(self):
            self.hide()
            self.deleteLater()
        app = QApplication.instance()
        if app is not None:
            app.exit(0)


class Slider(QSlider):
    """The wheel scrolls the page, also with the mouse over a slider: otherwise it changes a setting unnoticed."""

    def wheelEvent(self, event):
        event.ignore()


class Switch(QAbstractButton):
    """Smooth animated rounded toggle switch (42x22)."""

    def __init__(self, parent=None, checked=False, command=None, variable=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedSize(42, 22)
        self._pos = 1.0 if checked else 0.0
        self._hovered = False
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(120)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.variable = variable if variable is not None else Var(bool(checked))
        self.setChecked(bool(self.variable.get()))
        self._syncing = False
        self._var_cb = self.variable.on_change(self._from_var)
        self.destroyed.connect(lambda *_: self.variable.remove(self._var_cb))
        self.toggled.connect(self._on_toggled)
        self._command = command
        self.clicked.connect(self._on_clicked)

    def _on_anim(self, value):
        self._pos = float(value)
        self.update()

    def _from_var(self, value):
        if self._syncing:
            return
        self._syncing = True
        try:
            self.setChecked(bool(value))
        finally:
            self._syncing = False

    def _on_toggled(self, on):
        self._pos = 1.0 if on else 0.0
        self._anim.stop()
        if not self._syncing:
            self._syncing = True
            try:
                self.variable.set(bool(on))
            finally:
                self._syncing = False
        self.update()

    def _on_clicked(self, on):
        start = 0.0 if on else 1.0
        end = 1.0 if on else 0.0
        self._anim.stop()
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        self._anim.start()
        if self._command is not None:
            self._command()

    def set_command(self, fn):
        self._command = fn

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if on:
            track = QColor(ACCENT_HOVER if self._hovered or self.hasFocus() else ACCENT)
            border = QColor(TEXT if self.hasFocus() else track)
            knob = QColor("#17120a")
        else:
            track = QColor(HOVER if self._hovered or self.hasFocus() else FIELD)
            border = QColor(ACCENT if self.hasFocus() else LINE)
            knob = QColor(MUTED)
        p.setBrush(track)
        p.setPen(QPen(border, 1.0))
        p.drawRoundedRect(rect, 10.5, 10.5)
        gap = 3.0
        d = self.height() - 2 * gap
        x = gap + self._pos * (self.width() - d - 2 * gap)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(knob)
        p.drawEllipse(QRectF(x, gap, d, d))
        p.end()


class PowerSwitch(QAbstractButton):
    """Master on/off card switch at the top of the sidebar."""

    _COLORS = {
        "translating": GOOD,
        "gathering": INFO,
        "waiting": ACCENT,
        "off": BAD,
    }

    def __init__(self, parent=None, command=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(40)
        self.mode = "translating"
        self._hovered = False
        self._command = command
        self.clicked.connect(lambda: self._command() if self._command else None)

    def set_mode(self, on, gathering, waiting, label_text):
        self.setChecked(bool(on))
        self.mode = "off" if not on else "waiting" if waiting else "gathering" if gathering else "translating"
        self.setText(label_text)
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        accent = QColor(self._COLORS.get(self.mode, BAD))
        bg = QColor(HOVER if self._hovered and not self.hasFocus() else CARD)
        border = QColor(ACCENT if self.hasFocus() else LINE)
        p.setBrush(bg)
        p.setPen(QPen(border, 1.0))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8.0, 8.0)

        p.setFont(QFont(FONT, 10, QFont.Weight.Bold))
        p.setPen(accent)
        p.drawText(QRectF(12, 0, self.width() - 64, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())

        sw, sh, gap = 42.0, 22.0, 3.0
        sx = self.width() - sw - 10.0
        sy = (self.height() - sh) / 2.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(sx, sy, sw, sh), sh / 2.0, sh / 2.0)
        d = sh - 2 * gap
        kx = sx + (sw - d - gap if self.isChecked() else gap)
        p.setBrush(QColor("#17120a"))
        p.drawEllipse(QRectF(kx, sy + gap, d, d))
        p.end()


class Words(QLabel):
    """Text that only wraps when it is wider than allowed. A plain QLabel wraps early, and counts its height for a width it does not get."""

    def __init__(self, text, parent, most):
        super().__init__(text, parent)
        self.setWordWrap(True)
        self.setMaximumWidth(most)

    def heightForWidth(self, width):
        return super().heightForWidth(min(width, self.maximumWidth()))

    def sizeHint(self):
        self.ensurePolished()
        m = self.contentsMargins()
        width = max(self.fontMetrics().horizontalAdvance(line) for line in self.text().split("\n")) + m.left() + m.right() + 2
        width = min(width, self.maximumWidth())
        return QSize(width, self.heightForWidth(width))


class NavButton(QPushButton):
    """Sidebar navigation item with mouse-transparent icon, subtitle, and status dot."""

    def __init__(self, parent, title, icon_glyph, subtitle="", has_dot=False):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(52)
        self._hovered = False
        self._dot_color = MUTED

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 6, 10, 6)
        layout.setSpacing(12)

        self.icon_label = QLabel(icon_glyph, self)
        self.icon_label.setFont(QFont(ICONS, 12))
        self.icon_label.setFixedWidth(22)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(self.icon_label)

        words = QVBoxLayout()
        words.setContentsMargins(0, 0, 0, 0)
        words.setSpacing(0)
        self.title_label = QLabel(title, self)
        self.title_label.setFont(QFont(FONT, 11))
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        top = QHBoxLayout()  # the dot is beside the title, so the line below it has all the room
        top.addWidget(self.title_label, 1)
        words.addLayout(top)
        self.sub_label = QLabel(subtitle, self)
        self.sub_label.setFont(QFont(FONT, 8))
        self.sub_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        words.addWidget(self.sub_label)
        layout.addLayout(words, 1)

        self.dot_label = None
        if has_dot:
            self.dot_label = QLabel("\u25cf", self)
            self.dot_label.setFont(QFont(FONT, 9))
            self.dot_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            top.addWidget(self.dot_label)
        self.toggled.connect(lambda _: self._recolor())
        self._recolor()

    def set_dot_color(self, color):
        self._dot_color = color
        if self.dot_label is not None:
            self.dot_label.setStyleSheet(f"color: {color}; background: transparent;")

    def _recolor(self):
        chosen = self.isChecked()
        lit = self._hovered or self.hasFocus()
        fg_title = ACCENT if chosen else TEXT if lit else MUTED
        fg_icon = ACCENT if chosen else TEXT if lit else MUTED
        self.title_label.setStyleSheet(f"color: {fg_title}; background: transparent;")
        self.icon_label.setStyleSheet(f"color: {fg_icon}; background: transparent;")
        self.sub_label.setStyleSheet(f"color: {MUTED}; background: transparent;")
        if self.dot_label is not None:
            self.dot_label.setStyleSheet(f"color: {self._dot_color}; background: transparent;")

    def enterEvent(self, event):
        self._hovered = True
        self._recolor()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._recolor()
        self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self._recolor()
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self._recolor()
        self.update()
        super().focusOutEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        chosen = self.isChecked()
        lit = self._hovered or self.hasFocus()
        back = "#2b2110" if chosen else CARD if lit else SIDE
        p.setBrush(QColor(back))
        if self.hasFocus() and not chosen:
            p.setPen(QPen(QColor(ACCENT), 1.0))
        else:
            p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8.0, 8.0)
        p.end()


class Tooltip(QObject):
    """One small dark tooltip window shared by everything that has a tip."""

    DELAY = 450

    def __init__(self, root):
        super().__init__(root)
        self.root = root
        self.win = None
        self.label = None
        self.timer = None
        self._delays = {}

    def add(self, text, *widgets, delay=None):
        ms = self.DELAY if delay is None else delay
        for w in widgets:
            w.tip_text = text
            self._delays[w] = ms
            w.installEventFilter(self)

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.Type.Enter:
            text = getattr(obj, "tip_text", None)
            if text:
                self._soon(text, self._delays.get(obj, self.DELAY))
        elif kind in (QEvent.Type.Leave, QEvent.Type.MouseButtonPress, QEvent.Type.Hide, QEvent.Type.Destroy):
            self.hide()
        return False

    def _soon(self, text, delay=None):
        self.hide()
        ms = self.DELAY if delay is None else delay
        self.timer = self.root.after(ms, lambda: self.show(text))

    def show(self, text):
        self.timer = None
        if self.win is None:
            self.win = QLabel()
            self.win.setObjectName("TipLabel")
            self.win.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
            self.win.setWordWrap(True)
            self.win.setMaximumWidth(340)
            self.label = self.win
        self.win.setText(text)
        self.win.adjustSize()
        pos = QCursor.pos()
        w, h = self.win.width(), self.win.height()
        x, y = pos.x() + 14, pos.y() + 18
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            x = max(g.left(), min(x, g.right() - w - 8))
            if y + h > g.bottom() - 8:
                y = pos.y() - h - 10
            y = max(g.top(), y)
        self.win.move(x, y)
        self.win.show()
        self.win.raise_()

    def hide(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.win is not None and isValid(self.win):
            self.win.hide()


class Card:
    """A rounded box with rows: title and short explanation on the left, the control on the right."""

    def __init__(self, parent, title=None):
        self.parent = parent
        self.parent_layout = parent.layout()
        self.root = _root_of(parent)
        self.k = 1.0
        if title:
            lbl = QLabel(title, parent)
            lbl.setObjectName("Head")
            lbl.setContentsMargins(4, 10, 4, 0)
            self.parent_layout.addWidget(lbl)
        self.box = QFrame(parent)
        self.box.setObjectName("Card")
        self.box_layout = QVBoxLayout(self.box)
        self.box_layout.setContentsMargins(18, 6, 18, 6)
        self.box_layout.setSpacing(0)
        self.parent_layout.addWidget(self.box)
        self.rows = 0

    def add_line(self):
        line = QFrame(self.box)
        line.setObjectName("Line")
        line.setFixedHeight(1)
        self.box_layout.addWidget(line)

    def row(self, title, about="", tip="", wide=False, words_width=430):
        """Returns the control container widget (with .layout() already attached)."""
        root = self.root or _root_of(self.box)
        if self.rows:
            self.add_line()
        self.rows += 1

        row_w = QWidget(self.box)
        row_w.setObjectName("Row")
        row_layout = QHBoxLayout(row_w)
        row_layout.setContentsMargins(0, 9, 0, 9)
        row_layout.setSpacing(16)

        words = QWidget(row_w)
        words.setObjectName("RowIn")
        words_layout = QVBoxLayout(words)
        words_layout.setContentsMargins(0, 0, 0, 0)
        words_layout.setSpacing(2)

        head = QWidget(words)
        head.setObjectName("RowIn")
        head_layout = QHBoxLayout(head)
        head_layout.setContentsMargins(0, 0, 0, 0)
        head_layout.setSpacing(4)

        name = QLabel(title, head) if wide else Words(title, head, words_width)
        head_layout.addWidget(name)
        if tip:
            mark_lbl = QLabel("\ue946", head)
            mark_lbl.setObjectName("Muted")
            mark_lbl.setFont(QFont(ICONS, 9))
            mark_lbl.setContentsMargins(3, 2, 3, 2)
            mark_lbl.setCursor(Qt.CursorShape.ArrowCursor)
            mark_lbl.installEventFilter(_HoverColorFilter(mark_lbl, TEXT, MUTED))
            if root is not None:
                root.tip.add(tip, mark_lbl, delay=250)
            head_layout.addWidget(mark_lbl)
        head_layout.addStretch(1)
        words_layout.addWidget(head)

        about_lbl = None
        if about:
            about_lbl = Words(about, words, 230 if wide else words_width)
            about_lbl.setObjectName("Muted")
            words_layout.addWidget(about_lbl)

        row_layout.addWidget(words, 1)

        side = QWidget(row_w)
        side.setObjectName("RowIn")
        if wide:
            grid = QGridLayout(side)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(10)
            grid.setColumnMinimumWidth(0, 210)
            grid.setColumnMinimumWidth(1, 56)
            grid.setColumnStretch(0, 1)
            side.setFixedWidth(280)
        else:
            side_layout = QHBoxLayout(side)
            side_layout.setContentsMargins(0, 0, 0, 0)
            side_layout.setSpacing(8)
            side_layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row_layout.addWidget(side, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.box_layout.addWidget(row_w)
        row_w.title_label = name
        row_w.about_label = about_lbl
        side.row_widget = row_w
        if root is not None:
            root.rows.append((row_w, title, about, tip))
        return side


class _HoverColorFilter(QObject):
    def __init__(self, label, hover_color, normal_color):
        super().__init__(label)
        self._label = label
        self._hover = hover_color
        self._normal = normal_color

    def eventFilter(self, _obj, event):
        if event.type() == QEvent.Type.Enter:
            self._label.setStyleSheet(f"color: {self._hover}; background: transparent;")
        elif event.type() == QEvent.Type.Leave:
            self._label.setStyleSheet(f"color: {self._normal}; background: transparent;")
        return False


class Fold(Card):
    """A card for things few people need: only its title shows until it is clicked."""

    def __init__(self, parent, title, about=""):
        self.parent = parent
        self.parent_layout = parent.layout()
        self.root = _root_of(parent)
        self.k = 1.0
        self.outer = QFrame(parent)
        self.outer.setObjectName("Card")
        outer_layout = QVBoxLayout(self.outer)
        outer_layout.setContentsMargins(18, 6, 18, 6)
        outer_layout.setSpacing(0)

        self.head = QPushButton(title, self.outer)
        self.head.setCursor(Qt.CursorShape.PointingHandCursor)
        self.head.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        set_kind(self.head, "fold")

        head_overlay = QHBoxLayout(self.head)
        head_overlay.setContentsMargins(0, 0, 0, 0)
        head_overlay.setSpacing(8)
        head_overlay.addStretch(1)
        self.note = QLabel(self.head)
        self.note.setObjectName("Muted")
        self.note.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        head_overlay.addWidget(self.note)
        self.arrow = QLabel("\ue70d", self.head)
        self.arrow.setObjectName("Muted")
        self.arrow.setFont(QFont(ICONS, 9))
        self.arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        head_overlay.addWidget(self.arrow)

        self.about = about
        self.say("")
        self.head.clicked.connect(self.clicked)
        outer_layout.addWidget(self.head)

        self.box = QWidget(self.outer)
        self.box.setObjectName("RowIn")
        self.box_layout = QVBoxLayout(self.box)
        self.box_layout.setContentsMargins(0, 0, 0, 4)
        self.box_layout.setSpacing(0)
        self.box.hide()
        outer_layout.addWidget(self.box)

        self.rows = 1
        self.open = False
        self.box.where = (title, lambda: self.open or self.toggle())
        self.outer.opens = self.box.where[1]
        self.outer.head = self.head
        self.parent_layout.addWidget(self.outer)
        if self.root is not None:
            self.root.rows.append((self.outer, title, about, ""))

    def say(self, problem):
        self.note.setText(problem or self.about)
        self.note.setStyleSheet(f"color: {BAD if problem else MUTED}; background: transparent; font-size: 9pt;")

    def clicked(self):
        self.toggle()
        if self.open:
            page = self.outer.parentWidget()
            while page is not None and not isinstance(page, Scroll):
                page = page.parentWidget()
            if page is not None:
                page.reveal(self.outer)

    def toggle(self):
        self.open = not self.open
        self.box.setVisible(self.open)
        self.arrow.setText("\ue70e" if self.open else "\ue70d")


class Scroll(QScrollArea):
    """Smooth native Qt scroll area. Put content inside .inside (vertical layout)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        wrap = QWidget()
        wrap.setObjectName("ScrollContent")
        wrap_layout = QHBoxLayout(wrap)
        wrap_layout.setContentsMargins(0, 0, 12, 0)
        wrap_layout.setSpacing(0)

        self.inside = QWidget(wrap)
        self.inside.setObjectName("ScrollContent")
        self.inside.setMaximumWidth(900)
        self.inside_layout = QVBoxLayout(self.inside)
        self.inside_layout.setContentsMargins(0, 0, 0, 12)
        self.inside_layout.setSpacing(8)
        self.inside_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        wrap_layout.addWidget(self.inside, 1, Qt.AlignmentFlag.AlignTop)
        self.setWidget(wrap)
        self._anim = None

    def wheelEvent(self, event):
        if self._anim is not None and self._anim.state() == QPropertyAnimation.State.Running:
            self._anim.stop()
        super().wheelEvent(event)

    def reveal(self, part):
        """Smoothly scrolls until part is visible (or aligned at top if taller than viewport)."""
        QApplication.processEvents()
        self.inside.adjustSize()
        self.widget().adjustSize()
        bar = self.verticalScrollBar()
        if bar is None or bar.maximum() <= 0:
            return
        pos = part.mapTo(self.widget(), QPoint(0, 0))
        top = pos.y()
        part_h = part.height()
        shown = self.viewport().height()
        now = bar.value()
        low = top + part_h + 12 - shown
        goal = top if top < now else max(now, min(top, low))
        goal = max(0, min(bar.maximum(), goal))
        if goal == now:
            return
        if self._anim is not None:
            self._anim.stop()
        anim = QPropertyAnimation(bar, b"value", self)
        anim.setDuration(180)
        anim.setStartValue(now)
        anim.setEndValue(goal)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim = anim
        anim.start()


class _PickPopup(QFrame):
    def __init__(self, owner):
        super().__init__(owner, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.owner = owner
        self.setObjectName("PickPopup")

    def hideEvent(self, event):
        super().hideEvent(event)
        if self.owner.win is self:
            self.owner.win = None


class Pick(QPushButton):
    """A drop-down button opening a frameless searchable popup list."""

    def __init__(self, parent, variable, options, chosen=None, live=False, width=22, label=str):
        super().__init__(parent)
        self.variable = variable
        self.chosen = chosen
        self.live = live
        self.label = label
        self.win = None
        self.search = Var("")
        self.field = None
        self.list = None
        self.found = []
        self.before = None
        self.look, self.options = (options, []) if callable(options) else (None, list(options))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(max(120, width * 8))
        self._var_cb = variable.on_change(lambda *_: self._label())
        self.destroyed.connect(lambda *_: variable.remove(self._var_cb))
        self.clicked.connect(self._toggle_open)
        self._label()

    def _toggle_open(self):
        if self.win is not None and isValid(self.win):
            self.close()
        else:
            self.open()

    def _label(self):
        name = self.label(self.variable.get()) or ""
        self.setText((name if len(name) <= 24 else name[:23] + "…") + "   ▾")

    def open(self):
        if self.win is not None and isValid(self.win):
            self.close()
            return
        if self.look is not None:
            self.options = list(self.look())
        self.before = self.variable.get()
        popup = _PickPopup(self)
        lay = QVBoxLayout(popup)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        self.field = QLineEdit(popup)
        self.field.setMinimumWidth(240)
        self.field.installEventFilter(self)
        self.search = Var("")
        self.search.on_change(lambda val: self._sync_search_text(val))
        self.field.textChanged.connect(lambda txt: self.search.set(txt))
        lay.addWidget(self.field)

        self.list = QListWidget(popup)
        self.list.setObjectName("PickList")
        self.list.setMouseTracking(True)
        self.list.setFixedHeight(270)
        self.list.setMinimumWidth(240)
        self.list.itemClicked.connect(lambda _item: self._take())
        self.list.itemEntered.connect(lambda item: self._mark(self.list.row(item)))
        lay.addWidget(self.list)

        self.win = popup
        self._fill()
        popup.adjustSize()
        pos = self.mapToGlobal(QPoint(0, self.height() + 2))
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            if pos.y() + popup.height() > g.bottom():
                pos.setY(self.mapToGlobal(QPoint(0, -popup.height() - 2)).y())
            pos.setX(max(g.left(), min(pos.x(), g.right() - popup.width())))
        popup.move(pos)
        popup.show()
        self.field.setFocus()

    def _sync_search_text(self, val):
        if self.field is not None and isValid(self.field) and self.field.text() != val:
            self.field.setText(val)
        if self.list is not None and isValid(self.list):
            self._fill()

    def eventFilter(self, obj, event):
        if obj is self.field and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key.Key_Down:
                self._move(1)
                return True
            if key == Qt.Key.Key_Up:
                self._move(-1)
                return True
            if key == Qt.Key.Key_PageDown:
                self._move(10)
                return True
            if key == Qt.Key.Key_PageUp:
                self._move(-10)
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._take()
                return True
            if key == Qt.Key.Key_Escape:
                self.close(True)
                return True
        return super().eventFilter(obj, event)

    def _line(self, value):
        return self.label(value)

    def _fill(self):
        if self.list is None or not isValid(self.list):
            return
        typed = fold(self.search.get().strip())
        if typed:
            prefix = [o for o in self.options if fold(self.label(o)).startswith(typed)]
            self.found = prefix + [o for o in self.options if o not in prefix and (typed in fold(self.label(o)) or typed in fold(o))]
        else:
            self.found = list(self.options)
        self.list.clear()
        if self.found:
            for opt in self.found:
                self.list.addItem(QListWidgetItem(self._line(opt)))
            at = self.found.index(self.variable.get()) if not typed and self.variable.get() in self.found else 0
            self._mark(at)
            self.list.scrollToItem(self.list.item(at))
        else:
            item = QListWidgetItem(t("Nothing found"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(item)

    def _mark(self, i):
        if self.found and self.list is not None and isValid(self.list):
            i = max(0, min(i, len(self.found) - 1))
            self.list.setCurrentRow(i)

    def _move(self, step):
        if self.found and self.list is not None and isValid(self.list):
            cur = max(0, self.list.currentRow())
            i = max(0, min(cur + step, len(self.found) - 1))
            self._mark(i)
            self.list.scrollToItem(self.list.item(i))
            if self.live:
                self._use(self.found[i])

    def _use(self, value):
        if value != self.variable.get():
            self.variable.set(value)
            if self.chosen is not None:
                self.chosen(value)

    def _take(self):
        if self.list is None or not isValid(self.list):
            return
        at = self.list.currentRow()
        if self.found and 0 <= at < len(self.found):
            self._use(self.found[at])
            self.close()

    def close(self, undo=False):
        win = self.win
        self.win = None
        if win is not None and isValid(win):
            win.hide()
            win.deleteLater()
        self.field = None
        self.list = None
        if undo:
            self._use(self.before)
        if isValid(self):
            self.setFocus()


class PickMany(Pick):
    """Multi-select searchable drop-down: clicking toggles items and keeps the list open."""

    def __init__(self, parent, values, options, changed, text, width=22, label=str):
        self.values = list(values)
        self.changed = changed
        self.text_label = text
        super().__init__(parent, Var(""), lambda: [*self.values, *(o for o in options if o not in self.values)], width=width, label=label)

    def _label(self):
        self.setText(self.text_label + "   ▾")

    def _line(self, value):
        return ("\u2713  " if value in self.values else "     ") + self.label(value)

    def _take(self):
        if self.list is None or not isValid(self.list):
            return
        at = self.list.currentRow()
        if self.found and 0 <= at < len(self.found):
            value = self.found[at]
            if value in self.values:
                self.values.remove(value)
            else:
                self.values.append(value)
            self.list.item(at).setText(self._line(value))
            self._mark(at)
            self.changed(list(self.values))
