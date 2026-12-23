"""Before packing: version information for the .exe, and the licence texts of everything that is shipped."""
import shutil
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cs2trans import __version__

four = tuple(([int(p) for p in __version__.split(".")] + [0] * 4)[:4])
(ROOT / "build" / "version.txt").write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={four}, prodvers={four}), kids=[
StringFileInfo([StringTable('040904B0', [StringStruct('FileDescription', 'CS2 Chat Translator'), StringStruct('ProductName', 'CS2 Chat Translator'),
StringStruct('FileVersion', '{__version__}'), StringStruct('ProductVersion', '{__version__}')])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])""", "utf-8")

out = ROOT / "build" / "licenses"
shutil.rmtree(out, ignore_errors=True)
out.mkdir(parents=True)
lines = ["CS2 Chat Translator itself: MIT, see CS2-Chat-Translator-LICENSE.txt. It contains or downloads:", "", "NLLB-200-distilled-600M by Meta AI, converted to CTranslate2 int8 by JustFrederik. CC BY-NC 4.0,",
         "https://creativecommons.org/licenses/by-nc/4.0/ - https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8", ""]
for name in ("ctranslate2", "sentencepiece", "lingua-language-detector", "numpy"):
    dist = metadata.distribution(name)
    lines.append(f"{name} {dist.version}: {dist.metadata.get('License-Expression') or (dist.metadata.get('License') or 'see file').splitlines()[0]}  {dist.metadata.get('Home-page') or ''}")
    for f in dist.files:
        if any(w in f.name.lower() for w in ("licen", "copying", "notice")) and f.locate().is_file():
            shutil.copyfile(f.locate(), out / f"{name}-{'-'.join(f.parts[-2:])}")
shutil.copyfile(ROOT / "LICENSE", out / "CS2-Chat-Translator-LICENSE.txt")
lines.append("Names of languages in cs2trans/ui: Unicode CLDR, with changes. See unicode-LICENSE.txt")
shutil.copyfile(ROOT / "installer" / "unicode-LICENSE.txt", out / "unicode-LICENSE.txt")
lines.append(f"Python {sys.version.split()[0]} and Tcl/Tk: see python-LICENSE.txt")
shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", out / "python-LICENSE.txt")
(out / "ctranslate2-LICENSE.txt").write_text("""MIT License

Copyright (c) 2018-     SYSTRAN.
Copyright (c) 2019-     The OpenNMT Authors.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
IN THE SOFTWARE.
""", "utf-8")
shutil.copyfile(out / "lingua-language-detector-licenses-LICENSE", out / "sentencepiece-LICENSE.txt")  # the same licence text: Apache 2.0
(out / "README.txt").write_text("\n".join(lines) + "\n", "utf-8")
print(__version__)
