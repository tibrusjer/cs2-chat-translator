"""Transparent, click-through, always-on-top window. A normal Windows window: nothing is injected into CS2."""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes

from .lang import t
from .style import draw, samples, voice_samples

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
GWL_EXSTYLE = -20
TRANSPARENT, TOOLWINDOW, LAYERED, NOACTIVATE = 0x20, 0x80, 0x80000, 0x08000000


class _Monitor(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("all", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


user32.MonitorFromPoint.argtypes, user32.MonitorFromPoint.restype = [wintypes.POINT, wintypes.DWORD], wintypes.HANDLE
user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Monitor)]


def screen_at(x, y):
    """(left, top, right, bottom) of the monitor at this point, or the nearest one."""
    info = _Monitor(size=ctypes.sizeof(_Monitor))
    user32.GetMonitorInfoW(user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2), ctypes.byref(info))
    return info.all.left, info.all.top, info.all.right, info.all.bottom


def place(win, voice):
    """Where a box is before it has been moved: at the left side, and the one for voice chat right above the middle of the screen's right side."""
    w, h = win.winfo_screenwidth(), win.winfo_screenheight()
    return {"x": int(w * 0.66) if voice else 20, "right": w - 20 if voice else 0, "bottom": int(h * 0.6), "top": 0, "grow_down": False}


class VoiceSettings:
    """The settings as the box for voice chat sees them: its own place and look, everything else shared."""
    OWN = {"style": "voice_style"}

    def __init__(self, settings):
        self.settings = settings

    def __getitem__(self, key):
        place = self.settings["voice_place"]
        return place[key] if key in place else self.settings[self.OWN.get(key, key)]

    def update(self, **place):
        self.settings["voice_place"].update(place)


def only_gathering(settings):
    """The user wants nothing on screen: the chat is only collected for training. Counts only while they agree to that."""
    return bool(settings["on"] and settings["train"] and settings["gather_only"])


def silent(settings):
    """Nothing is translated or shown: the app is switched off, or it only gathers."""
    return not settings["on"] or only_gathering(settings)


class Overlay:
    def __init__(self, root, settings, on_moved, voice=False):
        self.settings, self.on_moved, self.voice = settings, on_moved, voice
        self.partner = None  # the box for voice chat, while it has one of its own; both are moved together
        self.items = []  # [expires, frame, player, how to draw it]
        self.timer = None
        self.visible, self.moving = True, False
        self.flash = 0  # until then it shows even when switched off, to say so
        self.win = tk.Toplevel(root, padx=10, pady=6)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.body = tk.Frame(self.win)
        self.body.pack(anchor="w")
        self.bar = tk.Frame(self.win, bg="#2d5d3a")
        self.hint = tk.Label(self.bar, bg="#2d5d3a", fg="white", font=("Segoe UI", 12, "bold"), padx=12, pady=10)
        self.done = tk.Label(self.bar, bg="#f5a524", fg="#17120a", font=("Segoe UI", 12, "bold"), padx=16, pady=4, cursor="hand2")
        self.done.pack(side="right", padx=10, pady=8)
        self.hint.pack(side="left")
        self.done.bind("<ButtonRelease-1>", lambda _: self.moving and self.finish())
        self.finish = self.toggle_move  # the box for voice chat asks the other one, so that both are done
        self.start = None
        for event, do in (("<ButtonPress-1>", self._grab), ("<B1-Motion>", self._drag), ("<ButtonRelease-1>", self._drop)):
            self.win.bind(event, do)  # anywhere on the box
        self.win.update_idletasks()
        self.hwnd = int(self.win.wm_frame(), 16)
        self.apply()

    def _click_through(self, on):
        style = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE) | LAYERED | TOOLWINDOW | NOACTIVATE
        style = style | TRANSPARENT if on else style & ~TRANSPARENT
        user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE, style)

    def apply(self):
        """Takes over changed settings, also for messages already on screen."""
        style = self.settings["style"]
        self.win.attributes("-alpha", max(30, style["opacity"]) / 100)
        self.win["bg"] = self.body["bg"] = style["back_color"]
        moving = self.moving
        if moving:
            self._toggle_move()
        self.body.pack_configure(anchor=self._side())
        for item in self.items:
            item[1].destroy()
            item[1] = item[3]()
            item[1].pack(anchor=self._side(), pady=1)
        self._layout()
        if moving:
            self._toggle_move()  # again, in the new style

    def _side(self):
        return "e" if self.settings["style"]["align"] == "right" else "w"

    def add(self, msg, translation, language=None, player=None):
        """player: the real name, when the filter changed the one that is shown."""
        self._show(lambda: draw(self.body, self.settings["style"], msg, translation, language, self._width()), self.settings["seconds"], player or msg.name)

    def _width(self):
        """Longest line: about a third of the screen the overlay is on."""
        left, _, right, _ = screen_at(self.settings["x"], self.settings["bottom"] - 1)
        return int((right - left) * 0.32)

    def notice(self, text, detail="", seconds=6):
        """A message from the app itself."""
        def make():
            style = self.settings["style"]
            frame = tk.Frame(self.body, bg=style["back_color"])
            for words, color, size in ((text, "#8fe388", style["size"]), (detail, style["detail_color"], max(8, round(style["size"] * 0.72)))):
                if words:
                    tk.Label(frame, text=words, bg=style["back_color"], fg=color, font=(style["font"], size), justify=style["align"],
                             wraplength=int(self._width() * 1.25)).pack(anchor=self._side())
            return frame
        self._show(make, seconds, None)

    def drop(self, player):
        """Takes a muted player's messages off the screen."""
        for item in [i for i in self.items if i[2] == player]:
            item[1].destroy()
            self.items.remove(item)
        self._layout()

    def _show(self, make, seconds, player):
        if silent(self.settings):
            return
        frame = make()
        frame.pack(anchor=self._side(), pady=1)
        self.items.append([time.monotonic() + seconds, frame, player, make])
        while len(self.items) > self.settings["max_lines"]:
            self.items.pop(0)[1].destroy()
        self._layout()
        if not self.timer:
            self.timer = self.win.after(250, self._tick)

    def _layout(self):
        """One corner stays put: the left or right one on the aligned side, at the bottom, or at the top when it is in the upper half of a screen."""
        if self.start:
            return  # being dragged right now
        if not self.moving and not (self.items and (self.visible or time.monotonic() < self.flash)):
            self.win.withdraw()
            return
        self.win.update_idletasks()
        s, bar = self.settings, self.bar.winfo_reqheight() if self.moving else 0
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight() - bar
        right = s["right"] or s["x"] + int(self.win.winfo_screenwidth() * 0.34)
        x = right - w if self._side() == "e" else s["x"]
        y = s["top"] if s["grow_down"] else s["bottom"] - h
        left, top, end, floor = screen_at(right - 1 if self._side() == "e" else s["x"], s["top"] if s["grow_down"] else s["bottom"] - 1)
        x, y = max(left, min(x, end - w)), max(top, min(y, floor - h))  # also when a monitor is gone or has another size
        self.win.geometry(f"{w}x{h + bar}+{x}+{y - (0 if s['grow_down'] else bar)}")
        self.win.deiconify()
        self._click_through(not self.moving)  # Tk resets window styles, so set them on every show
        user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)  # topmost; no size/move/activate

    def _tick(self):
        self.timer = None
        now = time.monotonic()
        expired = [i for i in self.items if i[0] <= now]
        if expired:
            self.items = [i for i in self.items if i[0] > now]
            for _, frame, *_ in expired:
                frame.destroy()
            self._layout()
        if self.items:
            self.timer = self.win.after(250, self._tick)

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
            item[1].destroy()
        self.items = []
        self._layout()

    def examples(self):
        return voice_samples() if self.voice else samples() + ([] if self.partner else voice_samples())

    def toggle_move(self):
        self._toggle_move()
        if self.partner and self.partner.moving != self.moving:
            self.partner._toggle_move()

    def _toggle_move(self):
        """While moving, example messages show where the chat will be."""
        self.moving = not self.moving
        if self.moving:
            self.done["text"] = t("Done")
            keys = self.settings["hotkeys"]["move"]
            self.hint["text"] = t("Drag this box to where you want the chat, then click Done or press {keys}", keys=keys) if keys else t("Drag this box to where you want the chat")
            self.body.pack_forget()
            self.example = tk.Frame(self.win, bg=self.settings["style"]["back_color"])
            for sample in self.examples():
                draw(self.example, self.settings["style"], *sample, self._width()).pack(anchor=self._side(), pady=1)
            self._place_bar()
        else:
            self.bar.pack_forget()
            self.example.destroy()
            self.body.pack(anchor=self._side())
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
        self.toggle_move()  # shows where it is now

    def _place_bar(self):
        self.example.pack_forget()
        self.bar.pack(fill="x", side="bottom" if self.settings["grow_down"] else "top")
        self.example.pack(anchor=self._side())

    def _grab(self, e):
        self.start = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y()) if self.moving and e.widget is not self.done else None

    def _drag(self, e):
        if self.start and self.moving:
            self.win.geometry(f"+{e.x_root - self.start[0]}+{e.y_root - self.start[1]}")

    def _drop(self, e):
        if not self.start or not self.moving:
            return
        x, y = e.x_root - self.start[0], e.y_root - self.start[1]
        self.start = None
        s, bar = self.settings, self.bar.winfo_reqheight()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight() - bar
        y += 0 if s["grow_down"] else bar  # where the messages are, without the bar
        _, top, _, floor = screen_at(x + w // 2, y + h // 2)
        s.update(x=x, right=x + w, top=y, bottom=y + h, grow_down=y + h / 2 < (top + floor) / 2)
        self._place_bar()
        self._layout()
        self.on_moved()
