import argparse
import ctypes
import dataclasses
import json
import os
import queue
import re
import threading
import time
from collections import deque
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError

from PySide6.QtCore import QObject, Qt, Signal

from . import __version__, autostart, dialogs as filedialog, dialogs as messagebox, heard, hotkeys, lang, lists, model, obs, problems, report, rude, said, update, voice
from .chatwindow import ChatWindow
from .chatlog import ChatMessage, LogFollower, console_log, find_game, game_from_choice, steam_name
from .corrections import Corrections, key
from .lang import mark, name as language_name, t
from .languages import LANGUAGES
from .overlay import Overlay, VoiceSettings, only_gathering, place, silent, from_pixels, screen_pixels
from .paths import DATA, INSTALLED, NAME, ROOT
from .reply import QUICK, ReplyWindow
from .share import Sharer, safe_to_share, teaches
from .style import clean
from .translator import Translator
from .tray import Tray, show_running_app
from .unknown import MARKED, UnknownLog
from .voice import Voice
from .widgets import RootWindow, Var, clipboard_get, clipboard_set
from .window import Window

SETTINGS_FILE = DATA / "settings.json"
UNKNOWN_FILE = DATA / "unknown_phrases.csv"
SHARE_FILE = DATA / "share_waiting.json"
TRAIN_FILE = "training_waiting.json"  # next to it
CORRECTIONS_FILE = "my_translations.json"  # next to the settings
MISHEARD_FILE = "my_voice_corrections.json"
DEFAULTS = {"on": True, "language": "English", "app_language": "", "quick": None, "guide_done": False, "seconds": 14, "max_lines": 7, "style": {}, "obs_same": True, "obs_custom": False, "obs_style": {}, "obs_text": True, "obs_voice": True, "obs_split": False, "obs_filter": "", "filter": "", "auto_mute": 0, "obs_voice_style": {},
            "only_translated": True, "log_unknown": True, "check_updates": True, "update_lists": True, "share": False, "share_asked": False, "train": False, "gather_only": False, "gather_voice": False, "ignore_name": "", "show_own": True, "game_folder": "", "muted": [],
            "reply_language": "Russian", "to_tray": False, "tray_explained": False, "hotkeys": {}, "x": 20, "right": 0, "bottom": 0, "top": 0, "grow_down": False, "voice": False, "voice_agreed": False, "voice_model": "parakeet", "voice_folder": "", "voice_apart": False, "voice_style": {}, "voice_place": {},
            "voice_discord": False, "voice_program": "", "voice_hidden": [], "retry": False, "chat_window": False, "chat_place": "", "places_scaled": False}


def load_settings():
    try:
        saved = json.loads(SETTINGS_FILE.read_text("utf-8"))
    except (OSError, ValueError):
        mine = lang.CHAT.get(lang.windows(), "English")  # first start: who has a Russian Windows wants to read Russian
        saved = {"language": mine, "reply_language": "English" if mine == "Russian" else "Russian"}
    else:
        saved.setdefault("guide_done", True)  # knows the app from an earlier version
        saved.setdefault("show_own", not saved.get("ignore_name"))  # in earlier versions, a name there meant: leave my messages out
        saved.setdefault("voice_agreed", bool(saved.get("voice")) and not saved.get("gather_voice"))
    s = {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}
    if saved.get("log_path") and not s["game_folder"]:  # setting used by earlier versions
        s["game_folder"] = str(game_from_choice(saved["log_path"]) or "")
    earlier = {"size": "font_size", "opacity": "opacity", "show_original": "show_original", "show_language": "show_language"}
    s["style"] = clean(s["style"] or {new: saved[old] for new, old in earlier.items() if old in saved})
    s["obs_style"] = clean(s["obs_style"] or s["style"])
    s["voice_style"] = clean(s["voice_style"] or s["style"])
    s["obs_voice_style"] = clean(s["obs_voice_style"] or s["obs_style"])
    if not isinstance(s["voice_place"], dict) or set(s["voice_place"]) != {"x", "right", "bottom", "top", "grow_down"} or not all(isinstance(v, int) for v in s["voice_place"].values()):
        s["voice_place"] = {}
    s["hotkeys"] = hotkeys.clean(s["hotkeys"])
    for key in ("language", "reply_language"):
        if s[key] not in LANGUAGES:
            s[key] = DEFAULTS[key]
    if s["app_language"] not in lang.APP_LANGUAGES:
        s["app_language"] = ""  # the same as Windows
    s["voice_program"] = s["voice_program"] if re.fullmatch(r"[^\\/:*?\"<>|]{1,100}\.exe", str(s["voice_program"]), re.I) else ""
    s["quick"] = [str(x)[:120] for x in s["quick"]][:8] if isinstance(s["quick"], list) else None
    s["auto_mute"] = s["auto_mute"] if s["auto_mute"] in rude.AUTO_MUTE else 0
    for key in ("filter", "obs_filter"):
        s[key] = s[key] if s[key] in rude.LEVELS else ""
    s["voice_hidden"] = [n for n in LANGUAGES if n in s["voice_hidden"]] if isinstance(s["voice_hidden"], list) else []
    s["muted"] = [str(n) for n in s["muted"]] if isinstance(s["muted"], list) else []
    return s


ASK_AFTER = 1500  # milliseconds after the first start


class TestMessage(ChatMessage):
    """From the "Show test message" button. Only goes on screen: nobody wrote it, so it is not a player, chat history or an unknown phrase."""


class VoiceMessage(ChatMessage):
    """Something said in voice chat. Nobody knows by whom, and it may be misheard: not a player, not an unknown phrase, and never shared."""


class Retry:
    """A message from the Text page whose language the app got wrong, and the right one."""
    def __init__(self, entry, language):
        self.entry, self.language = entry, language


class NewLists:
    """New slang came in: the translating thread reads the lists again."""


class Gathering:
    """Only gathering was switched on or off."""


class Reheard(Retry):
    """A line of the Voice page that was misheard, and what was really said (in place of the language)."""


class _UiBridge(QObject):
    """Wakes Qt's main thread instantly whenever a worker thread calls self.ui.put(...)."""

    wake = Signal()


class _UiQueue(queue.Queue):
    def __init__(self, bridge):
        super().__init__()
        self._bridge = bridge

    def put(self, item, block=True, timeout=None):
        super().put(item, block, timeout)
        self._bridge.wake.emit()


class App:
    def __init__(self, log_path=None, with_game=False):
        self.settings = load_settings()
        lang.use(self.settings["app_language"])
        self.root = RootWindow()
        if not self.settings["places_scaled"]:
            from_pixels(self.settings)
            self.settings["places_scaled"] = True
        self._ui_bridge = _UiBridge(self.root)
        self._ui_bridge.wake.connect(self._drain_ui, Qt.ConnectionType.QueuedConnection)
        self.incoming, self.replies, self.ui = queue.Queue(), queue.Queue(), _UiQueue(self._ui_bridge)
        self.fixed_log = log_path
        self.follower = None
        self.tray = self.new_version = None
        self.model_state, self.model_text = "", ""  # "missing", "failed" (does not load) or "downloading"; and what to say about it
        self.model_changed, self.model_stop = threading.Event(), threading.Event()
        self.update_text = self.update_check = ""  # update_check: "checking", "newest", "failed", "error" or "limit" (until update_again), after a click on the button
        self.update_again = ""
        self.update_text, self.log_missing, self.game_found = "", False, False
        self.closing = False
        self.quick_for = None
        self.taken, self.before = set(), None  # shortcuts another program has; what to go back to if a new one is taken
        self.restyle_timer = None
        self.steam_name = steam_name()
        self.players, self.players_lock = {}, threading.Lock()  # everyone who has written, newest last
        self.joined = {}  # everyone who came into the match, also who never writes; only to keep their names out of what is sent
        self.last_shown = self.last_language = None
        self.unknown = UnknownLog(UNKNOWN_FILE)
        self.sharer = Sharer(SHARE_FILE)
        self.samples = Sharer(SHARE_FILE.with_name(TRAIN_FILE), self.sharer.url, "/samples")
        self.corrections = Corrections(SETTINGS_FILE.with_name(CORRECTIONS_FILE))
        self.misheard = heard.Learned(SETTINGS_FILE.with_name(MISHEARD_FILE))
        self.slurs = {}  # player: how many in this match
        self.history, self.heard_count = deque(maxlen=200), 0  # this session's chat; never saved
        self.voices = deque(maxlen=200)  # and what was said

        self.root.setWindowTitle(f"CS2 Chat Translator {__version__}")
        self.window = Window(self)
        self.root.set_close_handler(self.close)
        if not self.settings["bottom"]:
            self.settings["bottom"] = place(self.root, False)["bottom"]
        if not SETTINGS_FILE.exists():  # never part of a release, so an update cannot replace it
            self.save()
        self.overlay, self.voice_overlay = Overlay(self.root, self.settings, self.save), None
        if self.settings["voice_apart"]:
            self.set_voice_apart(True)
        self.reply = ReplyWindow(self.root, lambda text, language: (self.replies.put((text, language)), self.incoming.put(None)), lambda: self.last_language, self.settings, self.quick)
        self.feed = obs.Feed(self.settings, screen_pixels())
        try:
            obs.refresh()
        except OSError:
            pass  # OBS is using it; next time
        self.feed.clear()
        self.voice = Voice(lambda text, discord=False: self.incoming.put(VoiceMessage("", "VOICE", "Discord" if discord else t("Teammate"), False, text)), lambda: self.ui.put(self.window.sync))
        self.status, self.log_status = Var(""), Var("")
        self.say(mark("Loading the translation model…"))
        self.status.on_change(lambda *_: self.window.sync())
        self.follow()
        if not with_game:
            self.show()
        threading.Thread(target=self.work, daemon=True).start()
        threading.Thread(target=self.run_tray, daemon=True).start()
        threading.Thread(target=self.sharer.run, args=(lambda: self.settings["on"] and self.settings["share"],), daemon=True).start()
        threading.Thread(target=self.samples.run, args=(lambda: self.settings["on"] and self.settings["train"],), daemon=True).start()
        if self.settings["voice_model"] not in voice.MODELS and not (self.settings["voice_model"] == "own" and self.settings["voice_folder"]):
            self.settings["voice_model"] = DEFAULTS["voice_model"]
        self.voice_getting, self.voice_text, self.voice_stop = "", {}, threading.Event()  # the speech model being downloaded, and what to say about each
        threading.Thread(target=self.voice.run, daemon=True).start()
        self.apply_voice()
        self.chat = None
        if self.settings["chat_window"]:
            self.set_chat_window(True)
        self.root.after(3000, self.look_for_update)
        self.root.after(20000, self.look_for_slang)
        threading.Thread(target=update.clean_up, daemon=True).start()
        if self.settings["guide_done"] and not with_game:  # otherwise after the guide
            self.root.after(ASK_AFTER, self.ask_share_once)
        if with_game:
            self.root.after(5000, self.follow_game)

    def say(self, text, /, **values):
        """The line at the top of the Text page. text is English; the window picks the colour by it."""
        self.said = text, values
        self.status.set(t(text, **values))

    # ---- settings ----
    def quick(self):
        """The quick replies: the user's own, or ready-made ones in their language."""
        if self.settings["quick"] is not None:
            return self.settings["quick"]
        if self.quick_for != self.settings["language"]:
            self.quick_for, book = self.settings["language"], said.load().get(LANGUAGES[self.settings["language"]])
            self.quick_ready = [book.say(*(("rush {p}", {"p": "B"}) if q == "rush B" else (q, {}))) for q in QUICK] if book else list(QUICK)
        return self.quick_ready

    def set_quick(self, lines):
        self.settings["quick"] = lines
        self.save()

    def set_app_language(self, code):
        """The drop-down that calls this is part of the window that is drawn again, so it gets to finish first."""
        self.settings["app_language"] = code
        self.save()
        self.root.after(10, self.speak)

    def speak(self):
        lang.use(self.settings["app_language"])
        self.reply.build()
        self.window.rebuild()
        self.update_check = ""
        self.say(self.said[0], **self.said[1])
        self.say_log()
        self.overlay.apply()
        if self.overlay.partner:
            self.overlay.partner.apply()
        if self.chat:
            self.chat.apply()
        if self.tray:
            self.tray.menu = self.menu()

    def set(self, key, value):
        self.settings[key] = value
        if key == "language" and value == self.settings["reply_language"]:  # nobody needs a reply in their own language
            self.settings["reply_language"] = "Russian" if value == "English" else "English"
        self.restyled()

    def set_voice_apart(self, on):
        """Voice chat in a box of its own, or together with the text."""
        if on and not self.voice_overlay:
            if not self.settings["voice_place"]:  # the first time: the look of the text, at the other side
                self.settings["voice_place"] = place(self.root, True)
                self.settings["voice_style"].update(self.settings["style"])
            self.voice_overlay = Overlay(self.root, VoiceSettings(self.settings), self.save, voice=True)
            self.voice_overlay.finish = self.overlay.toggle_move
        self.settings["voice_apart"] = on
        self.overlay.set_partner(self.voice_overlay if on else None)
        self.save()

    def ask_voice(self, on):
        """The switch on the Voice page. Says first what it costs. Returns whether it is on now."""
        on = on and messagebox.askyesno(t("Turn on voice chat?"), t("This may hurt the performance of your game.\n\nUnderstanding speech uses your processor while someone talks, and 400 to 2000 MB of memory while CS2 runs, depending on the speech model. "
                                        "On a PC that is already working hard, the game can stutter or lose frames. If you notice that, switch it off again.\n\nTurn it on?"), icon="warning")
        self.settings["voice_agreed"] = self.settings["voice_agreed"] or on
        self.settings["gather_voice"] = False  # the user decided it: it stays like this after gathering
        self.set_voice(on)
        return on

    def quick_voice(self):
        """In the tray menu: asks only the first time, and leads to the Voice page when there is no speech model yet."""
        on = not self.settings["voice"]
        there = on and self.downloaded_voice()
        if on and not there:
            self.show()
            self.window.go("Voice")
            return
        if on:
            self.settings["voice_model"] = there
            if not self.settings["voice_agreed"]:
                self.show()
                self.ask_voice(True)
                return
        self.settings["gather_voice"] = False
        self.set_voice(on)

    def quick_gather(self):
        on = not only_gathering(self.settings)
        if on and not self.settings["train"]:  # there is a question to answer first
            self.show()
        self.gather(on)

    def downloaded_voice(self):
        """The chosen speech model if it is there, or else another one that is."""
        chosen = self.settings["voice_model"]
        for name in (chosen, *(m for m in voice.MODELS if m != chosen)):
            if (name != "own" or self.settings["voice_folder"]) and not voice.missing(self.voice_name(name)):
                return name
        return None

    def my_name(self):
        """What the user is called in the game: as they typed it, or else as in Steam."""
        return self.settings["ignore_name"].strip() or self.steam_name

    def set_my_name(self, name):
        name = name.strip()
        self.set("ignore_name", "" if name == self.steam_name else name)

    def voice_name(self, key=None):
        """How voice.py knows a speech model: by its key, or the user's own one by its folder."""
        key = key or self.settings["voice_model"]
        return str(self.settings["voice_folder"]) if key == "own" else key

    def choose_own_voice(self):
        folder = not self.voice_getting and filedialog.askdirectory(parent=self.root, title=t("Your own model"), initialdir=self.settings["voice_folder"] or None)
        if not folder:
            return
        if not voice.kind_of(folder):
            self.voice_text = {"own": t("The app cannot use this folder. It must hold the unpacked files of a model for sherpa-onnx or Vosk: the .onnx files with tokens.txt, or a Vosk folder with am/final.mdl.")}
            self.window.sync()
            return
        self.settings["voice_folder"] = folder
        if self.settings["voice_model"] == "own":  # the other one is not used any more
            self.voice.set(False, self.voice_name(), self.discord())
        self.save()
        self.pick_voice("own")

    def set_voice(self, on):
        self.settings["voice"] = on
        self.save()
        self.apply_voice()
        self.window.sync()

    def apply_voice(self):
        self.voice.set(self.settings["on"] and self.settings["voice"], self.voice_name(), self.discord())

    def discord(self):
        """What the helper listens to besides the game: a program, "auto" for Discord, or None."""
        return (self.settings["voice_program"] or "auto") if self.settings["voice_discord"] else None

    def set_filter(self, key, level):
        """key: "filter" for the game, "obs_filter" for the stream. Also for what is there already, except in the overlay, where it is gone in a moment."""
        self.settings[key] = level
        self.save()
        self.feed.write()
        if self.chat:
            self.chat.refresh()

    def set_voice_hidden(self, languages):
        """What is said in these languages is left out: of the Voice page, the overlay, the stream and the chat window."""
        self.settings["voice_hidden"] = languages
        self.save()
        self.window.sync()

    def set_voice_program(self, name):
        """The user says which program Discord is. "": the app looks for it."""
        self.settings["voice_program"] = name
        self.set_voice(self.settings["voice"])

    def set_discord(self, on):
        """Listens to Discord too, or not any more."""
        self.settings["voice_discord"] = on
        self.set_voice(self.settings["voice"])

    def set_chat_window(self, on):
        """The chat in a window of its own, for a second screen."""
        if on and not self.chat:
            self.chat = ChatWindow(self.root, self.settings, lambda: sorted([*self.history, *self.voices], key=lambda e: e["at"]), self.save, lambda: self.set_chat_window(False))
        elif not on and self.chat:
            self.chat.close()
            self.chat = None
        self.settings["chat_window"] = on
        self.save()
        self.window.sync()

    def set_retry(self, on):
        self.settings["retry"] = on
        self.save()
        if "Text" in self.window.pages:
            self.window.history.refresh()

    def retry(self, entry, language):
        """The user says in which language a message is; it is translated again."""
        self.incoming.put(Retry(entry, language))

    def rehear(self, entry, said):
        """The user knows what was said: for this line, and for the same words from now on."""
        try:
            self.misheard.learn(entry["msg"].text, said)
        except OSError as e:
            messagebox.showerror(t("Could not save your correction"), str(e))
            return
        self.incoming.put(Reheard(entry, said))

    def reheard(self, entry, said, result, language, why):
        entry["msg"].text = said
        entry.update(result=result, language=language, why=why)
        if "Voice" in self.window.pages:
            self.window.voices.changed(entry)
        if self.chat:
            self.chat.refresh()

    def retried(self, entry, result, language, why):
        entry.update(result=result, language=language, why=why)
        if "Text" in self.window.pages:
            self.window.history.changed(entry)
        if self.chat:
            self.chat.refresh()

    def pick_voice(self, name):
        """The button of a speech model: uses it, downloads it first, or stops that download."""
        if self.voice_getting:
            if self.voice_getting == name:
                self.voice_stop.set()
            return
        real, own = self.voice_name(name), name == "own"
        if not own and not voice.missing(name):
            self.settings["voice_model"] = name
            self.set_voice(self.settings["voice"])
            return
        self.voice_stop.clear()
        self.voice_getting, self.voice_text, shown = name, {name: t("Starting…")}, -1
        self.window.sync()

        def progress(done, total):
            nonlocal shown
            if done * 200 // total != shown:
                shown = done * 200 // total
                text = t("{percent}   ({done} of {total} MB)", percent=f"{done / total:.0%}", done=done // 1_000_000, total=total // 1_000_000)
                self.ui.put(lambda: self.voice_getting == name and (self.voice_text.update({name: text}), self.window.sync()))

        def ended(text):
            self.voice_getting, self.voice_text = "", {name: text}
            if not text:
                self.settings["voice_model"] = name
                self.set_voice(self.settings["voice"])
                if only_gathering(self.settings):
                    self.gather_voice()
            self.window.sync()

        def get():
            try:
                voice.download(real, progress, self.voice_stop.is_set)
                text = ""
                if own:
                    self.ui.put(lambda: (self.voice_text.update({name: t("Checking the model…")}), self.window.sync()))
                    wrong = voice.check(real)
                    text = t("This model does not work: {error}", error=wrong) if wrong else ""
            except model.Stopped:
                text = t("Stopped. The next time it goes on from there.")
            except Exception as e:
                text = model.explain(e)
            self.ui.put(lambda: ended(text))
        threading.Thread(target=get, daemon=True).start()

    def restyled(self):
        """While a slider is dragged this runs many times a second, so the files wait for a short pause."""
        self.overlay.apply()
        if self.overlay.partner:
            self.overlay.partner.apply()
        if self.chat:
            self.chat.apply()
        if self.restyle_timer:
            self.root.after_cancel(self.restyle_timer)
        self.restyle_timer = self.root.after(120, self.restyle_done)

    def restyle_done(self):
        self.restyle_timer = None
        self.feed.write()
        self.save()

    def save(self):
        temp = SETTINGS_FILE.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps(self.settings, indent=2, ensure_ascii=False), "utf-8")
            os.replace(temp, SETTINGS_FILE)
        except OSError as e:
            problems.note(e)
            temp.unlink(missing_ok=True)

    def choose_game(self):
        start = self.settings["game_folder"] or find_game() or "/"
        chosen = filedialog.askdirectory(title=t("Choose the Counter-Strike 2 folder"), initialdir=str(start), mustexist=True)
        if not chosen:
            return
        game = game_from_choice(chosen)
        if not game:
            messagebox.showwarning(t("CS2 not found there"), t("That folder does not contain Counter-Strike 2.\n\nIn Steam: right-click "
                                   "Counter-Strike 2 > Manage > Browse local files, and choose that folder."))
            return
        self.settings["game_folder"] = str(game)
        self.save()
        self.follow()

    def auto_game(self):
        self.settings["game_folder"] = ""
        self.save()
        self.follow()

    def watched_log(self):
        """(console.log or None, how it was found)."""
        if self.fixed_log:
            return Path(self.fixed_log), mark("chosen at start")
        own = self.settings["game_folder"]
        if own and game_from_choice(own):
            return console_log(own), mark("chosen by you")
        game = find_game()
        how = mark("your folder is gone, so it was detected automatically") if own else mark("detected automatically")
        return (console_log(game) if game else None), how

    # ---- new versions ----
    def look_for_update(self):
        def look():
            try:
                new = update.check()
            except Exception:  # offline, or GitHub has a bad day; tomorrow again
                return
            if new:
                self.ui.put(lambda: self.offer_update(new))
        if self.settings["check_updates"] and not self.new_version:
            threading.Thread(target=look, daemon=True).start()
        self.root.after(24 * 3600 * 1000, self.look_for_update)

    def look_for_slang(self):
        """New slang and corrections from the developers, once a day."""
        def look():
            try:
                if lists.fetch():
                    self.incoming.put(NewLists())
            except Exception:  # offline, or a damaged file; tomorrow again
                pass
        if self.settings["update_lists"]:
            threading.Thread(target=look, daemon=True).start()
        self.root.after(24 * 3600 * 1000, self.look_for_slang)

    # ---- the translation model ----
    def load_model(self):
        """In the translating thread: waits until there is a model that works."""
        waited = False
        while True:
            state, text = "missing", ""
            try:
                model.use()
            except OSError as e:  # full disk, for example
                text = str(e)
            if not model.missing():
                try:
                    translator = Translator(self.settings["language"])
                    break
                except Exception as e:
                    state, text = "failed", str(e)
            self.ui.put(lambda s=state, t=text: self.model_is(s, t))
            waited = True
            self.model_changed.wait()
            self.model_changed.clear()
            self.ui.put(lambda: self.model_is("", ""))
        if waited:  # chat from minutes ago is of no use now
            while True:
                try:
                    item = self.incoming.get_nowait()
                except queue.Empty:
                    break
                if isinstance(item, tuple):
                    self.replies.put(item)
            if not self.replies.empty():
                self.incoming.put(None)
        return translator

    def model_is(self, state, text=""):
        self.model_state, self.model_text = state, text
        self.say({"missing": mark("Download the translation model to start"), "failed": mark("The translation model does not load"), "downloading": mark("Downloading the translation model…")}.get(state, mark("Loading the translation model…")))
        self.window.sync()

    def get_model(self):
        """The button: starts the download, or stops it."""
        if self.model_state == "downloading":
            self.model_stop.set()
            return
        again, total = self.model_state == "failed", model.size()
        self.model_stop.clear()
        self.model_is("downloading", t("Starting…"))

        def fetch():
            shown = -1

            def progress(done):
                nonlocal shown
                if done * 200 // total != shown:
                    shown = done * 200 // total
                    self.ui.put(lambda: self.model_state == "downloading" and self.model_is("downloading", t("{percent}   ({done} of {total} MB)", percent=f"{done / total:.0%}", done=done // 1_000_000, total=total // 1_000_000)))
            try:
                model.download(progress, self.model_stop.is_set, again)
            except model.Stopped:
                self.ui.put(lambda: self.model_is("missing", t("Stopped. The next time it goes on from there.")))
            except Exception as e:
                self.ui.put(lambda e=e: self.model_is("missing", model.explain(e)))
            else:
                self.model_changed.set()
        threading.Thread(target=fetch, daemon=True).start()

    def check_now(self):
        """The button in the settings. Unlike the daily check it always says how it went, and works with that switched off."""
        def look():
            try:
                new, result = update.check(), "newest"
            except Exception as e:
                self.update_again = update.try_again(e)
                new, result = None, "limit" if self.update_again else "error" if isinstance(e, HTTPError) else "failed"
            self.ui.put(lambda: done(new, result))

        def done(new, result):
            self.update_check = "" if new else result
            self.offer_update(new) if new else self.window.sync()
        if self.update_check != "checking":
            self.update_check = "checking"
            self.window.sync()
            threading.Thread(target=look, daemon=True).start()

    def offer_update(self, new):
        self.new_version = new
        self.update_text = ""  # what the button says instead, while it is busy
        self.window.sync()

    def get_update(self):
        new = self.new_version
        if not INSTALLED:  # nothing to replace: show the download page
            if str(new.get("page", "")).startswith("https://"):
                os.startfile(new["page"])
            return
        if autostart.game_running() and not messagebox.askyesno(t("Update now?"), t("CS2 is running. The translator closes for a moment during the update. Continue?")):
            return

        def tell(text):
            self.update_text = text
            self.window.sync()
        tell(t("Downloading…"))

        def fetch():
            shown = -1

            def progress(share):
                nonlocal shown
                if int(share * 20) != shown:
                    shown = int(share * 20)
                    self.ui.put(lambda: tell(f"{t('Downloading…')} {min(share, 1):.0%}"))
            try:
                update.install(update.download(new, progress))
            except Exception as e:
                self.ui.put(lambda e=e: (self.offer_update(new), messagebox.showerror(t("Update failed"), str(e))))
        threading.Thread(target=fetch, daemon=True).start()

    # ---- sending phrases to the developers, only if the user says yes ----
    ABOUT_SHARE = mark("Chat messages the app did not understand, with the language it guessed, its own translation and why it was unsure, the language "
                   "you translate to, and the app version.\n\nNo player names, nothing about you, and no messages that seem to contain links, "
                   "addresses, long numbers or the name of someone in the match.\n\nIt is sent when you are back in the main menu.")

    def ask_share_once(self):
        if self.sharer.url and not self.settings["share_asked"]:
            self.ask_share()

    def ask_share(self):
        self.settings["share_asked"] = True
        self.set_share(messagebox.askyesno(
            t("Help improve translations?"),
            t("Send phrases the app didn't understand so they can be improved in updates?\n\n"
              "\u2022 Sent: unknown phrases, translations/corrections, languages, and app version\n"
              "\u2022 Never sent: player names, personal info, links, or long numbers\n"
              "\u2022 When: only in the main menu \u2014 change anytime in Settings"),
            default="no"))

    def set_share(self, on):
        self.settings["share"] = on
        self.save()
        self.window.sync()
        self.sharer.wake.set() if on else self.sharer.forget()

    # the chat itself, for training: a separate question, only asked when the user clicks the switch
    ABOUT_TRAIN = mark("Everything written in the game chat, and what the app hears in the game's voice chat if you use that. For each message: the text, its language, the language you translate to, your own correction if you made one, and the app version.\n\nThis is written and said by you and by other players. It is used to train a custom model for translation and localization, and for nothing else.\n\nNo player names, nothing about you, nothing from Discord, and no messages that seem to contain links, addresses, long numbers or the name of someone in the match. A name that is misspelled or said out loud can slip through.\n\nIt is sent in random order when you are back in the main menu. What has been sent cannot be traced back to you, so it cannot be taken out again later.")

    def set_train(self, on):
        """The switch. Returns what it is afterwards: turning it on needs a yes to the explanation."""
        on = on and messagebox.askyesno(t("Help train a better translation model?"), t("May the app collect chat and voice transcripts and send them to the developers?\n\nWhat is sent: {what}\n\nYou can turn this off at any time. What is still waiting is then deleted.", what=t(self.ABOUT_TRAIN)), default="no")
        self.settings["train"] = on
        self.save()
        if on:
            self.samples.wake.set()
        else:
            self.samples.forget()
        self.gather(self.settings["gather_only"] and on)
        return on

    def gather(self, on):
        """Nothing on screen or on the stream, and no translating: the chat is only collected. Asks for the yes to that first, if there is none yet."""
        self.settings["gather_only"] = on
        if on and not self.settings["train"]:
            self.set_train(True)  # comes back here with the answer
            return
        self.save()
        if on:
            self.gather_voice()
            if not self.settings["on"]:
                self.set_on(True)
            self.clear_screens()
        elif self.settings["gather_voice"]:
            self.settings["gather_voice"] = False
            self.set_voice(False)
        self.incoming.put(Gathering())
        self.ready()

    def gather_voice(self):
        """Voice chat too, if there is a speech model for it. Only until gathering ends, when it was off before."""
        name = not self.settings["voice"] and self.downloaded_voice()
        if name:
            self.settings["voice_model"], self.settings["gather_voice"] = name, True
            self.set_voice(True)

    def set_on(self, on):
        """The switch at the top of the menu. Off: the chat is not read, translated, shown or sent, and nobody is listened to."""
        self.settings["on"] = on
        self.save()
        if not on:
            self.clear_screens()
        self.apply_voice()
        self.incoming.put(Gathering())  # the model may rest
        self.ready()

    def clear_screens(self):
        self.overlay.clear()
        if self.overlay.partner:
            self.overlay.partner.clear()
        self.feed.clear()

    def ready(self):
        """What the line on the Text page says when all is well."""
        if self.said[0].startswith(("Ready", "Gathering", "Off", "Translation error")):
            self.say(mark("Off - the chat is not read") if not self.settings["on"] else mark("Gathering chat - nothing is shown in the game") if only_gathering(self.settings) else mark("Ready - waiting for chat"))
        self.window.sync()

    def sample(self, msg, entry, me, language=None):
        """Keeps one message for the training collection, if it may."""
        language = language or entry["language"]
        if teaches(msg.text, isinstance(msg, VoiceMessage), language):
            names = [msg.name, me, *self.names_here()]
            fixed = entry["fixed"] and safe_to_share(entry["result"] or "", names)
            kind = ("voice" if isinstance(msg, VoiceMessage) else "chat") + (" corrected" if fixed else "")
            self.samples.add(msg.text, language or "?", entry["result"] if fixed else "", kind, entry["target"], names)

    def show_share(self, train=False):
        sharer = self.samples if train else self.sharer
        with sharer.lock:
            waiting = [w["message"] for w in sharer.waiting]
        messagebox.showinfo(t("What is sent"), t(self.ABOUT_TRAIN if train else self.ABOUT_SHARE) + "\n\n" + t("Waiting to be sent: {count}", count=len(waiting)) + "".join(f"\n  {m[:80]}" for m in waiting[-10:]))

    # ---- starting with the game, tray ----
    def set_autostart(self, on):
        """Returns what it really is afterwards."""
        try:
            autostart.set_enabled(on)
        except OSError as e:
            messagebox.showerror(t("Could not change that"), str(e))
        return autostart.enabled()

    def follow_game(self):
        """Started together with CS2, so stop together with it too."""
        if autostart.game_running():
            self.root.after(5000, self.follow_game)
        else:
            self.quit()

    def show(self):
        if not self.window.current:
            self.window.build()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def close(self):
        if not (self.settings["to_tray"] and self.tray and self.tray.ready):
            self.quit()
            return
        self.root.withdraw()
        if not self.settings["tray_explained"]:
            self.settings["tray_explained"] = True
            self.save()
            self.tray.balloon(t("Still running"), t("Chat is still being translated. Right-click this icon to quit."))

    # ---- OBS ----
    def obs_plugin(self):
        title, there = t("OBS plugin"), obs.installed()
        if there:
            question = t("Remove the OBS plugin? Close OBS first. The chat layer in your scenes stays until you delete it in OBS.")
        else:
            question = (t("Install the OBS plugin? The next time OBS starts, it adds a \"CS2 Chat Translation\" layer to every scene that has a game "
                        "or window capture. You can move, resize, hide or delete it like any other source."))
        if not messagebox.askyesno(title, question):
            return
        try:
            obs.remove() if there else obs.install()
        except OSError as e:
            messagebox.showerror(title, t("That did not work. Close OBS and try again.") + f"\n\n{e}")
        else:
            self.feed.write()
            messagebox.showinfo(title, t("Removed.") if there else t("Installed. Restart OBS if it is open."))
        if self.tray:
            self.tray.set_keys(self.wanted_keys())
        self.window.sync()

    # ---- muting ----
    def set_muted(self, name, on):
        muted = [n for n in self.settings["muted"] if n != name] + ([name] if on else [])
        self.settings["muted"] = muted[-500:]
        self.slurs.pop(name, None)  # a new start for who is let back in
        self.save()
        self.window.sync()
        if on:
            self.overlay.drop(name)
            self.feed.drop(name)

    def slur_by(self, name):
        """Mutes who wrote too many in one match."""
        if name in self.settings["muted"]:
            return
        self.slurs[name] = self.slurs.get(name, 0) + 1
        if self.slurs[name] >= self.settings["auto_mute"] > 0:
            self.set_muted(name, True)
            self.overlay.notice(t("Muted {player}", player=rude.clean(self.settings["filter"], name, "", None, None, self.settings["language"])[0]), t("Undo this on the Text page, under Players"))

    def hide_stream(self):
        """The panic key: nothing on the stream until it is pressed again."""
        self.feed.hide(not self.feed.hidden)
        keys = self.settings["hotkeys"]["panic"]
        if self.feed.hidden:
            self.overlay.notice(t("Chat hidden from your stream"), t("Press {keys} to show it again", keys=keys) if keys else "", 4)
        else:
            self.overlay.notice(t("Chat is on your stream again"), "", 4)
        self.window.sync()

    def mute_last(self):
        if self.last_shown and self.last_shown not in self.settings["muted"]:
            self.set_muted(self.last_shown, True)
            self.overlay.notice(t("Muted {player}", player=rude.clean(self.settings["filter"], self.last_shown, "", None, None, self.settings["language"])[0]), t("Undo this on the Text page, under Players"))

    def known_players(self):
        with self.players_lock:
            return list(self.players)

    def names_here(self):
        """Names that must not be in anything that is sent."""
        with self.players_lock:
            return list(self.players | self.joined)

    def has_joined(self, name):
        with self.players_lock:
            self.joined.pop(name, None)
            self.joined[name] = True
            if len(self.joined) > 200:
                del self.joined[next(iter(self.joined))]

    def heard(self, msg, language):
        with self.players_lock:
            new = msg.name not in self.players
            self.players.pop(msg.name, None)
            self.players[msg.name] = True
            if len(self.players) > 200:
                del self.players[next(iter(self.players))]
        if msg.name != self.my_name():  # nobody answers themselves
            self.last_language = language or self.last_language
        if new:
            self.window.sync()

    def shown(self, msg, result, language):
        if silent(self.settings):
            return
        if not isinstance(msg, (TestMessage, VoiceMessage)):
            if msg.name in self.settings["muted"]:
                return
            if msg.name != self.my_name():
                self.last_shown = msg.name
        spoken, language = language, language_name(language) if result else None
        name, text, translation = rude.clean(self.settings["filter"], msg.name, msg.text, result, spoken, self.settings["language"])
        (self.overlay.partner if msg.channel == "VOICE" and self.overlay.partner else self.overlay).add(dataclasses.replace(msg, name=name, text=text), translation, language, msg.name)
        self.feed.add(msg, result, language, spoken)

    def replied(self, text, result, language):
        self.reply.done(result)
        if result:
            self.overlay.notice(t("Copied: {text}", text=result), f"{language_name(language)}: {text}   -   " + t("open chat, Ctrl+V, Enter"))

    def send_list(self):
        """Opens a filled-in issue on GitHub. The user reads it and submits it there."""
        count, text, link = report.make(self.unknown.snapshot(), self.settings["language"], self.names_here())
        if count:
            clipboard_set(text)
            os.startfile(link)
        return count

    def report_problem(self):
        """Shows what would be on GitHub, and opens the filled-in form there if the user agrees. They submit it themselves."""
        text = problems.details(self.settings, " / ".join(x for x in (self.model_state or "model ready", "CS2 found" if self.game_found else "CS2 not found", "no chat log" if self.log_missing else "") if x))
        if messagebox.askokcancel(t("Report a problem"), t("This opens a form on GitHub, where you describe the problem. You need a GitHub account, and everyone can read it.\n\nThese details are filled in for you, without chat messages or names:") + "\n\n" + text):
            os.startfile(problems.link(text))

    def game_state(self, old, new):
        self.steam_name = steam_name()  # it may have been changed, or another account
        if new == "MAINMENU":  # a match is over
            self.sharer.match_over(self.names_here())
            self.samples.match_over(self.names_here())
            self.slurs.clear()
        elif new == "INGAME" and old == "LOADINGSCREEN" and self.overlay.visible:  # shows that the overlay works before anyone writes
            self.overlay.notice(t("CS2 Chat Translator is on"), t("Chat in other languages appears here") if self.settings["only_translated"] else t("The chat appears here"), 8)

    def correct(self, entry, better):
        """The user knows it better. Also goes into the list that can be sent to the developers."""
        text, language, target, was = entry["msg"].text, entry["language"], entry["target"], None if entry["fixed"] else entry["result"]
        try:
            self.corrections.set(text, language, better, target)
        except OSError as e:
            messagebox.showerror(t("Could not save your translation"), str(e))
            return
        for e in self.history:
            if e["target"] == target and key(e["msg"].text) == key(text):
                e.setdefault("own", e["result"])  # for when the correction is removed
                e.update(result=better, fixed=True)
        if self.settings["log_unknown"]:
            self.unknown.suggest(text, language or "?", was, better)
        if self.settings["share"] and safe_to_share(better, self.names_here()):
            self.sharer.add(text, language or "?", was, f"better: {better}", target, self.names_here())
        if self.settings["train"] and (len(re.findall(r"[^\W\d_]+", text)) > 1 or re.search(r"[\u3040-\u30ff\u4e00-\u9fff]{3}", text)):
            self.samples.correct(text, language or "?", better, "chat corrected", target, [entry["msg"].name, self.my_name(), *self.names_here()])

    def uncorrect(self, message, target):
        try:
            self.corrections.remove(message, target)
        except OSError as e:
            messagebox.showerror(t("Could not remove your translation"), str(e))
            return
        self.unknown.suggest(message, "", "", "")
        for e in self.history:
            if e["fixed"] and e["target"] == target and key(e["msg"].text) == key(message):
                e.update(result=e.pop("own", e["result"]), fixed=False)

    def mark_unsure(self, entry):
        """The Unsure button: puts a message in the list of phrases to translate later, also if that list is off. A second click takes it out again."""
        text, language, on = entry["msg"].text, entry["language"] or "?", not self.unknown.marked(entry["msg"].text)
        self.unknown.mark(text, language, entry["result"], on)
        if not on:
            self.sharer.drop(text, MARKED)
        elif self.settings["share"]:
            self.sharer.add(text, language, entry["result"], MARKED, entry["target"], self.names_here())
        self.window.sync()

    def toggle_overlay(self):
        if silent(self.settings):
            return
        self.overlay.toggle()
        self.window.sync()

    def read_chat(self, entry):
        self.heard_count += 1
        entry.update(id=self.heard_count, at=time.monotonic(), time=entry["msg"].time[:5] or datetime.now().strftime("%H:%M"))
        gone = self.history[0] if len(self.history) == self.history.maxlen else None
        self.history.append(entry)
        if "Text" in self.window.pages:
            self.window.history.added(entry, gone)
        if self.chat:
            self.chat.added(entry)
        self.window.sync()

    def hear_voice(self, entry):
        entry.update(at=time.monotonic(), time=datetime.now().strftime("%H:%M"))
        self.voices.append(entry)
        if "Voice" in self.window.pages:
            self.window.voices.added(entry)
        if self.chat:
            self.chat.added(entry)

    def open_unknown(self):
        self.unknown.save()
        os.startfile(UNKNOWN_FILE)

    def follow(self):
        if self.follower:
            self.follower.stop()
        log, how = self.watched_log()
        self.game_found, self.log_missing = bool(log), bool(log) and not log.exists()
        self.where = log, how
        self.say_log()
        if log:
            self.follower = LogFollower(log, self.incoming.put, on_state=lambda old, new: self.ui.put(lambda: self.game_state(old, new)), active=lambda: self.settings["on"], on_join=self.has_joined)
            self.follower.start()
            if self.log_missing:
                self.root.after(3000, self.look_for_log, log)
        self.window.sync()

    def say_log(self):
        log, how = self.where
        folder = log and (log.parents[2] if len(log.parents) > 2 and log.parent.name == "csgo" else log)
        self.log_status.set(f"{folder}  ({t(how)})" if log else t("Could not find Counter-Strike 2. Choose its folder on the Settings page."))

    def look_for_log(self, log):
        """The set-up help goes away by itself once CS2 writes its log."""
        if self.log_missing and self.follower.path == log:
            if log.exists():
                self.log_missing = False
                self.window.sync()
            else:
                self.root.after(3000, self.look_for_log, log)

    def test(self, voice=False):
        if silent(self.settings):
            self.window.go("Text")  # says why nothing shows
            return
        if not self.overlay.visible:
            self.toggle_overlay()
        russian = self.settings["language"] != "Russian"
        for text in ("привет, у вас читер в команде", "скинь авп пожалуйста") if russian else ("cześć, macie cheatera w drużynie", "dziękuję bardzo"):
            self.incoming.put(TestMessage("", "ALL", "Test", False, text))
        if voice:
            self.incoming.put(TestMessage("", "VOICE", t("Teammate"), False, "идём на б быстро" if russian else "chodźmy na B, szybko"))

    # ---- threads: only talk to Qt through self.ui ----
    def work(self):
        translator = self.load_model()
        spoken = {}  # player: the last three languages they were seen to write, while the app runs
        self.ui.put(lambda: (self.say(mark("Ready - waiting for chat")), self.ready()))
        if silent(self.settings):
            translator.rest()
        def answer(text, language):
            translator.target = self.settings["language"]
            try:
                result = translator.reply(text, language)
            except Exception as e:
                problems.note(e)
                result = None
            self.ui.put(lambda t=text, r=result, l=language: self.replied(t, r, l))
            if silent(self.settings):
                translator.rest()

        def again(entry, language):
            msg, translator.target = entry["msg"], entry["target"]
            translator.tell(msg.text, language)
            try:
                result = translator.translate(msg.text)
            except Exception as e:
                problems.note(e)
                result = None
            spoken[msg.name] = [language, *(x for x in spoken.pop(msg.name, ()) if x != language)][:3]  # helps with their next short message
            self.ui.put(lambda: self.retried(entry, result, language, "" if result else mark("not shown: nothing to translate")))

        def once_more(entry, said):
            translator.target = entry["target"]
            try:
                result = translator.translate(said)
            except Exception as e:
                problems.note(e)
                result = None
            language = translator.source
            self.ui.put(lambda: self.reheard(entry, said, result, language, "" if result else mark("not shown: nothing to translate")))

        while True:
            while True:
                try:
                    answer(*self.replies.get_nowait())
                except queue.Empty:
                    break
            msg = self.incoming.get()
            if msg is None:
                continue
            if isinstance(msg, tuple):  # a reply to translate
                answer(*msg)
                continue
            if isinstance(msg, Gathering):
                if silent(self.settings):
                    translator.rest()
                continue
            if isinstance(msg, NewLists):
                translator.read_lists()
                rude.read_lists()
                self.ui.put(self.window.sync)
                continue
            if isinstance(msg, Reheard):
                once_more(msg.entry, msg.language)
                self.incoming.put(Gathering())  # the model may rest again
                continue
            if isinstance(msg, Retry):
                again(msg.entry, msg.language)
                self.incoming.put(Gathering())
                continue
            quiet = only_gathering(self.settings)
            real, voice_chat = not isinstance(msg, (TestMessage, VoiceMessage)), isinstance(msg, VoiceMessage)
            if not self.settings["on"]:
                continue
            me = self.my_name()
            if real and me and msg.name == me and not self.settings["show_own"]:
                continue
            if real and msg.name in self.settings["muted"]:
                self.ui.put(lambda m=msg: self.heard(m, None))
                continue
            if voice_chat:
                msg.text = self.misheard.fix(heard.callouts(msg.text, translator.language_of(msg.text)))
            if voice_chat and self.settings["voice_hidden"] and translator.language_of(msg.text) in self.settings["voice_hidden"]:
                continue  # before it is translated, which is the most work
            source = doubt = None
            target = translator.target = self.settings["language"]
            fixed = self.corrections.find(msg.text, target)
            try:
                if fixed:
                    result, source = fixed["translation"], fixed["language"] or None
                elif quiet:
                    result, source = None, translator.language_of(msg.text)
                else:
                    result = translator.translate(msg.text, spoken.get(msg.name, ()))
                    source, doubt = translator.source, translator.doubt
                    if real and source and not translator.guessed:  # a guess is no proof for the next guess
                        spoken[msg.name] = [source, *(x for x in spoken.pop(msg.name, ()) if x != source)][:3]
                        if len(spoken) > 500:
                            del spoken[next(iter(spoken))]
                if doubt and real:
                    language, why = doubt
                    if self.settings["log_unknown"]:
                        self.unknown.add(msg.text, language, result, why)
                        self.ui.put(self.window.sync)
                    if self.settings["share"]:
                        self.sharer.add(msg.text, language, result, why, translator.target, [msg.name, me, *self.names_here()])
            except Exception as e:
                problems.note(e)
                self.ui.put(lambda e=e: self.say(mark("Translation error: {error}"), error=e))
                result = None
            if real:
                self.ui.put(lambda m=msg, l=source: self.heard(m, l))
                if not quiet and self.settings["auto_mute"] and msg.name != me and rude.slur(msg.text, result, source, target):
                    self.ui.put(lambda n=msg.name: self.slur_by(n))  # before it is shown
            shown = "" if result else mark("not translated: only gathering data") if quiet else mark("shown as it is") if not self.settings["only_translated"] else \
                mark("not shown: language not recognised") if doubt and not source else mark("not shown: nothing to translate")
            entry = {"msg": msg, "result": result, "language": source, "target": target, "fixed": bool(fixed), "why": shown}
            if self.settings["train"] and (real or voice_chat and msg.name != "Discord"):  # what is said on Discord is private
                sample_lang = source or (None if doubt else (translator.language_of(msg.text) if hasattr(translator, "language_of") else None))
                self.sample(msg, entry, me, sample_lang)
            for level in {self.settings["filter"], self.settings["obs_filter"]}:
                rude.clean(level, msg.name, msg.text, result, source, target)  # remembered: the first time takes a moment, and the window should not wait for it
            if real or voice_chat:
                self.ui.put(lambda e=entry, show=self.hear_voice if voice_chat else self.read_chat: show(e))
            if result or not self.settings["only_translated"]:
                self.ui.put(lambda m=msg, r=result, l=source: self.shown(m, r, l))

    def menu(self):
        s, later = self.settings, lambda do: lambda: self.root.after(10, do)  # they may ask something, and the chat goes on meanwhile
        return [(t("Open"), self.show), (t("Reply…"), self.reply.open), None,
                (t("Switched on"), later(lambda: self.set_on(not s["on"])), lambda: s["on"]),
                (t("Show the overlay"), self.toggle_overlay, lambda: self.overlay.visible and not silent(s), lambda: not silent(s)),
                (t("Translate voice chat"), later(self.quick_voice), lambda: s["voice"]),
                *([(t("Only gather data"), later(self.quick_gather), lambda: only_gathering(s))] if self.sharer.url else []), None,
                (t("Quit"), self.quit_all)]

    def run_tray(self):
        self.tray = Tray(ROOT / "cs2trans" / "icon.ico", self.ui.put, self.show, self.quit,
                         self.menu(),
                         self.wanted_keys(),
                         self.keys_set)
        self.tray.run()

    def _drain_ui(self):
        try:
            while not self.closing:
                self.ui.get_nowait()()
        except queue.Empty:
            pass

    pump = _drain_ui

    def wanted_keys(self):
        do = {"mute": self.mute_last, "reply": self.reply.open, "overlay": self.toggle_overlay, "move": self.overlay.toggle_move, "panic": self.hide_stream}
        self.key_order = [a for a in do if self.settings["hotkeys"][a] and (a != "panic" or obs.installed())]  # other programs keep the key when it does nothing
        return [(*hotkeys.parse(self.settings["hotkeys"][a]), do[a]) for a in self.key_order]

    def pause_hotkeys(self, on):
        """While the user presses new keys, the old ones must not work."""
        if self.tray:
            self.tray.set_keys([] if on else self.wanted_keys())

    def set_hotkeys(self, new):
        """If another program has a new one, keys_set goes back to what it was."""
        self.before, self.settings["hotkeys"] = self.settings["hotkeys"], {**self.settings["hotkeys"], **new}
        self.save()
        self.pause_hotkeys(False)
        self.window.sync()

    def keys_set(self, keys, taken):
        if keys is not self.tray.keys or not keys:
            return  # an answer from before the last change
        self.taken, before, self.before = {self.key_order[i] for i in taken}, self.before, None
        refused = {a: self.settings["hotkeys"][a] for a in self.taken if before and before[a] != self.settings["hotkeys"][a]}
        if refused:
            self.settings["hotkeys"] = {**self.settings["hotkeys"], **{a: before[a] for a in refused}}
            self.save()
            self.pause_hotkeys(False)
        self.window.sync()
        for action, text in refused.items():
            self.window.key_refused(action, text)

    def quit_all(self):
        """Quit in the tray menu: nothing stays behind, not even the helper that waits for CS2."""
        autostart.stop_watcher()
        self.quit()

    def quit(self):
        self.closing = True
        if self.chat:
            self.chat.close()
            self.chat = None
        self.voice.stop(wait=True)
        self.feed.clear()
        self.save()
        if self.tray:
            self.tray.remove()
        self.root.destroy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", help="follow this file instead of CS2's console.log")
    ap.add_argument("--with-game", action="store_true", help="start in the tray and stop when CS2 stops")
    args = ap.parse_args()
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    mutex = k32.CreateMutexW(None, False, NAME)
    if ctypes.get_last_error() == 183:
        if not args.with_game and not show_running_app():
            lang.use(load_settings()["app_language"])
            ctypes.windll.user32.MessageBoxW(None, t("CS2 Chat Translator is already running."), "CS2 Chat Translator", 0x40)
        return
    problems.watch(DATA / "problems.json")
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CS2ChatTranslator")  # own taskbar icon, not Python's
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)  # below normal: the game comes first
    autostart.ensure_watcher()
    App(args.log, args.with_game).root.mainloop()
    del mutex
