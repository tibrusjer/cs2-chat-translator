"""Runs every test, a few at a time, at the lowest priority and on a hidden desktop, so nothing covers your screen or takes your keyboard or clipboard.

    .venv\\Scripts\\python.exe tools\\run_tests.py            all of them
    .venv\\Scripts\\python.exe tools\\run_tests.py update lang  only these

test_hotkeys.py on its own presses real keys; here the key presses are imitated.
"""
import ctypes
import os
import re
import runpy
import subprocess
import sys
import tempfile
import time
import types
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AT_ONCE, LIMIT = 6, 110  # tests side by side (some load the model, 0.7 GB each); seconds for one test
k32, user32 = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32", use_last_error=True)


def one(name):
    """In the process of a single test."""
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x40)
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    clip = [""]  # not the user's clipboard
    import cs2trans.widgets as widgets
    import cs2trans.app as app_mod
    import cs2trans.window as win_mod
    import cs2trans.reply as reply_mod
    widgets.clipboard_set = app_mod.clipboard_set = win_mod.clipboard_set = reply_mod.clipboard_set = lambda text: clip.__setitem__(0, str(text))
    widgets.clipboard_get = app_mod.clipboard_get = lambda: clip[0]
    if name in ("hotkeys", "reply"):  # there is no notification area on a hidden desktop
        os.environ["CS2T_TEST"] = "Hidden" + name
        import cs2trans.tray as tray
        tray.shell32 = type("Fake", (), {"Shell_NotifyIconW": lambda self, *a: 1})()
    file = ROOT / "tests" / f"test_{name}.py"
    if name != "hotkeys":
        sys.argv = [str(file)]
        runpy.run_path(str(file), run_name="__main__")
        return
    trays, made = [], tray.Tray.__init__

    def init(self, *a, **k):
        made(self, *a, **k)
        trays.append(self)
    tray.Tray.__init__ = init

    def press(*codes):  # what Windows posts when a registered shortcut is pressed
        mods = (2 if 0x11 in codes else 0) | (1 if 0x12 in codes else 0)
        for n, (m, code, _) in enumerate(trays[-1].active):
            if (m, code) == (mods, codes[-1]):
                tray.user32.PostMessageW(trays[-1].hwnd, tray.WM_HOTKEY, n, 0)
    source = file.read_text("utf-8").replace("class Rules", "press = _press\nclass Rules", 1)
    module = sys.modules["__main__"] = types.ModuleType("__main__")  # unittest looks for the tests there
    module.__dict__.update(__file__=str(file), _press=press)
    sys.argv = [str(file)]
    exec(compile(source, str(file), "exec"), module.__dict__)


class _Startup(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("r", w.LPWSTR), ("desktop", w.LPWSTR), ("t", w.LPWSTR)] + [(n, w.DWORD) for n in "abcdefgh"] + \
               [("s", w.WORD), ("s2", w.WORD), ("p", ctypes.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]


class _Process(ctypes.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


def start(command, desktop):
    startup, process = _Startup(), _Process()
    startup.cb, startup.desktop = ctypes.sizeof(startup), desktop
    if not k32.CreateProcessW(None, ctypes.create_unicode_buffer(command), None, None, False, 0x08004000, None, str(ROOT), ctypes.byref(startup), ctypes.byref(process)):
        raise ctypes.WinError(ctypes.get_last_error())
    return process


def main(names):
    user32.CreateDesktopW.restype = w.HANDLE
    user32.CreateDesktopW.argtypes = [w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
    if not user32.CreateDesktopW("cs2trans_tests", None, None, 0, 0x10000000, None):
        raise ctypes.WinError(ctypes.get_last_error())
    folder, todo, running, failed = Path(tempfile.mkdtemp(prefix="cs2trans-tests-")), list(names), {}, []
    while todo or running:
        while todo and len(running) < AT_ONCE:
            name = todo.pop(0)
            log = folder / f"{name}.txt"
            running[name] = start(f'cmd /c ""{sys.executable}" "{__file__}" --one {name} > "{log}" 2>&1"', "cs2trans_tests"), time.monotonic(), log
        for name, (process, began, log) in list(running.items()):
            late = time.monotonic() - began > LIMIT
            if late:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            if late or k32.WaitForSingleObject(w.HANDLE(process.process), 0) == 0:
                text = log.read_text("utf-8", "replace") if log.exists() else ""
                result = re.findall(r"^(?:OK|FAILED).*$", text, re.M)
                ok = not late and bool(result) and result[-1].startswith("OK")
                print(f"{name:10} {'took too long' if late else result[-1] if result else 'did not finish'}", flush=True)
                if not ok:
                    failed.append(name)
                    print("    " + "\n    ".join(text.splitlines()[-25:]), flush=True)
                del running[name]
        time.sleep(0.2)
    print("All tests pass." if not failed else f"Failed: {', '.join(failed)}. Full output: {folder}")
    return bool(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:2] == ["--one"]:
        one(sys.argv[2])
    else:
        sys.exit(main(sys.argv[1:] or sorted(f.stem[5:] for f in (ROOT / "tests").glob("test_*.py"))))
