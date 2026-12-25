"""The sound one program plays, and nothing else: no microphone, no music. That is CS2, and Discord if the user switches that on. Windows itself hands it over (process loopback, Windows 10 2004 and newer);
the program is not opened, read or changed."""
import ctypes
import functools
import threading
import uuid
from ctypes import POINTER, byref, c_byte, c_int, c_int64, c_long, c_uint16, c_uint32, c_ulong, c_void_p, c_wchar_p

RATE = 16000  # samples per second, mono
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateEventW.restype = k32.GetCurrentThread.restype = c_void_p
k32.CreateEventW.argtypes = [c_void_p, c_int, c_int, c_wchar_p]
k32.WaitForSingleObject.restype = c_uint32
k32.WaitForSingleObject.argtypes = [c_void_p, c_uint32]
k32.SetThreadPriority.argtypes = [c_void_p, c_int]
k32.CloseHandle.argtypes = [c_void_p]
k32.SetEvent.argtypes = [c_void_p]
_PENDING = set()  # keeps async handlers alive if Windows answers after our timeout


def _guid(text):
    return (c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


CLIENT, CAPTURE = _guid("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2"), _guid("C8ADBD64-E71E-48A0-A4DE-185C395CD317")
KNOWN = {uuid.UUID(x).bytes_le for x in ("00000000-0000-0000-C000-000000000046", "41D949AB-9862-444A-80F6-C261334DA5EB", "94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90")}  # IUnknown, the handler, IAgileObject


class _Target(ctypes.Structure):
    _fields_ = [("kind", c_int), ("pid", c_uint32), ("mode", c_int)]


class _Variant(ctypes.Structure):
    _fields_ = [("vt", c_uint16), ("r", c_uint16 * 3), ("size", c_ulong), ("data", c_void_p)]


class _Format(ctypes.Structure):
    _pack_ = 1
    _layout_ = "ms"
    _fields_ = [("tag", c_uint16), ("channels", c_uint16), ("rate", c_uint32), ("bytes", c_uint32), ("align", c_uint16), ("bits", c_uint16), ("extra", c_uint16)]


_method = functools.lru_cache(None)(lambda types: ctypes.WINFUNCTYPE(c_long, c_void_p, *types))


def _call(thing, index, *args, types=()):
    """Method number index of a COM object. Raises OSError if it fails."""
    table = ctypes.cast(ctypes.cast(thing, POINTER(c_void_p))[0], POINTER(c_void_p))
    result = _method(types)(table[index])(thing, *args)
    if result < 0:
        raise OSError(f"0x{result & 0xffffffff:08X}")
    return result


def _release(obj):
    if obj and obj.value:
        try:
            _call(obj, 2)
        except OSError:
            pass


class _Handler:
    """The object Windows calls when the sound is ready."""

    def __init__(self):
        self.done = threading.Event()
        _PENDING.add(self)

        def query(this, wanted, out):
            known = ctypes.string_at(wanted, 16) in KNOWN
            out[0] = this if known else None
            return 0 if known else -2147467262  # E_NOINTERFACE

        def completed(this, operation):
            self.done.set()
            _PENDING.discard(self)
            return 0
        self.methods = (ctypes.WINFUNCTYPE(c_long, c_void_p, c_void_p, POINTER(c_void_p))(query), ctypes.WINFUNCTYPE(c_ulong, c_void_p)(lambda this: 2),
                        ctypes.WINFUNCTYPE(c_ulong, c_void_p)(lambda this: 1), ctypes.WINFUNCTYPE(c_long, c_void_p, c_void_p)(completed))
        self.table = (c_void_p * 4)(*(ctypes.cast(m, c_void_p) for m in self.methods))
        self.object = c_void_p(ctypes.addressof(self.table))


class GameSound:
    """read() gives what was played since the last time, as 16-bit samples. Windows keeps only 30 ms, so a small thread collects it."""
    LIMIT = RATE * 2 * 60  # bytes; more than a minute behind: something is wrong, and old speech is of no use

    def __init__(self, pid):
        self.parts, self.lock, self.stop, self.error, self._event, ready = [], threading.Lock(), False, None, None, threading.Event()
        self.thread = threading.Thread(target=self._collect, args=(pid, ready), daemon=True)
        self.thread.start()
        if not ready.wait(15):
            self.stop = True
            raise OSError("no answer from Windows")
        if self.error:
            raise self.error

    def _open(self, pid):
        operation, client, capture, event = c_void_p(), c_void_p(), c_void_p(), None
        try:
            target = _Target(1, pid, 0)  # process loopback, this program and the ones it started itself, but not what those start: for Discord it must be the first one, see autostart.discord_pid
            variant = _Variant(vt=65, size=ctypes.sizeof(target), data=ctypes.addressof(target))
            self.handler = _Handler()
            activate = ctypes.OleDLL("mmdevapi").ActivateAudioInterfaceAsync
            activate.argtypes = [c_wchar_p, c_void_p, c_void_p, c_void_p, c_void_p]
            try:
                activate("VAD\\Process_Loopback", CLIENT, byref(variant), byref(self.handler.object), byref(operation))
            except OSError:
                _PENDING.discard(self.handler)
                raise
            if not self.handler.done.wait(10):
                raise OSError("no answer from Windows")
            result = c_long()
            try:
                _call(operation, 3, byref(result), byref(client), types=(c_void_p, c_void_p))
            finally:
                _release(operation)
                operation = c_void_p()
            if result.value < 0:
                raise OSError(f"0x{result.value & 0xffffffff:08X}")
            form = _Format(1, 1, RATE, RATE * 2, 2, 16, 0)
            # shared mode; loopback, tell us when there is something, and let Windows convert to the format we want
            _call(client, 3, 0, 0x00020000 | 0x00040000 | 0x80000000 | 0x08000000, 2_000_000, 0, byref(form), None, types=(c_int, c_uint32, c_int64, c_int64, c_void_p, c_void_p))
            event = k32.CreateEventW(None, False, False, None)
            if not event:
                raise OSError("could not create event")
            _call(client, 13, event, types=(c_void_p,))
            _call(client, 14, CAPTURE, byref(capture), types=(c_void_p, c_void_p))
            _call(client, 10)
            return client, capture, event
        except Exception:
            _release(capture)
            _release(client)
            _release(operation)
            if event:
                k32.CloseHandle(event)
            raise

    def _collect(self, pid, ready):
        client, capture, event, co_init = c_void_p(), c_void_p(), None, False
        try:
            ctypes.OleDLL("ole32").CoInitializeEx(None, 0)
            co_init = True
            client, capture, event = self._open(pid)
            self._event = event
            k32.SetThreadPriority(k32.GetCurrentThread(), 2)  # it does next to nothing, but must not come too late
            ready.set()
            size, data, frames, flags = c_uint32(), c_void_p(), c_uint32(), c_uint32()
            while not self.stop:
                if k32.WaitForSingleObject(event, 200) == 0xFFFFFFFF:
                    raise OSError("wait failed")
                while _call(capture, 5, byref(size), types=(c_void_p,)) >= 0 and size.value:
                    hr = _call(capture, 3, byref(data), byref(frames), byref(flags), None, None, types=(c_void_p,) * 5)
                    if hr == 0x08890001 or not frames.value:  # AUDCLNT_S_BUFFER_EMPTY
                        break
                    part = bytes(frames.value * 2) if flags.value & 2 else ctypes.string_at(data, frames.value * 2)  # 2: silence
                    _call(capture, 4, frames.value, types=(c_uint32,))
                    with self.lock:
                        self.parts.append(part)
        except OSError as e:
            self.error = e
        finally:
            self._event = None
            if client and client.value:
                try:
                    _call(client, 11)
                except OSError:
                    pass
            _release(capture)
            _release(client)
            if event:
                k32.CloseHandle(event)
            if co_init:
                ctypes.OleDLL("ole32").CoUninitialize()
            ready.set()

    def read(self):
        if self.error:
            raise self.error
        with self.lock:
            parts, self.parts = self.parts, []
        return b"".join(parts)[-self.LIMIT:]

    def close(self):
        self.stop = True
        event = self._event
        if event:
            k32.SetEvent(event)
        self.thread.join(2)
