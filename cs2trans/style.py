"""How chat looks: the style settings and the Qt controls for Overlay and Stream."""
import re

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from . import dialogs as messagebox
from .chatlog import ChatMessage
from .lang import code, mark, name as language_name, t
from .preview import ColorPicker, LiveView
from .widgets import Card, LINE, Pick, Scroll, Switch, Var, set_kind

DEFAULT = {
    "font": "Segoe UI",
    "size": 14,
    "bold": False,
    "italic": False,
    "text_color": "#ffffff",
    "team_colors": True,
    "name_color": "#7ab8ff",
    "detail_color": "#93a1ad",
    "back_color": "#101418",
    "opacity": 85,
    "outline": 0,
    "align": "left",
    "show_tag": True,
    "show_language": True,
    "show_original": True,
}
LIMITS = {"size": (9, 48), "opacity": (0, 100), "outline": (0, 6)}
TEAMS = {
    "ALL": "#c3c9d1",
    "CT": "#7ab8ff",
    "T": "#ffd75e",
    "VOICE": "#8fe388",
}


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


def samples():
    """Two example messages, not in the language of the app."""
    found = [
        ("ru", ChatMessage("", "CT", "Ivan", False, "сзади тебя, 20 хп"), t("behind you, he has 20 HP"), language_name("Russian")),
        ("pl", ChatMessage("", "T", "Jan", False, "dziękuję bardzo"), t("thank you very much"), language_name("Polish")),
        ("tr", ChatMessage("", "T", "Mehmet", False, "b ye gelin hepsi orada"), t("come to B, they are all there"), language_name("Turkish")),
    ]
    return [s for own, *s in found if own != code()][:2]


def voice_samples():
    """An example of voice chat, as the app shows it: nobody can tell who is speaking."""
    own = code() == "ru"
    return [(
        ChatMessage("", "VOICE", t("Teammate"), False, "Chodźmy na B, szybko!" if own else "Идём на Б, быстро!"),
        t("Let's go to B, quickly!"),
        language_name("Polish" if own else "Russian"),
    )]


class Tab:
    """The controls for one style. changed() is called after each change."""

    def __init__(self, parent, style, changed, for_obs, extra=None):
        self.style = style
        self.changed = changed
        self.quiet = True
        self.vars = {}
        self.swatches = {}
        self.picker = None

        self.frame = QWidget(parent)
        frame_lay = QVBoxLayout(self.frame)
        frame_lay.setContentsMargins(0, 0, 0, 0)
        frame_lay.setSpacing(0)

        self.parts = {}
        for name in ("look", "messages", "colours"):
            part = QWidget(self.frame)
            pl = QVBoxLayout(part)
            pl.setContentsMargins(0, 0, 0, 0)
            pl.setSpacing(0)
            self.parts[name] = part
            frame_lay.addWidget(part)

        fonts = sorted({n for n in QFontDatabase.families() if not n.startswith("@")}, key=str.lower)

        c = Card(self.parts["look"])
        self._slider(c, "size", t("Text size"), "", *LIMITS["size"])
        fv = self.vars["font"] = Var(style["font"])
        fv.on_change(lambda val: val in fonts and self._set("font", val))
        font_side = c.row(t("Font"), tip=t("Type to search, or use arrow keys to preview fonts live."))
        font_pick = Pick(font_side, fv, fonts, live=True)
        font_side.layout().addWidget(font_pick)
        self._slider(c, "opacity", t("Background"), t("0 is completely see-through: only the text shows."), *LIMITS["opacity"])
        self._slider(c, "outline", t("Outline"), "", *LIMITS["outline"])

        looks = c.row(t("Style"), tip=t("Player names are always bold."))
        bold_btn = self._choice(looks, "bold", t("Bold"))
        italic_btn = self._choice(looks, "italic", t("Italic"))
        looks.layout().addWidget(bold_btn)
        looks.layout().addWidget(italic_btn)

        align_side = c.row(t("Align"))
        av = self.vars["align"] = Var(style["align"])
        align_group = QButtonGroup(align_side)
        align_group.setExclusive(True)
        align_btns = {}
        for val, shown in (("left", t("Left")), ("right", t("Right"))):
            b = QPushButton(shown, align_side)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            set_kind(b, "choice")
            b.clicked.connect(lambda _=False, v=val: (av.set(v), self._set("align", v)))
            align_group.addButton(b)
            align_side.layout().addWidget(b)
            align_btns[val] = b
        av.on_change(lambda val: val in align_btns and align_btns[val].setChecked(True))

        c = Card(self.parts["messages"])
        if extra:
            extra(c)
        self._switch(c, "show_original", t("Original text"))
        self._switch(c, "show_language", t("Language"))
        self._switch(c, "show_tag", t("Team tag"))

        c = Card(self.parts["colours"])
        self._switch(c, "team_colors", t("Names in team colours"), t("Blue for CT, yellow for T, and grey for all-chat (CS2 doesn't log teams there)."))
        self._color(c, "name_color", t("Name colour"), t("Used for all names. Choosing one switches off the team colours."))
        self._color(c, "text_color", t("Text colour"))
        self._color(c, "detail_color", t("Original text and language colour"))
        self._color(c, "back_color", t("Background colour"))
        reset_side = c.row(t("Default look"))
        reset_btn = QPushButton(t("Reset"), reset_side)
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(lambda: self.load(DEFAULT, True))
        reset_side.layout().addWidget(reset_btn)

        self.show("look")
        self.load(style)

    def show(self, name):
        for key, part in self.parts.items():
            part.setVisible(key == name)

    def _switch(self, card, key, title, tip=""):
        v = self.vars[key] = Var(bool(self.style[key]))
        side = card.row(title, tip=tip)
        sw = Switch(side, checked=v.get(), variable=v, command=lambda: self._set(key, v.get()))
        side.layout().addWidget(sw)

    def _choice(self, parent, key, text):
        v = self.vars[key] = Var(bool(self.style[key]))
        b = QPushButton(text, parent)
        b.setCheckable(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        set_kind(b, "choice")
        v.on_change(lambda val: b.setChecked(bool(val)))
        b.clicked.connect(lambda checked: (v.set(bool(checked)), self._set(key, bool(checked))))
        return b

    def _slider(self, card, key, title, tip, low, high):
        v = self.vars[key] = Var(str(self.style[key]))
        side = card.row(title, tip=tip, wide=True)
        grid = side.layout()
        slider = QSlider(Qt.Orientation.Horizontal, side)
        slider.setRange(low, high)
        slider.setValue(int(self.style[key]))
        entry = QLineEdit(side)
        entry.setFixedWidth(52)
        entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        entry.setText(str(self.style[key]))

        def on_slide(val):
            s = str(int(val))
            if v.get() != s:
                v.set(s)

        def on_var(val):
            txt = str(val)
            if entry.text() != txt:
                entry.setText(txt)
            try:
                number = min(max(int(txt), low), high)
            except ValueError:
                return
            if slider.value() != number:
                slider.blockSignals(True)
                slider.setValue(number)
                slider.blockSignals(False)
            self._set(key, number)

        slider.valueChanged.connect(on_slide)
        entry.textChanged.connect(lambda txt: v.set(txt))
        v.on_change(on_var)
        grid.addWidget(slider, 0, 0)
        grid.addWidget(entry, 0, 1)

    def _color(self, card, key, title, tip=""):
        side = card.row(title, tip=tip)
        b = self.swatches[key] = QPushButton(side)
        b.setFixedSize(76, 26)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda _=False, k=key: self._pick(k))
        side.layout().addWidget(b)

    def _pick(self, key):
        teams = self.style["team_colors"]

        def picked(color):
            if key == "name_color":
                use = teams and color == picker.first
                self.vars["team_colors"].set(use)
                self.style["team_colors"] = use
            self._set(key, color)

        if self.picker is not None and isValid(self.picker):
            self.picker.close()
            self.picker.deleteLater()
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
            col = self.style[key]
            button.setStyleSheet(f"QPushButton {{ background-color: {col}; border: 1px solid {LINE}; border-radius: 6px; padding: 0; }}")

    def load(self, style, tell=False):
        self.quiet = True
        self.style.update(clean(style))
        for key, v in self.vars.items():
            val = self.style[key]
            if key in LIMITS:
                v.set(str(val))
            else:
                v.set(val)
        self._paint()
        self.quiet = False
        if tell:
            self.changed()


class Live:
    """A live view with coalesced 16 ms repaints while dragging sliders."""

    def __init__(self, page, on_change):
        self.page = page
        self.on_change = on_change
        self.waiting = None
        self.preview = LiveView(page)

    def changed(self):
        if self.waiting is None:
            timer = QTimer(self.page)
            timer.setSingleShot(True)
            timer.timeout.connect(self.draw_now)
            self.waiting = timer
            timer.start(16)

    def draw_now(self):
        if self.waiting is not None:
            if isValid(self.waiting):
                self.waiting.stop()
                self.waiting.deleteLater()
            self.waiting = None
        self.show_preview()
        self.on_change()


def pages_bar(parent, names, chosen, show):
    """Segmented pill buttons that switch between control sub-pages."""
    bar = QWidget(parent)
    lay = QHBoxLayout(bar)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(8)
    group = QButtonGroup(bar)
    group.setExclusive(True)
    buttons = {}
    for value, text in names:
        b = QPushButton(text, bar)
        b.setCheckable(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        set_kind(b, "page-choice")
        b.setChecked(chosen.get() == value)
        b.clicked.connect(lambda _=False, v=value: (chosen.set(v), show()))
        group.addButton(b)
        lay.addWidget(b)
        buttons[value] = b
    lay.addStretch(1)
    chosen.on_change(lambda val: val in buttons and buttons[val].setChecked(True))
    return bar


def choose_box(parent, chosen, show):
    """Whose settings are shown: text chat or voice chat."""
    parent.unlisted = lambda: True
    side = Card(parent).row(t("Settings for"), tip=t("You can also click a box in the live view."))
    group = QButtonGroup(side)
    group.setExclusive(True)
    buttons = {}
    for value, shown in (("text", t("Text chat")), ("voice", t("Voice chat"))):
        b = QPushButton(shown, side)
        b.setCheckable(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        set_kind(b, "choice")
        b.setChecked(chosen.get() == value)
        b.clicked.connect(lambda _=False, v=value: (chosen.set(v), show()))
        group.addButton(b)
        side.layout().addWidget(b)
        buttons[value] = b
    chosen.on_change(lambda val: val in buttons and buttons[val].setChecked(True))


def filter_row(card, settings, key, chosen):
    """The filter for slurs and insults. key: "filter" or "obs_filter"."""
    names = {"": mark("Off"), "slurs": mark("Slurs"), "all": mark("Slurs, insults, swearing")}
    about = t("In the overlay and the chat window.") if key == "filter" else t("For your viewers.")
    v = Var(settings[key])
    side = card.row(
        t("Hide slurs and insults"),
        about,
        t("Replaces matched words with *** in text and names (not 100% exhaustive). The app's Text and Voice pages stay unfiltered."),
    )
    pick = Pick(side, v, ["", "slurs", "all"], lambda level: chosen(key, level), width=26, label=lambda level: t(names[level]))
    side.layout().addWidget(pick)
    return pick


LOOKS = (("look", mark("Look")), ("messages", mark("Messages")), ("colours", mark("Colours")))


class OverlayPage(Live):
    """The live view stays in place. Below it are short sub-pages of controls."""

    def __init__(self, page, settings, changed, test, overlay, extra, apart):
        super().__init__(page, changed)
        self.settings = settings
        page_lay = page.layout()
        page_lay.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignLeft)
        self.page_now = Var("place")
        bar = pages_bar(page, [("place", t("Position")), *((key, t(text)) for key, text in LOOKS)], self.page_now, self.show_part)
        bar.setContentsMargins(0, 12, 0, 12)
        page_lay.addWidget(bar)

        scroll = Scroll(page)
        page_lay.addWidget(scroll, 1)
        self.inside = scroll.inside
        inside_lay = self.inside.layout()
        self.extra = extra
        self.set_apart = apart
        self.voice = None

        self.place = QWidget(self.inside)
        place_lay = QVBoxLayout(self.place)
        place_lay.setContentsMargins(0, 0, 0, 0)
        place_lay.setSpacing(0)
        c = Card(self.place)
        side = c.row(t("Place on the screen"), t("Drag it anywhere, on any screen."), t("During a match, press Esc in CS2 first to get a mouse pointer."))
        reset = QPushButton(t("Reset"), side)
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(overlay.reset)
        move = QPushButton(t("Move"), side)
        move.setCursor(Qt.CursorShape.PointingHandCursor)
        set_kind(move, "accent")
        move.clicked.connect(lambda: overlay.moving or overlay.toggle_move())
        side.layout().addWidget(reset)
        side.layout().addWidget(move)

        self.apart = Var(bool(settings["voice_apart"]))
        apart_side = c.row(t("Voice chat in its own box"), t("With its own place and look."))
        apart_side.layout().addWidget(Switch(apart_side, checked=self.apart.get(), variable=self.apart, command=self.toggle_apart))

        test_side = c.row(t("Test message"), t("Shows examples in the overlay."))
        test_btn = QPushButton(t("Show"), test_side)
        test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        test_btn.clicked.connect(test)
        test_side.layout().addWidget(test_btn)
        inside_lay.addWidget(self.place)

        self.choice = QWidget(self.inside)
        ch_lay = QVBoxLayout(self.choice)
        ch_lay.setContentsMargins(0, 0, 0, 0)
        ch_lay.setSpacing(0)
        self.part = Var("text")
        choose_box(self.choice, self.part, self.show_part)
        inside_lay.addWidget(self.choice)

        self.preview.set_box_click(self.pick_box)
        self.game = Tab(self.inside, settings["style"], self.changed, False, extra)
        inside_lay.addWidget(self.game.frame)

        def open_part(name):
            self.page_now.set(name)
            self.part.set("text")
            self.show_part()

        for name, text, frame in (("place", t("Position"), self.place), *((name, t(text), self.game.parts[name]) for name, text in LOOKS)):
            frame.where = (text, lambda name=name: open_part(name))
        self.show_part()

    def toggle_apart(self):
        self.set_apart(self.apart.get())
        self.part.set("text")
        self.show_part()

    def pick_box(self, value):
        if self.apart.get():
            self.part.set(value)
            if self.page_now.get() == "place":
                self.page_now.set("look")
            self.show_part()

    def show_part(self):
        now, apart = self.page_now.get(), self.apart.get()
        self.place.setVisible(now == "place")
        self.choice.setVisible(now != "place" and apart)
        if now == "place":
            self.game.frame.hide()
            if self.voice is not None:
                self.voice.frame.hide()
        else:
            if apart and self.voice is None:
                self.voice = Tab(self.inside, self.settings["voice_style"], self.changed, False)
                self.voice.frame.unlisted = lambda: True
                self.inside.layout().addWidget(self.voice.frame)
            use_voice = apart and self.part.get() == "voice"
            self.game.frame.setVisible(not use_voice)
            if self.voice is not None:
                self.voice.frame.setVisible(use_voice)
            tab = self.voice if use_voice else self.game
            tab.show(now)
        self.show_preview()

    def show_preview(self):
        if self.apart.get():
            marked = None if self.page_now.get() == "place" else ("text", "voice").index(self.part.get())
            self.preview.show(self.settings["style"], samples()[:2], TEAMS, False, (self.settings["voice_style"], voice_samples()), marked)
        else:
            self.preview.show(self.settings["style"], samples() + voice_samples(), TEAMS, False)


class StreamLook(Live):
    """The stream looks the same as the game, or has a style of its own."""

    def __init__(self, page, card, settings, changed, refresh, set_filter):
        super().__init__(page, changed)
        self.refresh = refresh
        self.settings = settings
        if not settings["obs_voice_style"]:
            settings["obs_voice_style"] = dict(settings["obs_style"])

        side = card.row(t("Show on stream"), tip=t("Voice chat also needs to be enabled on the Voice page."))
        self.kinds = {}
        for key, shown in (("obs_text", t("Text chat")), ("obs_voice", t("Voice chat"))):
            v = self.kinds[key] = Var(bool(settings[key]))
            b = QPushButton(shown, side)
            b.setCheckable(True)
            b.setChecked(v.get())
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            set_kind(b, "choice")
            v.on_change(lambda val, btn=b: btn.setChecked(bool(val)))
            b.clicked.connect(lambda checked, var=v: (var.set(bool(checked)), self.toggle_kinds()))
            side.layout().addWidget(b)

        self.filter = filter_row(card, settings, "obs_filter", set_filter)
        self.split = Var(bool(settings["obs_split"]))
        sp_side = card.row(
            t("Voice chat in its own layer"),
            t("With its own place and look."),
            t('Adds a "CS2 Voice Translation" source in OBS. Switching off leaves that layer empty.'),
        )
        sp_side.layout().addWidget(Switch(sp_side, checked=self.split.get(), variable=self.split, command=self.toggle_split))

        self.same = Var(bool(settings["obs_same"]))
        same_side = card.row(t("Same look as in the game"))
        same_side.layout().addWidget(Switch(same_side, checked=self.same.get(), variable=self.same, command=self.toggle_same))

        self.page_now = Var("look")
        page_lay = page.layout()
        page_lay.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignLeft)
        self.bar = pages_bar(page, [(key, t(text)) for key, text in LOOKS], self.page_now, self.show_part)
        self.bar.setContentsMargins(0, 8, 0, 8)
        page_lay.addWidget(self.bar)

        self.scroll = Scroll(page)
        page_lay.addWidget(self.scroll, 1)
        inside_lay = self.scroll.inside.layout()

        self.choice = QWidget(self.scroll.inside)
        ch_lay = QVBoxLayout(self.choice)
        ch_lay.setContentsMargins(0, 0, 0, 0)
        ch_lay.setSpacing(0)
        self.part = Var("text")
        self.voice = None
        choose_box(self.choice, self.part, self.show_part)
        inside_lay.addWidget(self.choice)

        self.preview.set_box_click(self.pick_box)
        self.stream = Tab(self.scroll.inside, settings["obs_style"], self.changed, True)
        inside_lay.addWidget(self.stream.frame)
        self.scroll.unlisted = self.same.get

        def open_part(name):
            self.page_now.set(name)
            self.part.set("text")
            self.show_part()

        for name, text in LOOKS:
            self.stream.parts[name].where = (t(text), lambda name=name: open_part(name))
        self.follow_same()

    def follow_same(self):
        hide_custom = self.same.get()
        self.preview.setVisible(not hide_custom)
        self.bar.setVisible(not hide_custom)
        self.scroll.setVisible(not hide_custom)
        if not hide_custom:
            self.show_part()

    def toggle_same(self):
        self.settings["obs_same"] = self.same.get()
        if not self.same.get() and not self.settings["obs_custom"]:
            self.settings["obs_custom"] = True
            self.stream.load(self.settings["style"])
            self.settings["obs_voice_style"].update(self.settings["voice_style" if self.settings["voice_apart"] else "style"])
        self.follow_same()
        self.changed()

    def toggle_kinds(self):
        self.settings.update({key: v.get() for key, v in self.kinds.items()})
        self.changed()

    def toggle_split(self):
        try:
            if self.split.get():
                self.refresh()
        except OSError as e:
            self.split.set(False)
            messagebox.showerror(t("OBS plugin"), t("That did not work. Close OBS and try again.") + f"\n\n{e}")
        self.settings["obs_split"] = self.split.get()
        self.part.set("text")
        self.follow_same()
        self.changed()

    def pick_box(self, value):
        if self.split.get() and all(v.get() for v in self.kinds.values()):
            self.part.set(value)
            self.show_part()

    def show_part(self):
        split = self.split.get()
        self.choice.setVisible(split)
        if split and self.voice is None:
            self.voice = Tab(self.scroll.inside, self.settings["obs_voice_style"], self.changed, True)
            self.voice.frame.unlisted = lambda: True
            self.scroll.inside.layout().addWidget(self.voice.frame)
        use_voice = split and self.part.get() == "voice"
        self.stream.frame.setVisible(not use_voice)
        if self.voice is not None:
            self.voice.frame.setVisible(use_voice)
        tab = self.voice if use_voice else self.stream
        tab.show(self.page_now.get())
        self.show_preview()

    def show_preview(self):
        text, v_on, s = self.kinds["obs_text"].get(), self.kinds["obs_voice"].get(), self.settings
        if text and v_on and self.split.get():
            self.preview.show(s["obs_style"], samples(), TEAMS, True, (s["obs_voice_style"], voice_samples()), ("text", "voice").index(self.part.get()))
        elif text or v_on:
            self.preview.show(s["obs_voice_style" if self.split.get() and not text else "obs_style"], (samples() if text else []) + (voice_samples() if v_on else []), TEAMS, True)
        else:
            self.preview.clear_chat()
