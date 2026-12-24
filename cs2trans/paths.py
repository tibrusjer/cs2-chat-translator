"""Where things are: in the project folder when run from source, split into program and user data when installed, together again when portable."""
import os
import sys
from pathlib import Path

NAME = "CS2ChatTranslator" + os.environ.get("CS2T_TEST", "")  # what Windows knows the running app by; tests use another, to leave a real copy alone
INSTALLED = bool(getattr(sys, "frozen", False))
PORTABLE = INSTALLED and Path(sys.executable).with_name("portable.txt").is_file()
if INSTALLED:
    PROGRAM = Path(sys.executable).parent
    ROOT = Path(sys._MEIPASS)
    DATA = PROGRAM / "data" if PORTABLE else Path(os.environ.get("CS2T_DATA") or Path(os.environ["LOCALAPPDATA"]) / "CS2ChatTranslator")  # an update never touches this
    START = [sys.executable]
else:
    PROGRAM = ROOT = DATA = Path(__file__).resolve().parent.parent
    START = [str(Path(sys.executable).with_name("pythonw.exe")), str(ROOT / "cs2trans" / "__main__.py")]
try:
    DATA.mkdir(parents=True, exist_ok=True)
    if PORTABLE:
        test = DATA / f"test{os.getpid()}"  # a name of its own: the app and its helpers may start at the same moment
        test.touch()
        test.unlink()
except OSError:
    if not PORTABLE:
        raise
    import ctypes
    from . import lang
    from .lang import t
    lang.use()
    ctypes.windll.user32.MessageBoxW(None, t("The app cannot save its settings here:\n{folder}\n\nMove the whole folder to a place where you can write files, such as Documents, and start it again.", folder=DATA),
                                     "CS2 Chat Translator", 0x30)
    sys.exit(1)
MODEL_DIR = PROGRAM / "models" / "nllb"
if PORTABLE and not (MODEL_DIR / "model.bin").is_file():  # version 1.0 came with it there
    MODEL_DIR = DATA / "models" / "nllb"  # moves along to a new version, together with the settings
