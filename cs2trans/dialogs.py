"""Dark-themed modal dialogs matching the app window, drop-in compatible with tkinter.messagebox."""
import tkinter as tk
from tkinter import messagebox as _native, ttk

from .lang import t
from .widgets import ACCENT, BACK, BAD, CARD, FONT, ICONS, INFO, LINE, MUTED, TEXT, dark_title

_ICONS = {
    "question": ("\ue897", ACCENT),
    "info": ("\ue946", INFO),
    "warning": ("\ue7ba", ACCENT),
    "error": ("\ue783", BAD),
}
_current = None


def _show(kind, native, title, message, buttons, default_index, cancel_value, parent=None):
    global _current
    owner = parent or tk._default_root
    if not owner or not hasattr(owner, "k"):
        return getattr(_native, native)(title, message, parent=parent)
    k = owner.k
    glyph, color = _ICONS[kind]
    win = tk.Toplevel(owner, bg=BACK)
    win.withdraw()
    win.title(title)
    win.resizable(False, False)

    body = tk.Frame(win, bg=BACK, padx=round(22 * k), pady=round(20 * k))
    body.pack(fill="both", expand=True)
    tk.Frame(body, bg=BACK, width=round(380 * k), height=0).pack()

    parts = [p for p in str(message).split("\n\n") if p.strip()] or [""]
    head = tk.Frame(body, bg=BACK)
    head.pack(fill="x")
    tk.Label(head, text=glyph, bg=BACK, fg=color, font=(ICONS, 16)).pack(side="left", anchor="n", padx=(0, round(14 * k)), pady=(round(1 * k), 0))
    lead_font = (FONT, 11, "bold") if len(parts) > 1 else (FONT, 10)
    tk.Label(head, text=parts[0], bg=BACK, fg=TEXT, font=lead_font, wraplength=round(400 * k), justify="left").pack(side="left", anchor="w", fill="x", expand=True)

    if len(parts) > 1:
        details = tk.Frame(body, bg=BACK)
        details.pack(fill="x", pady=(round(12 * k), 0))
        for i, para in enumerate(parts[1:]):
            lines = [line.strip() for line in para.splitlines() if line.strip()]
            pad_top = 0 if i == 0 else round(10 * k)
            if lines and all(line.startswith("\u2022 ") for line in lines):
                card = ttk.Frame(details, style="Card.TFrame", padding=(round(14 * k), round(10 * k)))
                card.pack(fill="x", pady=(pad_top, 0))
                for idx, line in enumerate(lines):
                    row = ttk.Frame(card, style="In.TFrame")
                    row.pack(fill="x", pady=(0 if idx == 0 else round(6 * k), 0))
                    tk.Label(row, text="\u2022", bg=CARD, fg=ACCENT, font=(FONT, 10, "bold")).pack(side="left", anchor="n", padx=(0, round(8 * k)))
                    tk.Label(row, text=line[2:], bg=CARD, fg=TEXT, font=(FONT, 10), justify="left", wraplength=round(385 * k)).pack(side="left", anchor="w", fill="x", expand=True)
            else:
                tk.Label(details, text=para, bg=BACK, fg=MUTED, font=(FONT, 9), justify="left", wraplength=round(430 * k)).pack(anchor="w", pady=(0 if i == 0 else round(8 * k), 0))

    tk.Frame(win, bg=LINE, height=1).pack(fill="x")
    foot = tk.Frame(win, bg=CARD, padx=round(20 * k), pady=round(12 * k))
    foot.pack(fill="x")
    bar = tk.Frame(foot, bg=CARD)
    bar.pack(side="right")

    result = [cancel_value]

    def choose(value):
        result[0] = value
        win.destroy()

    widgets = []
    for idx, (label, value, accent) in enumerate(buttons):
        b = ttk.Button(bar, text=label, style="Accent.TButton" if accent else "TButton", width=10, command=lambda v=value: choose(v))
        b.pack(side="left", padx=(0 if idx == 0 else round(8 * k), 0))
        widgets.append(b)

    win.protocol("WM_DELETE_WINDOW", lambda: choose(cancel_value))
    win.bind("<Escape>", lambda _: choose(cancel_value))

    win.default_button = widgets[default_index]

    def on_enter(_):
        w = win.focus_get() or win.focus_lastfor()
        (w if w in widgets else widgets[default_index]).invoke()

    win.bind("<Return>", on_enter)
    if len(widgets) == 2:
        win.bind("<Left>", lambda _: widgets[0].focus_set())
        win.bind("<Right>", lambda _: widgets[1].focus_set())

    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    if owner.state() == "normal" and owner.winfo_ismapped():
        win.transient(owner)
        x = owner.winfo_rootx() + (owner.winfo_width() - w) // 2
        y = owner.winfo_rooty() + (owner.winfo_height() - h) // 2
    else:
        win.attributes("-topmost", True)
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
    left, top = win.winfo_vrootx(), win.winfo_vrooty()
    x = max(left, min(x, left + win.winfo_vrootwidth() - w))
    y = max(top, min(y, top + win.winfo_vrootheight() - h))
    win.geometry(f"+{x}+{y}")
    dark_title(win)
    win.deiconify()
    win.lift()
    try:
        win.grab_set()
    except tk.TclError:
        pass
    widgets[default_index].focus_set()
    widgets[default_index].focus_force()
    win.after_idle(lambda: win.winfo_exists() and widgets[default_index].focus_set())

    prev = _current
    _current = win
    try:
        win.wait_window()
    finally:
        _current = prev
    return result[0]


def askyesno(title, message, default="yes", parent=None, yes=None, no=None):
    return _show("question", "askyesno", title, message, [(yes or t("Yes"), True, default != "no"), (no or t("No"), False, False)], 1 if default == "no" else 0, False, parent)


def askokcancel(title, message, default="ok", parent=None):
    return _show("question", "askokcancel", title, message, [(t("OK"), True, True), (t("Cancel"), False, False)], 1 if default == "cancel" else 0, False, parent)


def showinfo(title, message, parent=None):
    return _show("info", "showinfo", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)


def showwarning(title, message, parent=None):
    return _show("warning", "showwarning", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)


def showerror(title, message, parent=None):
    return _show("error", "showerror", title, message, [(t("OK"), "ok", True)], 0, "ok", parent)
