"""Tray icon and global hotkeys. Both need a Windows message loop, so they share one thread."""
import ctypes
from ctypes import wintypes

from .paths import NAME

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32")
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
WINDOW = NAME + "Tray"
ICON_EVENT, SHOW_EVENT, QUIT_EVENT, KEYS_EVENT, WM_HOTKEY = 0x8001, 0x8002, 0x8003, 0x8004, 0x0312


class _Class(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("proc", WNDPROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("instance", wintypes.HINSTANCE), ("icon", wintypes.HICON),
                ("cursor", wintypes.HANDLE), ("brush", wintypes.HBRUSH), ("menu", wintypes.LPCWSTR), ("name", wintypes.LPCWSTR)]


class _Icon(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("hwnd", wintypes.HWND), ("id", wintypes.UINT), ("flags", wintypes.UINT), ("message", wintypes.UINT), ("icon", wintypes.HICON),
                ("tip", wintypes.WCHAR * 128), ("state", wintypes.DWORD), ("mask", wintypes.DWORD), ("info", wintypes.WCHAR * 256), ("version", wintypes.UINT),
                ("title", wintypes.WCHAR * 64), ("info_flags", wintypes.DWORD), ("guid", ctypes.c_byte * 16), ("balloon", wintypes.HICON)]


user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD] + [ctypes.c_int] * 4 + [wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]
user32.LoadImageW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_Icon)]


def show_running_app():
    """Asks the copy that is already running to show its window."""
    hwnd = user32.FindWindowW(WINDOW, None)
    if hwnd:
        user32.AllowSetForegroundWindow(-1)
        user32.PostMessageW(hwnd, SHOW_EVENT, 0, 0)
    return bool(hwnd)


def quit_running_app():
    hwnd = user32.FindWindowW(WINDOW, None)
    if hwnd:
        user32.PostMessageW(hwnd, QUIT_EVENT, 0, 0)


def look(item):
    """How Windows draws this item of the menu."""
    if not item:
        return 0x0800
    ticked, usable = (*item[2:], None, None)[:2]
    return (8 if ticked and ticked() else 0) | (1 if usable and not usable() else 0)


class Tray:
    def __init__(self, icon_path, call, show, quit_app, menu, keys, on_keys):
        """call(fn) runs fn on the main (Qt) thread. menu: [(text, fn)], or (text, fn, ticked, usable) with functions that tell how it is right now; None is a line.

        keys: [(modifiers, key code, fn)]. on_keys(keys, taken) tells which numbers in that list another program already has."""
        self.quit_app = quit_app
        self.icon_path, self.call, self.show, self.menu, self.keys, self.on_keys = str(icon_path), call, show, menu, keys, on_keys
        self.active, self.hwnd = [], None
        self.icon = None
        self.ready = False

    def run(self):
        self.proc = WNDPROC(self._message)  # keep a reference, Windows calls it later
        cls = _Class(proc=self.proc, name=WINDOW)
        user32.RegisterClassW(ctypes.byref(cls))
        hwnd = self.hwnd = user32.CreateWindowExW(0, WINDOW, WINDOW, 0, 0, 0, 0, 0, None, None, None, None)
        self.restarted = user32.RegisterWindowMessageW("TaskbarCreated")
        self.icon = _Icon(size=ctypes.sizeof(_Icon), hwnd=hwnd, id=1, flags=1 | 2 | 4, message=ICON_EVENT, tip="CS2 Chat Translator",
                          icon=user32.LoadImageW(None, self.icon_path, 1, 16, 16, 0x10))
        self.ready = bool(shell32.Shell_NotifyIconW(0, ctypes.byref(self.icon)))
        self._register(hwnd)
        m = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            user32.DispatchMessageW(ctypes.byref(m))

    def set_keys(self, keys):
        """From any thread. Windows wants the change itself made by the thread that owns the shortcuts."""
        self.keys = keys
        if self.hwnd:
            user32.PostMessageW(self.hwnd, KEYS_EVENT, 0, 0)

    def _register(self, hwnd):
        for i in range(len(self.active)):
            user32.UnregisterHotKey(hwnd, i)
        keys = self.active = self.keys
        taken = [i for i, (mods, code, _) in enumerate(keys) if not user32.RegisterHotKey(hwnd, i, mods | 0x4000, code)]  # 0x4000: no repeat
        self.call(lambda: self.on_keys(keys, taken))

    def _message(self, hwnd, message, w, l):
        if message == SHOW_EVENT or (message == ICON_EVENT and l == 0x0202):  # left click
            self.call(self.show)
        elif message == WM_HOTKEY and w < len(self.active):
            self.call(self.active[w][2])
        elif message == KEYS_EVENT:
            self._register(hwnd)
        elif message == QUIT_EVENT:
            self.call(self.quit_app)
        elif message == ICON_EVENT and l == 0x0205:  # right click
            self._popup(hwnd)
        elif message == self.__dict__.get("restarted"):  # Explorer restarted and lost our icon
            shell32.Shell_NotifyIconW(0, ctypes.byref(self.icon))
        else:
            return user32.DefWindowProcW(hwnd, message, w, l)
        return 0

    def _popup(self, hwnd):
        menu = user32.CreatePopupMenu()
        items = self.menu
        for i, item in enumerate(items, 1):
            user32.AppendMenuW(menu, look(item), i, item[0] if item else None)
        at = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(at))
        user32.SetForegroundWindow(hwnd)
        chosen = user32.TrackPopupMenu(menu, 0x0100 | 0x0002, at.x, at.y, 0, hwnd, None)  # return the choice
        user32.DestroyMenu(menu)
        if chosen:
            self.call(items[chosen - 1][1])

    def balloon(self, title, text):
        if self.ready:
            note = _Icon.from_buffer_copy(self.icon)
            note.flags, note.title, note.info = 0x10, title, text
            shell32.Shell_NotifyIconW(1, ctypes.byref(note))

    def remove(self):
        self.set_keys([])
        if self.ready:
            shell32.Shell_NotifyIconW(2, ctypes.byref(self.icon))
            self.ready = False
