"""The translation model and the language detector: too large to ship with every version, so they are downloaded once. The same files as in installer/setup.iss."""
import hashlib
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile

from .lang import t
from .paths import INSTALLED, MODEL_DIR

URL = "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/302d78f00e6fdb50a1064059df7c392b735e9d05/"
FILES = {"config.json": (159, "0c2f6fa2057c7264d052fb4a62ba3476eeae70487acddfa8e779a53a00cbf44c"),
         "shared_vocabulary.txt": (2568098, "a132a83330f45514c2476eb81d1d69b3c41762264d16ce0a7ea982e5d6c728e5"),
         "sentencepiece.bpe.model": (4852054, "14bb8dfb35c0ffdea7bc01e56cea38b9e3d5efcdcb9c251d6b40538e1aab555a"),
         "model.bin": (622595991, "ed1beaf75134de7505315a5223162f56acff397eff6b50638a500d3936fe707b")}

# Lingua, the language detector: the official package from PyPI. From source it comes with requirements.txt instead.
LINGUA = "lingua-2.2.0"
WHEEL = LINGUA + ".whl"
WHEEL_URL = "https://files.pythonhosted.org/packages/5f/c1/2e55c62abc6653383917f9d008090820182d32b8e1f19213af1c06e16411/lingua_language_detector-2.2.0-cp314-cp314-win_amd64.whl"
LIBRARY = "lingua/lingua.cp314-win_amd64.pyd", 304664064, "71a613a46e45e63986d2ca195debb7f052fe36bebabc23d160f99f3e0f08d3c1"  # inside the package
if INSTALLED:
    FILES[WHEEL] = 170064682, "3423749db1861937443141e1871a726b8d70dc6e7fe4f6584c477eef5b87fc38"


class Stopped(Exception):
    pass


def size():
    return sum(s for s, _ in FILES.values())


def library():
    return MODEL_DIR.parent / LINGUA / LIBRARY[0]


def missing():
    """Names of the files that are not there or not complete. The package counts as there once it is unpacked."""
    def there(name):
        try:
            return library().stat().st_size == LIBRARY[1] if name == WHEEL else (MODEL_DIR / name).stat().st_size == FILES[name][0]
        except OSError:
            return False
    return [name for name in FILES if not there(name)]


def left():
    """Bytes still to download."""
    return sum(FILES[n][0] for n in missing())


def _right(path, wanted):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == wanted


def move(new, folder):
    """Gives a folder that was just unpacked its name. A virus scanner may still be reading it, so not only once."""
    for _ in range(40):
        try:
            return new.replace(folder)
        except PermissionError:
            time.sleep(0.25)
    new.replace(folder)


def unpack():
    """The package that was just downloaded, by the app or by the installer. Only a checked one is used."""
    wheel = MODEL_DIR / WHEEL
    if WHEEL not in FILES or not wheel.exists():
        return
    if WHEEL in missing() and _right(wheel, FILES[WHEEL][1]):
        folder = MODEL_DIR.parent / LINGUA
        new = folder.with_name(LINGUA + ".new")  # complete or not there at all
        for old in (new, folder):
            shutil.rmtree(old, ignore_errors=True)
        with zipfile.ZipFile(wheel) as z:
            z.extractall(new, [n for n in z.namelist() if n.startswith("lingua/") or "/licenses/" in n])
        move(new, folder)
    wheel.unlink()


def use():
    """Makes the unpacked detector importable."""
    unpack()
    folder = str(MODEL_DIR.parent / LINGUA)
    if INSTALLED and folder not in sys.path:
        sys.path.append(folder)


def fetch(url, part, full, wanted, progress, stopped):
    """One file of a known size and contents, going on where it stopped last time. progress gets the bytes of this file so far."""
    seen = part.stat().st_size if part.exists() else 0
    if seen > full:
        part.unlink()
        seen = 0
    if seen < full:
        request = urllib.request.Request(url, headers={"User-Agent": "CS2ChatTranslator", **({"Range": f"bytes={seen}-"} if seen else {})})
        with urllib.request.urlopen(request, timeout=30) as r:
            if seen and r.status != 206:
                seen = 0  # the server starts from the beginning
            with open(part, "ab" if seen else "wb") as f:
                while chunk := r.read(1 << 18):
                    if stopped():
                        raise Stopped
                    f.write(chunk)
                    seen += len(chunk)
                    if seen > full:
                        break
                    progress(seen)
    if seen < full:
        raise OSError(t("The connection was lost. Click the button to go on where it stopped."))
    if not _right(part, wanted):
        part.unlink()
        raise OSError(t("The downloaded file is damaged. Please try again."))


def download(progress, stopped, check=False):
    """Fetches what is missing, going on where it stopped last time. check: also replaces files with the right size but the wrong contents."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if check:
        for name in FILES:
            path, wanted = (library(), LIBRARY[2]) if name == WHEEL else (MODEL_DIR / name, FILES[name][1])
            if name not in missing() and not _right(path, wanted):
                path.unlink()
    todo, part = missing(), lambda name: MODEL_DIR / (name + ".part")
    have = {n: part(n).stat().st_size if part(n).exists() else 0 for n in todo}
    if shutil.disk_usage(MODEL_DIR).free < sum(FILES[n][0] - have[n] for n in todo) + (LIBRARY[1] if WHEEL in todo else 0) + 50_000_000:
        raise OSError(t("There is not enough free space on this disk. The model needs {size} MB.", size=(size() + (LIBRARY[1] if WHEEL in FILES else 0)) // 1_000_000))
    done = size() - sum(FILES[n][0] for n in todo)
    for name in todo:
        full = FILES[name][0]
        fetch(WHEEL_URL if name == WHEEL else URL + name, part(name), full, FILES[name][1], lambda n: progress(done + n), stopped)
        part(name).replace(MODEL_DIR / name)
        if name == WHEEL:
            unpack()
        done += full


def explain(error):
    if isinstance(error, urllib.error.HTTPError):
        return t("The download server answered with an error ({code}). Try again later.", code=error.code)
    if isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return t("Could not reach the download server. Check your internet connection and try again.")
    return str(error)
