"""Looks for a newer version on GitHub Releases, and downloads its installer when the user asks for it."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from . import __version__
from .lang import t

REPO_FILE = Path(__file__).with_name("update_repo.txt")  # "owner/name"; empty: no update check
API = "https://api.github.com"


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
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "CS2ChatTranslator", "Accept": "application/vnd.github+json" if url.startswith(API) else "*/*"}), timeout=20)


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
        if re.fullmatch(r"CS2-Chat-Translator-Setup-[\d.]+\.exe", asset["name"]) and digest.startswith("sha256:"):
            return {"version": release["tag_name"].lstrip("v"), "url": asset["browser_download_url"], "sha256": digest[7:], "size": asset["size"], "page": release["html_url"]}
    return None


def download(new, progress=lambda share: None):
    """The checked installer file. Raises OSError if it is not exactly what the release lists."""
    folder = Path(tempfile.mkdtemp(prefix="cs2trans-update-"))
    target, seen, digest = folder / f"CS2-Chat-Translator-Setup-{new['version']}.exe", 0, hashlib.sha256()
    with _open(new["url"]) as r, open(target, "wb") as f:
        while chunk := r.read(1 << 18):
            f.write(chunk)
            digest.update(chunk)
            seen += len(chunk)
            progress(seen / max(new["size"], 1))
    if digest.hexdigest() != new["sha256"]:
        target.unlink()
        raise OSError(t("The downloaded file is damaged. Please try again."))
    return target


def install(setup):
    """The installer closes the app, replaces it and starts it again."""
    subprocess.Popen([str(setup), "/SILENT", "/NORESTART"], creationflags=0x00000208, close_fds=True,
                     env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})  # the new version must not inherit the old one's set-up
