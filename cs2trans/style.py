"""How chat looks: the style settings, drawing a message with them, and the controls for it."""
import re
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from .chatlog import ChatMessage
from .lang import code, mark, name as language_name, t
from .preview import ColorPicker, LiveView
from .widgets import LINE, Card, Pick, Scroll

DEFAULT = {"font": "Segoe UI", "size": 14, "bold": False, "italic": False, "text_color": "#ffffff", "team_colors": True, "name_color": "#7ab8ff",
           "detail_color": "#93a1ad", "back_color": "#101418", "opacity": 85, "outline": 0, "align": "left",
           "show_tag": True, "show_language": True, "show_original": True}
LIMITS = {"size": (9, 48), "opacity": (0, 100), "outline": (0, 6)}
TEAMS = {"ALL": "#c3c9d1",  # grey: the log does not say which team wrote it
          "CT": "#7ab8ff", "T": "#ffd75e", "VOICE": "#8fe388"}  # nobody knows which team is speaking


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


def voice_samples():
    """An example of voice chat, as the app shows it: nobody can tell who is speaking."""
    own = code() == "ru"
    return [(ChatMessage("", "VOICE", t("Teammate"), False, "Chodźmy na B, szybko!" if own else "Идём на Б, быстро!"), t("Let's go to B, quickly!"), language_name("Polish" if own else "Russian"))]


class Tab:
    """The controls for one style. changed() is called after each change."""

    def __init__(self, parent, style, changed, for_obs, extra=None):
        """parts: the pages of controls by name; the owner shows one at a time. extra(card) adds rows to the messages."""
        self.style, self.changed, self.quiet, self.vars = style, changed, True, {}
        self.frame, self.swatches, self.picker = ttk.Frame(parent), {}, None
        f, k = self.frame, parent._root().k
        self.parts = {name: ttk.Frame(f) for name in ("look", "messages", "colours")}
        lowest = 0 if for_obs else 30  # in the game the text fades too, so it must stay readable
        fonts = sorted({n for n in tkfont.families() if not n.startswith("@")}, key=str.lower)
        c = Card(self.parts["look"])
        self._slider(c, "size", t("Text size"), t("Also changes the original text, which is a bit smaller."), *LIMITS["size"])
        v = self.vars["font"] = tk.StringVar(f)
        v.trace_add("write", lambda *_: v.get() in fonts and self._set("font", v.get()))
        Pick(c.row(t("Font"), tip=t("All fonts on this PC. Type to search, or use the arrow keys to try them one by one in the live view.")), v, fonts, live=True).pack()
        self._slider(c, "opacity", t("Background"), t("0 is completely see-through: only the text shows.") if for_obs else
                     t("Lower lets more of the game through. The text fades along with it, so it stops at 30."), lowest, 100)
        if for_obs:
            self._slider(c, "outline", t("Outline"), t("A black edge around the letters. Keeps text readable without a background. 0 is none."), *LIMITS["outline"])
        looks = c.row(t("Style"), tip=t("Player names are always bold."))
        self._choice(looks, "bold", t("Bold")).pack(side="left", padx=(0, round(8 * k)))
        self._choice(looks, "italic", t("Italic")).pack(side="left")
        side = c.row(t("Align"), tip=t("Right is handy when the chat sits at the right edge of the screen."))
        v2 = self.vars["align"] = tk.StringVar(f)
        for text, shown in (("left", t("Left")), ("right", t("Right"))):
            ttk.Radiobutton(side, text=shown, value=text, variable=v2, style="Choice.TRadiobutton", command=lambda: self._set("align", v2.get())).pack(side="left", padx=(round(8 * k) if text == "right" else 0, 0))
        c = Card(self.parts["messages"])
        if extra:
            extra(c)
        self._switch(c, "show_original", t("Original text"), t("The message as it was written, below the translation."))
        self._switch(c, "show_language", t("Language"), t("The language the message was written in."))
        self._switch(c, "show_tag", t("Team tag"), t("[CT], [T] or [ALL] in front of the name."))
        c = Card(self.parts["colours"])
        self._switch(c, "team_colors", t("Names in team colours"), t("Blue for CT, yellow for T, grey for messages to everyone, as the game's log does not tell the team there."))
        self._color(c, "name_color", t("Name colour"), t("Used for all names. Choosing one switches off the team colours."))
        self._color(c, "text_color", t("Text colour"))
        self._color(c, "detail_color", t("Original text and language colour"))
        self._color(c, "back_color", t("Background colour"))
        ttk.Button(c.row(t("Default look")), text=t("Reset"), command=lambda: self.load(DEFAULT, True)).pack()
        self.show("look")
        self.load(style)

    def show(self, name):
        for key, part in self.parts.items():
            part.pack(fill="x") if key == name else part.pack_forget()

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
        ttk.Entry(side, textvariable=v, width=4, justify="center").grid(row=0, column=1, sticky="ew")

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


def pages_bar(parent, names, chosen, show):
    """Buttons that switch between pages of controls. names: (value, text)."""
    k, bar = parent._root().k, ttk.Frame(parent)
    for value, text in names:
        ttk.Radiobutton(bar, text=text, value=value, variable=chosen, style="PageChoice.TRadiobutton", command=show).pack(side="left", padx=(0, round(8 * k)))
    return bar


def choose_box(parent, chosen, show):
    """Whose settings are shown: those of the text or those of the voice chat."""
    parent.unlisted = lambda: True  # not in the search
    side = Card(parent).row(t("Settings for"), tip=t("You can also click a box in the live view."))
    for value, shown in (("text", t("Text chat")), ("voice", t("Voice chat"))):
        ttk.Radiobutton(side, text=shown, value=value, variable=chosen, style="Choice.TRadiobutton", command=show).pack(side="left", padx=(round(8 * parent._root().k) if value == "voice" else 0, 0))


def filter_row(card, settings, key, chosen):
    """The filter for slurs and insults. key: "filter" or "obs_filter"."""
    names = {"": mark("Off"), "slurs": mark("Slurs"), "all": mark("Slurs, insults, swearing")}
    about = t("In the overlay and the chat window.") if key == "filter" else t("For your viewers.")
    v = tk.StringVar(card.box, value=settings[key])
    pick = Pick(card.row(t("Hide slurs and insults"), about, t("Puts *** in place of the words, in the translation, the original text and player names. Slurs: also telling someone to kill themselves. "
                                                             "It knows the common words in many languages, but no filter catches everything. The Text and Voice pages in the app still show everything.")),
                v, ["", "slurs", "all"], lambda level: chosen(key, level), width=26, label=lambda level: t(names[level]))
    pick.pack()
    return pick


LOOKS = (("look", mark("Look")), ("messages", mark("Messages")), ("colours", mark("Colours")))


class OverlayPage(Live):
    """The live view stays in place. Below it are a few short pages of controls instead of one long list."""

    def __init__(self, page, settings, changed, test, overlay, extra, apart):
        super().__init__(page, changed)
        self.settings, k, tip = settings, page._root().k, page._root().tip.add
        self.preview.pack(anchor="w")
        self.page_now = tk.StringVar(page, value="place")
        pages_bar(page, [("place", t("Position")), *((key, t(text)) for key, text in LOOKS)], self.page_now, self.show_part).pack(fill="x", pady=round(12 * k))
        scroll = Scroll(page)
        scroll.pack(fill="both", expand=True)
        self.inside, self.extra, self.set_apart, self.voice = scroll.inside, extra, apart, None
        self.place = ttk.Frame(self.inside)
        c = Card(self.place)
        side = c.row(t("Place on the screen"), t("Drag it anywhere, on any screen."), t("Drag the box with example messages to any place on any screen, and click Done. During a match, open the CS2 menu with Esc first, so that you have a mouse pointer."))
        reset = ttk.Button(side, text=t("Reset"), command=overlay.reset)
        reset.pack(side="left", padx=(0, round(8 * k)))
        tip(t("Puts the overlay back at the left side of your main screen."), reset)
        ttk.Button(side, text=t("Move"), style="Accent.TButton", command=lambda: overlay.moving or overlay.toggle_move()).pack(side="left")
        self.apart = tk.BooleanVar(page, value=settings["voice_apart"])
        ttk.Checkbutton(c.row(t("Voice chat in its own box"), t("With its own place and look."), t("Off: text and voice chat are shown together. On: voice chat gets a second box, with its own place on the screen and its own look. For your stream, see the Stream page.")),
                        variable=self.apart, style="Switch.TCheckbutton", command=self.toggle_apart).pack()
        ttk.Button(c.row(t("Test message"), t("Shows examples in the overlay."), t("Sends two text messages and an example of voice chat through the app, to check that translation and overlay work.")), text=t("Show"), command=test).pack()
        self.choice, self.part = ttk.Frame(self.inside), tk.StringVar(page, value="text")
        choose_box(self.choice, self.part, self.show_part)
        for n, value in enumerate(("text", "voice")):
            self.preview.tag_bind(f"box{n}", "<Button-1>", lambda _, value=value: self.pick_box(value))
        self.game = Tab(self.inside, settings["style"], self.changed, False, extra)

        def open_part(name):
            self.page_now.set(name)
            self.part.set("text")
            self.show_part()
        for name, text, frame in (("place", t("Position"), self.place), *((name, t(text), self.game.parts[name]) for name, text in LOOKS)):
            frame.where = text, lambda name=name: open_part(name)
        self.show_part()

    def toggle_apart(self):
        self.set_apart(self.apart.get())
        self.part.set("text")
        self.show_part()

    def pick_box(self, value):
        """A click in the live view: the settings of that box."""
        if self.apart.get():
            self.part.set(value)
            if self.page_now.get() == "place":
                self.page_now.set("look")
            self.show_part()

    def show_part(self):
        """The chosen page of controls, for the box that was chosen."""
        now, apart = self.page_now.get(), self.apart.get()
        for part in (self.place, self.choice, self.game.frame, *([self.voice.frame] if self.voice else [])):
            part.pack_forget()
        if now == "place":
            self.place.pack(fill="x")
        else:
            if apart:
                self.choice.pack(fill="x")
            if apart and not self.voice:
                self.voice = Tab(self.inside, self.settings["voice_style"], self.changed, False)
                self.voice.frame.unlisted = lambda: True  # the search leads to the same setting of the text chat, with the choice above it
            tab = self.voice if apart and self.part.get() == "voice" else self.game
            tab.show(now)
            tab.frame.pack(fill="x")
        self.show_preview()

    def show_preview(self):
        if self.apart.get():
            marked = None if self.page_now.get() == "place" else ("text", "voice").index(self.part.get())
            self.preview.show(self.settings["style"], samples()[:2], TEAMS, False, (self.settings["voice_style"], voice_samples()), marked)
        else:
            self.preview.show(self.settings["style"], samples() + voice_samples(), TEAMS, False)


class StreamLook(Live):
    """The stream looks the same as the game, or has a style of its own. Its controls only show while they are used."""

    def __init__(self, page, card, settings, changed, refresh, set_filter):
        """refresh: brings the installed plugin up to date."""
        super().__init__(page, changed)
        self.refresh = refresh
        self.settings, k = settings, page._root().k
        if not settings["obs_voice_style"]:
            settings["obs_voice_style"] = dict(settings["obs_style"])
        side = card.row(t("Show on stream"), tip=t("Switch off what your viewers should not see. Voice chat must also be switched on on the Voice page. In OBS you can hide a layer with its eye, too."))
        self.kinds = {}
        for key, shown in (("obs_text", t("Text chat")), ("obs_voice", t("Voice chat"))):
            v = self.kinds[key] = tk.BooleanVar(page, value=settings[key])
            ttk.Checkbutton(side, text=shown, variable=v, style="Choice.TRadiobutton", command=self.toggle_kinds).pack(side="left", padx=(round(8 * k) if key == "obs_voice" else 0, 0))
        self.filter = filter_row(card, settings, "obs_filter", set_filter)
        self.split = tk.BooleanVar(page, value=settings["obs_split"])
        ttk.Checkbutton(card.row(t("Voice chat in its own layer"), t("With its own place and look."), t("Off: one layer in OBS shows text and voice chat together. On: the plugin adds a second layer called \"CS2 Voice Translation\" to every scene that has the chat layer. "
                                                                                                         "You can move, resize or hide each one in OBS. Switched off again, the second layer stays but is empty.")),
                        variable=self.split, style="Switch.TCheckbutton", command=self.toggle_split).pack()
        self.same = tk.BooleanVar(page, value=settings["obs_same"])
        ttk.Checkbutton(card.row(t("Same look as in the game"), tip=t("Switch this off to give your stream its own style. That style is kept when you switch this on again.")),
                        variable=self.same, style="Switch.TCheckbutton", command=self.toggle_same).pack()
        self.page_now = tk.StringVar(page, value="look")
        self.bar = pages_bar(page, [(key, t(text)) for key, text in LOOKS], self.page_now, self.show_part)
        self.scroll = Scroll(page)
        self.choice, self.part, self.voice = ttk.Frame(self.scroll.inside), tk.StringVar(page, value="text"), None
        choose_box(self.choice, self.part, self.show_part)
        for n, value in enumerate(("text", "voice")):
            self.preview.tag_bind(f"box{n}", "<Button-1>", lambda _, value=value: self.pick_box(value))
        self.stream = Tab(self.scroll.inside, settings["obs_style"], self.changed, True)
        self.scroll.unlisted = self.same.get  # the look of the overlay is used, so there is nothing to find here

        def open_part(name):
            self.page_now.set(name)
            self.part.set("text")
            self.show_part()
        for name, text in LOOKS:
            self.stream.parts[name].where = t(text), lambda name=name: open_part(name)
        self.follow_same()

    def follow_same(self):
        if self.same.get():
            self.preview.pack_forget()
            self.bar.pack_forget()
            self.scroll.pack_forget()
        else:
            self.preview.pack(anchor="w", pady=(0, round(8 * self.page._root().k)))
            self.bar.pack(fill="x", pady=(0, round(8 * self.page._root().k)))
            self.scroll.pack(fill="both", expand=True)
            self.show_part()

    def toggle_same(self):
        self.settings["obs_same"] = self.same.get()
        if not self.same.get() and not self.settings["obs_custom"]:  # first time: start from the look of the game
            self.settings["obs_custom"] = True
            self.stream.load(self.settings["style"])
            self.settings["obs_voice_style"].update(self.settings["voice_style" if self.settings["voice_apart"] else "style"])
        self.follow_same()
        self.changed()

    def toggle_kinds(self):
        self.settings.update({key: v.get() for key, v in self.kinds.items()})
        self.changed()

    def toggle_split(self):
        """The plugin of an earlier version cannot do this, so it is brought up to date first."""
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
        if self.split.get() and all(v.get() for v in self.kinds.values()):  # with one box in view, that box can be either
            self.part.set(value)
            self.show_part()

    def show_part(self):
        for part in (self.choice, self.stream.frame, *([self.voice.frame] if self.voice else [])):
            part.pack_forget()
        split = self.split.get()
        if split:
            self.choice.pack(fill="x")
            if not self.voice:
                self.voice = Tab(self.scroll.inside, self.settings["obs_voice_style"], self.changed, True)
                self.voice.frame.unlisted = lambda: True
        tab = self.voice if split and self.part.get() == "voice" else self.stream
        tab.show(self.page_now.get())
        tab.frame.pack(fill="x")
        self.show_preview()

    def show_preview(self):
        text, voice, s = self.kinds["obs_text"].get(), self.kinds["obs_voice"].get(), self.settings
        if text and voice and self.split.get():
            self.preview.show(s["obs_style"], samples(), TEAMS, True, (s["obs_voice_style"], voice_samples()), ("text", "voice").index(self.part.get()))
        elif text or voice:
            self.preview.show(s["obs_voice_style" if self.split.get() and not text else "obs_style"], (samples() if text else []) + (voice_samples() if voice else []), TEAMS, True)
        else:
            self.preview.delete("chat")
