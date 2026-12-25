"""Before packing: version information for the .exe, and the licence texts of everything that is shipped."""
import os
import shutil
import subprocess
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

ct2_dir = Path(metadata.distribution("ctranslate2").locate_file("ctranslate2"))
probe = "import ctranslate2; t = ctranslate2.get_supported_compute_types('cpu'); raise SystemExit(0 if 'int8' in t and 'int16' not in t else 1)"
if any(k in p.name.lower() for p in ct2_dir.glob("*.dll") for k in ("iomp", "mkl", "cudnn")) or subprocess.run([sys.executable, "-c", probe], env={**os.environ, "CT2_USE_MKL": "1"}).returncode != 0:
    raise SystemExit("ctranslate2 still contains Intel MKL/OpenMP; run installer/build_ctranslate2.py first")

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
for name in ("PySide6-Essentials", "shiboken6"):
    dist = metadata.distribution(name)
    lines.append(f"{name} {dist.version}: LGPL-3.0-only  https://www.qt.io/licensing/")
(out / "pyside6-LGPL-3.0.txt").write_text("""PySide6-Essentials, shiboken6 and the Qt 6 runtime libraries (Qt6Core.dll, Qt6Gui.dll, Qt6Widgets.dll and Qt plugins)
are included unmodified as dynamic libraries under the GNU Lesser General Public License v3.0 (LGPL-3.0-only).

License text: lgpl-3.0.txt and gpl-3.0.txt in this folder
Source code:  https://code.qt.io/cgit/pyside/pyside-setup.git/
              https://code.qt.io/cgit/qt/qt5.git/

Users may replace these dynamic libraries with compatible modified versions under the terms of LGPL-3.0.
""", "utf-8")
for name in ("lgpl-3.0.txt", "gpl-3.0.txt"):  # the LGPL builds on the GPL, so both texts go along
    shutil.copyfile(ROOT / "installer" / name, out / name)
shutil.copyfile(ROOT / "LICENSE", out / "CS2-Chat-Translator-LICENSE.txt")
lines += ["", "Only downloaded when the user picks a speech model for voice chat: sherpa-onnx 2.0.4 and Vosk 0.3.45 with its models (Apache-2.0), Silero VAD and Whisper by OpenAI (MIT),",
          "Parakeet TDT 0.6B v3 by NVIDIA, converted to ONNX int8 by the sherpa-onnx project (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/), Parakeet Ultra by Moondream (CC BY 4.0),",
          "GigaAM v4 (MIT), Omnilingual ASR by Meta (Apache-2.0). Two of the Vosk models are by Rhasspy (MIT).", ""]
lines.append("Names of languages in cs2trans/ui: Unicode CLDR, with changes. See unicode-LICENSE.txt")
shutil.copyfile(ROOT / "installer" / "unicode-LICENSE.txt", out / "unicode-LICENSE.txt")
lines.append(f"Python {sys.version.split()[0]}: see python-LICENSE.txt")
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
onednn_license = ROOT / "build" / "onednn-src" / "LICENSE"
shutil.copyfile(onednn_license if onednn_license.is_file() else out / "lingua-language-detector-licenses-LICENSE", out / "onednn-LICENSE.txt")
onednn_notices = ROOT / "build" / "onednn-src" / "THIRD-PARTY-PROGRAMS"
if onednn_notices.is_file():
    shutil.copyfile(onednn_notices, out / "onednn-THIRD-PARTY-PROGRAMS.txt")
lines.insert(6, "oneDNN 3.1.1 (statically linked into ctranslate2): Apache-2.0  https://github.com/oneapi-src/oneDNN")
(out / "README.txt").write_text("\n".join(lines) + "\n", "utf-8")
print(__version__)
