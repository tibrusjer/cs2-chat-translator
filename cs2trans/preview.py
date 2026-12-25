"""The live view in Overlay/Stream settings: chat over a cached Dust-like backdrop, plus the dark colour picker."""
import colorsys
import re

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QWidget,
)

from .lang import t
from .widgets import ACCENT, CARD, dark_title, ensure_app, set_kind

SKY, WALL, GROUND = "#8fb4cf", "#c9ab78", "#a5854f"


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _mix(over, under, share):
    return "#%02x%02x%02x" % tuple(round(a * share + b * (1 - share)) for a, b in zip(_rgb(over), _rgb(under)))


class LiveView(QWidget):
    WIDTH = 666
    HEIGHT = 180

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.shown = 1.0
        self._boxes = []  # [(rect, style, rows, edge, marked, name)]
        self.box_rects = {}
        self.rendered = []  # [(text, hex_color)]
        self.content_rect = None
        self._on_pick = None
        self._backdrop = self._make_backdrop()

    def set_box_click(self, callback):
        self._on_pick = callback

    def _make_backdrop(self):
        pix = QPixmap(self.WIDTH, self.HEIGHT)
        w, h = float(self.WIDTH), float(self.HEIGHT)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor("#dbe8ef"))
        grad.setColorAt(1.0, QColor(SKY))
        p.fillRect(0, 0, self.WIDTH, self.HEIGHT, grad)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(WALL))
        p.drawPolygon(QPolygonF([QPointF(0, 48), QPointF(w * 0.38, 56), QPointF(w * 0.38, h), QPointF(0, h)]))
        p.setBrush(QColor(_mix("#000000", WALL, 0.18)))
        p.drawPolygon(QPolygonF([QPointF(w * 0.38, 56), QPointF(w * 0.65, 56), QPointF(w * 0.65, h), QPointF(w * 0.38, h)]))
        p.setBrush(QColor(_mix("#ffffff", WALL, 0.12)))
        p.drawPolygon(QPolygonF([QPointF(w * 0.65, 56), QPointF(w, 38), QPointF(w, h), QPointF(w * 0.65, h)]))
        p.setBrush(QColor("#3b3226"))
        p.drawRect(QRectF(w * 0.46, h * 0.45, w * 0.11, h * 0.39))
        p.setBrush(QColor(GROUND))
        p.drawPolygon(QPolygonF([QPointF(0, h), QPointF(0, h * 0.9), QPointF(w * 0.38, h * 0.82), QPointF(w * 0.65, h * 0.82), QPointF(w, h * 0.89), QPointF(w, h)]))
        p.end()
        return pix

    def clear_chat(self):
        self._boxes = []
        self.box_rects = {}
        self.rendered = []
        self.content_rect = None
        self.update()

    def show_boxes(self, style, samples, teams, stream, second=None, marked=None):
        """Render one or two overlay/stream preview boxes with true per-pixel alpha and outlines."""
        boxes = [(style, samples), *([second] if second else [])]
        room = self.WIDTH / len(boxes)
        pixels = [s["size"] * (96.0 / 72.0 / 1080.0 * 1.4 * 1080.0 if stream else 96.0 / 72.0) for s, _ in boxes]
        measured = [self._measure(s, some, teams, p) for (s, some), p in zip(boxes, pixels)]
        self.shown = min(1.0, *((room - 16) / w for _, w, _, _ in measured), *((self.HEIGHT - 16) / h for _, _, h, _ in measured))
        scale = self.shown * (0.98 if self.shown < 1 else 1.0)

        self._boxes = []
        self.box_rects = {}
        self.rendered = []
        union = None
        for n, ((s, some), p) in enumerate(zip(boxes, pixels)):
            rows, width, height, pad = self._measure(s, some, teams, p * scale)
            start, end = n * room, (n + 1) * room
            right = s["align"] == "right"
            left = (end - 8 - width) if right else (start + 8)
            top = self.HEIGHT - 8 - height
            rect = QRectF(left, top, width, height)
            edge = s["outline"] * self.shown
            name = "text" if n == 0 else "voice"
            self._boxes.append((rect, dict(s), rows, pad, edge, marked == n, name))
            self.box_rects[name] = rect
            union = rect if union is None else union.united(rect)
            for _, _, parts in rows:
                for text, color, _font, _adv in parts:
                    self.rendered.append((text, color))
        self.content_rect = union
        self.update()

    # Alias matching the previous LiveView API
    show = show_boxes

    def _measure(self, style, samples, teams, pixels):
        px = max(6, round(pixels))

        def make(size, bold):
            f = QFont(style["font"])
            f.setPixelSize(max(6, round(size)))
            f.setBold(bool(bold or style["bold"]))
            f.setItalic(bool(style["italic"]))
            return f

        name_font = make(px, True)
        text_font = make(px, False)
        small = make(px * 0.72, False)
        pad = max(4.0, round(px * 0.6))
        y = pad / 2.0
        rows = []
        for msg, translation, language in samples:
            lang_label = language if style["show_language"] else None
            color = teams.get(msg.channel, "#cccccc") if style["team_colors"] else style["name_color"]
            parts = [((f"[{msg.channel}] " if style["show_tag"] else "") + msg.name + (" " if lang_label else ": "), color, name_font)]
            if lang_label:
                parts.append((f"({lang_label}): ", style["detail_color"], text_font))
            parts.append((translation, style["text_color"], text_font))
            lines = [(parts, text_font)]
            if style["show_original"]:
                lines.append(([(msg.text, style["detail_color"], small)], small))
            for line, font in lines:
                fm = QFontMetrics(font)
                sized = [(txt, col, fnt, float(QFontMetrics(fnt).horizontalAdvance(txt))) for txt, col, fnt in line]
                rows.append((y, sum(it[3] for it in sized), sized))
                y += fm.height()
            y += px * 0.15
        max_row_w = max((r[1] for r in rows), default=10.0)
        return rows, max_row_w + 2 * pad, y + pad / 2.0, pad

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.drawPixmap(0, 0, self._backdrop)

        for rect, style, rows, pad, edge, marked, _name in self._boxes:
            alpha = round(max(0, min(100, int(style["opacity"]))) * 2.55)
            if alpha > 0:
                bg = QColor(style["back_color"])
                bg.setAlpha(alpha)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(bg)
                p.drawRoundedRect(rect, 3.0, 3.0)
            if marked:
                p.setPen(QPen(QColor(ACCENT), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(rect.adjusted(-1.5, -1.5, 1.5, 1.5), 3.0, 3.0)
            right = style["align"] == "right"
            for y, row_width, parts in rows:
                x = rect.left() + (rect.width() - pad - row_width if right else pad)
                for text, color, font, advance in parts:
                    fm = QFontMetrics(font)
                    baseline_y = rect.top() + y + fm.ascent()
                    if edge > 0:
                        path = QPainterPath()
                        path.addText(x, baseline_y, font, text)
                        p.setPen(QPen(QColor("#000000"), edge * 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                        p.setBrush(Qt.BrushStyle.NoBrush)
                        p.drawPath(path)
                    p.setFont(font)
                    p.setPen(QColor(color))
                    p.drawText(QPointF(x, baseline_y), text)
                    x += advance
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._on_pick is not None:
            pos = event.position()
            for name, rect in self.box_rects.items():
                if rect.contains(pos):
                    self._on_pick(name)
                    return
        super().mousePressEvent(event)


class ColorPicker(QDialog):
    """Three HSV sliders and a hex code. picked(color) is called live; Cancel restores the original colour."""

    def __init__(self, parent, title, color, picked):
        ensure_app()
        super().__init__(parent.window() if isinstance(parent, QWidget) else None)
        self.setObjectName("ColorPicker")
        self.setWindowTitle(title)
        self.setModal(False)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.first = color
        self.picked = picked
        self.busy = False

        grid = QGridLayout(self)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        self.sliders = []
        for r, text in enumerate((t("Colour"), t("Strength"), t("Brightness"))):
            grid.addWidget(QLabel(text, self), r, 0)
            sl = QSlider(Qt.Orientation.Horizontal, self)
            sl.setRange(0, 1000)
            sl.setFixedWidth(260)
            sl.valueChanged.connect(lambda _v: self._slid())
            grid.addWidget(sl, r, 1)
            self.sliders.append(sl)

        grid.addWidget(QLabel(t("Code"), self), 3, 0)
        self.code = QLineEdit(self)
        self.code.setFixedWidth(100)
        self.code.textChanged.connect(lambda _txt: self._typed())
        grid.addWidget(self.code, 3, 1, Qt.AlignmentFlag.AlignLeft)

        self.sample = QWidget(self)
        self.sample.setFixedHeight(26)
        grid.addWidget(self.sample, 4, 0, 1, 2)

        btns = QHBoxLayout()
        btns.addStretch(1)
        ok_btn = QPushButton(t("OK"), self)
        set_kind(ok_btn, "accent")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton(t("Cancel"), self)
        cancel_btn.clicked.connect(self.cancel)
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        grid.addLayout(btns, 5, 0, 1, 2)

        self.set(color)
        self.adjustSize()
        self.setFixedSize(self.sizeHint())
        dark_title(self)
        self.show()

    def set(self, color):
        self.code.setText(color)

    def cancel(self):
        self.set(self.first)
        self.reject()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancel()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.accept()
            return
        super().keyPressEvent(event)

    def _slid(self):
        if self.busy:
            return
        h, s, v = (sl.value() / 1000.0 for sl in self.sliders)
        color = "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))
        self.busy = True
        try:
            self.code.setText(color)
        finally:
            self.busy = False

    def _typed(self):
        color = self.code.text().strip().lower()
        if not re.fullmatch(r"#[0-9a-f]{6}", color):
            return
        if not self.busy:
            self.busy = True
            try:
                for sl, part in zip(self.sliders, colorsys.rgb_to_hsv(*(c / 255.0 for c in _rgb(color)))):
                    sl.setValue(round(part * 1000))
            finally:
                self.busy = False
        self.sample.setStyleSheet(f"background-color: {color}; border-radius: 4px;")
        self.picked(color)
