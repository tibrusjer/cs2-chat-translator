"""The OBS side: installing the plugin, and writing the messages its layer shows."""
import json
import os
import shutil
import time
from pathlib import Path

from .paths import ROOT
from .style import TEAMS

SOURCE = ROOT / "obs-plugin"
PLUGIN = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "obs-studio" / "plugins" / "cs2-chat-translator"
FILES = {"cs2-chat-translator.dll": "bin/64bit", "overlay.html": "data"}
HEIGHT = 0.42  # the layer's share of the picture height, as in plugin.c


def installed():
    return all((PLUGIN / folder / name).is_file() for name, folder in FILES.items())


def install():
    for name, folder in FILES.items():
        (PLUGIN / folder).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / name, PLUGIN / folder / name)


def refresh():
    """Brings an installed overlay page up to date with this version of the app."""
    page = PLUGIN / FILES["overlay.html"] / "overlay.html"
    if installed() and page.read_bytes() != (SOURCE / page.name).read_bytes():
        shutil.copyfile(SOURCE / page.name, page)


def remove():
    """Deletes only what this app put there. The DLL goes first: if OBS has it open, nothing is removed."""
    for name, folder in [*FILES.items(), ("messages.js", "data")]:
        (PLUGIN / folder / name).unlink(missing_ok=True)
    for folder in ("bin/64bit", "bin", "data", "."):
        try:
            (PLUGIN / folder).rmdir()
        except OSError:
            pass


class Feed:
    def __init__(self, settings, screen_height):
        self.settings, self.screen_height, self.messages = settings, screen_height, []

    def add(self, msg, translation, language):
        self.messages = self.messages[-19:] + [{"time": time.time(), "channel": msg.channel, "name": msg.name, "language": language,
                                                "text": translation or msg.text, "original": msg.text if translation else None}]
        self.write()

    def drop(self, player):
        self.messages = [m for m in self.messages if m["name"] != player]
        self.write()

    def clear(self):
        self.messages = []
        self.write()

    def write(self):
        if not installed():
            return
        style = self.settings["style" if self.settings["obs_same"] else "obs_style"]
        pixels = style["size"] * 96 / 72 / self.screen_height * 1.4  # streams are watched smaller than you play
        data = {"seconds": self.settings["seconds"], "max_lines": self.settings["max_lines"], "messages": self.messages, "teams": TEAMS,
                "style": {**style, "size": pixels / HEIGHT}}
        target = PLUGIN / "data" / "messages.js"
        fresh = target.with_suffix(".tmp")
        for _ in range(5):
            try:
                fresh.write_text(f"feed({json.dumps(data)});", "utf-8")  # json.dumps keeps it ASCII
                os.replace(fresh, target)
                return
            except OSError:  # OBS is reading it this very moment
                time.sleep(0.01)
