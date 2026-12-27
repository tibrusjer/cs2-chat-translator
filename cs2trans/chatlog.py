"""Finds and follows CS2's console.log. Only reads a text file; never touches the game process."""
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

# CS2 puts an invisible left-to-right mark (U+200E) right after the player name,
# which reliably separates chat from every other console line.
CHAT = re.compile(
    r"^(?:\d\d/\d\d (?P<time>\d\d:\d\d:\d\d)\s+)?\[(?P<channel>[^\]]+)\] (?P<name>.*?)\u200e"
    r"(?:\ufe6b(?P<place>.*?))?(?P<dead> \[[^\]]+\])?: (?P<text>.*)$"
)

STATE = re.compile(rb"ChangeGameUIState: CSGO_GAME_UI_STATE_(\w+) -> CSGO_GAME_UI_STATE_(\w+)")  # MAINMENU, LOADINGSCREEN, INGAME, PAUSEMENU

JOINED = re.compile(rb"(?:\d\d/\d\d [\d:]{8}\s+)?+(?!\[SteamNetSockets\])(.{1,128}) connected\s*")  # a player, also one who never writes


@dataclass
class ChatMessage:
    time: str
    channel: str
    name: str
    dead: bool
    text: str


def parse_line(line):
    m = CHAT.match(line.lstrip("\ufeff").rstrip("\r\n"))
    if not m or not m["text"].strip():
        return None
    return ChatMessage(m["time"] or "", m["channel"], m["name"].strip(), bool(m["dead"]), m["text"].strip())


GAME = Path("steamapps/common/Counter-Strike Global Offensive")


def _steam_folders():
    import winreg
    for root, key, name in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(root, key) as k:
                yield Path(winreg.QueryValueEx(k, name)[0])
        except OSError:
            pass
    yield Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"


def steam_name(folders=None, account=None):
    """The name of whoever is logged in to Steam, or else was last, from Steam's own list of accounts on this PC. "" if there is none. Nothing else in that list is used."""
    if account is None:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as k:
                account = winreg.QueryValueEx(k, "ActiveUser")[0]
        except OSError:
            account = 0
    for steam in folders or _steam_folders():
        try:
            lines = (steam / "config" / "loginusers.vdf").read_text("utf-8", errors="replace").splitlines()
        except OSError:
            continue
        users, one = {}, {}
        for line in lines:
            if m := re.fullmatch(r'\s*"(\d{17})"\s*', line):
                one = users[int(m[1])] = {}
            elif m := re.fullmatch(r'\s*"(\w+)"\s+"((?:[^"\\]|\\.)*)"\s*', line):
                one[m[1].lower()] = re.sub(r"\\(.)", r"\1", m[2])
        now = users.get(account + 76561197960265728) if account else None
        now = now or max(users.values(), key=lambda u: (u.get("mostrecent") == "1" or u.get("autologin") == "1", int(u.get("timestamp") or 0) if (u.get("timestamp") or "0").isdigit() else 0), default={})
        if now.get("personaname", "").strip():
            return now["personaname"].strip()
    return ""


def find_game(steam_folders=None):
    """CS2's install folder, or None. Looks through every Steam library."""
    leftovers = []
    for steam in steam_folders or _steam_folders():
        libraries = [steam]
        try:
            vdf = (steam / "steamapps" / "libraryfolders.vdf").read_text("utf-8", "replace")
            libraries += [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"(.+?)"', vdf)]
        except OSError:
            pass
        for library in libraries:
            if (library / GAME / "game" / "csgo").is_dir():
                if (library / "steamapps" / "appmanifest_730.acf").is_file():
                    return library / GAME
                leftovers.append(library / GAME)  # a folder left behind after the game was moved
    return leftovers[0] if leftovers else None


def game_from_choice(chosen):
    """The install folder for whatever the user picked: the game folder, one inside it, or a Steam library. None if it is not CS2."""
    chosen = Path(chosen)
    for folder in (chosen, *chosen.parents):
        if (folder / "game" / "csgo").is_dir():
            return folder
    for inside in (GAME, Path(*GAME.parts[1:]), Path(GAME.name)):
        if (chosen / inside / "game" / "csgo").is_dir():
            return chosen / inside
    return None


def console_log(game):
    return Path(game) / "game" / "csgo" / "console.log"


def find_console_log():
    game = find_game()
    return console_log(game) if game else None


class LogFollower(threading.Thread):
    """Calls on_message for each chat line appended after start."""

    def __init__(self, path, on_message, interval=0.25, on_state=None, active=None, on_join=None):
        super().__init__(daemon=True)
        self.path, self.on_message, self.interval, self.on_state, self.active = Path(path), on_message, interval, on_state, active
        self.on_join = on_join  # the name of a player who came in
        self._was_active = True
        self.stopped = threading.Event()
        self.rest = b""
        self.pos = self._size()  # skip old chat

    def _size(self):
        try:
            with open(self.path, "rb") as f:
                return f.seek(0, os.SEEK_END)
        except OSError:
            return 0

    MAX_READ = 2_000_000  # skip ahead if the game dumps megabytes of console spew at once

    def poll(self):
        if self.active and not self.active():
            self._was_active = False
            return
        if not self._was_active:
            self._was_active = True
            self.pos, self.rest = self._size(), b""
            return
        # Reopened every time so we never hold a handle that could block CS2 from replacing the file.
        try:
            with open(self.path, "rb") as f:
                size = f.seek(0, os.SEEK_END)
                if size < self.pos:  # game restarted and began a new log
                    self.pos, self.rest = 0, b""
                if size == self.pos:
                    return
                jumped = size - self.pos > self.MAX_READ
                if jumped:
                    self.pos, self.rest = size - 262_144, b""
                f.seek(self.pos)
                data = f.read(size - self.pos)
        except OSError:
            return
        self.pos += len(data)
        if jumped and b"\n" in data:
            data = data.split(b"\n", 1)[1]
        *lines, self.rest = (self.rest + data).split(b"\n")
        if len(self.rest) > 65_536:
            self.rest = b""
        for raw in lines:
            if b"\xe2\x80\x8e" in raw:
                msg = parse_line(raw.decode("utf-8", "replace"))
                if msg:
                    self.on_message(msg)
                    continue
            if self.on_state and b"ChangeGameUIState:" in raw and (state := STATE.search(raw)):
                self.on_state(state[1].decode(), state[2].decode())
            elif self.on_join and b" connected" in raw[-12:] and (joined := JOINED.fullmatch(raw)):
                self.on_join(joined[1].decode("utf-8", "replace").strip())

    def run(self):
        while not self.stopped.wait(self.interval):
            self.poll()

    def stop(self):
        self.stopped.set()
