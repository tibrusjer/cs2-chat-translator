"""The OBS side: installing the plugin, and writing the messages its layer shows."""
import json
import os
import time
from pathlib import Path

from . import rude
from .paths import ROOT
from .style import TEAMS

SOURCE = ROOT / "obs-plugin"
PLUGIN = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "obs-studio" / "plugins" / "cs2-chat-translator"
FILES = {"cs2-chat-translator.dll": "bin/64bit", "overlay.html": "data"}
VOICE = "voice.html"  # the same page again: the layer for voice chat
SPLIT = "split"  # this file tells the plugin that voice chat has its own layer
HEIGHT = 0.42  # the layer's share of the picture height, as in plugin.c


def installed():
    return all((PLUGIN / folder / name).is_file() for name, folder in FILES.items())


def install():
    for folder in FILES.values():
        (PLUGIN / folder).mkdir(parents=True, exist_ok=True)
    _copy()


def refresh():
    """Brings an installed plugin up to date with this version of the app."""
    if installed():
        _copy()


def _copy():
    """Only what is different. The DLL goes last: that fails while OBS has it open."""
    for source, target in (("overlay.html", "data/overlay.html"), ("overlay.html", f"data/{VOICE}"), ("cs2-chat-translator.dll", "bin/64bit/cs2-chat-translator.dll")):
        new, target = (SOURCE / source).read_bytes(), PLUGIN / target
        if not target.is_file() or target.read_bytes() != new:
            target.write_bytes(new)


def remove():
    """Deletes only what this app put there. The DLL goes first: if OBS has it open, nothing is removed."""
    for name, folder in [*FILES.items(), ("messages.js", "data"), (VOICE, "data"), (SPLIT, "data")]:
        (PLUGIN / folder / name).unlink(missing_ok=True)
    for folder in ("bin/64bit", "bin", "data", "."):
        try:
            (PLUGIN / folder).rmdir()
        except OSError:
            pass


class Feed:
    def __init__(self, settings, screen_height):
        self.settings, self.screen_height, self.messages = settings, screen_height, []
        self.hidden = False  # the streamer wants everything gone, now

    def add(self, msg, translation, language, spoken=None):
        """language: as it is shown. spoken: its English name, for the filter."""
        if self.hidden:
            return
        self.messages = self.messages[-39:] + [{"time": time.time(), "channel": msg.channel, "name": msg.name, "language": language,
                                                "text": translation or msg.text, "original": msg.text if translation else None, "spoken": spoken, "target": self.settings["language"]}]
        self.write()

    def drop(self, player):
        self.messages = [m for m in self.messages if m["name"] != player]
        self.write()

    def hide(self, on):
        """What was there does not come back afterwards."""
        self.hidden = on
        self.clear()

    def clear(self):
        self.messages = []
        self.write()

    def for_viewers(self, m):
        name, text, translation = rude.clean(self.settings["obs_filter"], m["name"], m["original"] or m["text"], m["text"] if m["original"] else None, m["spoken"], m["target"])
        return {**{k: v for k, v in m.items() if k not in ("spoken", "target")}, "name": name, "text": translation or text, "original": text if translation else None}

    def write(self):
        if not installed():
            return
        s = self.settings
        text = s["style" if s["obs_same"] else "obs_style"]
        voice = (s["obs_voice_style"] or text) if not s["obs_same"] else s["voice_style"] if s["voice_apart"] else text
        look = lambda style: {**style, "size": style["size"] * 96 / 72 / self.screen_height * 1.4 / HEIGHT}  # streams are watched smaller than you play
        shown = [self.for_viewers(m) for m in self.messages if s["obs_voice" if m["channel"] == "VOICE" else "obs_text"]]
        data = {"seconds": s["seconds"], "max_lines": s["max_lines"], "messages": shown, "teams": TEAMS, "split": s["obs_split"], "style": look(text), "voice_style": look(voice)}
        split = PLUGIN / "data" / SPLIT
        try:
            split.touch() if s["obs_split"] else split.unlink(missing_ok=True)
        except OSError:
            pass  # next time
        target = PLUGIN / "data" / "messages.js"
        fresh = target.with_suffix(".tmp")
        for _ in range(5):
            try:
                fresh.write_text(f"feed({json.dumps(data)});", "utf-8")  # json.dumps keeps it ASCII
                os.replace(fresh, target)
                return
            except OSError:  # OBS is reading it this very moment
                time.sleep(0.01)
