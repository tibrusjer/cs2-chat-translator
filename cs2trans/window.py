"""The app window: a sidebar with pages. A page is built when it is first opened. The work itself is done by App."""
import os
import tkinter as tk
from tkinter import ttk

from . import __version__, autostart, hotkeys, model, obs, update
from .history import HistoryPage
from .languages import LANGUAGES
from .paths import PORTABLE
from .style import OverlayPage, StreamLook
from .widgets import ACCENT, BAD, CARD, FONT, GOOD, ICONS, MUTED, SIDE, TEXT, Card, Fold, Pick, Scroll, apply_theme, dark_title

PAGES = (("Chat", "\ue8bd"), ("Overlay", "\ue7f4"), ("Stream", "\ue714"), ("Settings", "\ue713"))  # the last one sits at the bottom
KEYS = (("mute", "Mute the last player", "Hides everyone's messages from whoever wrote the last message on screen. Undo it on the Chat page, under Players."),
        ("reply", "Write a reply", "Type in your language and get it translated and copied, ready to paste in the game chat."),
        ("overlay", "Show or hide the overlay", "Messages are still translated while the overlay is hidden."),
        ("move", "Move the overlay", "Drag the box to any place on any screen, then click Done or press the keys again. During a match, open the CS2 menu with Esc first to get a mouse pointer. Afterwards, clicks go straight through to the game."))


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
            b.pack(fill="x", pady=round(2 * k), side="bottom" if name == "Settings" else "top")
            i = self.icons[name] = tk.Label(b, text=icon, font=(ICONS, 12), bg=SIDE)
            i.place(x=round(18 * k), rely=0.5, anchor="w")
            i.bind("<Button-1>", lambda _, n=name: self.go(n))
            for event in ("<Enter>", "<Leave>"):
                b.bind(event, lambda _: root.after_idle(self._color_icons))
        self.area = ttk.Frame(root, padding=(round(26 * k), round(20 * k), round(14 * k), round(14 * k)))
        self.area.pack(side="left", fill="both", expand=True)
        w, h = round(920 * k), min(round(700 * k), root.winfo_screenheight() - 90)
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{max(0, (root.winfo_screenheight() - h) // 2 - 20)}")
        root.minsize(round(860 * k), round(520 * k))
        root.bind_all("<MouseWheel>", self._wheel)
        self.go("Chat")
        dark_title(root)

    def _color_icons(self):
        for name, i in self.icons.items():
            chosen, over = name == self.current, i.master.instate(["active"])
            i.configure(bg="#2b2110" if chosen else CARD if over else SIDE, fg=ACCENT if chosen else TEXT if over else MUTED)

    def go(self, name):
        self.root.tip.hide()
        if name not in self.pages:
            page = ttk.Frame(self.area)
            if name != "Chat":  # has its status there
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
    def _switch(self, card, key, title, tip, about=""):
        v = tk.BooleanVar(self.root, value=self.app.settings[key])
        b = ttk.Checkbutton(card.row(title, about, tip), variable=v, style="Switch.TCheckbutton", command=lambda: self.app.set(key, v.get()))
        b.variable = v
        b.pack()
        return b

    def _number(self, card, key, title, tip, low, high, unit):
        side = card.row(title, tip=tip, wide=True)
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
    def _chat(self, page):
        app, k = self.app, self.k
        top = ttk.Frame(page)
        top.pack(fill="x", pady=(0, round(12 * k)), padx=(0, round(10 * k)))
        dot = ttk.Label(top, text="\u25cf", font=(FONT, 15))
        dot.pack(side="left", padx=(0, round(10 * k)))
        v = tk.StringVar(self.root, value=app.settings["language"])
        self.language = Pick(top, v, list(LANGUAGES), lambda x: app.set("language", x))
        self.language.configure(style="Page.TButton")
        self.language.pack(side="right")
        to = ttk.Label(top, text="Translate to", style="Muted.TLabel")
        to.pack(side="right", padx=round(10 * k))
        self.root.tip.add("Choose from 202 languages. Type to search. English gives the best results, because the lists of gamer slang are in English.", to, self.language)
        ttk.Label(top, textvariable=app.status, font=(FONT, 13, "bold"), wraplength=round(330 * k), justify="left").pack(side="left")

        # only there when there is something to do
        notes = ttk.Frame(page)
        notes.pack(fill="x", padx=(0, round(10 * k)))
        ttk.Frame(notes, height=1).pack()  # an empty frame would keep its last height
        self.update_box = ttk.Frame(notes)
        self.update_button = ttk.Button(Card(self.update_box).row("A new version is ready", "", "Unpack the new portable version next to this one, and move the \"data\" folder over to keep your settings." if PORTABLE else
                                        "Downloaded from GitHub and checked. Then the app closes, updates itself and starts again. Your settings are kept."), style="Accent.TButton", command=app.get_update)
        self.update_button.pack()
        self.model_box = ttk.Frame(notes)
        m = Card(self.model_box)
        self.model_button = ttk.Button(m.row("Translation model", "Needed once. After that, translating works without internet.",
                                             "NLLB-200 by Meta, for non-commercial use, from huggingface.co, and the language detector Lingua, from pypi.org. Both are checked. You can stop and go on later."), command=app.get_model)
        self.model_button.pack()
        model_note = ttk.Label(m.box, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left")
        self.help_card = ttk.Frame(notes)
        h = Card(self.help_card)
        side = h.row("Turn on the chat log in CS2", "In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game.",
                     "With -condebug, CS2 writes its console, including the chat, to a text file. The app only reads that file. It does not touch the game.")
        self.copy_button = ttk.Button(side, text="Copy  -condebug", style="Accent.TButton", command=self._copy_option)
        self.copy_button.pack()
        ttk.Label(h.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(8 * k)))
        self.lost_box = ttk.Frame(notes)
        ttk.Button(Card(self.lost_box).row("Counter-Strike 2 was not found", "Choose the folder it is installed in."), text="Choose", style="Accent.TButton", command=app.choose_game).pack()
        self.hidden_box = ttk.Frame(notes)
        ttk.Button(Card(self.hidden_box).row("The overlay is switched off"), text="Show it", command=app.toggle_overlay).pack()

        self.history = HistoryPage(page, app)

        def refresh():
            text = app.status.get()
            dot["foreground"] = GOOD if text.startswith("Ready") else ACCENT if text.startswith(("Loading", "Downloading")) else BAD
            if app.new_version:
                self.update_button.configure(text=app.update_text or f"{'Get' if PORTABLE else 'Update to'} {app.new_version['version']}", state="disabled" if app.update_text else "normal")
            busy = app.model_state == "downloading"
            self.model_button.configure(text="Stop" if busy else "Download again" if app.model_state == "failed" else f"Download ({model.left() // 1_000_000} MB)", style="TButton" if busy else "Accent.TButton")
            model_note["text"] = app.model_text
            model_note.pack(anchor="w", pady=(0, round(8 * k))) if app.model_text else model_note.pack_forget()
            for box, on in ((self.update_box, app.new_version), (self.model_box, app.model_state), (self.help_card, app.log_missing), (self.lost_box, not app.game_found), (self.hidden_box, not app.overlay.visible)):
                if bool(on) != bool(box.winfo_manager()):
                    box.pack(fill="x") if on else box.pack_forget()
            self.history.count()
        self.watch.append(("Chat", refresh))

    def key_refused(self, action, text):
        if "Settings" in self.pages:
            self.keys[action].say(f"{hotkeys.pretty(text)} is used by another program", BAD)

    def _copy_option(self):
        self.root.clipboard_clear()
        self.root.clipboard_append("-condebug")
        self.copy_button["text"] = "Copied"
        self.root.after(1500, lambda: self.copy_button.configure(text="Copy  -condebug"))

    def _overlay(self, page):
        def extra(card, more):
            self._number(card, "seconds", "Time on screen", "How long a message stays. Also used on your stream.", 3, 60, "sec")
            self._switch(card, "only_translated", "Only show translated messages", "Turn this off to see the whole chat in the overlay, also messages that are already in your language.")
            self._number(more, "max_lines", "Messages at once", "The oldest one goes when a new one comes in. Also used on your stream.", 1, 20, "")
        self.appearance = OverlayPage(page, self.app.settings, self.app.restyled, self.app.test, self.app.overlay, extra)

    def _stream(self, page):
        app, k = self.app, self.k
        c = Card(page)
        self.obs_button = ttk.Button(c.row("OBS plugin", "Shows the translated chat to your viewers.",
                                           "OBS game capture does not record the overlay. The plugin adds the chat as its own layer called \"CS2 Chat Translation\" to every scene with a game or "
                                           "window capture. You can move, resize, hide or delete it like any source. Works with OBS 28 and newer. With display capture you do not need it: the "
                                           "overlay is already on stream."), command=app.obs_plugin)
        self.obs_button.pack()
        note = ttk.Label(page, text="Keep this app open while you stream. Rude messages are translated too: mute a player to keep them off your stream.", style="Muted.TLabel",
                         wraplength=round(640 * k), justify="left")
        self.look = StreamLook(page, c, app.settings, app.restyled)
        note.pack(anchor="w", padx=round(4 * k), pady=(round(2 * k), round(8 * k)), after=c.box)
        self.watch.append(("Stream", lambda: self.obs_button.configure(text="Remove" if obs.installed() else "Add to OBS", style="TButton" if obs.installed() else "Accent.TButton")))

    def _settings(self, page):
        app, k, page = self.app, self.k, self._scroll(page)
        c = Card(page)
        v = tk.StringVar(self.root, value=app.settings["ignore_name"])
        ttk.Entry(c.row("My name in the game", tip="Your own messages are left out. Write it exactly as it is in the game. Leave it empty to see your own messages as well."), textvariable=v, width=24).pack()
        v.trace_add("write", lambda *_: app.set("ignore_name", v.get()))
        on = self.autostart = tk.BooleanVar(self.root, value=autostart.enabled())
        ttk.Checkbutton(c.row("Start with CS2", tip="Opens in the tray when the game starts, and closes with it. A small helper starts with Windows and looks every few seconds whether CS2 is running. "
                              "Quit in the tray menu stops it until you open the app or start Windows again. Switching this off removes it. Steam and the game are not changed."),
                        variable=on, style="Switch.TCheckbutton", command=lambda: on.set(app.set_autostart(on.get()))).pack()
        self._switch(c, "to_tray", "Keep running when I close the window", "Translation goes on in the background. Click the icon next to the clock to open the window again, or right-click it to quit.")
        if update.repo():
            self._updates(c)

        self.shortcuts = f = Fold(page, "Shortcuts")
        self.keys = {action: KeyButton(f.row(text, tip=tip + "\n\nTo change the keys, click them and press the new ones. Choose keys you do not use in the game."), app, action, text)
                     for action, text, tip in KEYS}
        self.reset_keys = ttk.Button(f.box, text="Reset shortcuts", command=lambda: app.set_hotkeys(dict(hotkeys.DEFAULT)))
        self._phrases(Fold(page, "Improve the translations"))

        f = Fold(page, "Advanced")
        side = f.row("Counter-Strike 2 folder", tip="Found through Steam by itself. Choose the folder yourself if you have more than one installation. The app only reads the chat log in it.")
        self.auto_button = ttk.Button(side, text="Find it for me", command=app.auto_game)
        self.auto_button.pack(side="left", padx=(0, round(8 * k)))
        ttk.Button(side, text="Change", command=app.choose_game).pack(side="left")
        ttk.Label(f.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(10 * k)))
        if update.repo():
            self._switch(f, "check_updates", "Look for new versions every day", "Asks GitHub for the newest version number. Nothing is installed until you click update.")
        if not app.game_found:
            f.toggle()
        f = Fold(page, "About")
        f.row("Private by design", "Translation happens on this PC. No Google, no AI service. The app reads CS2's own chat log and draws a normal window on top. It does not read the game's memory or change any game files.")
        f.row("Translation model", "NLLB-200 by Meta, 202 languages, for non-commercial use (CC BY-NC 4.0).")

        def refresh():
            self.auto_button.configure(state="normal" if app.settings["game_folder"] or not app.game_found else "disabled")
            for b in self.keys.values():
                b.refresh()
            taken = [a for a in app.taken if app.settings["hotkeys"].get(a)]
            self.shortcuts.note["text"] = "Used by another program" if taken else ""
            changed = app.settings["hotkeys"] != hotkeys.DEFAULT
            if changed != bool(self.reset_keys.winfo_manager()):
                self.reset_keys.pack(anchor="w", pady=round(8 * k)) if changed else self.reset_keys.pack_forget()
        self.watch.append(("Settings", refresh))

    def _updates(self, c):
        app = self.app
        self.check_button = ttk.Button(c.row(f"Version {__version__}"))
        self.check_button.pack()
        note = ttk.Label(c.box, style="Card.Muted.TLabel")

        def refresh():
            new, state = app.new_version, app.update_check
            if new:
                self.check_button.configure(text=app.update_text or f"{'Get' if PORTABLE else 'Update to'} {new['version']}", command=app.get_update,
                                            style="Accent.TButton", state="disabled" if app.update_text else "normal")
            else:
                self.check_button.configure(text="Checking…" if state == "checking" else "Check for updates", command=app.check_now, state="disabled" if state == "checking" else "normal")
            text = f"Version {new['version']} is available." if new else {"newest": "This is the newest version.", "failed": "Could not reach GitHub. Check your internet connection and try again."}.get(state, "")
            note.configure(text=text, foreground=BAD if state == "failed" and not new else MUTED)
            note.pack(anchor="w", pady=(0, round(10 * self.k))) if text else note.pack_forget()
        self.watch.append(("Settings", refresh))

    def _phrases(self, c):
        app = self.app
        self._switch(c, "log_unknown", "List messages the app may have misunderstood", "Saved on this PC with the app's own translation and how often it was seen. Player names are never saved.")
        side = c.row("The list", tip="Opens in Excel or another spreadsheet program, with the most common phrases at the top. Close it again when you are done: while it is open, new phrases wait in memory.")
        self.unknown_button = ttk.Button(side, command=app.open_unknown)
        self.unknown_button.pack(side="right")
        self.watch.append(("Settings", lambda: self.unknown_button.configure(text=f"Open ({len(app.unknown.rows)})")))
        if update.repo():
            side = c.row("Send it to the developers", "Opens GitHub with your phrases filled in. What you send there is public.",
                         "You need a free GitHub account. Messages that seem to contain links, addresses, long numbers or the name of someone you just played with are left out, "
                         "but look through the list yourself too.")
            self.send_button = ttk.Button(side, text="Send", command=self._send_list)
            self.send_button.pack()
        if app.sharer.url:
            self.share = self._switch(c, "share", "Send automatically after each match", app.ABOUT_SHARE)
            self.share.configure(command=lambda: app.set_share(self.share.variable.get()))
            self.watch.append(("Settings", lambda: self.share.variable.set(app.settings["share"])))
            ttk.Button(c.row("What is sent?"), text="Show", command=app.show_share).pack()

    def _send_list(self):
        self.send_button["text"] = "Opening…" if self.app.send_list() else "Nothing to send"
        self.root.after(2500, lambda: self.send_button.configure(text="Send"))
