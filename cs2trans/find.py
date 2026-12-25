"""The search field in the menu: finds every setting in the app by what it is called or what its explanation says, and leads to it."""
import tkinter as tk
from tkinter import ttk

from .lang import fold, mark, t
from .history import EDGE
from .widgets import ACCENT, CARD, FONT, HOVER, ICONS, MUTED, SIDE, TEXT, Card, Scroll

MOST = 8  # results, so that they fit in the smallest window
ALSO = {  # what else people call it
    "Shortcuts": mark("hotkeys, keybinds, keys"), "Hide slurs and insults": mark("censor, profanity, swear words, toxic"), "Background": mark("transparent, opacity, see-through"),
    "Chat in its own window": mark("second monitor, separate window"), "Start with CS2": mark("autostart, startup, launch"), "Text colour": mark("color, colors")}


def texts(w):
    """Everything there is to read in this part of a page."""
    own = [str(w["text"])] if w.winfo_class() in ("TLabel", "TButton", "TRadiobutton", "TCheckbutton") else []
    return own + [x for c in w.winfo_children() for x in texts(c)]


class Finder:
    def __init__(self, window, side):
        self.window, self.root = window, window.root
        k = self.k = window.k
        self.text, self.found, self.at, self.page, self.lines, self.bar, self.timer = tk.StringVar(self.root), [], 0, None, [], None, None
        self.entry = ttk.Entry(side, textvariable=self.text, style="Side.TEntry")
        self.entry.pack(fill="x", pady=(0, round(12 * k)))
        self.hint = tk.Label(self.entry, text=t("Find a setting"), bg=SIDE, fg=MUTED, font=(FONT, 9), cursor="xterm")
        self.hint.bind("<Button-1>", lambda _: self.entry.focus_set())
        icon = tk.Label(self.entry, text="\ue721", bg=SIDE, fg=MUTED, font=(ICONS, 9))
        icon.place(x=round(12 * k), rely=0.5, anchor="w")
        icon.bind("<Button-1>", lambda _: self.entry.focus_set())
        self.hint.place(x=round(32 * k), rely=0.5, anchor="w")
        self.text.trace_add("write", lambda *_: self.search())
        self.entry.bind("<FocusIn>", lambda _: self.prepare())
        self.entry.bind("<Return>", lambda _: self.open())
        self.entry.bind("<Escape>", lambda _: self.text.set(""))
        for key, step in (("<Down>", 1), ("<Up>", -1)):
            self.entry.bind(key, lambda _, step=step: self.mark(self.at + step) or "break")

    def prepare(self):
        """The pages that were not opened yet are built one by one, so that the first letter does not have to wait for all of them."""
        if self.window.make_all(1) and self.entry.winfo_exists():
            self.entry.after(20, self.prepare)

    # ---- what there is ----
    def places(self):
        """(title, explanation, all its words, where it is, what opens that place, what to point at)."""
        w, app = self.window, self.window.app
        self.root.rows[:] = [r for r in self.root.rows if r[0].winfo_exists()]
        for row, title, about, tip in list(self.root.rows):
            steps, part, page = [(None, row.opens)] if hasattr(row, "opens") else [], row, None
            while part is not None:
                if getattr(part, "unlisted", None) and part.unlisted():
                    break
                if getattr(part, "where", None) and part is not row:
                    steps.insert(0, part.where)
                page = next((name for name, p in w.pages.items() if p is part), None)
                if page:
                    break
                part = part.master
            if page and page != "Guide":
                yield title, about.strip(), " ".join([about, tip, *texts(row), *(t(words) for name, words in ALSO.items() if t(name) == title)]), [t(page), *(name for name, _ in steps if name)], self._way(page, [do for _, do in steps]), row
        def tab(value):
            w.history.which.set(value)
            w.history.refresh()
        chat = [t("Text")]
        yield t("Translate to"), "", t("Your language"), chat, self._way("Text", []), w.language
        yield t("Players"), t("Mute a player, or undo it."), "", chat, self._way("Text", [lambda: tab("players")]), w.history.tabs["players"]
        yield t("Correct a translation"), t("Click {link} next to a message.", link=t("Wrong?")), "", chat, self._way("Text", [lambda: tab("chat")]), w.history.tabs["chat"]
        yield t("My translations"), t("What you corrected yourself."), "", chat, self._way("Text", [lambda: tab("mine")]), w.history.tabs["mine"]
        yield t("Translate voice chat"), "", "", [t("Voice")], self._way("Voice", []), w.voice_switch

    def _way(self, page, steps):
        def go():
            self.window.go(page)
            for do in steps:
                do()
        return go

    # ---- results ----
    def search(self):
        words = fold(self.text.get()).split()
        self.hint.place_forget() if self.text.get() else self.hint.place(x=round(32 * self.k), rely=0.5, anchor="w")
        if not words:
            self.close()
            return
        self.window.make_all()
        hits = {}
        for n, place in enumerate(self.places()):
            title, about, rest = fold(place[0]), fold(place[1]), fold(place[2])
            if all(x in title or x in about or x in rest for x in words):
                rank = 0 if title.startswith(words[0]) and all(x in title for x in words) else 1 if all(x in title for x in words) else 2 if all(x in title or x in about for x in words) else 3
                hits.setdefault((place[0], tuple(place[3])), (rank, n, place))
        self.found = [place for *_, place in sorted(hits.values(), key=lambda h: h[:2])][:MOST]
        self.draw()

    def draw(self):
        w, k = self.window, self.k
        if self.page:
            self.page.destroy()
        elif w.current:
            w.pages[w.current].pack_forget()
        self.root.tip.hide()
        self.page, self.lines = ttk.Frame(w.area), []
        self.page.pack(fill="both", expand=True)
        ttk.Label(self.page, text=t("Search"), style="Title.TLabel").pack(anchor="w", pady=(0, round(8 * k)))
        box = Card(self.page).box
        box.pack_configure(padx=(0, round(EDGE * k)))
        if not self.found:
            ttk.Label(box, text=t("Nothing found. Try another word."), style="Card.Muted.TLabel").pack(anchor="w", pady=round(10 * k))
        for n, (title, about, _, path, *_) in enumerate(self.found):
            line = tk.Frame(box, bg=CARD, padx=round(10 * k), pady=round(5 * k), cursor="hand2")
            line.pack(fill="x")
            top = tk.Frame(line, bg=CARD)
            top.pack(fill="x")
            tk.Label(top, text=title, bg=CARD, fg=TEXT, font=(FONT, 10)).pack(side="left")
            tk.Label(top, text="  \u203a  ".join(path), bg=CARD, fg=ACCENT, font=(FONT, 9)).pack(side="right")
            if about:
                tk.Label(line, text=about if len(about) < 86 else about[:84].rstrip() + "\u2026", bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w")
            self.lines.append(line)
            self._each(line, lambda x, n=n: (x.bind("<Button-1>", lambda _: self.open(n)), x.bind("<Enter>", lambda _: self.mark(n))))
        self.mark(0)

    def _each(self, w, do):
        do(w)
        for c in w.winfo_children():
            self._each(c, do)

    def mark(self, n):
        if self.lines:
            self.at = n % len(self.lines)
            for i, line in enumerate(self.lines):
                self._each(line, lambda x, color=HOVER if i == self.at else CARD: x.configure(bg=color))

    def close(self, restore=True):
        """Back to the page that was open."""
        if self.page:
            self.page.destroy()
            self.page, self.lines, self.found = None, [], []
            if restore and self.window.current:
                self.window.pages[self.window.current].pack(fill="both", expand=True)

    def open(self, n=None):
        if not self.found:
            return
        *_, go, widget = self.found[self.at if n is None else n]
        go()
        self.root.update_idletasks()
        part = widget
        while part is not None and not isinstance(part, Scroll):
            part = part.master
        if part:
            part.reveal(widget)
        self.point(widget)

    def point(self, widget):
        """Shows for a moment which one it is."""
        self.unpoint()
        self.root.focus_set()
        if widget.winfo_class() != "TFrame":
            widget.focus_set()
            return
        if getattr(widget, "head", None):  # a section
            widget.head.focus_set()
            return
        bar = self.bar = tk.Frame(widget.master, bg=ACCENT, width=round(3 * self.k))
        self.pointed = widget.winfo_children()[0].winfo_children()[0].winfo_children()[0]
        bar.place(in_=widget, x=-round(10 * self.k), rely=0.15, relheight=0.7)  # in the edge of the card, beside the words
        self.pointed.configure(foreground=ACCENT)
        self.timer = self.root.after(3000, self.unpoint)

    def unpoint(self):
        if self.timer:  # a timer that is left behind can call something else
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.bar and self.bar.winfo_exists():
            self.bar.destroy()
            self.pointed.configure(foreground="")
