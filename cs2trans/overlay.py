"""Transparent, click-through, always-on-top window. A normal Windows window: nothing is injected into CS2."""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes

from .style import draw

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
GWL_EXSTYLE = -20
TRANSPARENT, TOOLWINDOW, LAYERED, NOACTIVATE = 0x20, 0x80, 0x80000, 0x08000000


class Overlay:
    def __init__(self, root, settings, on_moved):
        self.settings, self.on_moved = settings, on_moved
        self.items = []  # [expires, frame, player, how to draw it]
        self.visible, self.moving = True, False
        self.win = tk.Toplevel(root, padx=10, pady=6)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.body = tk.Frame(self.win)
        self.body.pack(anchor="w")
        self.hint = tk.Label(self.win, bg="#2d5d3a", fg="white", font=("Segoe UI", 12, "bold"), padx=12, pady=10)
        self.hint.bind("<ButtonPress-1>", self._grab)
        self.hint.bind("<B1-Motion>", self._drag)
        self.win.update_idletasks()
        self.hwnd = int(self.win.wm_frame(), 16)
        self.apply()
        self._tick()

    def _click_through(self, on):
        style = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE) | LAYERED | TOOLWINDOW | NOACTIVATE
        style = style | TRANSPARENT if on else style & ~TRANSPARENT
        user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE, style)

    def apply(self):
        """Takes over changed settings, also for messages already on screen."""
        style = self.settings["style"]
        self.win.attributes("-alpha", max(30, style["opacity"]) / 100)
        self.win["bg"] = self.body["bg"] = style["back_color"]
        self.body.pack_configure(anchor=self._side())
        for item in self.items:
            item[1].destroy()
            item[1] = item[3]()
            item[1].pack(anchor=self._side(), pady=1)
        self._layout()

    def _side(self):
        return "e" if self.settings["style"]["align"] == "right" else "w"

    def add(self, msg, translation, language=None):
        width = int(self.win.winfo_screenwidth() * 0.32)
        self._show(lambda: draw(self.body, self.settings["style"], msg, translation, language, width), self.settings["seconds"], msg.name)

    def notice(self, text, detail="", seconds=6):
        """A message from the app itself."""
        def make():
            style = self.settings["style"]
            frame = tk.Frame(self.body, bg=style["back_color"])
            for t, color, size in ((text, "#8fe388", style["size"]), (detail, style["detail_color"], max(8, round(style["size"] * 0.72)))):
                if t:
                    tk.Label(frame, text=t, bg=style["back_color"], fg=color, font=(style["font"], size), justify=style["align"],
                             wraplength=int(self.win.winfo_screenwidth() * 0.4)).pack(anchor=self._side())
            return frame
        self._show(make, seconds, None)

    def drop(self, player):
        """Takes a muted player's messages off the screen."""
        for item in [i for i in self.items if i[2] == player]:
            item[1].destroy()
            self.items.remove(item)
        self._layout()

    def _show(self, make, seconds, player):
        frame = make()
        frame.pack(anchor=self._side(), pady=1)
        self.items.append([time.monotonic() + seconds, frame, player, make])
        while len(self.items) > self.settings["max_lines"]:
            self.items.pop(0)[1].destroy()
        self._layout()

    def _layout(self):
        """The bottom corner on the aligned side stays put; the box grows upwards."""
        if not self.moving and not (self.visible and self.items):
            self.win.withdraw()
            return
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        x, bottom = self.settings["x"], self.settings["bottom"]
        if self._side() == "e":
            x = (self.settings["right"] or x + int(self.win.winfo_screenwidth() * 0.34)) - w
        self.win.geometry(f"{w}x{h}+{x}+{max(0, bottom - h)}")
        self.win.deiconify()
        self._click_through(not self.moving)  # Tk resets window styles, so set them on every show
        user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)  # topmost; no size/move/activate

    def _tick(self):
        now = time.monotonic()
        expired = [i for i in self.items if i[0] <= now]
        if expired:
            self.items = [i for i in self.items if i[0] > now]
            for _, frame, *_ in expired:
                frame.destroy()
            self._layout()
        self.win.after(250, self._tick)

    def toggle(self):
        self.visible = not self.visible
        self._layout()

    def toggle_move(self):
        self.moving = not self.moving
        if self.moving:
            keys = self.settings["hotkeys"]["move"]
            self.hint["text"] = "Drag me where you want the chat, then press " + (keys or "Move overlay in the app") + " to lock"
            self.hint.pack(fill="x")
        else:
            self.hint.pack_forget()
        self._layout()
        if not self.moving:
            self.on_moved()

    def _grab(self, e):
        self.start = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y())

    def _drag(self, e):
        x, y = e.x_root - self.start[0], e.y_root - self.start[1]
        self.win.geometry(f"+{x}+{y}")
        self.settings["x"], self.settings["bottom"] = x, y + self.win.winfo_height()
        self.settings["right"] = x + self.win.winfo_width()
