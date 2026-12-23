"""The update button of the portable version, from the click to the new version running. Uses a copy in a temporary folder, never your own app.

    .venv\\Scripts\\python.exe tools\\try_update.py 1.3 1.4

Both zip files have to be in dist, and the new one must have --replace (1.4 or later). A stand-in for GitHub on this PC offers the new version. The app that is clicked
runs from source, with the folder of the old packed version as its own; everything after the download is done by the real, packed new version.
"""
import ctypes
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = "CS2 Chat Translator Portable"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ["CS2T_TEST"] = "Click"  # names of its own, so a running copy is left alone
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenMutexW.restype = w.HANDLE


def running():
    handle = k32.OpenMutexW(0x00100000, False, "CS2ChatTranslatorClick")
    if handle:
        k32.CloseHandle(w.HANDLE(handle))
    return bool(handle)


def until(true, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if true():
            return True
        time.sleep(0.1)
    return False


def click(folder, new, version):
    """The app that is clicked, in a process of its own."""
    from unittest import mock
    import cs2trans.app as A
    import cs2trans.tray as tray
    from cs2trans import update
    data = new.read_bytes()

    class GitHub(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            url = f"http://127.0.0.1:{self.server.server_port}/{new.name}"
            body = data if self.path.endswith(".zip") else json.dumps({"tag_name": "v" + version, "html_url": "", "assets": [
                {"name": new.name, "digest": "sha256:" + hashlib.sha256(data).hexdigest(), "size": len(data), "browser_download_url": url}]}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    A.SETTINGS_FILE, A.UNKNOWN_FILE, A.SHARE_FILE = (folder / "data" / n for n in ("settings.json", "unknown.csv", "waiting.json"))
    A.INSTALLED, A.Translator = True, mock.Mock(side_effect=RuntimeError("not needed"))
    A.autostart.game_running = lambda *a: False  # otherwise it asks first, while you play
    A.obs.installed = lambda: False
    tray.shell32 = type("Fake", (), {"Shell_NotifyIconW": lambda self, *a: 1})()
    update.API, update.PORTABLE, update.PROGRAM, update.__version__ = f"http://127.0.0.1:{server.server_port}", True, folder, "0.1"
    mutex = k32.CreateMutexW(None, False, "CS2ChatTranslatorClick")
    app = A.App(folder / "chat.log")
    app.window.go("Settings")
    app.check_now()

    def press():
        if app.new_version and version in app.window.check_button["text"]:
            print("the button says:", app.window.check_button["text"], flush=True)
            app.window.check_button.invoke()
        else:
            app.root.after(100, press)
    app.root.after(100, press)
    app.root.mainloop()
    print("closed by the new version", flush=True)
    del mutex


def main(old, version):
    top = Path(tempfile.mkdtemp(prefix="cs2trans-try-"))
    shutil.unpack_archive(ROOT / "dist" / f"CS2-Chat-Translator-Portable-{old}.zip", top)
    folder = top / TOP
    (folder / "data").mkdir()
    (folder / "data" / "settings.json").write_text('{"seconds": 17, "share_asked": true, "guide_done": true, "app_language": "en"}')
    (folder / "chat.log").write_text("")
    exe, new = folder / "CS2 Chat Translator.exe", ROOT / "dist" / f"CS2-Chat-Translator-Portable-{version}.zip"
    before = hashlib.sha256(exe.read_bytes()).digest()
    began = time.time()
    try:
        subprocess.run([sys.executable, __file__, "--click", str(folder), str(new), version], timeout=60, check=True)
        changed = until(lambda: exe.exists() and hashlib.sha256(exe.read_bytes()).digest() != before, 30)
        again = until(running, 20)
        print("replaced:", changed, "| running again:", again, f"| {time.time() - began:.0f} s after the start of the test")
        tidy = until(lambda: not list(folder.glob("cs2trans-update-*")), 30)
        print("cleaned up:", tidy)
        kept = '"seconds": 17' in (folder / "data" / "settings.json").read_text()
        print("settings kept:", kept)
        return not (changed and again and tidy and kept)
    finally:
        subprocess.run([str(exe), "--quit"], timeout=30)
        until(lambda: not running(), 10)
        time.sleep(1)
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1] == "--click":
        click(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        sys.exit(main(*sys.argv[1:3]))
