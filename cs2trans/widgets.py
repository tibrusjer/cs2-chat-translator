"""The look of the app: a dark theme on top of tkinter's own fast ttk widgets, plus tooltips, cards and a searchable drop-down."""
import ctypes
import struct
import tkinter as tk
import zlib
from tkinter import ttk

from .lang import fold, t

BACK, SIDE, CARD, LINE, FIELD, HOVER = "#0e1014", "#090a0d", "#16191f", "#272b34", "#1f232c", "#2a2f3a"
TEXT, MUTED, ACCENT, ACCENT_HOVER, GOOD, BAD, INFO = "#f1f3f6", "#98a1b0", "#f5a524", "#ffb94a", "#4cc38a", "#f2665e", "#62aef5"
FONT, ICONS = "Segoe UI", "Segoe MDL2 Assets"


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def png(width, height, rows, alpha=False):
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    head = struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + r for r in rows), 1)) + chunk(b"IEND", b"")


def picture(root, width, height, back, shapes, stretch=(0, 0)):
    """Smooth rounded shapes, which Tk cannot draw itself. shapes: (x0, y0, x1, y1, radius, colour), bottom first.

    stretch repeats the middle column and row that many times. Tk fills a box by tiling the middle of its picture, so a tiny middle is very slow."""
    rows, ground = [], bytes(rgb(back))
    shapes = [((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r, r, rgb(color)) for x0, y0, x1, y1, r, color in shapes]
    for y in range(height):
        row = bytearray()
        for x in range(width):
            c = ground
            for mx, my, flat_x, flat_y, r, color in shapes:
                dx, dy = abs(x + 0.5 - mx) - flat_x, abs(y + 0.5 - my) - flat_y
                edge = r + 0.5 - ((dx * dx + dy * dy) ** 0.5 if dx > 0 and dy > 0 else max(dx, dy))  # how far inside
                if edge >= 1:
                    c = color
                elif edge > 0:
                    c = [round(a * edge + b * (1 - edge)) for a, b in zip(color, c)]
            row += bytes(c)
        middle = width // 2 * 3
        rows.append(bytes(row[:middle] + row[middle:middle + 3] * stretch[0] + row[middle:]))
    rows[height // 2:height // 2] = [rows[height // 2]] * stretch[1]
    width, height = width + stretch[0], height + stretch[1]
    image = tk.PhotoImage(master=root, data=png(width, height, rows), format="png")
    root.pictures.append(image)
    return image


def apply_theme(root):
    k = root.k = root.winfo_fpixels("1i") / 96  # Windows display scaling
    root.pictures = []
    root.rows = []  # every row with a setting, for the search: (row, title, about, tip)
    root.configure(bg=BACK)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BACK, foreground=TEXT, font=(FONT, 10), borderwidth=0, focuscolor=ACCENT, troughcolor=FIELD, insertcolor=TEXT,
                selectbackground=ACCENT, selectforeground="#000000")
    r = round(8 * k)
    side = 2 * r + 4

    def box(name, back, fill, line=None, states=(), stretch=(160, 30)):
        def one(fill, line):
            inner = [(1, 1, side - 1, side - 1, r - 1, fill)] if line else []
            return picture(root, side, side, back, [(0, 0, side, side, r, line or fill)] + inner, stretch)
        s.element_create(name, "image", one(fill, line), *[(state, one(f, l)) for state, f, l in states], border=r + 1, sticky="nsew", width=side, height=side, padding=0)

    # cards
    box("Card.box", BACK, CARD, LINE, stretch=(400, 200))
    s.layout("Card.TFrame", [("Card.box", {"sticky": "nsew"})])
    s.configure("In.TFrame", background=CARD)
    s.configure("Line.TFrame", background=LINE)
    for name, back in (("", BACK), ("Card.", CARD), ("Side.", SIDE)):
        s.configure(name + "TLabel", background=back, foreground=TEXT)
        s.configure(name + "Muted.TLabel", background=back, foreground=MUTED, font=(FONT, 9))
    s.configure("Title.TLabel", font=(FONT, 18, "bold"))
    s.configure("Head.TLabel", foreground=ACCENT, font=(FONT, 10, "bold"))
    s.configure("Big.Card.TLabel", background=CARD, font=(FONT, 13, "bold"))
    # buttons
    text = lambda element: [(element, {"sticky": "nsew", "children": [("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})]
    for name, back, fill, line, over, ink in (("TButton", CARD, FIELD, LINE, HOVER, TEXT), ("Accent.TButton", CARD, ACCENT, None, ACCENT_HOVER, "#17120a"),
                                              ("Go.TButton", CARD, GOOD, None, "#6fd6a3", "#0b1a12"), ("Page.TButton", BACK, FIELD, LINE, HOVER, TEXT), ("PageAccent.TButton", BACK, ACCENT, None, ACCENT_HOVER, "#17120a")):
        box(name + ".box", back, fill, line, [("disabled", CARD, LINE), ("pressed", LINE, line), ("focus", over, ACCENT), ("active", over, line)])
        s.layout(name, text(name + ".box"))
        s.configure(name, foreground=ink, background=back, anchor="center", padding=(round(16 * k), round(7 * k)))
        s.map(name, foreground=[("disabled", "#5d6573")], background=[])
    s.layout("Quick.TButton", text("TButton.box"))
    s.configure("Quick.TButton", foreground=TEXT, background=CARD, anchor="w", padding=(round(12 * k), round(5 * k)))
    s.map("Quick.TButton", foreground=[], background=[])
    s.layout("Fold.TButton", [("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "w"})]})])
    s.configure("Fold.TButton", background=CARD, foreground=TEXT, anchor="w", padding=(0, round(9 * k)))
    s.map("Fold.TButton", foreground=[("focus", ACCENT), ("active", ACCENT)], background=[])
    box("Nav.box", SIDE, SIDE, None, [("selected", "#2b2110", None), ("focus", CARD, ACCENT), ("active", CARD, None)])
    s.layout("Nav.TRadiobutton", [("Nav.box", {"sticky": "nsew", "children": [("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": "nsew"})]})]})])
    s.configure("Nav.TRadiobutton", foreground=MUTED, background=SIDE, font=(FONT, 11), padding=(round(52 * k), round(6 * k), round(10 * k), round(25 * k)))
    s.map("Nav.TRadiobutton", foreground=[("selected", ACCENT), ("active", TEXT), ("focus", TEXT)], background=[])
    # choices next to each other
    for name, back in (("Choice.TRadiobutton", CARD), ("PageChoice.TRadiobutton", BACK)):
        box(name + ".box", back, FIELD, LINE, [("selected", "#2b2110", ACCENT), ("focus", HOVER, ACCENT), ("active", HOVER, LINE)])
        s.layout(name, [(name + ".box", {"sticky": "nsew", "children": [("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": ""})]})]})])
        s.configure(name, foreground=MUTED, background=back, padding=(round(18 * k), round(7 * k)))
        s.map(name, foreground=[("selected", ACCENT), ("active", TEXT)], background=[])
    # switches
    w, h, gap = round(42 * k), round(22 * k), 3 * k

    def switch(on, track, line=None, back=CARD, knob=None):
        x = w - h + gap if on else gap
        return picture(root, w, h, back, [(0, 0, w, h, h / 2, line or track), (1, 1, w - 1, h - 1, h / 2 - 1, track),
                                          (x, gap, x + h - 2 * gap, h - gap, h / 2 - gap, knob or ("#17120a" if on else MUTED))])
    for prefix, back in (("Switch.", CARD), ("PageSwitch.", BACK)):
        s.element_create(prefix + "knob", "image", switch(False, FIELD, LINE, back), (("selected", "focus"), switch(True, ACCENT_HOVER, TEXT, back)), ("selected", switch(True, ACCENT, None, back)),
                         ("focus", switch(False, HOVER, ACCENT, back)), ("active", switch(False, HOVER, LINE, back)), sticky="")
    s.layout("Switch.TCheckbutton", [("Switch.knob", {"sticky": ""})])
    s.configure("Switch.TCheckbutton", background=CARD)
    s.map("Switch.TCheckbutton", background=[])
    s.layout("PageSwitch.TCheckbutton", [("PageSwitch.knob", {"sticky": ""})])  # on the page itself instead of on a card
    s.configure("PageSwitch.TCheckbutton", background=BACK)
    s.map("PageSwitch.TCheckbutton", background=[])
    # the switch for everything, at the top of the menu: green on, blue only gathering (user1), amber not ready (user2), red off
    box("Power.box", SIDE, CARD, LINE, [("focus", CARD, ACCENT), ("active", HOVER, LINE)])
    dark = "#17120a"
    s.element_create("Power.knob", "image", switch(False, BAD, None, CARD, dark),
                     (("user1", "active", "!focus"), switch(True, INFO, None, HOVER, dark)), ("user1", switch(True, INFO, None, CARD, dark)),
                     (("user2", "active", "!focus"), switch(True, ACCENT, None, HOVER, dark)), ("user2", switch(True, ACCENT, None, CARD, dark)),
                     (("selected", "active", "!focus"), switch(True, GOOD, None, HOVER, dark)), ("selected", switch(True, GOOD, None, CARD, dark)),
                     (("active", "!focus"), switch(False, BAD, None, HOVER, dark)), sticky="")
    s.layout("Power.TCheckbutton", [("Power.box", {"sticky": "nsew", "children": [("Checkbutton.padding", {"sticky": "nsew", "children": [("Power.knob", {"side": "right", "sticky": ""}), ("Checkbutton.label", {"side": "left", "sticky": "w"})]})]})])
    s.configure("Power.TCheckbutton", background=CARD, foreground=BAD, font=(FONT, 10, "bold"), padding=(round(12 * k), round(9 * k), round(10 * k), round(9 * k)))
    s.map("Power.TCheckbutton", foreground=[("user1", INFO), ("user2", ACCENT), ("selected", GOOD)], background=[])
    # text fields and drop-downs
    box("Field.box", CARD, FIELD, LINE, [("focus", FIELD, ACCENT)])
    box("SideField.box", SIDE, SIDE, LINE, [("focus", SIDE, ACCENT)])
    s.layout("Side.TEntry", [("SideField.box", {"sticky": "nsew", "children": [("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
    s.layout("TEntry", [("Field.box", {"sticky": "nsew", "children": [("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
    a = round(5 * k)  # the theme's own arrow is a square block that covers the rounded outline
    s.element_create("Field.downarrow", "image", picture(root, 2 * a, a, FIELD, [(i, i, 2 * a - i, i + 1, 0, ACCENT) for i in range(a)]), sticky="")
    s.layout("TCombobox", [("Field.box", {"sticky": "nsew", "children": [("Combobox.padding", {"sticky": "nsew", "children": [
        ("Field.downarrow", {"side": "right", "sticky": ""}), ("Combobox.textarea", {"expand": 1, "sticky": "nsew"})]})]})])
    for name in ("TEntry", "TCombobox"):
        s.configure(name, foreground=TEXT, fieldbackground=FIELD, background=FIELD, arrowcolor=ACCENT, bordercolor=FIELD, lightcolor=FIELD, darkcolor=FIELD, gripsize=0, padding=(round(10 * k), round(7 * k)))
        s.map(name, fieldbackground=[], background=[], foreground=[], bordercolor=[], lightcolor=[], darkcolor=[])
    s.configure("Side.TEntry", fieldbackground=SIDE, background=SIDE, padding=(round(32 * k), round(7 * k), round(8 * k), round(7 * k)))
    # sliders
    t, d = round(4 * k), round(16 * k)
    s.element_create("Slide.trough", "image", picture(root, t * 3, d, CARD, [(0, (d - t) / 2, t * 3, (d + t) / 2, t / 2, "#363c49")], (300, 0)), border=(t, 0), sticky="ew", width=3 * t)
    knob = lambda color: picture(root, d, d, CARD, [(0, (d - t) / 2, d, (d + t) / 2, 0, "#363c49"), (0.5, 0.5, d - 0.5, d - 0.5, d / 2 - 0.5, color)])
    s.element_create("Slide.slider", "image", knob(ACCENT), ("pressed", knob(TEXT)), ("active", knob(ACCENT_HOVER)), ("focus", knob(ACCENT_HOVER)), sticky="")
    s.layout("Horizontal.TScale", [("Slide.trough", {"sticky": "ew", "children": [("Slide.slider", {"side": "left", "sticky": ""})]})])
    s.configure("Horizontal.TScale", background=CARD)
    s.map("Horizontal.TScale", background=[])
    # scroll bars: just the thumb
    s.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [("Vertical.Scrollbar.thumb", {"expand": 1, "sticky": "nsew"})]})])
    s.configure("Vertical.TScrollbar", background="#363c49", troughcolor=BACK, bordercolor=BACK, lightcolor="#363c49", darkcolor="#363c49", width=round(8 * k), gripsize=0)
    s.map("Vertical.TScrollbar", background=[("disabled", BACK), ("active", MUTED)], lightcolor=[("disabled", BACK)], darkcolor=[("disabled", BACK)], bordercolor=[("disabled", BACK)])
    for option, value in (("background", FIELD), ("foreground", TEXT), ("selectBackground", ACCENT), ("selectForeground", "#17120a"), ("borderWidth", 0), ("font", f"{{{FONT}}} 10")):
        root.option_add(f"*TCombobox*Listbox.{option}", value)
    root.unbind_class("TCombobox", "<MouseWheel>")  # scrolling the page must not change a setting
    root.tip = Tooltip(root)


def dark_title(win):
    """Asks Windows for a dark title bar (Windows 10 2004 and newer; ignored elsewhere)."""
    win.update_idletasks()
    ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(win.wm_frame(), 16)), 20, ctypes.byref(ctypes.c_int(1)), 4)


class Tooltip:
    """One small window, shared by everything that has a tip."""
    DELAY = 450

    def __init__(self, root):
        self.root, self.win, self.timer = root, None, None

    def add(self, text, *widgets, delay=None):
        ms = self.DELAY if delay is None else delay
        for w in widgets:
            w.tip_text = text
            w.bind("<Enter>", lambda e, t=text, d=ms: self._soon(t, d), add="+")
            for gone in ("<Leave>", "<ButtonPress>", "<Destroy>"):
                w.bind(gone, lambda e: self.hide(), add="+")

    def _soon(self, text, delay=None):
        self.hide()
        self.timer = self.root.after(self.DELAY if delay is None else delay, lambda: self.show(text))

    def show(self, text):
        self.timer = None
        k = self.root.k
        if not self.win:
            self.win = tk.Toplevel(self.root, bg=ACCENT, padx=1, pady=1)
            self.win.withdraw()
            self.win.overrideredirect(True)
            self.win.attributes("-topmost", True)
            self.label = tk.Label(self.win, bg="#20242d", fg=TEXT, font=(FONT, 9), justify="left", wraplength=round(340 * k), padx=round(12 * k), pady=round(9 * k))
            self.label.pack()
        self.label["text"] = text
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        x, y = self.root.winfo_pointerx() + round(14 * k), self.root.winfo_pointery() + round(18 * k)
        left, top = self.root.winfo_vrootx(), self.root.winfo_vrooty()
        x = max(left, min(x, left + self.root.winfo_vrootwidth() - w - 8))
        if y + h > top + self.root.winfo_vrootheight() - 8:
            y = self.root.winfo_pointery() - h - round(10 * k)
        self.win.geometry(f"+{x}+{y}")
        self.win.deiconify()

    def hide(self):
        if self.timer:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.win and self.win.winfo_exists():
            self.win.withdraw()


class Card:
    """A rounded box with rows: title and short explanation on the left, the control on the right."""

    def __init__(self, parent, title=None):
        self.k = parent._root().k
        if title:
            ttk.Label(parent, text=title, style="Head.TLabel").pack(anchor="w", padx=round(4 * self.k), pady=(round(14 * self.k), round(6 * self.k)))
        self.box = ttk.Frame(parent, style="Card.TFrame", padding=(round(18 * self.k), round(6 * self.k)))
        self.box.pack(fill="x", pady=(0, round(6 * self.k)))
        self.rows = 0

    def row(self, title, about="", tip="", wide=False, words_width=430):
        """Returns the frame for the control. wide: the control gets half the width, as sliders need."""
        k, root = self.k, self.box._root()
        if self.rows:
            ttk.Frame(self.box, style="Line.TFrame", height=1).pack(fill="x")
        self.rows += 1
        r = ttk.Frame(self.box, style="In.TFrame", padding=(0, round(9 * k)))
        r.pack(fill="x")
        r.columnconfigure(0, weight=1)
        root.rows.append((r, title, about, tip))
        words = ttk.Frame(r, style="In.TFrame")
        words.grid(row=0, column=0, sticky="w")
        head = ttk.Frame(words, style="In.TFrame")
        head.pack(anchor="w")
        name = ttk.Label(head, text=title, style="Card.TLabel", wraplength=0 if wide else round(words_width * k), justify="left")
        name.pack(side="left")
        if about:
            small = ttk.Label(words, text=about, style="Card.Muted.TLabel", wraplength=round((230 if wide else words_width) * k), justify="left")
            small.pack(anchor="w")
        if tip:
            mark = ttk.Label(head, text="\ue946", style="Card.Muted.TLabel", font=(ICONS, 9), padding=(round(3 * k), round(2 * k)))
            mark.pack(side="left", padx=(round(4 * k), 0))
            mark.bind("<Enter>", lambda _, m=mark: m.configure(foreground=TEXT), add="+")
            mark.bind("<Leave>", lambda _, m=mark: m.configure(foreground=""), add="+")
            root.tip.add(tip, mark, delay=250)
        side = ttk.Frame(r, style="In.TFrame")
        side.grid(row=0, column=1, sticky="e", padx=(round(16 * k), 0))
        if wide:
            side.configure(width=round(280 * k))
            side.columnconfigure(0, weight=1, minsize=round(240 * k))
            side.columnconfigure(1, minsize=round(56 * k))  # the number, so that all sliders are the same
        return side


class Fold(Card):
    """A card for things few people need: only its title shows until it is clicked."""

    def __init__(self, parent, title, about=""):
        """about: a few words on what is inside, next to the title."""
        k = self.k = parent._root().k
        outer = ttk.Frame(parent, style="Card.TFrame", padding=(round(18 * k), round(6 * k)))
        outer.pack(fill="x", pady=(0, round(6 * k)))
        self.head = ttk.Button(outer, text=title, style="Fold.TButton", command=self.clicked)
        self.head.pack(fill="x")
        self.arrow = tk.Label(self.head, text="\ue70d", bg=CARD, fg=MUTED, font=(ICONS, 9))
        self.arrow.place(relx=1, rely=0.5, anchor="e")
        self.about, self.note = about, tk.Label(self.head, bg=CARD, font=(FONT, 9))
        self.say("")
        self.note.place(relx=1, x=-round(24 * k), rely=0.5, anchor="e")
        over = None

        def sync():
            if self.head.winfo_exists():
                self.head.state(["active"] if over is not None else ["!active"])

        def enter(w):
            nonlocal over
            over = w
            self.head.after_idle(sync)

        def leave(w):
            nonlocal over
            if over is w:
                over = None
            self.head.after_idle(sync)

        for part in (self.head, self.arrow, self.note):
            part.bind("<Enter>", lambda _, w=part: enter(w), add="+")
            part.bind("<Leave>", lambda _, w=part: leave(w), add="+")
        for part in (self.arrow, self.note):
            part.bind("<Button-1>", lambda _: self.clicked())
        self.box, self.rows, self.open = ttk.Frame(outer, style="In.TFrame"), 1, False
        self.box.where, outer.head = (title, lambda: self.open or self.toggle()), self.head
        outer.opens = self.box.where[1]
        parent._root().rows.append((outer, title, about, ""))

    def say(self, problem):
        """In place of the description, as long as there is a problem."""
        self.note.configure(text=problem or self.about, fg=BAD if problem else MUTED)

    def clicked(self):
        self.toggle()
        page = self.box.master
        while page and not isinstance(page, Scroll):
            page = page.master
        if self.open and page:
            page.reveal(self.box.master)

    def toggle(self):
        self.open = not self.open
        self.box.pack(fill="x") if self.open else self.box.pack_forget()
        self.arrow["text"] = "\ue70e" if self.open else "\ue70d"


class Pick(ttk.Button):
    """A drop-down with a search field. label(value) is what it shows for a value. chosen(value) is called on click or Enter, and with live also while moving with the arrow keys. options: a list, or a function that gives one each time it opens."""

    def __init__(self, parent, variable, options, chosen=None, live=False, width=22, label=str):
        super().__init__(parent, command=self.open, width=width)
        self.variable, self.chosen, self.live, self.win, self.label = variable, chosen, live, None, label
        self.look, self.options = (options, []) if callable(options) else (None, options)
        self.trace = variable.trace_add("write", lambda *_: self._label())
        self.bind("<Destroy>", lambda e: e.widget is self and variable.trace_remove("write", self.trace), add="+")
        self._label()

    def _label(self):
        name = self.label(self.variable.get())
        self["text"] = (name if len(name) <= 24 else name[:23] + "…") + "   ▾"

    def open(self):
        if self.win:
            self.close()
            return
        root, k = self._root(), self._root().k
        if self.look:
            self.options = self.look()
        self.before = self.variable.get()
        self.win = tk.Toplevel(root, bg=LINE, padx=1, pady=1)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        inside = tk.Frame(self.win, bg=CARD, padx=round(8 * k), pady=round(8 * k))
        inside.pack()
        self.search = tk.StringVar(self.win)
        self.field = ttk.Entry(inside, textvariable=self.search, width=30)
        self.field.pack(fill="x", pady=(0, round(6 * k)))
        body = tk.Frame(inside, bg=CARD)
        body.pack(fill="both")
        self.list = tk.Listbox(body, height=12, width=32, bg=CARD, fg=TEXT, selectbackground=ACCENT, selectforeground="#17120a", font=(FONT, 10), borderwidth=0,
                               highlightthickness=0, activestyle="none", exportselection=False)
        bar = ttk.Scrollbar(body, command=self.list.yview)
        self.list.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.list.pack(side="left", fill="both")
        self.search.trace_add("write", lambda *_: self._fill())
        self._fill()
        self.list.bind("<ButtonRelease-1>", lambda _: self._take())
        self.list.bind("<Motion>", lambda e: self._mark(self.list.nearest(e.y)))
        for key, step in (("<Down>", 1), ("<Up>", -1), ("<Next>", 10), ("<Prior>", -10)):
            self.field.bind(key, lambda _, n=step: self._move(n))
        self.field.bind("<Return>", lambda _: self._take())
        self.win.bind("<Escape>", lambda _: self.close(True))
        self.win.bind("<FocusOut>", lambda _: self.win and self.win.after(50, self._left))
        x, y = self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 2
        self.win.update_idletasks()
        if y + self.win.winfo_reqheight() > self.winfo_screenheight():
            y = self.winfo_rooty() - self.win.winfo_reqheight() - 2
        x = min(x, self.winfo_rootx() + self.winfo_width() - self.win.winfo_reqwidth())
        self.win.geometry(f"+{x}+{y}")
        self.field.focus_force()

    def _line(self, value):
        return self.label(value)

    def _fill(self):
        typed = fold(self.search.get().strip())
        found = [o for o in self.options if fold(self.label(o)).startswith(typed)]
        self.found = found + [o for o in self.options if o not in found and (typed in fold(self.label(o)) or typed in fold(o))] if typed else list(self.options)
        self.list.delete(0, "end")
        self.list.insert("end", *([self._line(o) for o in self.found] or [t("Nothing found")]))
        at = self.found.index(self.variable.get()) if not typed and self.variable.get() in self.found else 0
        self._mark(at)
        self.list.see(max(0, at - 4))
        self.list.see(at)

    def _mark(self, i):
        if self.found:
            self.list.selection_clear(0, "end")
            self.list.selection_set(i)

    def _move(self, step):
        if self.found:
            i = min(max((self.list.curselection() or (0,))[0] + step, 0), len(self.found) - 1)
            self._mark(i)
            self.list.see(i)
            if self.live:
                self._use(self.found[i])
        return "break"

    def _use(self, value):
        if value != self.variable.get():
            self.variable.set(value)
            if self.chosen:
                self.chosen(value)

    def _take(self):
        at = self.list.curselection()
        if self.found and at:
            self._use(self.found[at[0]])
            self.close()

    def _left(self):
        inside = self.win and self.win.focus_displayof()
        if self.win and not (inside and str(inside).startswith(str(self.win))):
            self.close()

    def close(self, undo=False):
        if self.win:
            win, self.win = self.win, None
            win.destroy()
            if undo:
                self._use(self.before)
            self.focus_set()


class PickMany(Pick):
    """The same list for more than one value: a click ticks a value or takes the tick away, and the list stays open. text: what the button says. changed(values) is called after each click."""

    def __init__(self, parent, values, options, changed, text, width=22, label=str):
        self.values, self.changed, self.text = list(values), changed, text
        super().__init__(parent, tk.StringVar(parent), lambda: [*self.values, *(o for o in options if o not in self.values)], width=width, label=label)  # the ticked ones first

    def _label(self):
        self["text"] = self.text + "   ▾"

    def _line(self, value):
        return ("\u2713  " if value in self.values else "     ") + self.label(value)

    def _take(self):
        at = self.list.curselection()
        if self.found and at:
            i, value = at[0], self.found[at[0]]
            self.values.remove(value) if value in self.values else self.values.append(value)
            self.list.delete(i)
            self.list.insert(i, self._line(value))
            self._mark(i)
            self.changed(list(self.values))


class Scroll(ttk.Frame):
    """A page that scrolls when it is taller than the window. Put things in .inside"""

    def __init__(self, parent):
        super().__init__(parent)
        self.view = tk.Canvas(self, bg=BACK, highlightthickness=0, borderwidth=0, yscrollincrement=1)
        self.bar = ttk.Scrollbar(self, command=self.view.yview)
        self.view.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.view.pack(side="left", fill="both", expand=True)
        self.inside = ttk.Frame(self.view)
        item = self.view.create_window(0, 0, window=self.inside, anchor="nw")
        self.inside.bind("<Configure>", lambda e: self.view.configure(scrollregion=(0, 0, e.width, e.height)))
        self.jump = None
        self.view.bind("<Configure>", lambda e: self.view.itemconfigure(item, width=min(e.width - round(12 * self._root().k), round(900 * self._root().k))))

    def wheel(self, delta):
        if self.inside.winfo_height() > self.view.winfo_height():
            self.view.yview_scroll(int(-delta * 0.6 * self._root().k), "units")

    def reveal(self, part):
        """Glides until all of this part of the page is in view. Of a part that is higher than the window, the top is what counts."""
        self.update_idletasks()
        self.view.configure(scrollregion=(0, 0, self.inside.winfo_reqwidth(), self.inside.winfo_reqheight()))
        top, shown = part.winfo_rooty() - self.inside.winfo_rooty(), self.view.winfo_height()
        now = self.view.canvasy(0)
        low = top + part.winfo_height() + round(12 * self._root().k) - shown
        self._glide(round(top if top < now else max(now, min(top, low))))

    def _glide(self, goal, last=None):
        if self.jump:
            self.after_cancel(self.jump)
            self.jump = None
        now = round(self.view.canvasy(0))
        if now == goal or last is not None and now != last:  # there, or the user turned the wheel meanwhile
            return
        step = goal - now
        self.view.yview_scroll(round(step / 3) or (1 if step > 0 else -1), "units")
        after = round(self.view.canvasy(0))
        if after != now:  # not at the end of the page
            self.jump = self.after(15, self._glide, goal, after)
