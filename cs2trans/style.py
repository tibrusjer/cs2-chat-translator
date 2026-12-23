"""How chat looks: the style settings, drawing a message with them, and the controls for it."""
import re
import tkinter as tk
from tkinter import font as tkfont, ttk

from .chatlog import ChatMessage
from .lang import code, name as language_name, t
from .preview import ColorPicker, LiveView
from .widgets import LINE, Card, Fold, Pick, Scroll

DEFAULT = {"font": "Segoe UI", "size": 14, "bold": False, "italic": False, "text_color": "#ffffff", "team_colors": True, "name_color": "#7ab8ff",
           "detail_color": "#93a1ad", "back_color": "#101418", "opacity": 85, "outline": 0, "align": "left",
           "show_tag": True, "show_language": True, "show_original": True}
LIMITS = {"size": (9, 48), "opacity": (0, 100), "outline": (0, 6)}
TEAMS = {"ALL": "#c3c9d1",  # grey: the log does not say which team wrote it
          "CT": "#7ab8ff", "T": "#ffd75e"}


def clean(style):
    """A complete, valid style from whatever was saved."""
    out = dict(DEFAULT)
    for key, value in (style if isinstance(style, dict) else {}).items():
        if key in LIMITS and isinstance(value, (int, float)):
            out[key] = min(max(int(value), LIMITS[key][0]), LIMITS[key][1])
        elif key.endswith("_color") and re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
            out[key] = value
        elif key == "align" and value in ("left", "right") or key == "font" and isinstance(value, str) and value:
            out[key] = value
        elif isinstance(DEFAULT.get(key), bool):
            out[key] = bool(value)
    return out


def draw(parent, style, msg, translation, language, width):
    """One chat message as a frame."""
    back, right = style["back_color"], style["align"] == "right"
    look = lambda size, *extra: (style["font"], size, *dict.fromkeys([*(["bold"] if style["bold"] else []), *(["italic"] if style["italic"] else []), *extra]))
    frame = tk.Frame(parent, bg=back)
    line = tk.Frame(frame, bg=back)
    line.pack(anchor="e" if right else "w")
    name = msg.name if len(msg.name) <= 22 else msg.name[:21] + "…"
    language = language if style["show_language"] else None
    label = lambda where, text, color, font: tk.Label(where, text=text, bg=back, fg=color, font=font, justify=style["align"], wraplength=width)
    color = TEAMS.get(msg.channel, "#cccccc") if style["team_colors"] else style["name_color"]
    label(line, (f"[{msg.channel}] " if style["show_tag"] else "") + name + ("" if language else ":"), color, look(style["size"], "bold")).pack(side="left", anchor="n")
    if language:
        label(line, f"({language}):", style["detail_color"], look(style["size"])).pack(side="left", anchor="n")
    label(line, translation or msg.text, style["text_color"], look(style["size"])).pack(side="left", anchor="n")
    if translation and style["show_original"]:
        label(frame, msg.text, style["detail_color"], look(max(8, round(style["size"] * 0.72)))).pack(anchor="e" if right else "w")
    return frame


def samples():
    """Two example messages, not in the language of the app."""
    found = [("ru", ChatMessage("", "CT", "Ivan", False, "сзади тебя, 20 хп"), t("behind you, he has 20 HP"), language_name("Russian")),
             ("pl", ChatMessage("", "T", "Jan", False, "dziękuję bardzo"), t("thank you very much"), language_name("Polish")),
             ("tr", ChatMessage("", "T", "Mehmet", False, "b ye gelin hepsi orada"), t("come to B, they are all there"), language_name("Turkish"))]
    return [s for own, *s in found if own != code()][:2]


class Tab:
    """The controls for one style. changed() is called after each change."""

    def __init__(self, parent, style, changed, for_obs, extra=None):
        """extra(card, more) adds rows to the visible and the folded part."""
        self.style, self.changed, self.quiet, self.vars = style, changed, True, {}
        self.frame, self.swatches, self.picker = ttk.Frame(parent), {}, None
        f, k = self.frame, parent._root().k
        lowest = 0 if for_obs else 30  # in the game the text fades too, so it must stay readable
        fonts = sorted({n for n in tkfont.families() if not n.startswith("@")}, key=str.lower)
        c = Card(f)
        self._slider(c, "size", t("Text size"), t("Also changes the original text, which is a bit smaller."), *LIMITS["size"])
        v = self.vars["font"] = tk.StringVar(f)
        v.trace_add("write", lambda *_: v.get() in fonts and self._set("font", v.get()))
        Pick(c.row(t("Font"), tip=t("All fonts on this PC. Type to search, or use the arrow keys to try them one by one in the live view.")), v, fonts, live=True).pack()
        self._slider(c, "opacity", t("Background"), t("0 is completely see-through: only the text shows.") if for_obs else
                     t("Lower lets more of the game through. The text fades along with it, so it stops at 30."), lowest, 100)
        m = self.more = Fold(f, t("More options"))
        if extra:
            extra(c, m)
        if for_obs:
            self._slider(m, "outline", t("Outline"), t("A black edge around the letters. Keeps text readable without a background. 0 is none."), *LIMITS["outline"])
        self._switch(m, "show_original", t("Original text"), t("The message as it was written, below the translation."))
        self._switch(m, "show_language", t("Language"), t("The language the message was written in."))
        self._switch(m, "show_tag", t("Team tag"), t("[CT], [T] or [ALL] in front of the name."))
        looks = m.row(t("Style"), tip=t("Player names are always bold."))
        self._choice(looks, "bold", t("Bold")).pack(side="left", padx=(0, round(8 * k)))
        self._choice(looks, "italic", t("Italic")).pack(side="left")
        side = m.row(t("Align"), tip=t("Right is handy when the chat sits at the right edge of the screen."))
        v2 = self.vars["align"] = tk.StringVar(f)
        for text, shown in (("left", t("Left")), ("right", t("Right"))):
            ttk.Radiobutton(side, text=shown, value=text, variable=v2, style="Choice.TRadiobutton", command=lambda: self._set("align", v2.get())).pack(side="left", padx=(round(8 * k) if text == "right" else 0, 0))
        self._color(m, "text_color", t("Text colour"))
        self._color(m, "detail_color", t("Original text and language colour"))
        self._color(m, "back_color", t("Background colour"))
        self._switch(m, "team_colors", t("Names in team colours"), t("Blue for CT, yellow for T, grey for messages to everyone, as the game's log does not tell the team there."))
        self._color(m, "name_color", t("Name colour"), t("Used for all names. Choosing one switches off the team colours."))
        ttk.Button(m.row(t("Default look")), text=t("Reset"), command=lambda: self.load(DEFAULT, True)).pack()
        self.load(style)

    def _switch(self, card, key, title, tip):
        v = self.vars[key] = tk.BooleanVar(self.frame)
        ttk.Checkbutton(card.row(title, tip=tip), variable=v, style="Switch.TCheckbutton", command=lambda: self._set(key, v.get())).pack()

    def _choice(self, parent, key, text):
        v = self.vars[key] = tk.BooleanVar(self.frame)
        return ttk.Checkbutton(parent, text=text, variable=v, style="Choice.TRadiobutton", command=lambda: self._set(key, v.get()))

    def _slider(self, card, key, title, tip, low, high):
        """A slider and a number field that follow each other."""
        v = self.vars[key] = tk.StringVar(self.frame)
        side = card.row(title, tip=tip, wide=True)
        slider = ttk.Scale(side, from_=low, to=high, command=lambda x: str(round(float(x))) != v.get() and v.set(str(round(float(x)))))
        slider.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        def typed(*_):
            try:
                number = min(max(int(v.get()), low), high)
            except ValueError:
                return  # half-typed number
            if round(slider.get()) != number:
                slider.configure(value=number)
            self._set(key, number)
        v.trace_add("write", typed)
        ttk.Entry(side, textvariable=v, width=4, justify="center").grid(row=0, column=1)

    def _color(self, card, key, title, tip=""):
        edge = tk.Frame(card.row(title, tip=tip), bg=LINE, padx=1, pady=1)
        edge.pack()
        b = self.swatches[key] = tk.Button(edge, width=9, relief="flat", borderwidth=0, cursor="hand2", command=lambda: self._pick(key))
        b.pack()

    def _pick(self, key):
        teams = self.style["team_colors"]

        def picked(color):
            if key == "name_color":  # an own colour replaces the team colours; Cancel brings them back
                use = teams and color == picker.first
                self.vars["team_colors"].set(use)
                self.style["team_colors"] = use
            self._set(key, color)
        if self.picker and self.picker.winfo_exists():
            self.picker.destroy()
        picker = None
        self.picker = picker = ColorPicker(self.frame, t("Choose a colour"), self.style[key], lambda c: picker and picked(c))
        return picker

    def _set(self, key, value):
        if self.quiet or self.style[key] == value:
            return
        self.style[key] = value
        self._paint()
        self.changed()

    def _paint(self):
        for key, button in self.swatches.items():
            button.configure(bg=self.style[key], activebackground=self.style[key])

    def load(self, style, tell=False):
        self.quiet = True
        self.style.update(clean(style))
        for key, v in self.vars.items():
            v.set(self.style[key])
        self._paint()
        self.quiet = False
        if tell:
            self.changed()


class Live:
    """A live view with the controls for it. Many changes in a row, as when a slider is dragged, are drawn once."""

    def __init__(self, page, on_change):
        self.page, self.on_change, self.waiting = page, on_change, None
        self.preview = LiveView(page)

    def changed(self):
        if not self.waiting:
            self.waiting = self.page.after(10, self.draw_now)

    def draw_now(self):
        if self.waiting:
            self.page.after_cancel(self.waiting)
        self.waiting = None
        self.show_preview()
        self.on_change()


class OverlayPage(Live):
    """The live view stays in place; the settings below it scroll."""

    def __init__(self, page, settings, changed, test, overlay, extra):
        super().__init__(page, changed)
        self.settings, k, tip = settings, page._root().k, page._root().tip.add
        self.preview.pack(anchor="w")
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=round(8 * k))
        for text, do, style, about in (
                (t("Move"), lambda: overlay.moving or overlay.toggle_move(), "PageAccent.TButton", t("Drag the box with example messages to any place on any screen, and click Done. During a match, open the CS2 menu with Esc first, so that you have a mouse pointer.")),
                (t("Reset position"), overlay.reset, "Page.TButton", t("Puts the overlay back at the left side of your main screen.")),
                (t("Show test message"), test, "Page.TButton", t("Sends two messages in another language through the app, to check that translation and overlay work."))):
            b = ttk.Button(bar, text=text, style=style, command=do)
            b.pack(side="left", padx=(0, round(8 * k)))
            tip(about, b)
        scroll = Scroll(page)
        scroll.pack(fill="both", expand=True)
        self.game = Tab(scroll.inside, settings["style"], self.changed, False, extra)
        self.game.frame.pack(fill="x")
        self.show_preview()

    def show_preview(self):
        self.preview.show(self.settings["style"], samples(), TEAMS, False)


class StreamLook(Live):
    """The stream looks the same as the game, or has a style of its own. Its controls only show while they are used."""

    def __init__(self, page, card, settings, changed):
        super().__init__(page, changed)
        self.settings = settings
        self.same = tk.BooleanVar(page, value=settings["obs_same"])
        ttk.Checkbutton(card.row(t("Same look as in the game"), tip=t("Switch this off to give your stream its own style. That style is kept when you switch this on again.")),
                        variable=self.same, style="Switch.TCheckbutton", command=self.toggle_same).pack()
        self.scroll = Scroll(page)
        self.stream = Tab(self.scroll.inside, settings["obs_style"], self.changed, True)
        self.stream.frame.pack(fill="x")
        self.follow_same()

    def follow_same(self):
        if self.same.get():
            self.preview.pack_forget()
            self.scroll.pack_forget()
        else:
            self.preview.pack(anchor="w", pady=(0, round(8 * self.page._root().k)))
            self.scroll.pack(fill="both", expand=True)
            self.show_preview()

    def toggle_same(self):
        self.settings["obs_same"] = self.same.get()
        if not self.same.get() and not self.settings["obs_custom"]:  # first time: start from the look of the game
            self.settings["obs_custom"] = True
            self.stream.load(self.settings["style"])
        self.follow_same()
        self.changed()

    def show_preview(self):
        self.preview.show(self.settings["obs_style"], samples(), TEAMS, True)
