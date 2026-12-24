"""Shortcuts as text, such as "Ctrl+Alt+F7". Windows takes a shortcut away from all other programs, so keys people need are refused."""
import ctypes

from .lang import t

DEFAULT = {"mute": "Ctrl+Alt+F7", "reply": "Ctrl+Alt+F8", "overlay": "Ctrl+Alt+F9", "move": "Ctrl+Alt+F10", "panic": "Ctrl+Alt+F11"}  # "" is switched off
MODS = {"Ctrl": 2, "Alt": 1, "Shift": 4}
ALONE = {**{f"F{n}": 0x6F + n for n in range(1, 25)}, "Pause": 0x13, "Scroll Lock": 0x91, "Insert": 0x2D, "Home": 0x24, "End": 0x23, "Page Up": 0x21, "Page Down": 0x22}
KEYS = {**ALONE, **{chr(c): c for c in (*range(0x30, 0x3A), *range(0x41, 0x5B))}, **{f"Num {n}": 0x60 + n for n in range(10)},
        "Space": 0x20, "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28}
NAMES = {code: name for name, code in KEYS.items()}
NEEDED = {"Ctrl+" + k for k in "ACFNOPSVWXYZ"} | {"Alt+F4", "Alt+Space"}


def parse(text):
    """(modifiers, key code), or None if the text is not a shortcut."""
    *mods, key = str(text).split("+")
    if key in KEYS and all(m in MODS for m in mods) and len(set(mods)) == len(mods):
        return sum(MODS[m] for m in mods), KEYS[key]


def name(mods, code):
    return "+".join([m for m, bit in MODS.items() if mods & bit] + [NAMES[code]]) if code in NAMES else ""


def pretty(text):
    return text.replace("+", " + ") or t("Off")


def typed(mods, code):
    """The character that Ctrl+Alt (the same as AltGr) and this key types on the keyboard in use, if any."""
    if mods & 3 != 3:
        return ""
    held, out = (ctypes.c_ubyte * 256)(), ctypes.create_unicode_buffer(8)
    held[0x11] = held[0x12] = 0x80
    held[0x10] = 0x80 if mods & 4 else 0
    ctypes.windll.user32.ToUnicode(code, 0, held, out, 8, 4)  # 4: leave the real keyboard state alone
    return out.value if out.value.isprintable() else ""


def problem(mods, code):
    """Why this cannot be a shortcut, or "" if it can."""
    text = name(mods, code)
    if not text:
        return t("That key cannot be used")
    if NAMES[code] == "F12":
        return t("Windows keeps F12 for itself")
    if not mods & 3 and NAMES[code] not in ALONE:
        return t("Add Ctrl or Alt, or you could not type it anymore")
    if text in NEEDED:
        return t("{keys} is needed in other programs", keys=pretty(text))
    if typed(mods, code):
        return t("That types {character} on your keyboard", character=typed(mods, code))
    return ""


def clean(saved):
    """Settings from a file: anything wrong becomes the default, and no two are the same."""
    saved, result = saved if isinstance(saved, dict) else {}, {}
    for action, default in DEFAULT.items():
        text = saved.get(action, default)
        keys = parse(text) if text else None
        text = "" if text == "" else name(*keys) if keys and not problem(*keys) else default
        result[action] = "" if text in result.values() else text
    return result
