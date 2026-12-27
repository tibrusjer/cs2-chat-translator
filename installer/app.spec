# PyInstaller: packs Python, Qt Widgets (no QML/OpenGL), the libraries and the app into dist/CS2 Chat Translator/. Run through build.cmd.
import os

root = os.path.abspath(os.path.join(SPECPATH, ".."))
data = [(os.path.join(root, "cs2trans", n), "cs2trans") for n in ("callouts.json", "english_words.txt", "russian_words.txt", "usual_words.json", "languages.bin", "everyday.txt", "rude.json", "sharing.json", "icon.ico", "share_url.txt", "update_repo.txt")]
data += [
    (os.path.join(root, "cs2trans", "slang"), "cs2trans/slang"),
    (os.path.join(root, "cs2trans", "ui"), "cs2trans/ui"),
    (os.path.join(root, "obs-plugin", "cs2-chat-translator.dll"), "obs-plugin"),
    (os.path.join(root, "obs-plugin", "overlay.html"), "obs-plugin"),
]

excludes = [
    "lingua",  # downloaded with the model, see cs2trans/model.py
    "yaml", "torch", "transformers", "PIL", "unittest", "pydoc",
    "tkinter", "_tkinter", "tcl", "tk",
    "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
    "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets", "PySide6.QtSql", "PySide6.QtSvg",
    "PySide6.QtSvgWidgets", "PySide6.QtPdf", "PySide6.QtPrintSupport", "PySide6.QtMultimedia",
    "PySide6.QtDBus", "PySide6.QtXml", "PySide6.QtTest", "PySide6.QtConcurrent",
    "PySide6.QtStateMachine", "PySide6.QtUiTools", "PySide6.QtDesigner", "PySide6.QtHelp",
    "PySide6.QtWebChannel", "PySide6.QtWebSockets",
]

a = Analysis([os.path.join(root, "installer", "start.py")], pathex=[root], datas=data, excludes=excludes)

# Strip software OpenGL and unused Qt6 DLLs/translations so the bundle stays lean and never loads a GPU backend.
_DROP_PREFIXES = (
    "opengl32sw", "d3dcompiler_47", "qt6qml", "qt6quick", "qt6opengl", "qt6network",
    "qt6designer", "qt6dbus", "qt6svg", "qt6pdf", "qt6shadertools", "qt6virtualkeyboard",
    "qt6labs", "qt6uitools",
)


def _keep(entry):
    name = entry[0].replace("\\", "/").lower()
    base = name.rsplit("/", 1)[-1]
    if base.startswith(_DROP_PREFIXES):
        return False
    if "/translations/" in name and "qtbase_" in base:
        return False
    return True


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

exe = EXE(
    PYZ(a.pure),
    a.scripts,
    exclude_binaries=True,
    name="CS2 Chat Translator",
    console=False,
    upx=False,
    icon=os.path.join(root, "cs2trans", "icon.ico"),
    version=os.path.join(root, "build", "version.txt"),
)
COLLECT(exe, a.binaries, a.datas, name="CS2 Chat Translator", upx=False)
