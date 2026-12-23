"""Remembers errors on this PC, and fills in a problem report on GitHub when the user asks for it. Nothing is sent by itself.

Kept for an error: when, which kind, and where in the app's code. Not its text, because that can contain chat, names or the user's folders.
"""
import json
import os
import platform
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from urllib.parse import urlencode

from . import __version__
from .paths import INSTALLED, PORTABLE
from .update import repo

KEEP = 8
recent, _file, _lock = [], None, threading.Lock()  # newest last


def describe(error):
    """ "KeyError in app.work:571 < threading.run:1012", without the message of the error."""
    where, tb = [], error.__traceback__
    while tb:
        code = tb.tb_frame.f_code
        where.append(f"{Path(code.co_filename.replace(chr(92), '/')).stem}.{code.co_name}:{tb.tb_lineno}")
        tb = tb.tb_next
    number = f" {error.winerror or error.errno}" if isinstance(error, OSError) and (getattr(error, "winerror", None) or error.errno) else ""
    return f"{type(error).__name__}{number} in " + (" < ".join(reversed(where[-6:])) or "?")


def note(error):
    if error is None or isinstance(error, (KeyboardInterrupt, SystemExit)):
        return
    with _lock:
        what = describe(error)
        same = next((e for e in recent if e["what"] == what), None)
        if same:
            recent.remove(same)
        recent.append({"when": time.strftime("%Y-%m-%d %H:%M"), "version": __version__, "what": what, "times": (same or {}).get("times", 0) + 1})
        del recent[:-KEEP]
        if _file and (not same or recent[-1]["times"] % 50 == 0):  # an error that keeps coming back must not keep the disk busy
            try:
                _file.write_text(json.dumps(recent, indent=1), "utf-8")
            except OSError:
                pass


def watch(file):
    """Called once, when the app starts: from now on errors are remembered, also after a restart."""
    global _file
    _file = Path(file)
    try:
        saved = json.loads(_file.read_text("utf-8"))
        recent[:] = [{"when": str(e["when"]), "version": str(e["version"]), "what": str(e["what"]), "times": int(e["times"])} for e in saved][-KEEP:]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    before = sys.excepthook, threading.excepthook, tk.Tk.report_callback_exception
    sys.excepthook = lambda kind, e, tb: (note(e), before[0](kind, e, tb))
    threading.excepthook = lambda a: (note(a.exc_value), before[1](a))

    def in_window(root, kind, e, tb):
        note(e)
        if sys.stderr:  # there is none in the packed app
            before[2](root, kind, e, tb)
    tk.Tk.report_callback_exception = in_window


def details(settings, state=""):
    """What the user sees and sends: facts about the app and the PC, never who they are or what was said."""
    lines = [f"App: {__version__}, " + ("portable" if PORTABLE else "installed" if INSTALLED else "from source"),
             f"Windows: {platform.version()}, {os.cpu_count()} processor threads",
             f"App language: {settings['app_language'] or 'same as Windows'}, translates to: {settings['language']}",
             f"Overlay: {'on' if settings['overlay_on'] else 'off'}" if "overlay_on" in settings else "",
             f"State: {state}" if state else "", "", "Recent errors:" if recent else "Recent errors: none"]
    lines += [f"{e['when']} ({e['version']}) x{e['times']}: {e['what']}" for e in reversed(recent)]
    return "\n".join(x for i, x in enumerate(lines) if x or i == 5)


def link(text):
    """GitHub's form for problems (.github/ISSUE_TEMPLATE/problem.yml) with the details filled in."""
    return f"https://github.com/{repo()}/issues/new?" + urlencode({"template": "problem.yml", "details": text[:5000]})
