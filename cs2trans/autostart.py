"""Starting together with CS2. A tiny watcher starts with Windows, waits for cs2.exe, then opens the app in the tray.

The game's launch options and files are not touched. Turning the setting off removes the entry, and the watcher then exits.
"""
import ctypes
import os
import subprocess
import time
import winreg
from ctypes import wintypes

from .paths import NAME, START

RUN_KEY, VALUE = r"Software\Microsoft\Windows\CurrentVersion\Run", NAME
STOP = NAME + "Stop"  # event that ends the watcher at once
WATCHER = NAME + "Watcher"  # held while the watcher runs
k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class _Process(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t), ("module", wintypes.DWORD),
                ("threads", wintypes.DWORD), ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD), ("exe", wintypes.WCHAR * 260)]


k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
k32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
k32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
k32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
for _f in (k32.CreateMutexW, k32.OpenMutexW, k32.CreateEventW, k32.OpenEventW):
    _f.restype = wintypes.HANDLE
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.SetEvent.argtypes = [wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
for _f in (k32.Process32FirstW, k32.Process32NextW):
    _f.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Process)]


INVALID_HANDLE = wintypes.HANDLE(-1).value


def game_running(name="cs2.exe"):
    """Looks at the list of running programs only; the game itself is never opened."""
    snapshot = k32.CreateToolhelp32Snapshot(2, 0)
    if not snapshot or snapshot == INVALID_HANDLE:
        return False
    entry = _Process(size=ctypes.sizeof(_Process))
    try:
        more = k32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            if entry.exe.lower() == name:
                return True
            more = k32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snapshot)
    return False


def _command():
    return " ".join(f'"{part}"' for part in START) + " --wait"


def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, VALUE)[0] == _command()
    except OSError:
        return False


def set_enabled(on):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        if on:
            winreg.SetValueEx(k, VALUE, 0, winreg.REG_SZ, _command())
        else:
            try:
                winreg.DeleteValue(k, VALUE)
            except FileNotFoundError:
                pass
    if on:
        launch("--wait")


def launch(*args):
    subprocess.Popen([*START, *args], creationflags=0x00000208, close_fds=True,  # detached, own group
                     env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})


def watch(start=lambda: launch("--with-game"), pause=3):
    """Starts the app each time CS2 starts, until the setting is turned off."""
    mutex = k32.CreateMutexW(None, False, WATCHER)
    if ctypes.get_last_error() == 183:
        return
    stop = k32.CreateEventW(None, True, False, STOP)
    before = False
    while enabled():
        now = game_running()
        if now and not before:
            start()
        before = now
        if k32.WaitForSingleObject(stop, int(pause * 1000)) == 0:
            break
    k32.CloseHandle(stop)
    k32.CloseHandle(mutex)


def _exists(mutex):
    handle = k32.OpenMutexW(0x00100000, False, mutex)
    if handle:
        k32.CloseHandle(handle)
    return bool(handle)


def ensure_watcher():
    """When the app opens: the watcher may have been stopped by Quit."""
    if enabled() and not _exists(WATCHER):
        launch("--wait")


def stop_watcher():
    """Until the app or Windows starts again. The setting stays on."""
    stop = k32.OpenEventW(2, False, STOP)
    if stop:
        k32.SetEvent(stop)
        k32.CloseHandle(stop)


def stop_all(seconds=10):
    """For the installer: closes the app and the watcher so their files can be replaced. True if both are gone."""
    from .tray import quit_running_app
    stop_watcher()
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not _exists(NAME) and not _exists(WATCHER):
            return True
        quit_running_app()  # again each time: the app may still have been starting
        time.sleep(0.2)
    return False
