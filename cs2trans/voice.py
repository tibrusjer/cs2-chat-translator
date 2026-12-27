"""Trial: understands voice chat. Off, and nothing of it is in a release: the user picks a speech model, and the app downloads it together with the programs it needs.

The listening is done by a helper process of its own (--voice): it has the lowest priority, gives its memory back when CS2 closes, and cannot take the app down.
Sound is only kept until it has been turned into text and is never saved. Transcripts stay on this PC unless the user opts in to training collection (and Discord transcripts are never collected).
"""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import zipfile
from collections import namedtuple
from pathlib import Path

from . import model
from .autostart import discord_pid, game_pid
from .lang import t
from .paths import MODEL_DIR, START

FOLDER = MODEL_DIR.parent / "voice"
File = namedtuple("File", "name size sha url folder", defaults=("",))  # folder: what a package is unpacked to; without it the file is used as it is
_PYPI, _HF, _VOSK = "https://files.pythonhosted.org/packages/", "https://huggingface.co/csukuangfj/", "https://alphacephei.com/vosk/models/"
_PARAKEET, _TINY, _BASE = (_HF + x for x in ("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/47ae16ffe8296c615b38407145d645adf5f9e8c0/", "sherpa-onnx-whisper-tiny/resolve/65176e2deb88badc814a94058666cadccc29b61c/",
                                             "sherpa-onnx-whisper-base/resolve/bb53ee204431c90d314c1cc08d28d23e5b7927cc/"))
SHERPA, VOSK = "sherpa-onnx-2.0.4", "vosk-0.3.45"
# Finds where someone speaks, and runs Parakeet and Whisper. Every model needs it.
BASIS = [File("sherpa_onnx.whl", 2920803, "750c9ebaddfb3de27e27dd78385d8a0dea9f8c333f4678e8aa05f959150983f5", _PYPI + "f1/4c/fe3f65b1b81153c3d986c2216cb30830baa1a1ba23546282e54937b5f57b/sherpa_onnx-2.0.4-cp314-cp314-win_amd64.whl", SHERPA),
         File("sherpa_onnx_core.whl", 18346926, "c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574", _PYPI + "17/1c/c257f40d17c228c627961f7d65fbb2aa4397c7393cb6779b99eeb32f9947/sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl", SHERPA + "-core"),
         File("silero_vad.onnx", 643854, "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6", "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx")]
_VOSK_PROGRAM = File("vosk.whl", 13997596, "6994ddc68556c7e5730c3b6f6bad13320e3519b13ce3ed2aa25a86724e7c10ac", _PYPI + "c0/4c/deb0861f7da9696f8a255f1731bb73e9412cca29c4b3888a3fcb2a930a59/vosk-0.3.45-py3-none-win_amd64.whl", VOSK)


def _vosk(name, size, sha):
    return [_VOSK_PROGRAM, File(name + ".zip", size, sha, _VOSK + name + ".zip", name)]



def _hf(name, repo, *files):
    """Files at Hugging Face: (their name, size, SHA-256)."""
    return [File(f"{name}/{n}", size, sha, f"{_HF}{repo}/{n}") for n, size, sha in files]


MODELS = {
    "parakeet": [File("parakeet/encoder.int8.onnx", 653312901, "269c3819b33395c9a85b68afa6378d76cb52ccb2f38cb9e657285c23e0a1ebe8", _PARAKEET + "encoder.int8.onnx"),
                 File("parakeet/decoder.int8.onnx", 11845274, "0222a86147299d4dee90edf95b6d13827edb42ad8b7c9cf0b2582f030937c0b5", _PARAKEET + "decoder.int8.onnx"),
                 File("parakeet/joiner.int8.onnx", 6355277, "cbd02f3696e9944970111fb439d9c3fd365a80374565f13f2b9c7007d253fc98", _PARAKEET + "joiner.int8.onnx"),
                 File("parakeet/tokens.txt", 93939, "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d", _PARAKEET + "tokens.txt")],
    "whisper-base": [File("whisper-base/encoder.int8.onnx", 29120534, "0b8fb1304b6109976038efff5ace81720e00386f3ff6b54ee8c75291ca0a1e11", _BASE + "base-encoder.int8.onnx"),
                     File("whisper-base/decoder.int8.onnx", 130672026, "9759d217388a01b3a4c7c15533201067b48ae819c4daafc8624e64b9409dc02d", _BASE + "base-decoder.int8.onnx"),
                     File("whisper-base/tokens.txt", 816730, "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126", _BASE + "base-tokens.txt")],
    "whisper-tiny": [File("whisper-tiny/encoder.int8.onnx", 12937772, "d24fb083ae3b1041fc24e97971d60e280c9342201fbb67b0ab428a8b4a51a434", _TINY + "tiny-encoder.int8.onnx"),
                     File("whisper-tiny/decoder.int8.onnx", 89855401, "d2fece8dd42771f1df975c6c0445770d0c292bf7547c2cae04a6c0cc57540925", _TINY + "tiny-decoder.int8.onnx"),
                     File("whisper-tiny/tokens.txt", 816730, "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126", _TINY + "tiny-tokens.txt")],
    "parakeet-ultra": _hf("parakeet-ultra", "sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8/resolve/402e1190ce85b9793118ee223db21fb0d12f52db",
                          ("encoder.int8.onnx", 652282345, "b43072e1b721f18a3df03fcfeb763ff7c4debdf29843598a3aba2f703e2780a3"), ("decoder.int8.onnx", 11845274, "1fab98fe6c12aded87d2da66272cc9e148d0a0044ce3850a12fe56302ec4a922"),
                          ("joiner.int8.onnx", 6355277, "8a71aaccfdba3d451775507a889afd2257d2e754463fd81095a8c8f290f924c2"), ("tokens.txt", 93939, "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d")),
    "whisper-small": _hf("whisper-small", "sherpa-onnx-whisper-small/resolve/8f3c18b358db4d1f2fc1eae49d75cd20989e4309",
                         ("small-encoder.int8.onnx", 112442483, "4cbe7b22fa9026b843b60a68640c747de05bafb1a11b57edc0e66c232d9f33a9"), ("small-decoder.int8.onnx", 262226114, "acad50b5c782696e91b55914cc5ab4f756f1532f76e22aa6fc615f39fb69a8ee"),
                         ("small-tokens.txt", 816730, "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126")),
    "whisper-turbo": _hf("whisper-turbo", "sherpa-onnx-whisper-turbo/resolve/2ca6ff69fc878651b770880507669577ac41c2ff",
                         ("turbo-encoder.int8.onnx", 674716297, "b02dcdf54f348741e93fe732b67d933c8dcb6735655f710640143081db38878b"), ("turbo-decoder.int8.onnx", 361080764, "20accd02388482eb3a46bd615631adfdc85e1eb2c7db9ea3f02a40ffe6b81547"),
                         ("turbo-tokens.txt", 816730, "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126")),
    "gigaam": _hf("gigaam", "sherpa-onnx-nemo-transducer-punct-giga-am-v4-ru-en-2026-11-28/resolve/963201ca6ea635f0c37efa8b1d1ab62f9b47cdb1",
                  ("encoder.int8.onnx", 240077125, "fb46dc31e87e4984dae9a2505dceb2cb9bf7b45dc12992dd09425dc0a773ce9d"), ("decoder.onnx", 4600143, "af4b2b18119edd8886f7f1707e425fdf6d33b04fecee10694946c097b75073d2"),
                  ("joiner.onnx", 2712927, "5dd00da87105cefba92ee239a04d6e1fdb8b22c3e8240223aa435da732828aee"), ("tokens.txt", 9982, "4af4f59269ff664ea6a55838b12fa0cb5e07bd5e019202b4d38b3fbc9275e923")),
    "omnilingual": [File("omnilingual.tar.bz2", 292313120, "951b32409aade32bd525310bb39e9666773ba3fc611a39e817f620936d76c631",
                         "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05.tar.bz2", "sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05")],
    "vosk-ru": _vosk("vosk-model-small-ru-0.22", 46236750, "961d5ff98a17f4aa6de69864d0aa71fa5bac682301d2b5d17a3f24c5c99a46d4"),
    "vosk-pl": _vosk("vosk-model-small-pl-0.22", 52979372, "c4cd16498ea544f446f9e9a55cbd602b71cfe5a2b6f2b0834d81e1b6fce15f0d"),
    "vosk-de": _vosk("vosk-model-small-de-0.15", 46499967, "b7e53c90b1f0a38456f4cd62b366ecd58803cd97cd42b06438e2c131713d5e43"),
    "vosk-tr": _vosk("vosk-model-small-tr-0.3", 36855784, "8c8d07cec1bce31add14967c16891c84152cdf76d391e33c08278119b9ea96e5"),
    "vosk-ar": _vosk("vosk-model-small-ar-0.3", 104351896, "8696c91f39ec67a08c513845cfac26dbd4e81937be4fba25233e6c5435c18ca9"),
    "vosk-ca": _vosk("vosk-model-small-ca-0.4", 43405881, "99f90bfff5c2b187c705ddbc20aaa2600eddc359466f404404f1db6029fba5d4"),
    "vosk-zh": _vosk("vosk-model-small-cn-0.22", 43898754, "3af8b0e7e0f835ae9d414ce5df580237a3cfb08d586c9fbbb0f7ff29ad5b14ba"),
    "vosk-cs": _vosk("vosk-model-small-cs-0.4-rhasspy", 46088666, "287c3bbefc8ad67b4ab9636eecef3d62acc3719990777d03e226db5a7f19fbda"),
    "vosk-en": _vosk("vosk-model-small-en-us-0.15", 41205931, "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"),
    "vosk-es": _vosk("vosk-model-small-es-0.42", 39817833, "09b239888f633ef2f0b4e09736e3d9936acfd810bc65d53fad45261762c6511f"),
    "vosk-fa": _vosk("vosk-model-small-fa-0.42", 53431220, "977cb5faa538f3a835ccfd35f5f6d8284b5c450b89c700b9bd4736b66536ad46"),
    "vosk-fr": _vosk("vosk-model-small-fr-0.22", 42233323, "cabf6180e177eb9b3a9a9d43a437bd5e549f3a7d09525e5d69a3fed787be12ad"),
    "vosk-hi": _vosk("vosk-model-small-hi-0.22", 44458845, "7c50a10866889f0ac21d912c20537a055a597ed09fc1d3e5bcd798f9f0017e48"),
    "vosk-it": _vosk("vosk-model-small-it-0.22", 49665141, "9ec65e75861d1c6c2e457cccd932705340dcdf233f5b239f00733b4de0bf3267"),
    "vosk-ja": _vosk("vosk-model-small-ja-0.22", 49704573, "efa092d280153a77615e9e0c7d7283e93e600de3d19d3bec686c57ef19d52eac"),
    "vosk-ka": _vosk("vosk-model-small-ka-0.42", 45682310, "a4aa25c879c479428694d6839bbdfcaf1e879361f34f6a9301d750e95cc63b6d"),
    "vosk-ko": _vosk("vosk-model-small-ko-0.22", 86914329, "eea36124087fed26c59996a4761519458e3bd185e8ea9d9865ad8760c4a1d989"),
    "vosk-kk": _vosk("vosk-model-small-kz-0.42", 59697294, "b6d6bfe6195c866805bd18b1f56723e4d2ba4866e81df1481006d0c5704fda4f"),
    "vosk-nl": _vosk("vosk-model-small-nl-0.22", 40441176, "039811c3b829de64e4f123a9f684a53784005b212a346ac0b899dc7efce2ed0a"),
    "vosk-pt": _vosk("vosk-model-small-pt-0.3", 32453112, "6e1ce909032e1afa7a88e68a3d628ecafff302bdf195befab308826c395e93b7"),
    "vosk-uk": _vosk("vosk-model-small-uk-v3-small", 143914407, "ee05b6a8c796c53c61cd1c821d38e897e5bd67b4d691d8797ec8f9e5100d4247"),
    "vosk-uz": _vosk("vosk-model-small-uz-0.22", 51061189, "ffb77328df64f222a3fac6e368e0baff9dc1258f11b6b5ca5deaa82e5f688e6a"),
    "vosk-vi": _vosk("vosk-model-small-vn-0.4", 33656337, "efe5c8494212110471a79befc48c79da679e5b1fc52a4ffb500222ff86d622e5"),
}
VOSK_LANGUAGES = {"vosk-ru": "Russian", "vosk-pl": "Polish", "vosk-de": "German", "vosk-tr": "Turkish",
                  "vosk-ar": "Arabic", "vosk-ca": "Catalan", "vosk-zh": "Chinese", "vosk-cs": "Czech", "vosk-en": "English", "vosk-es": "Spanish", "vosk-fa": "Persian", "vosk-fr": "French", "vosk-hi": "Hindi",
                  "vosk-it": "Italian", "vosk-ja": "Japanese", "vosk-ka": "Georgian", "vosk-ko": "Korean", "vosk-kk": "Kazakh", "vosk-nl": "Dutch", "vosk-pt": "Portuguese", "vosk-uk": "Ukrainian", "vosk-uz": "Uzbek", "vosk-vi": "Vietnamese"}
# What the game itself says: radio commands and the announcer.
RADIO = re.compile(r"(uh|um|oh|ah|hm+|mm+|mhm|(mm+ )?uh[ -]?huh|yeah|laying down smoke|flash by|throwing (a )?(smoke|flash\w*|grenade|fire|decoy|molotov|incendiary)( grenade)?|(deploying )?(smoke|flash\s?bang|decoy|grenade|molotov|incendiary)( out)?|fire in the hole|"
                   r"(i'?m )?(activating|planting|defusing) the bomb|(the )?bomb has been (planted|defused)|(counter[- ]?)?terrorists win|(\w+ ){0,2}terrorist win|round draw|there will be victory|defeat them|(get out,? okay )?no time for bloody dilly[ -]?dallying( about)?|"
                   r"(i )?need backup|enemy (spotted|down)|sector clear|reloading|cover me|affirmative|negative|roger( that)?|follow me|let'?s go|go go go|in position)", re.I)
ANNOUNCER = re.compile(r"(the )?bomb has been (planted|defused)|(counter[- ]?)?terrorists win", re.I)  # nobody says these; they get stuck to what a player says


# What Whisper makes of noise: a description, or the end of the videos it learned from.
NOISE = re.compile(r"^[\[(*♪].*[\])*♪]\W*$|^\W*(thank(s| you)( (so|very) much)?( for watching)?|you|bye( bye)?|продолжение следует|субтитры\b.*|спасибо за (просмотр|внимание)|dziękuję za (oglądanie|uwagę)|napisy\b.*|"
                   r"untertitel\b.*|vielen dank( fürs zuschauen)?|altyazı\b.*|izlediğiniz için teşekkür.*)\W*$", re.I)


def folder_of(name):
    """Where a model is. name: a key of MODELS, or the folder of the user's own model."""
    return FOLDER / (MODELS[name][-1].folder or name) if name in MODELS else Path(name)


def missing(name):
    """The files this model still needs. A package counts as there once it is unpacked. The user's own model only needs the program that runs it."""
    def there(f):
        try:
            return (FOLDER / f.folder).is_dir() if f.folder else (FOLDER / f.name).stat().st_size == f.size
        except OSError:
            return False
    files = MODELS[name] if name in MODELS else [_VOSK_PROGRAM] if (kind_of(name) or "")[:1] == ("vosk",) else []
    return [f for f in BASIS + files if not there(f)]


def left(name):
    """Bytes still to download."""
    return sum(f.size for f in missing(name))


def download(name, progress, stopped):
    """Fetches what is missing, going on where it stopped last time. Every file is checked before it is used."""
    todo, done, total = missing(name), 0, left(name)
    part = lambda f: FOLDER / (f.name + ".part")
    FOLDER.mkdir(parents=True, exist_ok=True)
    need = sum((f.size * 5 if f.folder else f.size) - (part(f).stat().st_size if part(f).exists() else 0) for f in todo) + 50_000_000
    if shutil.disk_usage(FOLDER).free < need:
        raise OSError(t("There is not enough free space on this disk. The model needs {size} MB.", size=need // 1_000_000))
    for f in todo:
        part(f).parent.mkdir(parents=True, exist_ok=True)
        model.fetch(f.url, part(f), f.size, f.sha, lambda n: progress(done + n, total), stopped)
        if f.folder:
            new = FOLDER / (f.folder + ".new")  # complete or not there at all
            shutil.rmtree(new, ignore_errors=True)
            if f.name.endswith(".tar.bz2"):
                with tarfile.open(part(f)) as z:
                    z.extractall(new, filter="data")
            else:
                with zipfile.ZipFile(part(f)) as z:
                    z.extractall(new)
            inner = new / f.folder  # most have their folder inside
            model.move(inner if inner.is_dir() else new, FOLDER / f.folder)
            shutil.rmtree(new, ignore_errors=True)
            part(f).unlink()
        else:
            part(f).replace(FOLDER / f.name)
        done += f.size


def spoken(text):
    """The text to translate, or None for noise and the game's own voices."""
    text = " ".join(text.split())
    if re.search(r"\b(.{6,60}?)(\W+\1){2,}", text, re.I):
        return None  # stuck: Whisper sometimes repeats itself until it is stopped
    bare = lambda part: re.sub(r"[^\w' -]", "", part).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    if len(bare(text)) < 2 or NOISE.search(text) or RADIO.fullmatch(bare(text)) or all(RADIO.fullmatch(bare(p)) for p in parts if bare(p)):
        return None
    return " ".join(p for p in parts if not ANNOUNCER.fullmatch(bare(p)))  # "Terrorists win. Oh my god, man."


class Voice:
    """In the app: starts the helper while CS2 runs and the switch is on. state is "", "missing" (no model), "waiting", "loading", "listening" or "failed"."""

    def __init__(self, heard, changed):
        self.heard, self.changed = heard, changed
        self.discord = None
        self.on, self.model, self.state, self.error, self.helper, self.wake = False, "", "", "", None, threading.Event()

    def set(self, on, name, discord=None):
        """Also after a download, and to change the model. discord: listen to Discord too; the name of its program, or "auto"."""
        if (on, name, discord) != (self.on, self.model, self.discord):
            self.stop()
        self.discord = discord
        if on and name not in MODELS and not kind_of(name):
            self.on, self.model = False, name
            self._is("failed", t("the folder with your model is not there any more"))
            return
        there = on and not missing(name)
        self.on, self.model = there, name
        self._is("" if not on else "waiting" if there else "missing")
        self.wake.set()

    def stop(self, wait=False):
        helper = self.helper
        if helper:
            try:
                helper.stdin.close()  # the helper ends when this closes, also if the app crashes
            except OSError:
                pass
            if wait:
                try:
                    helper.wait(1)
                except subprocess.TimeoutExpired:
                    try:
                        helper.terminate()
                        helper.wait(2)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                except OSError:
                    pass

    def _is(self, state, error=""):
        if (state, error) != (self.state, self.error):
            self.state, self.error = state, error
            self.changed()

    def run(self):
        """Thread."""
        while True:
            self.wake.wait(3 if self.on else None)
            self.wake.clear()
            pid = self.on and game_pid()
            if pid:
                self._listen(pid, self.model, self.discord)
                if self.on and self.state == "failed":
                    self.wake.wait(30)  # not again and again

    def _listen(self, pid, name, discord):
        error, wanted = "", lambda: self.on and self.model == name and self.discord == discord
        try:
            helper = self.helper = subprocess.Popen([*START, "--voice", str(pid), str(folder_of(name)), *(["--discord", discord] if discord else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=0x08000040)  # no window, idle priority
            try:
                if not wanted():  # changed in the meantime
                    self.stop()
                for line in helper.stdout:
                    try:
                        said = json.loads(line)
                    except ValueError:
                        continue
                    if not wanted():
                        continue
                    error = said.get("error", error)
                    if "state" in said:
                        self._is(said["state"])
                    if "text" in said:
                        self.heard(said["text"], bool(said.get("discord")))
                code = helper.wait()
                if code and not error:
                    error = f"code {code}"
            finally:
                for pipe in (helper.stdin, helper.stdout):
                    try:
                        pipe.close()
                    except OSError:
                        pass
        except OSError as e:
            error = str(e)
        self.helper = None
        if wanted():
            self._is("failed" if error else "waiting", error)


def check(folder):
    """Loads the user's own model once, in a helper, as a wrong one can end the program. Returns what is wrong, or ""."""
    try:
        done = subprocess.run([*START, "--voice", "0", str(folder)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, timeout=120, creationflags=0x08000040)
        said = [json.loads(line) for line in done.stdout.splitlines() if line.startswith(b"{")]
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        return str(e)[:200]
    return next((s["error"] for s in said if "error" in s), "" if {"state": "listening"} in said and not done.returncode else f"code {done.returncode}")


# ---- in the helper ----
def _tell(**what):
    global _out
    if _out is None:
        import msvcrt
        k32 = ctypes.WinDLL("kernel32")
        k32.GetStdHandle.restype = ctypes.c_void_p
        _out = sys.stdout or os.fdopen(msvcrt.open_osfhandle(k32.GetStdHandle(-11), 0), "w")  # pythonw and the packed app have none
    _out.write(json.dumps(what) + "\n")
    _out.flush()


_out = None


def _app_gone():
    """The app closes the line when the helper has to stop, and Windows does when the app crashes. Only a look: waiting for it in a thread blocks other libraries while they load, and then nothing is heard."""
    k32 = ctypes.WinDLL("kernel32")
    k32.GetStdHandle.restype = ctypes.c_void_p
    k32.PeekNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    return not k32.PeekNamedPipe(k32.GetStdHandle(-10), None, 0, None, None, None)


class _Vosk:
    """Called directly, because its Python package wants several others."""

    def __init__(self, folder):
        self.lib = lib = ctypes.CDLL(str(FOLDER / VOSK / "vosk" / "libvosk.dll"))
        lib.vosk_model_new.restype = lib.vosk_recognizer_new.restype = ctypes.c_void_p
        lib.vosk_model_new.argtypes, lib.vosk_recognizer_new.argtypes = [ctypes.c_char_p], [ctypes.c_void_p, ctypes.c_float]
        lib.vosk_recognizer_accept_waveform.argtypes, lib.vosk_recognizer_final_result.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int], [ctypes.c_void_p]
        lib.vosk_recognizer_final_result.restype = ctypes.c_char_p
        lib.vosk_set_log_level(-1)
        self.model = lib.vosk_model_new(folder.encode())
        if not self.model:
            raise OSError("the model does not load")
        self.recognizer = lib.vosk_recognizer_new(self.model, 16000)
        if not self.recognizer:
            raise OSError("the model does not load")

    def text(self, samples):
        import numpy
        sound = (numpy.asarray(samples) * 32767).astype(numpy.int16).tobytes()
        self.lib.vosk_recognizer_accept_waveform(self.recognizer, sound, len(sound))
        return json.loads(self.lib.vosk_recognizer_final_result(self.recognizer))["text"]


def kind_of(folder):
    """What is in a folder with a speech model: (kind, files), or None if the app cannot use it. The files say themselves what they are."""
    folder = Path(folder)
    try:
        if any((folder / f).is_file() for f in ("am/final.mdl", "final.mdl")):
            return "vosk", {}
        names = sorted((f.name for f in folder.iterdir() if f.suffix == ".onnx"), key=lambda n: ("int8" not in n, n))  # the small version first
        files = {part: n for part in ("encoder", "decoder", "joiner", "conv_frontend") if (n := next((n for n in names if part in n), None))}
        if {"encoder", "decoder", "conv_frontend"} <= set(files) and (folder / "tokenizer").is_dir():
            files.pop("joiner", None)
            return "qwen3", {**files, "tokenizer": "tokenizer"}
        files.pop("conv_frontend", None)
        tokens = next((f.name for f in sorted(folder.iterdir()) if f.name.endswith("tokens.txt")), None)
        if not tokens or not names:
            return None
        if len(files) == 3:
            return "transducer", {**files, "tokens": tokens}
        with open(folder / files.get("encoder", names[0]), "rb") as f:  # the description is at the end
            f.seek(max(0, f.seek(0, 2) - 60_000))
            about = f.read().lower()
        about = about[about.rfind(b"model_type"):][:60] if b"model_type" in about else b""
    except OSError:
        return None
    if len(files) == 2:
        return ("whisper", {**files, "tokens": tokens}) if b"whisper" in about else None
    kind = next((k for word, k in ((b"sense_voice", "sense_voice"), (b"omnilingual", "omnilingual_asr_ctc"), (b"zipformer2_ctc", "zipformer_ctc"), (b"encdec", "nemo_ctc")) if word in about), None)
    return (kind, {"model": names[0], "tokens": tokens}) if kind and not files else None


class Ears:
    """Finds speech in sound and writes it down. add() takes 16-bit samples and gives (text, seconds it took) for each sentence that just ended."""

    def __init__(self, folder, places=1):
        """places: how many sounds it listens to at the same time. Speech is looked for in each on its own."""
        kind, files = kind_of(folder) or (None, None)
        if not kind:
            raise OSError("not a speech model")
        core = FOLDER / (SHERPA + "-core")
        sys.path += [str(FOLDER / SHERPA), str(core)]
        self.folders = [os.add_dll_directory(str(core / "sherpa_onnx" / "lib"))]
        import sherpa_onnx
        target = Path(folder).resolve()
        os.chdir(FOLDER)  # short names: some of these libraries cannot open a path with, for example, Cyrillic letters
        self.finders = [sherpa_onnx.VoiceActivityDetector(sherpa_onnx.VadModelConfig(silero_vad=sherpa_onnx.SileroVadModelConfig(
            model="silero_vad.onnx", threshold=0.5, min_silence_duration=0.4, min_speech_duration=0.3, max_speech_duration=10)), buffer_size_in_seconds=30) for _ in range(places)]
        os.chdir(target)
        self.kind, self.rest = kind, [b""] * places
        if kind == "vosk":
            self.text = _Vosk(".").text
        else:
            more = {"transducer": {"model_type": ""}, "whisper": {"language": ""}}.get(kind, {})  # empty: it finds out
            self.model = getattr(sherpa_onnx.OfflineRecognizer, "from_" + kind + ("_asr" if kind == "qwen3" else ""))(**files, num_threads=2, **more)

    def text(self, samples):
        s = self.model.create_stream()
        if self.kind == "whisper":
            s.set_option("max_tokens_per_second", "15")  # the usual 6 cuts off Cyrillic letters
        s.accept_waveform(16000, samples)
        self.model.decode_stream(s)
        return s.result.text

    def add(self, sound, place=0):
        import numpy
        finder, rest = self.finders[place], self.rest[place] + sound
        while len(rest) >= 1024:
            finder.accept_waveform(numpy.frombuffer(rest[:1024], numpy.int16).astype(numpy.float32) / 32768)
            rest = rest[1024:]
        self.rest[place] = rest
        while not finder.empty():
            began, samples = time.perf_counter(), finder.front.samples
            finder.pop()
            yield self.text(samples), time.perf_counter() - began


def listen(pid, folder, discord=None):
    """--voice: until the program or the app ends. pid 0: only tries the model. discord: also to this program, whenever it runs; "auto" finds Discord by itself."""
    try:
        from .gamesound import GameSound
        _tell(state="loading")
        ears = Ears(folder, 2 if discord else 1)
        if not pid:
            import numpy
            ears.text(numpy.zeros(16000, numpy.float32))
            _tell(state="listening")
            os._exit(0)
        sound = GameSound(pid)
        _tell(state="listening")
        other, talk, look = 0, None, time.monotonic() + (0 if discord else 5)
        while True:
            time.sleep(0.1)
            if _app_gone():
                os._exit(0)
            for text, took in ears.add(sound.read()):
                if text := spoken(text):
                    _tell(text=text, took=round(took, 2))
            if talk:
                try:
                    for text, took in ears.add(talk.read(), 1):
                        if text := spoken(text):
                            _tell(text=text, took=round(took, 2), discord=True)
                except OSError:  # its sound is gone; the game goes on, and the next look tries again
                    talk.close()
                    other, talk = 0, None
            if time.monotonic() > look:
                look = time.monotonic() + 5
                if game_pid() != pid:
                    os._exit(0)
                if discord and (now := discord_pid("" if discord == "auto" else discord)) != other:
                    if talk:
                        talk.close()
                    try:
                        other, talk = now, GameSound(now) if now else None
                    except OSError:
                        other, talk = 0, None
    except Exception as e:
        _tell(error=f"{type(e).__name__}: {e}"[:200])
        os._exit(1)
