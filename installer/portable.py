"""Makes dist/CS2-Chat-Translator-Portable-<version>.zip: the packed program, the licences, the translation model and portable.txt."""
import hashlib
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
version, name = sys.argv[1], "CS2 Chat Translator"
target = ROOT / "dist" / f"CS2-Chat-Translator-Portable-{version}.zip"
known = dict(re.findall(r'DestName: "([^"]+)".*?Hash: "([0-9a-f]{64})"', (ROOT / "installer" / "setup.iss").read_text("utf-8")))  # the same model as the installer fetches
assert len(known) == 4
files = [(f, f.relative_to(ROOT / "dist" / name)) for f in (ROOT / "dist" / name).rglob("*") if f.is_file()]
files += [(f, Path("licenses", f.name)) for f in (ROOT / "build" / "licenses").iterdir()] + [(ROOT / "installer" / "portable.txt", Path("portable.txt"))]
for model, wanted in known.items():
    f = ROOT / "models" / "nllb" / model
    with open(f, "rb") as opened:
        if hashlib.file_digest(opened, "sha256").hexdigest() != wanted:
            sys.exit(f"{f} is not the expected file")
    files.append((f, Path("models", "nllb", model)))
part = target.with_suffix(".part")
with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f, inside in files:
        z.write(f, Path(f"{name} Portable", inside))
part.replace(target)
print(f"Done: {target.relative_to(ROOT)}")
