"""The app window: a sidebar with pages. A page is built when it is first opened. The work itself is done by App."""
import os
import tkinter as tk
from tkinter import ttk

from . import __version__, autostart, hotkeys, obs, update
from .languages import LANGUAGES
from .paths import PORTABLE
from .style import AppearancePage
from .widgets import ACCENT, BAD, CARD, FONT, GOOD, ICONS, MUTED, SIDE, TEXT, Card, Pick, Scroll, apply_theme, dark_title

PAGES = (("Home", "\ue80f"), ("Appearance", "\ue790"), ("Messages", "\ue8bd"), ("Players", "\ue716"), ("OBS", "\ue714"), ("Settings", "\ue713"))
KEYS = (("mute", "Mute the last player", "Hides everyone's messages from whoever wrote the last message on screen. Undo it on the Players page."),
        ("reply", "Write a reply", "Type in your language and get it translated and copied, ready to paste in the game chat."),
        ("overlay", "Show or hide the overlay", "Messages are still translated while the overlay is hidden."),
        ("move", "Move the overlay", "Drag it where you want it, then press the keys again to lock it. While locked, clicks go straight through to the game."))


class KeyButton(ttk.Button):
    """Shows a shortcut. Click it and press other keys to change it."""

    def __init__(self, parent, app, action, title):
        super().__init__(parent, command=self.listen, width=20)
        self.app, self.action, self.title, self.listening, self.found = app, action, title, False, None
        self.note = ttk.Label(parent, style="Card.Muted.TLabel")
        self.note.pack(side="left", padx=(0, round(10 * parent._root().k)))
        self.pack(side="left")
        self.bind("<KeyPress>", self._pressed)
        self.bind("<KeyRelease>", self._released)
        self.bind("<FocusOut>", lambda _: self.listening and self.stop())

    def refresh(self):
        if not self.listening:
            text = self.app.settings["hotkeys"][self.action]
            self["text"] = hotkeys.pretty(text)
            if self.action in self.app.taken and text:
                self.say("Used by another program", BAD)
            elif self.note["text"] == "Used by another program":
                self.say("")

    def say(self, text, color=MUTED):
        self.note.configure(text=text, foreground=color)

    def listen(self):
        if self.listening:
            return
        self.listening, self.found = True, None
        self.focus_set()
        self.app.pause_hotkeys(True)
        self["text"] = "Press the new keys"
        self.say("Backspace: switch off   Esc: cancel")

    def stop(self, new=None):
        self.listening = False
        self.say("")
        if new is None:
            self.app.pause_hotkeys(False)
        else:
            self.app.set_hotkeys({self.action: new})
        self.refresh()

    def _pressed(self, event):
        if not self.listening:
            return None
        mods = (2 if event.state & 4 else 0) | (1 if event.state & 0x20000 else 0) | (4 if event.state & 1 else 0)
        code = event.keycode
        if code in (0x10, 0x11, 0x12):  # Shift, Ctrl, Alt: more to come
            mods |= {0x10: 4, 0x11: 2, 0x12: 1}[code]
            self["text"] = " + ".join([m for m, bit in hotkeys.MODS.items() if mods & bit] + ["…"])
        elif not mods and code == 0x1B:
            self.stop()
        elif not mods and code in (0x08, 0x2E):
            self.stop("")
        else:
            text, wrong = hotkeys.name(mods, code), hotkeys.problem(mods, code)
            used = next((t for a, t, _ in KEYS if a != self.action and text and self.app.settings["hotkeys"][a] == text), None)
            wrong = wrong or (f"Already used for: {used}" if used else "")
            self.found = None if wrong else text
            self["text"] = hotkeys.pretty(text) if text else "Press the new keys"
            self.say(wrong, BAD)
        return "break"

    def _released(self, _):
        """Only now, or holding the keys would already set off the new shortcut."""
        if self.listening and self.found:
            self.stop(self.found)
        return "break" if self.listening else None


class Window:
    def __init__(self, app):
        self.app, self.root = app, app.root
        self.pages, self.current, self.watch = {}, None, []
        apply_theme(self.root)
        self.k = self.root.k

    # ---- frame ----
    def build(self):
        """Only when the window is first shown: started with CS2, the app may never need it."""
        k, root = self.k, self.root
        side = tk.Frame(root, bg=SIDE, width=round(190 * k), padx=round(12 * k), pady=round(18 * k))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CS2 Chat\nTranslator", bg=SIDE, fg="#f1f3f6", font=(FONT, 14, "bold"), justify="left").pack(anchor="w", padx=round(10 * k), pady=(0, round(18 * k)))
        self.chosen = tk.StringVar(root)
        self.icons = {}
        for name, icon in PAGES:
            b = ttk.Radiobutton(side, text=name, value=name, variable=self.chosen, style="Nav.TRadiobutton", command=lambda n=name: self.go(n))
            b.pack(fill="x", pady=round(2 * k))
            i = self.icons[name] = tk.Label(b, text=icon, font=(ICONS, 12), bg=SIDE)
            i.place(x=round(18 * k), rely=0.5, anchor="w")
            i.bind("<Button-1>", lambda _, n=name: self.go(n))
            for event in ("<Enter>", "<Leave>"):
                b.bind(event, lambda _: root.after_idle(self._color_icons))
        tk.Label(side, text=f"Version {__version__}", bg=SIDE, fg="#5d6573", font=(FONT, 9)).pack(side="bottom", anchor="w", padx=round(10 * k))
        self.area = ttk.Frame(root, padding=(round(26 * k), round(20 * k), round(14 * k), round(14 * k)))
        self.area.pack(side="left", fill="both", expand=True)
        w, h = round(920 * k), min(round(700 * k), root.winfo_screenheight() - 90)
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{max(0, (root.winfo_screenheight() - h) // 2 - 20)}")
        root.minsize(round(860 * k), round(480 * k))
        root.bind_all("<MouseWheel>", self._wheel)
        self.go("Home")
        dark_title(root)

    def _color_icons(self):
        for name, i in self.icons.items():
            chosen, over = name == self.current, i.master.instate(["active"])
            i.configure(bg="#2b2110" if chosen else CARD if over else SIDE, fg=ACCENT if chosen else TEXT if over else MUTED)

    def go(self, name):
        self.root.tip.hide()
        if name not in self.pages:
            page = ttk.Frame(self.area)
            ttk.Label(page, text=name, style="Title.TLabel").pack(anchor="w", pady=(0, round(8 * self.k)))
            getattr(self, "_" + name.lower())(page)
            self.pages[name] = page
        if self.current:
            self.pages[self.current].pack_forget()
        self.current = name
        self.chosen.set(name)
        self._color_icons()
        self.sync()
        self.pages[name].pack(fill="both", expand=True)

    def sync(self):
        """Brings everything that can change by itself up to date on the open page."""
        for page, update_it in self.watch:
            if page == self.current:
                update_it()

    def _wheel(self, event):
        w = event.widget
        while w is not None and not isinstance(w, str):
            if isinstance(w, Scroll):
                w.wheel(event.delta)
                return
            w = w.master

    def _scroll(self, page):
        s = Scroll(page)
        s.pack(fill="both", expand=True)
        return s.inside

    # ---- rows that belong to a setting ----
    def _switch(self, card, key, title, about, tip):
        v = tk.BooleanVar(self.root, value=self.app.settings[key])
        b = ttk.Checkbutton(card.row(title, about, tip), variable=v, style="Switch.TCheckbutton", command=lambda: self.app.set(key, v.get()))
        b.variable = v
        b.pack()
        return b

    def _number(self, card, key, title, about, tip, low, high, unit):
        side = card.row(title, about, tip, wide=True)
        shown = ttk.Label(side, style="Card.TLabel", width=9, anchor="e")

        def slid(x):
            n = round(float(x))
            shown["text"] = f"{n} {unit}"
            if n != self.app.settings[key]:
                self.app.set(key, n)
        slider = ttk.Scale(side, from_=low, to=high, value=self.app.settings[key], command=slid)
        slider.grid(row=0, column=0, sticky="ew")
        shown.grid(row=0, column=1, padx=(round(8 * self.k), 0))
        slid(self.app.settings[key])
        return slider

    # ---- pages ----
    def _home(self, page):
        app, k, page = self.app, self.k, self._scroll(page)
        c = Card(page)
        self.update_box = c.box
        side = c.row("A new version is ready", "Opens the download page." if PORTABLE else "Your settings and the translation model are kept.",
                     "Unpack the new portable version next to this one, and move the \"data\" folder over to keep your settings." if PORTABLE else "The new version is downloaded from GitHub and checked. Then the app closes, updates itself and starts again.")
        self.update_button = ttk.Button(side, style="Accent.TButton", command=app.get_update)
        self.update_button.pack()

        c = Card(page)
        status_box = c.box
        top = ttk.Frame(c.box, style="In.TFrame", padding=(0, round(10 * k)))
        top.pack(fill="x")
        dot = tk.Label(top, text="\u25cf", bg=CARD, font=(FONT, 15))
        dot.pack(side="left", padx=(0, round(10 * k)))
        ttk.Label(top, textvariable=app.status, style="Big.Card.TLabel", wraplength=round(560 * k), justify="left").pack(side="left")
        ttk.Label(c.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(10 * k)))
        buttons = ttk.Frame(c.box, style="In.TFrame", padding=(0, 0, 0, round(10 * k)))
        buttons.pack(fill="x")
        for text, do, tip in (("Show test message", app.test, "Sends two Russian messages through the app, to check that translation and overlay work."),
                              ("Move overlay", app.overlay.toggle_move, "Shows a green bar on the overlay. Drag it where you want the chat, then press this button again."),
                              ("Write a reply", app.reply.open, "Type in your own language. The translation is copied, so you can paste it in the game chat with Ctrl+V.")):
            b = ttk.Button(buttons, text=text, command=do)
            b.pack(side="left", padx=(0, round(8 * k)))
            self.root.tip.add(tip, b)

        self.help_card = ttk.Frame(page)
        self.help_card.pack(fill="x")
        h = Card(self.help_card, "One step left")
        side = h.row("Turn on the chat log in CS2", "In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game.",
                     "With -condebug, CS2 writes its console, including the chat, to a text file. The app only reads that file. It does not touch the game.")
        self.copy_button = ttk.Button(side, text="Copy  -condebug", style="Accent.TButton", command=self._copy_option)
        self.copy_button.pack()

        c = Card(page, "Translate")
        v = tk.StringVar(self.root, value=app.settings["language"])
        self.language = Pick(c.row("My language", "Chat in other languages is translated to this one.",
                                   "Choose from 202 languages. Type to search. English gives the best results, because the lists of gamer slang are in English."),
                             v, list(LANGUAGES), lambda x: app.set("language", x))
        self.language.pack()

        c = Card(page, "Shortcuts that work in the game")
        self.keys = {action: KeyButton(c.row(text, tip=tip + "\n\nTo change the keys, click them and press the new ones. Choose keys you do not use in the game."), app, action, text)
                     for action, text, tip in KEYS}
        self.reset_keys = ttk.Button(page, text="Reset shortcuts", style="Page.TButton", command=lambda: app.set_hotkeys(dict(hotkeys.DEFAULT)))

        def refresh():
            text = app.status.get()
            dot["fg"] = GOOD if text.startswith("Ready") else ACCENT if text.startswith("Loading") else BAD
            self._visible(self.update_box, app.new_version, before=status_box)
            if app.new_version:
                self.update_button.configure(text=app.update_text or f"{'Get' if PORTABLE else 'Update to'} {app.new_version['version']}", state="disabled" if app.update_text else "normal")
            for b in self.keys.values():
                b.refresh()
            changed = app.settings["hotkeys"] != hotkeys.DEFAULT
            if changed != bool(self.reset_keys.winfo_manager()):
                self.reset_keys.pack(anchor="w", pady=round(6 * k)) if changed else self.reset_keys.pack_forget()
            self._visible(self.help_card, app.log_missing, after=status_box)
        self.watch.append(("Home", refresh))

    def _visible(self, box, on, **where):
        if on and not box.winfo_manager():
            box.pack(fill="x", pady=(0, round(6 * self.k)), **where)
        elif not on and box.winfo_manager():
            box.pack_forget()

    def key_refused(self, action, text):
        if "Home" in self.pages:
            self.keys[action].say(f"{hotkeys.pretty(text)} is used by another program", BAD)

    def _copy_option(self):
        self.root.clipboard_clear()
        self.root.clipboard_append("-condebug")
        self.copy_button["text"] = "Copied"
        self.root.after(1500, lambda: self.copy_button.configure(text="Copy  -condebug"))

    def _appearance(self, page):
        self.appearance = AppearancePage(page, self.app.settings, self.app.restyled, self.app.test)

    def _messages(self, page):
        app, page = self.app, self._scroll(page)
        c = Card(page, "On screen")
        self._number(c, "seconds", "Show each message for", "After this it disappears by itself.", "Counts from the moment the translation appears. Also used on your stream.", 3, 60, "sec")
        self._number(c, "max_lines", "Messages at once", "The oldest one goes when a new one comes in.", "Fewer messages cover less of the game. Also used on your stream.", 1, 20, "")
        self._switch(c, "only_translated", "Only show translated messages", "Hides messages that are already in your language.",
                     "Turn this off to see the whole chat in the overlay, for example when you have hidden the chat in the game.")
        v = tk.StringVar(self.root, value=app.settings["ignore_name"])
        ttk.Entry(c.row("My name in the game", "Your own messages are left out.", "Write it exactly as it is in the game. If you change your Steam name, change it here too. Leave it empty to see your own "
                        "messages as well."), textvariable=v, width=24).pack()
        v.trace_add("write", lambda *_: app.set("ignore_name", v.get()))
        c = Card(page, "Phrases the app does not know")
        self._switch(c, "log_unknown", "Keep a list", "Saves messages it may have misunderstood.", "Saved on this PC with the app's own translation and how often it was seen. Player names are never saved.")
        side = c.row("Open the list", "Opens in Excel or another spreadsheet program.", "The most common phrases are at the top. Close the file again when you are done: while it is open, new phrases wait in memory.")
        self.unknown_button = ttk.Button(side, command=app.open_unknown)
        self.unknown_button.pack()
        self.watch.append(("Messages", lambda: self.unknown_button.configure(text=f"Open ({len(app.unknown.rows)})")))
        if app.sharer.url:
            self.share = self._switch(c, "share", "Help improve translations", "Sends these phrases to the developers.", app.ABOUT_SHARE)
            self.share.configure(command=lambda: app.set_share(self.share.variable.get()))
            self.watch.append(("Messages", lambda: self.share.variable.set(app.settings["share"])))
            ttk.Button(c.row("What is sent?", "Shows what is waiting to go out."), text="Show", command=app.show_share).pack()

    def _players(self, page):
        app = self.app
        ttk.Label(page, text="Switch a player off to hide everything they write, on screen and on your stream.", style="Muted.TLabel").pack(anchor="w", pady=(0, round(10 * self.k)))
        self.player_area, self.player_names = self._scroll(page), None

        def refresh():
            muted = app.settings["muted"]
            names = list(dict.fromkeys(muted[::-1] + [n for n in reversed(app.players) if n not in muted]))[:max(40, len(muted))]
            state = [(n, n in muted) for n in names]
            if state == self.player_names:
                return
            self.player_names = state
            for w in self.player_area.winfo_children():
                w.destroy()
            c = Card(self.player_area)
            if not names:
                c.row("Nobody has written anything yet", "Players show up here when they write in the chat.")
            for name, off in state:
                v = tk.BooleanVar(self.root, value=not off)
                b = ttk.Checkbutton(c.row(name[:50], "Muted" if off else ""), variable=v, style="Switch.TCheckbutton", command=lambda n=name, v=v: app.set_muted(n, not v.get()))
                b.variable = v
                b.pack()
        self.watch.append(("Players", refresh))

    def _obs(self, page):
        app, page = self.app, self._scroll(page)
        c = Card(page)
        self.obs_button = ttk.Button(c.row("OBS plugin", "Shows the translated chat to your viewers, also when you only capture the game.",
                                           "OBS game capture does not record the overlay. The plugin adds the chat as its own layer called \"CS2 Chat Translation\" to every scene with a game or "
                                           "window capture. You can move, resize, hide or delete it like any source. Works with OBS 28 and newer."), command=app.obs_plugin)
        self.obs_button.pack()
        ttk.Button(c.row("Look on stream", "Font, size, colours and outline.", "The stream can look the same as in the game, or have its own style."), text="Change",
                   command=lambda: (self.go("Appearance"), self.appearance.choose("stream"))).pack()
        c = Card(page, "Good to know")
        for title, about in (("Keep this app running while you stream", "The layer is empty when the app is closed."), ("Muted players stay off your stream", "So do your own replies."),
                             ("Rude messages are translated too", "Viewers see them as they are. Mute players who cross the line on the Players page or with the mute shortcut."),
                             ("Using display capture?", "Then the normal overlay is already on stream, and you do not need the plugin.")):
            c.row(title, about)
        self.watch.append(("OBS", lambda: self.obs_button.configure(text="Remove" if obs.installed() else "Add to OBS", style="TButton" if obs.installed() else "Accent.TButton")))

    def _settings(self, page):
        app, page = self.app, self._scroll(page)
        c = Card(page, "Game")
        side = c.row("Counter-Strike 2 folder", "", "Found through Steam by itself. Choose the folder yourself if you have more than one installation. The app only reads the chat log in it.")
        self.auto_button = ttk.Button(side, text="Find it for me", command=app.auto_game)
        self.auto_button.pack(side="left", padx=(0, round(8 * self.k)))
        ttk.Button(side, text="Change", command=app.choose_game).pack(side="left")
        ttk.Label(c.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * self.k), justify="left").pack(anchor="w", pady=(0, round(10 * self.k)))
        c = Card(page, "Start and close")
        v = tk.BooleanVar(self.root, value=autostart.enabled())
        ttk.Checkbutton(c.row("Start with CS2", "Opens in the tray when the game starts, and closes with it.",
                              "A small helper starts with Windows and looks every few seconds whether CS2 is running. Switching this off removes it. Steam and the game are not changed."),
                        variable=v, style="Switch.TCheckbutton", command=lambda: v.set(app.set_autostart(v.get()))).pack()
        self.autostart = v
        self._switch(c, "to_tray", "Keep running when I close the window", "The icon stays next to the clock.",
                     "Translation goes on in the background. Click the icon to open the window again, or right-click it to quit.")
        if update.repo():
            self._switch(c, "check_updates", "Tell me about new versions", "Checks once a day.", "Asks GitHub for the newest version number. Nothing is installed until you click update.")
        c = Card(page, "About")
        c.row("Private by design", "Translation happens on this PC. No Google, no AI service.",
              "The app reads CS2's own chat log and draws a normal window on top. It does not read the game's memory or change any game files.")
        c.row("Translation model", "NLLB-200 by Meta, for non-commercial use.", "Licence: CC BY-NC 4.0. The model knows 202 languages. Lists of gamer slang for 17 languages are added on top.")
        self.watch.append(("Settings", lambda: self.auto_button.configure(state="normal" if app.settings["game_folder"] or not app.game_found else "disabled")))
