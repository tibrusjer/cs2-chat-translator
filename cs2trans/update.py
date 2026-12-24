"""Looks for a newer version on GitHub Releases, and installs it when the user asks for it.

Installed: the new installer does the work. Portable: the new version is unpacked in a folder of its own (NEW) and started from there with --replace. It
closes the old one, puts itself in its place and starts it. The "data" folder is not touched, and if anything fails the old version is put back."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import __version__
from .lang import t
from .paths import PORTABLE, PROGRAM

REPO_FILE = Path(__file__).with_name("update_repo.txt")  # "owner/name"; empty: no update check
API = "https://api.github.com"
EXE = "CS2 Chat Translator.exe"
NEW, OLD = "cs2trans-update-new", "cs2trans-update-old"  # folders next to the portable program


def repo():
    try:
        name = REPO_FILE.read_text("utf-8").strip()
    except OSError:
        return ""
    return name if re.fullmatch(r"[\w.-]+/[\w.-]+", name) else ""


def number(version):
    m = re.fullmatch(r"v?(\d+(?:\.\d+)*)", version.strip())
    parts = [int(p) for p in m[1].split(".")] if m else []
    while parts and not parts[-1]:
        parts.pop()  # 1.0 is the same as 1
    return parts


def _open(url):
    if not isinstance(url, str) or not url.startswith(("https://", "http://127.0.0.1:")):
        raise OSError(f"Refused non-HTTPS update URL: {url}")
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "CS2ChatTranslator", "Accept": "application/vnd.github+json" if url.startswith(API) else "*/*"}), timeout=20)


def try_again(error):
    """GitHub answers 60 questions an hour for each internet address. When that is why it refused: the time from when it answers again, like "18:55", else ""."""
    if not isinstance(error, urllib.error.HTTPError) or error.code not in (403, 429):
        return ""
    try:
        if error.headers.get("X-RateLimit-Remaining") == "0":
            return time.strftime("%H:%M", time.localtime(int(error.headers["X-RateLimit-Reset"]) + 60))  # the minute after
        return time.strftime("%H:%M", time.localtime(time.time() + int(error.headers["Retry-After"]) + 60))
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def check():
    """{version, url, sha256, size, page} of a newer release, or None."""
    if not repo():
        return None
    with _open(f"{API}/repos/{repo()}/releases/latest") as r:
        release = json.load(r)
    if number(release["tag_name"]) <= number(__version__):
        return None
    for asset in release["assets"]:
        digest = str(asset.get("digest") or "")
        if re.fullmatch(r"CS2-Chat-Translator-Portable-[\d.]+\.zip" if PORTABLE else r"CS2-Chat-Translator-Setup-[\d.]+\.exe", asset["name"]) and digest.startswith("sha256:"):
            return {"version": release["tag_name"].lstrip("v"), "name": asset["name"], "url": asset["browser_download_url"], "sha256": digest[7:], "size": asset["size"], "page": release["html_url"]}
    return None


def download(new, progress=lambda share: None):
    """The checked installer or zip file. Raises OSError if it is not exactly what the release lists."""
    folder = Path(tempfile.mkdtemp(prefix="cs2trans-update-"))
    name = new.get("name") or Path(new["url"].split("?", 1)[0]).name
    limit = max(int(new.get("size") or 0), 1) + (1 << 18)
    target, seen, digest = folder / name, 0, hashlib.sha256()
    with _open(new["url"]) as r, open(target, "wb") as f:
        while chunk := r.read(1 << 18):
            f.write(chunk)
            digest.update(chunk)
            seen += len(chunk)
            if seen > limit:
                break
            progress(seen / max(new["size"], 1))
    if digest.hexdigest() != new["sha256"]:
        shutil.rmtree(folder, ignore_errors=True)
        raise OSError(t("The downloaded file is damaged. Please try again."))
    return target


def _start(*command):
    subprocess.Popen(list(map(str, command)), creationflags=0x00000208, close_fds=True,
                     env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})  # the new version must not inherit the old one's set-up


def install(file):
    """Closes the app, replaces it and starts it again."""
    if PORTABLE:
        _start(unpack(file, PROGRAM) / EXE, "--replace", PROGRAM)
    else:
        _start(file, "/SILENT", "/NORESTART")


def unpack(file, program):
    """The folder with the new version, next to the old one. Raises OSError if it is not complete."""
    new = Path(program) / NEW
    shutil.rmtree(new, ignore_errors=True)
    try:
        with zipfile.ZipFile(file) as z:
            if any(".." in Path(n).parts or n.startswith(("/", "\\")) or ":" in n for n in z.namelist()):
                raise zipfile.BadZipFile("unsafe path")
            z.extractall(new)
    except zipfile.BadZipFile as e:
        raise OSError(t("The downloaded file is damaged. Please try again.")) from e
    finally:
        shutil.rmtree(Path(file).parent, ignore_errors=True)  # made by download()
    for exe in new.glob("*/" + EXE):
        if (exe.parent / "portable.txt").is_file() and (exe.parent / "_internal").is_dir():
            return exe.parent
    raise OSError(t("The downloaded file is damaged. Please try again."))


def _patiently(do, seconds=15):
    """Windows and virus scanners hold on to files for a moment after a program ends."""
    end = time.monotonic() + seconds
    while True:
        try:
            return do()
        except PermissionError:
            if time.monotonic() > end:
                raise
            time.sleep(0.3)


def swap(source, program, seconds=15):
    """Puts the parts of the new version in the place of the old ones. Raises OSError, with the old version back as it was."""
    source, program = Path(source), Path(program)
    old, moved, placed = program / OLD, [], []
    shutil.rmtree(old, ignore_errors=True)
    try:
        old.mkdir(exist_ok=True)
        for part in source.iterdir():
            if part.name in ("data", "models"):  # never part of a release; the user's own
                continue
            here = program / part.name
            if here.exists():
                _patiently(lambda: here.rename(old / part.name), seconds)
                moved.append(part.name)
            placed.append(here)
            shutil.copytree(part, here) if part.is_dir() else shutil.copy2(part, here)
    except OSError:
        for here in placed:
            shutil.rmtree(here, ignore_errors=True) if here.is_dir() else here.unlink(missing_ok=True)
        for name in moved:
            _patiently(lambda: (old / name).rename(program / name), seconds)
        raise


def replace(program):
    """--replace: this is the new version, running from the folder NEW."""
    import ctypes
    from . import autostart, lang
    lang.use()
    try:
        if not autostart.stop_all(30):
            raise OSError(t("The app did not close."))
        swap(Path(sys.executable).parent, program)
    except OSError as e:
        ctypes.windll.user32.MessageBoxW(None, str(e) + "\n\n" + t("You still have the version you had."), t("Update failed"), 0x30)
    _start(Path(program) / EXE)


def clean_up():
    """After an update: removes the unpacked new version and the old one."""
    if PORTABLE:
        for folder in (PROGRAM / NEW, PROGRAM / OLD):
            for _ in range(40):
                if not folder.exists():
                    break
                shutil.rmtree(folder, ignore_errors=True)
                time.sleep(0.5)
