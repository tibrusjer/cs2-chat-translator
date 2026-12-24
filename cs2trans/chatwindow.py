"""The chat in a normal window of its own, for a second screen. Off until the user switches it on."""
import re
import tkinter as tk
from tkinter import ttk

from . import rude
from .history import chat_text
from .lang import name as language_name, t
from .overlay import screen_at
from .style import TEAMS
from .widgets import BACK, MUTED, dark_title


class ChatWindow:
    LINES = 1500  # more than this, and the oldest half goes

    def __init__(self, root, settings, entries, moved, closed):
        """entries(): everything so far, oldest first. moved() saves the settings; closed() is for the X of the window."""
        self.settings, self.entries, self.moved, self.closed, self.timer = settings, entries, moved, closed, None
        self.win = tk.Toplevel(root, bg=BACK)
        self.win.withdraw()
        self.win.protocol("WM_DELETE_WINDOW", closed)
        frame = ttk.Frame(self.win, padding=round(8 * root.k))
        frame.pack(fill="both", expand=True)
        self.view = chat_text(frame, root.k)
        self.view.tag_configure("empty", foreground=MUTED)
        for channel, color in TEAMS.items():
            self.view.tag_configure("team" + channel, foreground=color)
        self.win.minsize(round(260 * root.k), round(160 * root.k))
        self.win.geometry(self._place())
        self.apply()
        dark_title(self.win)
        self.win.deiconify()
        self.win.bind("<Configure>", self._moved)

    def _place(self):
        """Where it was the last time, if that is still on a screen. The first time: on another screen than the game's, if there is one."""
        saved = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", str(self.settings["chat_place"]))
        if saved:
            w, h, x, y = map(int, saved.groups())
            left, top, right, bottom = screen_at(x + w // 2, y + 10)
            if left <= x + w // 2 < right and top <= y + 10 < bottom:
                return saved[0]
        wide, high, k = self.win.winfo_screenwidth(), self.win.winfo_screenheight(), self.win._root().k
        screens = [screen_at(x, y) for x, y in ((wide + 1, high // 2), (-2, high // 2), (wide // 2, -2), (wide // 2, high + 1))]
        left, top, right, bottom = next((s for s in screens if s[:2] != (0, 0)), (0, 0, wide, high))
        w, h = round(460 * k), round(560 * k)
        return f"{w}x{h}+{left + (right - left - w) // 2}+{top + (bottom - top - h) // 2}"

    def _moved(self, event):
        if event.widget is self.win and self.win.state() == "normal":
            if self.timer:
                self.win.after_cancel(self.timer)
            self.timer = self.win.after(500, self._save)

    def _save(self):
        self.timer = None
        if self.settings["chat_place"] != self.win.geometry():
            self.settings["chat_place"] = self.win.geometry()
            self.moved()

    def apply(self):
        """Also after the look of the overlay or the language of the app was changed: the letters are as large as in the overlay."""
        font, size = self.settings["style"]["font"], self.settings["style"]["size"]
        self.win.title(t("CS2 chat"))
        self.view.configure(font=(font, size))
        for tag, points, *bold in (("head", max(8, round(size * 0.72))), ("small", max(8, round(size * 0.72))), ("name", max(8, round(size * 0.72)), "bold")):
            self.view.tag_configure(tag, font=(font, points, *bold))
        self.refresh()

    def refresh(self):
        entries = self.entries()
        self.view["state"] = "normal"
        self.view.delete("1.0", "end")
        self.view["state"] = "disabled"
        self.empty = not entries
        if self.empty:
            self._write([(t("No chat yet. Messages show up here as soon as someone writes in the game."), "empty")])
        for entry in entries:
            self._add(entry)
        self.view.yview_moveto(0)

    def _write(self, parts):
        self.view["state"] = "normal"
        self.view.insert("1.0", *[x for text, *tags in parts for x in (text, tuple(tags))])
        self.view["state"] = "disabled"

    def _add(self, entry):
        msg = entry["msg"]
        name, text, result = rude.clean(self.settings["filter"], msg.name, msg.text, entry["result"], entry["language"], entry["target"])
        self._write([(f"{entry['time']}  ", "head"), (name, "head", "name", "team" + msg.channel), (f"   {language_name(entry['language']) or '' if result else ''}\n", "head"),
                     ((result or text) + "\n",), *([(text + "\n", "small")] if result else [])])

    def added(self, entry):
        """The newest is at the top. Someone who is reading further down is not moved."""
        if self.empty:
            self.refresh()
            return
        at_top = self.view.yview()[0] <= 0
        self._add(entry)
        if int(self.view.index("end").split(".")[0]) > self.LINES:
            self.view["state"] = "normal"
            self.view.delete(f"{self.LINES // 2}.0", "end")
            self.view["state"] = "disabled"
        if at_top:
            self.view.yview_moveto(0)

    def close(self):
        if self.timer:
            self.win.after_cancel(self.timer)
            self._save()
        self.win.destroy()
