"""The translation model: too large to ship with the app, so it is downloaded once. The same files as in installer/setup.iss."""
import hashlib
import shutil
import urllib.error
import urllib.request

from .paths import MODEL_DIR

URL = "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/302d78f00e6fdb50a1064059df7c392b735e9d05/"
FILES = {"config.json": (159, "0c2f6fa2057c7264d052fb4a62ba3476eeae70487acddfa8e779a53a00cbf44c"),
         "shared_vocabulary.txt": (2568098, "a132a83330f45514c2476eb81d1d69b3c41762264d16ce0a7ea982e5d6c728e5"),
         "sentencepiece.bpe.model": (4852054, "14bb8dfb35c0ffdea7bc01e56cea38b9e3d5efcdcb9c251d6b40538e1aab555a"),
         "model.bin": (622595991, "ed1beaf75134de7505315a5223162f56acff397eff6b50638a500d3936fe707b")}


class Stopped(Exception):
    pass


def size():
    return sum(s for s, _ in FILES.values())


def missing():
    """Names of the files that are not there or not complete."""
    def there(name):
        try:
            return (MODEL_DIR / name).stat().st_size == FILES[name][0]
        except OSError:
            return False
    return [name for name in FILES if not there(name)]


def _right(path, name):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == FILES[name][1]


def download(progress, stopped, check=False):
    """Fetches what is missing, going on where it stopped last time. check: also replaces files with the right size but the wrong contents."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if check:
        for name in FILES:
            if name not in missing() and not _right(MODEL_DIR / name, name):
                (MODEL_DIR / name).unlink()
    todo, part = missing(), lambda name: MODEL_DIR / (name + ".part")
    have = {n: part(n).stat().st_size if part(n).exists() else 0 for n in todo}
    if shutil.disk_usage(MODEL_DIR).free < sum(FILES[n][0] - have[n] for n in todo) + 50_000_000:
        raise OSError(f"There is not enough free space on this disk. The model needs {size() // 1_000_000} MB.")
    done = size() - sum(FILES[n][0] for n in todo)
    for name in todo:
        full, seen = FILES[name][0], have[name]
        if seen > full:
            part(name).unlink()
            seen = 0
        if seen < full:
            request = urllib.request.Request(URL + name, headers={"User-Agent": "CS2ChatTranslator", **({"Range": f"bytes={seen}-"} if seen else {})})
            with urllib.request.urlopen(request, timeout=30) as r:
                if seen and r.status != 206:
                    seen = 0  # the server starts from the beginning
                with open(part(name), "ab" if seen else "wb") as f:
                    while chunk := r.read(1 << 18):
                        if stopped():
                            raise Stopped
                        f.write(chunk)
                        seen += len(chunk)
                        if seen > full:
                            break
                        progress(done + seen)
        if seen < full:
            raise OSError("The connection was lost. Click the button to go on where it stopped.")
        if not _right(part(name), name):
            part(name).unlink()
            raise OSError("The downloaded file is damaged. Please try again.")
        part(name).replace(MODEL_DIR / name)
        done += full


def explain(error):
    if isinstance(error, urllib.error.HTTPError):
        return f"The download server answered with an error ({error.code}). Try again later."
    if isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return "Could not reach the download server. Check your internet connection and try again."
    return str(error)
