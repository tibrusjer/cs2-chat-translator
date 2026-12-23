"""Stops the build if the program does not contain the present icon: PyInstaller can reuse an older one."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
icon = (ROOT / "cs2trans" / "icon.ico").read_bytes()
program = (ROOT / "dist" / "CS2 Chat Translator" / "CS2 Chat Translator.exe").read_bytes()
for i in range(struct.unpack_from("<H", icon, 4)[0]):
    size, start = struct.unpack_from("<II", icon, 6 + 16 * i + 8)
    if icon[start:start + size] not in program:
        sys.exit("The program has another icon than cs2trans/icon.ico")
