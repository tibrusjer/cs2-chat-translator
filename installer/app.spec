# PyInstaller: packs Python, the libraries and the app into dist/CS2 Chat Translator/. Run through build.cmd.
import os
root = os.path.abspath(os.path.join(SPECPATH, ".."))
data = [(os.path.join(root, "cs2trans", n), "cs2trans") for n in ("callouts.json", "english_words.txt", "russian_words.txt", "usual_words.json", "rude.json", "icon.ico", "share_url.txt", "update_repo.txt")]
data += [(os.path.join(root, "cs2trans", "slang"), "cs2trans/slang"), (os.path.join(root, "cs2trans", "ui"), "cs2trans/ui"), (os.path.join(root, "obs-plugin", "cs2-chat-translator.dll"), "obs-plugin"),
         (os.path.join(root, "obs-plugin", "overlay.html"), "obs-plugin")]
a = Analysis([os.path.join(root, "installer", "start.py")], pathex=[root], datas=data, excludes=["lingua",  # downloaded with the model, see cs2trans/model.py
                                                                                                 "yaml", "torch", "transformers", "PIL", "unittest", "pydoc"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="CS2 Chat Translator", console=False, upx=False,
          icon=os.path.join(root, "cs2trans", "icon.ico"), version=os.path.join(root, "build", "version.txt"))
COLLECT(exe, a.binaries, a.datas, name="CS2 Chat Translator", upx=False)
