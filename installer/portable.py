"""Makes dist/CS2-Chat-Translator-Portable-<version>.zip: the packed program, the licences and portable.txt. The app downloads the translation model itself."""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
version, name = sys.argv[1], "CS2 Chat Translator"
target = ROOT / "dist" / f"CS2-Chat-Translator-Portable-{version}.zip"
files = [(f, f.relative_to(ROOT / "dist" / name)) for f in (ROOT / "dist" / name).rglob("*") if f.is_file()]
files += [(f, Path("licenses", f.name)) for f in (ROOT / "build" / "licenses").iterdir()] + [(ROOT / "installer" / "portable.txt", Path("portable.txt"))]
part = target.with_suffix(".part")
with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f, inside in files:
        z.write(f, Path(f"{name} Portable", inside))
part.replace(target)
print(f"Done: {target.relative_to(ROOT)}")
