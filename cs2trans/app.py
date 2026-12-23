import argparse
import ctypes
import json
import os
import queue
import threading
import tkinter as tk
from collections import deque
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

from . import __version__, autostart, hotkeys, model, obs, report, update
from .chatlog import ChatMessage, LogFollower, console_log, find_game, game_from_choice
from .corrections import Corrections, key
from .languages import LANGUAGES
from .overlay import Overlay
from .paths import DATA, INSTALLED, NAME, PORTABLE, ROOT
from .reply import ReplyWindow
from .share import Sharer, safe_to_share
from .style import clean
from .translator import Translator
from .tray import Tray, show_running_app
from .unknown import UnknownLog
from .window import Window

SETTINGS_FILE = DATA / "settings.json"
UNKNOWN_FILE = DATA / "unknown_phrases.csv"
SHARE_FILE = DATA / "share_waiting.json"
CORRECTIONS_FILE = "my_translations.json"  # next to the settings
DEFAULTS = {"language": "English", "seconds": 14, "max_lines": 7, "style": {}, "obs_same": True, "obs_custom": False, "obs_style": {},
            "only_translated": True, "log_unknown": True, "check_updates": True, "share": False, "share_asked": False, "ignore_name": "", "game_folder": "", "muted": [],
            "reply_language": "Russian", "to_tray": True, "tray_explained": False, "hotkeys": {}, "x": 20, "right": 0, "bottom": 0, "top": 0, "grow_down": False}


def load_settings():
    try:
        saved = json.loads(SETTINGS_FILE.read_text("utf-8"))
    except (OSError, ValueError):
        saved = {}
    s = {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}
    if saved.get("log_path") and not s["game_folder"]:  # setting used by earlier versions
        s["game_folder"] = str(game_from_choice(saved["log_path"]) or "")
    earlier = {"size": "font_size", "opacity": "opacity", "show_original": "show_original", "show_language": "show_language"}
    s["style"] = clean(s["style"] or {new: saved[old] for new, old in earlier.items() if old in saved})
    s["obs_style"] = clean(s["obs_style"] or s["style"])
    s["hotkeys"] = hotkeys.clean(s["hotkeys"])
    for key in ("language", "reply_language"):
        if s[key] not in LANGUAGES:
            s[key] = DEFAULTS[key]
    s["muted"] = [str(n) for n in s["muted"]] if isinstance(s["muted"], list) else []
    return s


ASK_AFTER = 1500  # milliseconds after the first start


class TestMessage(ChatMessage):
    """From the "Show test message" button. Only goes on screen: nobody wrote it, so it is not a player, chat history or an unknown phrase."""


class App:
    def __init__(self, log_path=None, with_game=False):
        self.settings = load_settings()
        self.incoming, self.ui = queue.Queue(), queue.Queue()
        self.fixed_log = log_path
        self.follower = None
        self.tray = self.new_version = None
        self.model_state, self.model_text = "", ""  # "missing", "failed" (does not load) or "downloading"; and what to say about it
        self.model_changed, self.model_stop = threading.Event(), threading.Event()
        self.update_text = self.update_check = ""  # update_check: "checking", "newest" or "failed", after a click on the button
        self.update_text, self.log_missing, self.game_found = "", False, False
        self.closing = False
        self.taken, self.before = set(), None  # shortcuts another program has; what to go back to if a new one is taken
        self.restyle_timer = None
        self.players = {}  # everyone who has written, newest last
        self.last_shown = self.last_language = None
        self.unknown = UnknownLog(UNKNOWN_FILE)
        self.sharer = Sharer(SHARE_FILE)
        self.corrections = Corrections(SETTINGS_FILE.with_name(CORRECTIONS_FILE))
        self.history, self.heard_count = deque(maxlen=200), 0  # this session's chat; never saved

        self.root = tk.Tk()
        self.root.withdraw()  # until it is finished
        self.root.title(f"CS2 Chat Translator {__version__}")
        self.root.iconbitmap(default=str(ROOT / "cs2trans" / "icon.ico"))
        self.window = Window(self)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        if not self.settings["bottom"]:
            self.settings["bottom"] = int(self.root.winfo_screenheight() * 0.6)
        self.overlay = Overlay(self.root, self.settings, self.save)
        self.reply = ReplyWindow(self.root, lambda text, language: self.incoming.put((text, language)), lambda: self.last_language, self.settings)
        self.feed = obs.Feed(self.settings, self.root.winfo_screenheight())
        try:
            obs.refresh()
        except OSError:
            pass  # OBS is using it; next time
        self.feed.clear()
        self.status = tk.StringVar(value="Loading the translation model…")
        self.log_status = tk.StringVar()
        self.status.trace_add("write", lambda *_: self.window.sync())
        self.follow()
        if not with_game:
            self.show()
        threading.Thread(target=self.work, daemon=True).start()
        threading.Thread(target=self.run_tray, daemon=True).start()
        threading.Thread(target=self.sharer.run, args=(lambda: self.settings["share"],), daemon=True).start()
        self.root.after(50, self.pump)
        self.root.after(3000, self.look_for_update)
        if self.sharer.url and not self.settings["share_asked"] and not with_game:
            self.root.after(ASK_AFTER, self.ask_share)
        if with_game:
            self.root.after(5000, self.follow_game)

    # ---- settings ----
    def set(self, key, value):
        self.settings[key] = value
        self.restyled()

    def restyled(self):
        """While a slider is dragged this runs many times a second, so the files wait for a short pause."""
        self.overlay.apply()
        if self.restyle_timer:
            self.root.after_cancel(self.restyle_timer)
        self.restyle_timer = self.root.after(120, self.restyle_done)

    def restyle_done(self):
        self.restyle_timer = None
        self.feed.write()
        self.save()

    def save(self):
        SETTINGS_FILE.write_text(json.dumps(self.settings, indent=2, ensure_ascii=False), "utf-8")

    def choose_game(self):
        start = self.settings["game_folder"] or find_game() or "/"
        chosen = filedialog.askdirectory(title="Choose the Counter-Strike 2 folder", initialdir=str(start), mustexist=True)
        if not chosen:
            return
        game = game_from_choice(chosen)
        if not game:
            messagebox.showwarning("CS2 not found there", "That folder does not contain Counter-Strike 2.\n\nIn Steam: right-click "
                                   "Counter-Strike 2 > Manage > Browse local files, and choose that folder.")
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
            return Path(self.fixed_log), "chosen at start"
        own = self.settings["game_folder"]
        if own and game_from_choice(own):
            return console_log(own), "chosen by you"
        game = find_game()
        how = "your folder is gone, so it was detected automatically" if own else "detected automatically"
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
            old = [self.incoming.get() for _ in range(self.incoming.qsize())]
            for item in old:
                if isinstance(item, tuple):
                    self.incoming.put(item)
        return translator

    def model_is(self, state, text=""):
        self.model_state, self.model_text = state, text
        self.status.set({"missing": "Download the translation model to start", "failed": "The translation model does not load", "downloading": "Downloading the translation model…"}.get(state, "Loading translation model…"))
        self.window.sync()

    def get_model(self):
        """The button: starts the download, or stops it."""
        if self.model_state == "downloading":
            self.model_stop.set()
            return
        again, total = self.model_state == "failed", model.size()
        self.model_stop.clear()
        self.model_is("downloading", "Starting…")

        def fetch():
            shown = -1

            def progress(done):
                nonlocal shown
                if done * 200 // total != shown:
                    shown = done * 200 // total
                    self.ui.put(lambda: self.model_state == "downloading" and self.model_is("downloading", f"{done / total:.0%}   ({done // 1_000_000} of {total // 1_000_000} MB)"))
            try:
                model.download(progress, self.model_stop.is_set, again)
            except model.Stopped:
                self.ui.put(lambda: self.model_is("missing", "Stopped. The next time it goes on from there."))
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
            except Exception:
                new, result = None, "failed"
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
        if not INSTALLED or PORTABLE:  # nothing the installer could replace: show the download page
            os.startfile(new["page"])
            return
        if autostart.game_running() and not messagebox.askyesno("Update now?", "CS2 is running. The translator closes for a moment during the update. Continue?"):
            return

        def say(text):
            self.update_text = text
            self.window.sync()
        say("Downloading…")

        def fetch():
            shown = -1

            def progress(share):
                nonlocal shown
                if int(share * 20) != shown:
                    shown = int(share * 20)
                    self.ui.put(lambda: say(f"Downloading… {min(share, 1):.0%}"))
            try:
                update.install(update.download(new, progress))
            except Exception as e:
                self.ui.put(lambda e=e: (self.offer_update(new), messagebox.showerror("Update failed", str(e))))
        threading.Thread(target=fetch, daemon=True).start()

    # ---- sending phrases to the developers, only if the user says yes ----
    ABOUT_SHARE = ("Chat messages the app did not understand, with the language it guessed, its own translation and why it was unsure, the language "
                   "you translate to, and the app version.\n\nNo player names, nothing about you, and no messages that seem to contain links, "
                   "addresses, long numbers or the name of someone in the match.\n\nIt is sent when you are back in the main menu after a match.")

    def ask_share(self):
        self.settings["share_asked"] = True
        self.set_share(messagebox.askyesno("Help improve translations?", "May the app send phrases it does not understand to the developers, so they can be "
                                           f"added in an update?\n\nWhat is sent: {self.ABOUT_SHARE}\n\nYou can change this at any time.", default="no"))

    def set_share(self, on):
        self.settings["share"] = on
        self.save()
        self.window.sync()
        self.sharer.wake.set() if on else self.sharer.forget()

    def show_share(self):
        waiting = [w["message"] for w in self.sharer.waiting]
        messagebox.showinfo("What is sent", self.ABOUT_SHARE + f"\n\nWaiting to be sent: {len(waiting)}" + "".join(f"\n  {m[:80]}" for m in waiting[-10:]))

    # ---- starting with the game, tray ----
    def set_autostart(self, on):
        """Returns what it really is afterwards."""
        try:
            autostart.set_enabled(on)
        except OSError as e:
            messagebox.showerror("Could not change that", str(e))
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
            self.tray.balloon("Still running", "Chat is still being translated. Right-click this icon to quit.")

    # ---- OBS ----
    def obs_plugin(self):
        title, there = "OBS plugin", obs.installed()
        if there:
            question = "Remove the OBS plugin? Close OBS first. The chat layer in your scenes stays until you delete it in OBS."
        else:
            question = ("Install the OBS plugin? The next time OBS starts, it adds a \"CS2 Chat Translation\" layer to every scene that has a game "
                        "or window capture. You can move, resize, hide or delete it like any other source.")
        if not messagebox.askyesno(title, question):
            return
        try:
            obs.remove() if there else obs.install()
        except OSError as e:
            messagebox.showerror(title, f"That did not work. Close OBS and try again.\n\n{e}")
        else:
            self.feed.write()
            messagebox.showinfo(title, "Removed." if there else "Installed. Restart OBS if it is open.")
        self.window.sync()

    # ---- muting ----
    def set_muted(self, name, on):
        muted = [n for n in self.settings["muted"] if n != name] + ([name] if on else [])
        self.settings["muted"] = muted[-500:]
        self.save()
        self.window.sync()
        if on:
            self.overlay.drop(name)
            self.feed.drop(name)

    def mute_last(self):
        if self.last_shown and self.last_shown not in self.settings["muted"]:
            self.set_muted(self.last_shown, True)
            self.overlay.notice(f"Muted {self.last_shown}", "Undo this on the Chat page, under Players")

    def heard(self, msg, language):
        new = msg.name not in self.players
        self.players.pop(msg.name, None)
        self.players[msg.name] = True
        if len(self.players) > 200:
            del self.players[next(iter(self.players))]
        self.last_language = language or self.last_language
        if new:
            self.window.sync()

    def shown(self, msg, result, language):
        if not isinstance(msg, TestMessage):
            if msg.name in self.settings["muted"]:
                return
            self.last_shown = msg.name
        language = language if result else None
        self.overlay.add(msg, result, language)
        self.feed.add(msg, result, language)

    def replied(self, text, result, language):
        self.reply.done(result)
        if result:
            self.overlay.notice(f"Copied: {result}", f"{language}: {text}   -   open chat, Ctrl+V, Enter")

    def send_list(self):
        """Opens a filled-in issue on GitHub. The user reads it and submits it there."""
        count, text, link = report.make(list(self.unknown.rows.values()), self.settings["language"], list(self.players))
        if count:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            os.startfile(link)
        return count

    def game_state(self, old, new):
        if new == "MAINMENU":  # a match is over
            self.sharer.match_over(list(self.players))
        elif new == "INGAME" and old == "LOADINGSCREEN" and self.overlay.visible:  # shows that the overlay works before anyone writes
            self.overlay.notice("CS2 Chat Translator is on", "Chat in other languages appears here" if self.settings["only_translated"] else "The chat appears here", 8)

    def correct(self, entry, better):
        """The user knows it better. Also goes into the list that can be sent to the developers."""
        text, language, target, was = entry["msg"].text, entry["language"], entry["target"], None if entry["fixed"] else entry["result"]
        try:
            self.corrections.set(text, language, better, target)
        except OSError as e:
            messagebox.showerror("Could not save your translation", str(e))
            return
        for e in self.history:
            if e["target"] == target and key(e["msg"].text) == key(text):
                e.setdefault("own", e["result"])  # for when the correction is removed
                e.update(result=better, fixed=True)
        if self.settings["log_unknown"]:
            self.unknown.suggest(text, language or "?", was, better)
        if self.settings["share"] and safe_to_share(better, list(self.players)):
            self.sharer.add(text, language or "?", was, f"better: {better}", target, list(self.players))

    def uncorrect(self, message, target):
        try:
            self.corrections.remove(message, target)
        except OSError as e:
            messagebox.showerror("Could not remove your translation", str(e))
            return
        self.unknown.suggest(message, "", "", "")
        for e in self.history:
            if e["fixed"] and e["target"] == target and key(e["msg"].text) == key(message):
                e.update(result=e.pop("own", e["result"]), fixed=False)

    def toggle_overlay(self):
        self.overlay.toggle()
        self.window.sync()

    def read_chat(self, entry):
        self.heard_count += 1
        entry.update(id=self.heard_count, time=entry["msg"].time[:5] or datetime.now().strftime("%H:%M"))
        gone = self.history[0] if len(self.history) == self.history.maxlen else None
        self.history.append(entry)
        if "Chat" in self.window.pages:
            self.window.history.added(entry, gone)
        self.window.sync()

    def open_unknown(self):
        self.unknown.save()
        os.startfile(UNKNOWN_FILE)

    def follow(self):
        if self.follower:
            self.follower.stop()
        log, how = self.watched_log()
        self.game_found, self.log_missing = bool(log), bool(log) and not log.exists()
        if log:
            folder = log.parents[2] if len(log.parents) > 2 and log.parent.name == "csgo" else log
            self.log_status.set(f"{folder}  ({how})")
            self.follower = LogFollower(log, self.incoming.put, on_state=lambda old, new: self.ui.put(lambda: self.game_state(old, new)))
            self.follower.start()
            if self.log_missing:
                self.root.after(3000, self.look_for_log, log)
        else:
            self.log_status.set("Could not find Counter-Strike 2. Choose its folder on the Settings page.")
        self.window.sync()

    def look_for_log(self, log):
        """The set-up help goes away by itself once CS2 writes its log."""
        if self.log_missing and self.follower.path == log:
            if log.exists():
                self.log_missing = False
                self.window.sync()
            else:
                self.root.after(3000, self.look_for_log, log)

    def test(self):
        if not self.overlay.visible:
            self.toggle_overlay()
        for text in ("привет, у вас читер в команде", "скинь авп пожалуйста"):
            self.incoming.put(TestMessage("", "ALL", "Test", False, text))

    # ---- threads: only talk to tkinter through self.ui ----
    def work(self):
        translator = self.load_model()
        self.ui.put(lambda: self.status.set("Ready - waiting for chat"))
        while True:
            msg = self.incoming.get()
            if isinstance(msg, tuple):  # a reply to translate
                text, language = msg
                translator.target = self.settings["language"]
                try:
                    result = translator.reply(text, language)
                except Exception:
                    result = None
                self.ui.put(lambda t=text, r=result, l=language: self.replied(t, r, l))
                continue
            real = not isinstance(msg, TestMessage)
            me = self.settings["ignore_name"].strip()
            if real and me and msg.name == me:
                continue
            if real and msg.name in self.settings["muted"]:
                self.ui.put(lambda m=msg: self.heard(m, None))
                continue
            source = doubt = None
            target = translator.target = self.settings["language"]
            fixed = self.corrections.find(msg.text, target)
            try:
                if fixed:
                    result, source = fixed["translation"], fixed["language"] or None
                else:
                    result = translator.translate(msg.text)
                    source, doubt = translator.source, translator.doubt
                if doubt and real:
                    language, why = doubt
                    if self.settings["log_unknown"]:
                        self.unknown.add(msg.text, language, result, why)
                        self.ui.put(self.window.sync)
                    if self.settings["share"]:
                        self.sharer.add(msg.text, language, result, why, translator.target, [msg.name, me, *list(self.players)])
            except Exception as e:
                self.ui.put(lambda e=e: self.status.set(f"Translation error: {e}"))
                result = None
            if real:
                self.ui.put(lambda m=msg, l=source: self.heard(m, l))
            shown = "translated" if result else "shown as it is" if not self.settings["only_translated"] else \
                "not shown: language not recognised" if doubt and not source else "not shown: nothing to translate"
            entry = {"msg": msg, "result": result, "language": source, "target": target, "fixed": bool(fixed), "why": shown}
            if real:
                self.ui.put(lambda e=entry: self.read_chat(e))
            if result or not self.settings["only_translated"]:
                self.ui.put(lambda m=msg, r=result, l=source: self.shown(m, r, l))

    def run_tray(self):
        self.tray = Tray(ROOT / "cs2trans" / "icon.ico", self.ui.put, self.show, self.quit,
                         [("Open", self.show), ("Reply…", self.reply.open), ("Show/hide overlay", self.toggle_overlay), ("Quit", self.quit_all)],
                         self.wanted_keys(),
                         self.keys_set)
        self.tray.run()

    def pump(self):
        try:
            while not self.closing:
                self.ui.get_nowait()()
        except queue.Empty:
            pass
        if self.closing:
            return
        self.root.after(50, self.pump)

    def wanted_keys(self):
        do = {"mute": self.mute_last, "reply": self.reply.open, "overlay": self.toggle_overlay, "move": self.overlay.toggle_move}
        self.key_order = [a for a in do if self.settings["hotkeys"][a]]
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
    mutex = k32.CreateMutexW(None, False, NAME)
    if ctypes.get_last_error() == 183:
        if not args.with_game and not show_running_app():
            ctypes.windll.user32.MessageBoxW(None, "CS2 Chat Translator is already running.", "CS2 Chat Translator", 0x40)
        return
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CS2ChatTranslator")  # own taskbar icon, not Python's
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)  # below normal: the game comes first
    autostart.ensure_watcher()
    App(args.log, args.with_game).root.mainloop()
    del mutex
