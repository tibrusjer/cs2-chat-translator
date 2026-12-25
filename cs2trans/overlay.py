"""Transparent, click-through, always-on-top Qt overlay window with true per-pixel alpha and optional text outline."""
import ctypes
import re
import time
from ctypes import wintypes

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen, QTextLayout, QTextOption
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from shiboken6 import isValid

from .lang import t
from .style import TEAMS, samples, voice_samples

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
GWL_EXSTYLE = -20
TRANSPARENT, TOOLWINDOW, LAYERED, NOACTIVATE = 0x20, 0x80, 0x80000, 0x08000000


def screen_at(x, y):
    """(left, top, right, bottom) of the monitor at this point, or the nearest one, in the units Qt places windows with."""
    return _nearest(x, y, [(g.x(), g.y(), g.x() + g.width(), g.y() + g.height()) for g in (s.geometry() for s in QGuiApplication.screens())] or [(0, 0, 1920, 1080)])


def _nearest(x, y, boxes):
    return min(boxes, key=lambda b: max(b[0] - x, x - b[2] + 1, 0) ** 2 + max(b[1] - y, y - b[3] + 1, 0) ** 2)


def from_pixels(settings, screens=None):
    """Versions up to 1.6.3 saved places in real pixels; Qt counts in units that grow with the scaling of Windows. screens: [(left, top, width, height, scale)] as Qt gives them."""
    if screens is None:
        screens = [(g.x(), g.y(), g.width(), g.height(), s.devicePixelRatio()) for s in QGuiApplication.screens() for g in [s.geometry()]]
    if all(s[4] == 1 for s in screens):
        return
    scales = {(x, y, x + round(w * k), y + round(h * k)): k for x, y, w, h, k in screens}

    def point(x, y):
        box = _nearest(x, y, list(scales))
        return box[0] + round((x - box[0]) / scales[box]), box[1] + round((y - box[1]) / scales[box]), scales[box]
    for p in (settings, settings["voice_place"]):
        if p and p["bottom"]:
            right = p["right"] and point(p["right"] - 1, p["bottom"] - 1)[0] + 1
            top = point(p["x"], p["top"])[1]
            x, bottom, _ = point(p["x"], p["bottom"] - 1)
            p.update(x=x, right=right, top=top, bottom=bottom + 1)
    saved = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(settings["chat_place"]))
    if saved:
        w, h, x, y = map(int, saved.groups())
        x, y, k = point(x, y)
        settings["chat_place"] = f"{round(w / k)}x{round(h / k)}+{x}+{y}"


def place(_win, voice):
    """Where a box is before it has been moved: at the left side, and the one for voice chat right above the middle of the screen's right side."""
    screen = QGuiApplication.primaryScreen()
    geo = screen.geometry() if screen else QRectF(0, 0, 1920, 1080).toRect()
    w, h = geo.width(), geo.height()
    return {"x": int(w * 0.66) if voice else 20, "right": w - 20 if voice else 0, "bottom": int(h * 0.6), "top": 0, "grow_down": False}


def screen_pixels():
    """The height of the main screen in real pixels."""
    screen = QGuiApplication.primaryScreen()
    return round(screen.geometry().height() * screen.devicePixelRatio()) if screen else 1080


class VoiceSettings:
    """The settings as the box for voice chat sees them: its own place and look, everything else shared."""

    OWN = {"style": "voice_style"}

    def __init__(self, settings):
        self.settings = settings

    def __getitem__(self, key):
        p = self.settings["voice_place"]
        return p[key] if key in p else self.settings[self.OWN.get(key, key)]

    def update(self, **p):
        self.settings["voice_place"].update(p)


def only_gathering(settings):
    """The user wants nothing on screen: the chat is only collected for training. Counts only while they agree to that."""
    return bool(settings["on"] and settings["train"] and settings["gather_only"])


def silent(settings):
    """Nothing is translated or shown: the app is switched off, or it only gathers."""
    return not settings["on"] or only_gathering(settings)


def _make_font(style, size, bold=False):
    f = QFont(style["font"], max(6, int(round(size))))
    f.setBold(bool(bold or style["bold"]))
    f.setItalic(bool(style["italic"]))
    return f


def _draw_outlined_text(painter, x, y, text, font, color, outline_px):
    if outline_px > 0:
        path = QPainterPath()
        fm = QFontMetrics(font)
        path.addText(x, y + fm.ascent(), font, text)
        painter.setPen(QPen(QColor("#000000"), outline_px * 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
    painter.setFont(font)
    painter.setPen(color)
    painter.drawText(QPoint(int(round(x)), int(round(y + QFontMetrics(font).ascent()))), text)


def _layout_runs(runs, max_width):
    """Word-wraps [(text, font, color), ...] into lines [(line_w, line_h, [(x, text, font, color), ...]), ...]."""
    max_width = max(60, int(max_width))
    lines = []
    cur = []
    cur_x = 0.0
    cur_h = 0.0
    for text, font, color in runs:
        fm = QFontMetrics(font)
        line_h = float(fm.height())
        tokens = text.split(" ")
        for idx, tok in enumerate(tokens):
            piece = tok if idx == len(tokens) - 1 else tok + " "
            if not piece:
                continue
            w = float(fm.horizontalAdvance(piece))
            if cur and cur_x + w > max_width:
                lines.append((cur_x, cur_h, cur))
                cur = []
                cur_x = 0.0
                cur_h = 0.0
            if w > max_width and not cur:
                # Hard-break an extra-long single token
                layout = QTextLayout(piece, font)
                opt = QTextOption()
                opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
                layout.setTextOption(opt)
                layout.beginLayout()
                units = piece.encode("utf-16-le")  # Qt counts an emoji as two
                while True:
                    line = layout.createLine()
                    if not line.isValid():
                        break
                    line.setLineWidth(max_width)
                    seg = units[line.textStart() * 2:(line.textStart() + line.textLength()) * 2].decode("utf-16-le", "replace")
                    lines.append((float(fm.horizontalAdvance(seg)), line_h, [(0.0, seg, font, color)]))
                layout.endLayout()
                continue
            cur.append((cur_x, piece, font, color))
            cur_x += w
            cur_h = max(cur_h, line_h)
    if cur:
        lines.append((cur_x, cur_h, cur))
    return lines or [(0.0, 14.0, [])]


class _OverlayMessage(QWidget):
    """Single painted overlay message supporting crisp per-pixel alpha and outlines."""

    def __init__(self, style, main_runs, orig_text, max_width, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.style_data = dict(style)
        self.align_right = style["align"] == "right"
        self.outline = int(style.get("outline", 0))
        self.pad_edge = max(0, self.outline)
        self.main_runs = main_runs
        self.orig_text = orig_text or ""
        self._texts = [t for t, _, _ in main_runs] + ([self.orig_text] if self.orig_text else [])
        self._main_lines = _layout_runs(main_runs, max_width)
        self._orig_lines = []
        if self.orig_text:
            orig_font = _make_font(style, max(8, round(style["size"] * 0.72)), False)
            self._orig_lines = _layout_runs([(self.orig_text, orig_font, QColor(style["detail_color"]))], max_width)
        w = max((lw for lw, _, _ in self._main_lines + self._orig_lines), default=10.0)
        h = sum(lh for _, lh, _ in self._main_lines + self._orig_lines)
        self._size = QSize(int(round(w)) + self.pad_edge * 2 + 2, int(round(h)) + self.pad_edge * 2 + 2)
        self.setFixedSize(self._size)

    def sizeHint(self):
        return self._size

    def texts(self):
        return list(self._texts)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        y = float(self.pad_edge)
        total_w = float(self.width())
        for lw, lh, segs in self._main_lines + self._orig_lines:
            base_x = (total_w - lw - self.pad_edge) if self.align_right else float(self.pad_edge)
            for dx, text, font, color in segs:
                _draw_outlined_text(p, base_x + dx, y, text, font, color, self.outline)
            y += lh
        p.end()


def _message_runs(style, msg, translation, language):
    name = msg.name if len(msg.name) <= 22 else msg.name[:21] + "…"
    lang_label = language if style["show_language"] else None
    color = QColor(TEAMS.get(msg.channel, "#cccccc") if style["team_colors"] else style["name_color"])
    name_font = _make_font(style, style["size"], True)
    body_font = _make_font(style, style["size"], False)
    prefix = (f"[{msg.channel}] " if style["show_tag"] else "") + name + (" " if lang_label else ": ")
    runs = [(prefix, name_font, color)]
    if lang_label:
        runs.append((f"({lang_label}): ", body_font, QColor(style["detail_color"])))
    runs.append((translation or msg.text, body_font, QColor(style["text_color"])))
    orig = msg.text if (translation and style["show_original"]) else ""
    return runs, orig


class _OverlayWin(QWidget):
    def __init__(self, owner):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.owner = owner
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

    def paintEvent(self, _):
        style = self.owner.settings["style"]
        opacity = int(style["opacity"])
        alpha = round(max(0, min(100, opacity)) * 2.55)
        if self.owner.moving:
            alpha = max(alpha, 20)  # Windows lets clicks fall through what is fully transparent
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bar_h = self.owner.bar.height() if (self.owner.moving and not self.owner.bar.isHidden()) else 0
        if self.owner.moving and bar_h:
            y = 0 if self.owner.settings["grow_down"] else bar_h
            rect = QRectF(0, y, self.width(), max(1, self.height() - bar_h))
        else:
            rect = QRectF(0, 0, self.width(), self.height())
        if alpha > 0:
            col = QColor(style["back_color"])
            col.setAlpha(alpha)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(rect, 4.0, 4.0)
        if self.owner.moving and alpha < 64:
            pen = QPen(QColor(255, 255, 255, 110), 1.0, Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 4.0, 4.0)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.globalPosition().toPoint()
            self.owner._grab_at(pos.x(), pos.y(), self.childAt(event.position().toPoint()))

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            pos = event.globalPosition().toPoint()
            self.owner._drag_at(pos.x(), pos.y())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.globalPosition().toPoint()
            self.owner._drop_at(pos.x(), pos.y())


class _DoneLabel(QPushButton):
    def __init__(self, parent, on_done):
        super().__init__(parent)
        self._on_done = on_done
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "QPushButton { background-color: #f5a524; color: #17120a; font-size: 12pt; font-weight: 700; "
            "border: none; border-radius: 6px; padding: 4px 16px; }"
            "QPushButton:hover { background-color: #ffb94a; }"
        )
        self.clicked.connect(lambda: self._on_done())


class Overlay:
    def __init__(self, root, settings, on_moved, voice=False):
        self.root = root
        self.settings, self.on_moved, self.voice = settings, on_moved, voice
        self.partner = None
        self.items = []  # [expires, widget, player, make_fn]
        self.timer = None
        self.visible, self.moving = True, False
        self.flash = 0
        self.start = None

        self.win = _OverlayWin(self)
        root.own(self.win)
        self._outer = QVBoxLayout(self.win)
        self._outer.setContentsMargins(10, 6, 10, 6)
        self._outer.setSpacing(2)

        self.bar = QWidget(self.win)
        self.bar.setStyleSheet("background-color: #2d5d3a; border-radius: 4px;")
        bar_lay = QHBoxLayout(self.bar)
        bar_lay.setContentsMargins(12, 8, 10, 8)
        bar_lay.setSpacing(12)
        self.hint = QLabel(self.bar)
        self.hint.setStyleSheet("color: white; font-size: 12pt; font-weight: 700; background: transparent;")
        bar_lay.addWidget(self.hint, 1)
        self.done = _DoneLabel(self.bar, lambda: self.moving and self.finish())
        bar_lay.addWidget(self.done)
        self.bar.hide()

        self.body = QWidget(self.win)
        self.body.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._body_lay = QVBoxLayout(self.body)
        self._body_lay.setContentsMargins(0, 0, 0, 0)
        self._body_lay.setSpacing(2)

        self.example = None
        self._outer.addWidget(self.body)

        self.finish = self.toggle_move
        self.hwnd = int(self.win.winId())
        self.apply()

    def _click_through(self, on):
        self.hwnd = int(self.win.winId())
        style = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE) | LAYERED | TOOLWINDOW | NOACTIVATE
        style = (style | TRANSPARENT) if on else (style & ~TRANSPARENT)
        user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE, style)

    def _align_flag(self):
        return Qt.AlignmentFlag.AlignRight if self.settings["style"]["align"] == "right" else Qt.AlignmentFlag.AlignLeft

    def apply(self):
        """Takes over changed settings, also for messages already on screen."""
        moving = self.moving
        if moving:
            self._toggle_move()
        align = self._align_flag()
        self._outer.setAlignment(self.body, align)
        self._body_lay.setAlignment(align)
        for item in self.items:
            old = item[1]
            self._body_lay.removeWidget(old)
            old.deleteLater()
            new = item[3]()
            item[1] = new
            self._body_lay.addWidget(new, 0, align)
        self.win.update()
        self._layout()
        if moving:
            self._toggle_move()

    def add(self, msg, translation, language=None, player=None):
        """player: the real name, when the filter changed the one that is shown."""
        def make():
            runs, orig = _message_runs(self.settings["style"], msg, translation, language)
            return _OverlayMessage(self.settings["style"], runs, orig, self._width(), self.body)
        self._show(make, self.settings["seconds"], player or msg.name)

    def _width(self):
        """Longest line: about a third of the screen the overlay is on."""
        left, _, right, _ = screen_at(self.settings["x"], self.settings["bottom"] - 1)
        return max(120, int((right - left) * 0.32))

    def notice(self, text, detail="", seconds=6):
        """A message from the app itself."""
        def make():
            style = self.settings["style"]
            runs = [(text, _make_font(style, style["size"], False), QColor("#8fe388"))]
            return _OverlayMessage(style, runs, detail, int(self._width() * 1.25), self.body)
        self._show(make, seconds, None)

    def drop(self, player):
        """Takes a muted player's messages off the screen."""
        for item in [i for i in self.items if i[2] == player]:
            self._body_lay.removeWidget(item[1])
            item[1].deleteLater()
            self.items.remove(item)
        self._layout()

    def _show(self, make, seconds, player):
        if silent(self.settings):
            return
        frame = make()
        self._body_lay.addWidget(frame, 0, self._align_flag())
        self.items.append([time.monotonic() + seconds, frame, player, make])
        while len(self.items) > self.settings["max_lines"]:
            old = self.items.pop(0)[1]
            self._body_lay.removeWidget(old)
            old.deleteLater()
        self._layout()
        if self.timer is None:
            self.timer = QTimer(self.win)
            self.timer.setInterval(250)
            self.timer.timeout.connect(self._tick)
            self.timer.start()

    def _content_size(self):
        """Exact logical (w, h, bar_h) computed directly from fixed message sizes (zero stale layout cache)."""
        m = self._outer.contentsMargins()
        sp = self._outer.spacing()
        if self.moving and self.example is not None:
            msgs = [c for c in self.example.findChildren(_OverlayMessage) if isValid(c)]
            ex_sp = self.example.layout().spacing() if self.example.layout() else 2
            body_w = max((c.sizeHint().width() for c in msgs), default=0)
            body_h = sum(c.sizeHint().height() for c in msgs) + max(0, len(msgs) - 1) * ex_sp
            bar_lay = self.bar.layout()
            bm = bar_lay.contentsMargins()
            bar_w = self.hint.sizeHint().width() + self.done.sizeHint().width() + bm.left() + bm.right() + bar_lay.spacing()
            bar_h = max(self.hint.sizeHint().height(), self.done.sizeHint().height()) + bm.top() + bm.bottom()
            w = max(body_w, bar_w) + m.left() + m.right()
            h = body_h + m.top() + m.bottom()
            return max(1, w), max(1, h), max(0, bar_h + sp)
        msgs = [w for _, w, *_ in self.items if isValid(w)]
        b_sp = self._body_lay.spacing()
        body_w = max((c.sizeHint().width() for c in msgs), default=0)
        body_h = sum(c.sizeHint().height() for c in msgs) + max(0, len(msgs) - 1) * b_sp
        w = body_w + m.left() + m.right()
        h = body_h + m.top() + m.bottom()
        return max(1, w), max(1, h), 0

    def _layout(self):
        """One corner stays put: aligned left/right, anchored top or bottom."""
        if self.start:
            return
        if not self.moving and not (self.items and (self.visible or time.monotonic() < self.flash)):
            self.win.hide()
            return
        w, h, bar_h = self._content_size()
        s = self.settings
        screen = QGuiApplication.primaryScreen()
        fallback_w = screen.geometry().width() if screen else 1920
        right = s["right"] or s["x"] + int(fallback_w * 0.34)
        x = right - w if s["style"]["align"] == "right" else s["x"]
        y = s["top"] if s["grow_down"] else s["bottom"] - h
        left, top, end, floor = screen_at(right - 1 if s["style"]["align"] == "right" else s["x"], s["top"] if s["grow_down"] else s["bottom"] - 1)
        x = max(left, min(x, end - w))
        y = max(top, min(y, floor - h))
        win_y = y - (0 if s["grow_down"] else bar_h)
        self.win.setFixedSize(w, h + bar_h)
        self.win.move(x, win_y)
        self.win.show()
        self.win.update()
        self._click_through(not self.moving)
        user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

    def _tick(self):
        now = time.monotonic()
        expired = [i for i in self.items if i[0] <= now]
        if expired:
            self.items = [i for i in self.items if i[0] > now]
            for _, frame, *_ in expired:
                self._body_lay.removeWidget(frame)
                frame.deleteLater()
            self._layout()
        if not self.items and self.timer is not None:
            self.timer.stop()
            self.timer.deleteLater()
            self.timer = None

    def toggle(self):
        """Always says what happened: with no chat on screen, on and off look the same."""
        self.visible = not self.visible
        self.flash = time.monotonic() + 2.5
        keys = self.settings["hotkeys"]["overlay"]
        if self.visible:
            self.notice(t("Overlay on"), t("Chat in other languages appears here"), 3)
        else:
            self.notice(t("Overlay off"), t("Press {keys} to show it again", keys=keys) if keys else "", 2.5)
        self._join()

    def set_partner(self, partner):
        """partner: the box for voice chat, or None when it is shown together with the text."""
        if self.moving:
            self.toggle_move()
        if self.partner and not partner:
            self.partner.clear()
        self.partner = partner
        self._join()

    def _join(self):
        if self.partner:
            self.partner.visible = self.visible
            self.partner._layout()

    def clear(self):
        for item in self.items:
            self._body_lay.removeWidget(item[1])
            item[1].deleteLater()
        self.items = []
        self._layout()

    def examples(self):
        return voice_samples() if self.voice else samples() + ([] if self.partner else voice_samples())

    def toggle_move(self):
        self._toggle_move()
        if self.partner and self.partner.moving != self.moving:
            self.partner._toggle_move()

    def _toggle_move(self):
        self.moving = not self.moving
        if self.moving:
            self.done.setText(t("Done"))
            keys = self.settings["hotkeys"]["move"]
            self.hint.setText(
                t("Drag this box to where you want the chat, then click Done or press {keys}", keys=keys)
                if keys else t("Drag this box to where you want the chat")
            )
            self.body.hide()
            self.example = QWidget(self.win)
            self.example.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            ex_lay = QVBoxLayout(self.example)
            ex_lay.setContentsMargins(0, 0, 0, 0)
            ex_lay.setSpacing(2)
            align = self._align_flag()
            for msg, translation, language in self.examples():
                runs, orig = _message_runs(self.settings["style"], msg, translation, language)
                ex_lay.addWidget(_OverlayMessage(self.settings["style"], runs, orig, self._width(), self.example), 0, align)
            self._place_bar()
            self.bar.show()
        else:
            self.bar.hide()
            if self.example is not None:
                self._outer.removeWidget(self.example)
                self.example.deleteLater()
                self.example = None
            self.body.show()
        self._layout()
        if not self.moving:
            self.on_moved()

    def reset(self):
        if self.moving:
            self.toggle_move()
        self.settings.update(**place(self.win, False))
        if self.partner:
            self.partner.settings.update(**place(self.win, True))
        self.on_moved()
        self.toggle_move()

    def _place_bar(self):
        self._outer.removeWidget(self.bar)
        if self.example is not None:
            self._outer.removeWidget(self.example)
        align = self._align_flag()
        if self.settings["grow_down"]:
            if self.example is not None:
                self._outer.addWidget(self.example, 0, align)
            self._outer.addWidget(self.bar)
        else:
            self._outer.addWidget(self.bar)
            if self.example is not None:
                self._outer.addWidget(self.example, 0, align)

    def _grab_at(self, x_root, y_root, widget=None):
        self.start = (x_root - self.win.x(), y_root - self.win.y()) if (self.moving and widget is not self.done) else None

    def _drag_at(self, x_root, y_root):
        if self.start and self.moving:
            self.win.move(int(x_root - self.start[0]), int(y_root - self.start[1]))

    def _drop_at(self, x_root, y_root):
        if not self.start or not self.moving:
            return
        x = int(x_root - self.start[0])
        y = int(y_root - self.start[1])
        self.start = None
        s = self.settings
        w, h, bar_h = self._content_size()
        y += 0 if s["grow_down"] else bar_h
        _, top, _, floor = screen_at(x + w // 2, y + h // 2)
        s.update(x=x, right=x + w, top=y, bottom=y + h, grow_down=(y + h / 2 < (top + floor) / 2))
        self._place_bar()
        self._layout()
        self.on_moved()

    def _grab(self, e):
        self._grab_at(e.x_root, e.y_root, e.widget)

    def _drag(self, e):
        self._drag_at(e.x_root, e.y_root)

    def _drop(self, e):
        self._drop_at(e.x_root, e.y_root)

    def message_texts(self):
        out = []
        for _, w, *_ in self.items:
            if isValid(w) and hasattr(w, "texts"):
                out.extend(w.texts())
        return out
