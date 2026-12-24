"""The live view in the Appearance window: chat over a game-like picture, exactly as the settings make it look."""
import colorsys
import re
import tkinter as tk
from tkinter import font as tkfont, ttk

from .lang import t
from .widgets import ACCENT, CARD, dark_title, png, rgb

SKY, WALL, GROUND = "#8fb4cf", "#c9ab78", "#a5854f"


def mix(over, under, share):
    return "#%02x%02x%02x" % tuple(round(a * share + b * (1 - share)) for a, b in zip(rgb(over), rgb(under)))


def see_through(master, width, height, color, share):
    """A one-colour picture with transparency; a Tk canvas cannot draw that by itself."""
    row = bytes((*rgb(color), round(share * 255))) * width
    return tk.PhotoImage(master=master, data=png(width, height, [row] * height, True), format="png")


class LiveView(tk.Canvas):

    def __init__(self, parent):
        self.WIDTH, self.HEIGHT = round(666 * parent._root().k), round(180 * parent._root().k)
        super().__init__(parent, width=self.WIDTH, height=self.HEIGHT, highlightthickness=0, bg=WALL)
        self.shown = 1.0  # scale the text is shown at
        w, h = self.WIDTH, self.HEIGHT
        for y in range(h):  # sky, a sandy wall with a doorway, and the ground
            self.create_line(0, y, w, y, fill=mix("#dbe8ef", SKY, y / h))
        self.create_polygon(0, 48, w * .38, 56, w * .38, h, 0, h, fill=WALL, outline="")
        self.create_polygon(w * .38, 56, w * .65, 56, w * .65, h, w * .38, h, fill=mix("#000000", WALL, 0.18), outline="")
        self.create_polygon(w * .65, 56, w, 38, w, h, w * .65, h, fill=mix("#ffffff", WALL, 0.12), outline="")
        self.create_rectangle(w * .46, h * .45, w * .57, h * .84, fill="#3b3226", outline="")
        self.create_polygon(0, h, 0, h * .9, w * .38, h * .82, w * .65, h * .82, w, h * .89, w, h, fill=GROUND, outline="")

    def show(self, style, samples, teams, stream, second=None, marked=None):
        """stream: as on a 1080p stream (outline, only the background fades); otherwise as on this screen (everything fades). second: (style, samples) of a box of its own, in the right half. marked: the box whose settings are shown."""
        self.delete("chat")
        self.kept = []  # Tk forgets pictures and fonts that Python lets go of
        boxes = [(style, samples), *([second] if second else [])]
        room = self.WIDTH / len(boxes)
        points = self.winfo_fpixels("1p")
        pixels = [s["size"] * (96 / 72 / self.winfo_screenheight() * 1.4 * 1080 if stream else points) for s, _ in boxes]
        sizes = [self._measure(s, some, teams, p)[1:] for (s, some), p in zip(boxes, pixels)]
        self.shown = min(1.0, *((room - 16) / w for w, _ in sizes), *((self.HEIGHT - 16) / h for _, h in sizes))  # the same for both, so that they can be compared
        for n, ((s, some), p) in enumerate(zip(boxes, pixels)):
            self._box(s, *self._measure(s, some, teams, p * self.shown * (0.98 if self.shown < 1 else 1)), stream, n * room, (n + 1) * room, n, marked == n)

    def _box(self, style, rows, width, height, stream, start, end, n, marked):
        share = style["opacity"] / 100
        right = style["align"] == "right"
        left, top = (end - 8 - width if right else start + 8), self.HEIGHT - 8 - height
        back = see_through(self, max(1, int(width)), max(1, int(height)), style["back_color"], share)
        self.kept.append(back)
        tags = "chat", f"box{n}"
        self.create_image(left, top, image=back, anchor="nw", tags=tags)
        if marked:
            self.create_rectangle(left - 2, top - 2, left + width + 1, top + height + 1, outline=ACCENT, width=2, tags=tags)
        edge = style["outline"] * self.shown if stream else 0
        for y, row_width, parts in rows:
            x = left + (width - self.pad - row_width if right else self.pad)
            for text, color, font, advance in parts:
                if not stream:
                    color = mix(color, WALL, share)
                if edge:
                    steps = (-edge, -edge * 0.7, 0, edge * 0.7, edge)
                    for dx in steps:
                        for dy in steps:
                            if edge * 0.9 < (dx * dx + dy * dy) ** 0.5 < edge * 1.1:
                                self.create_text(x + dx, top + y + dy, text=text, font=font, fill="#000000", anchor="nw", tags=tags)
                self.create_text(x, top + y, text=text, font=font, fill=color, anchor="nw", tags=tags)
                x += advance

    def _measure(self, style, samples, teams, pixels):
        make = lambda size, bold: tkfont.Font(self, family=style["font"], size=-max(6, round(size)), weight="bold" if bold or style["bold"] else "normal", slant="italic" if style["italic"] else "roman")
        name_font, text_font, small = make(pixels, True), make(pixels, False), make(pixels * 0.72, False)
        self.kept.append((name_font, text_font, small))
        self.pad = max(4, round(pixels * 0.6))
        y, rows = self.pad / 2, []
        for msg, translation, language in samples:
            language = language if style["show_language"] else None
            color = teams.get(msg.channel, "#cccccc") if style["team_colors"] else style["name_color"]
            parts = [((f"[{msg.channel}] " if style["show_tag"] else "") + msg.name + (" " if language else ": "), color, name_font)]
            if language:
                parts.append((f"({language}): ", style["detail_color"], text_font))
            parts.append((translation, style["text_color"], text_font))
            lines = [(parts, text_font)] + ([([(msg.text, style["detail_color"], small)], small)] if style["show_original"] else [])
            for line, font in lines:
                sized = [(*p, p[2].measure(p[0])) for p in line]
                rows.append((y, sum(p[3] for p in sized), sized))
                y += font.metrics("linespace")
            y += pixels * 0.15
        return rows, max(r[1] for r in rows) + 2 * self.pad, y + self.pad / 2


class ColorPicker(tk.Toplevel):
    """Three sliders and a code. picked(color) is called while dragging; Cancel puts the first colour back."""

    def __init__(self, parent, title, color, picked):
        super().__init__(parent, padx=16, pady=14, bg=CARD)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.first, self.picked, self.busy = color, picked, False
        self.columnconfigure(1, weight=1)
        self.values = []
        for r, text in enumerate((t("Colour"), t("Strength"), t("Brightness"))):
            v = tk.DoubleVar(self)
            self.values.append(v)
            ttk.Label(self, text=text, style="Card.TLabel").grid(row=r, column=0, sticky="w", pady=4)
            ttk.Scale(self, variable=v, from_=0, to=1, length=260, command=lambda _: self._slid()).grid(row=r, column=1, padx=(10, 0))
        self.code = tk.StringVar(self)
        ttk.Label(self, text=t("Code"), style="Card.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(self, textvariable=self.code, width=10).grid(row=3, column=1, sticky="w", padx=(10, 0))
        self.code.trace_add("write", lambda *_: self._typed())
        self.sample = tk.Frame(self, height=26)
        self.sample.grid(row=4, columnspan=2, sticky="ew", pady=8)
        buttons = ttk.Frame(self, style="In.TFrame")
        buttons.grid(row=5, columnspan=2, sticky="e")
        ttk.Button(buttons, text=t("OK"), style="Accent.TButton", command=self.destroy).pack(side="left", padx=6)
        ttk.Button(buttons, text=t("Cancel"), command=self.cancel).pack(side="left")
        self.bind("<Escape>", lambda _: self.cancel())
        self.bind("<Return>", lambda _: self.destroy())
        self.set(color)
        dark_title(self)

    def set(self, color):
        self.code.set(color)

    def cancel(self):
        self.set(self.first)
        self.destroy()

    def _slid(self):
        color = "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hsv_to_rgb(*(v.get() for v in self.values)))
        self.busy = True  # keep the sliders where they are: grey has no colour to read back
        self.code.set(color)
        self.busy = False

    def _typed(self):
        color = self.code.get().strip().lower()
        if not re.fullmatch(r"#[0-9a-f]{6}", color):
            return  # half-typed
        if not self.busy:
            for v, part in zip(self.values, colorsys.rgb_to_hsv(*(c / 255 for c in rgb(color)))):
                v.set(part)
        self.sample["bg"] = color
        self.picked(color)
