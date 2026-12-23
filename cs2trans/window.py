"""The app window: a sidebar with pages. A page is built when it is first opened. The work itself is done by App."""
import os
import tkinter as tk
from tkinter import ttk

from . import __version__, autostart, hotkeys, model, obs, update
from .history import HistoryPage
from .lang import APP_LANGUAGES, mark, name as language_name, names as language_names, t
from .style import OverlayPage, StreamLook
from .widgets import ACCENT, BAD, CARD, FONT, GOOD, ICONS, MUTED, SIDE, TEXT, Card, Fold, Pick, Scroll, apply_theme, dark_title

PAGES = ((mark("Chat"), "\ue8bd"), (mark("Overlay"), "\ue7f4"), (mark("Stream"), "\ue714"), (mark("Settings"), "\ue713"))  # the last one sits at the bottom
KEYS = (("mute", mark("Mute the last player"), mark("Hides everyone's messages from whoever wrote the last message on screen. Undo it on the Chat page, under Players.")),
        ("reply", mark("Write a reply"), mark("Type in your language and get it translated and copied, ready to paste in the game chat.")),
        ("overlay", mark("Show or hide the overlay"), mark("Messages are still translated while the overlay is hidden.")),
        ("move", mark("Move the overlay"), mark("Drag the box to any place on any screen, then click Done or press the keys again. During a match, open the CS2 menu with Esc first to get a mouse pointer. Afterwards, clicks go straight through to the game.")))


class KeyButton(ttk.Button):
    """Shows a shortcut. Click it and press other keys to change it."""

    def __init__(self, parent, app, action, title):
        super().__init__(parent, command=self.listen, width=20)
        self.app, self.action, self.title, self.listening, self.found = app, action, title, False, None
        self.note = ttk.Label(parent, style="Card.Muted.TLabel", wraplength=round(190 * parent._root().k), justify="right")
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
                self.say(t("Used by another program"), BAD)
            elif self.note["text"] == t("Used by another program"):
                self.say("")

    def say(self, text, color=MUTED):
        self.note.configure(text=text, foreground=color)

    def listen(self):
        if self.listening:
            return
        self.listening, self.found = True, None
        self.focus_set()
        self.app.pause_hotkeys(True)
        self["text"] = t("Press the new keys")
        self.say(t("Backspace: switch off   Esc: cancel"))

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
            used = next((title for a, title, _ in KEYS if a != self.action and text and self.app.settings["hotkeys"][a] == text), None)
            wrong = wrong or (t("Already used for: {action}", action=t(used)) if used else "")
            self.found = None if wrong else text
            self["text"] = hotkeys.pretty(text) if text else t("Press the new keys")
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
        self._parts()
        w, h = round(920 * k), min(round(700 * k), root.winfo_screenheight() - 90)
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{max(0, (root.winfo_screenheight() - h) // 2 - 20)}")
        root.minsize(round(860 * k), round(520 * k))
        root.bind_all("<MouseWheel>", self._wheel)
        self.go("Chat" if self.app.settings["guide_done"] else "Guide")
        dark_title(root)

    def _parts(self):
        k, root = self.k, self.root
        side = self.side = tk.Frame(root, bg=SIDE, width=round(190 * k), padx=round(12 * k), pady=round(18 * k))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CS2 Chat\nTranslator", bg=SIDE, fg="#f1f3f6", font=(FONT, 14, "bold"), justify="left").pack(anchor="w", padx=round(10 * k), pady=(0, round(18 * k)))
        self.chosen = tk.StringVar(root)
        self.icons = {}
        for name, icon in PAGES:
            b = ttk.Radiobutton(side, text=t(name), value=name, variable=self.chosen, style="Nav.TRadiobutton", command=lambda n=name: self.go(n))
            b.pack(fill="x", pady=round(2 * k), side="bottom" if name == "Settings" else "top")
            i = self.icons[name] = tk.Label(b, text=icon, font=(ICONS, 12), bg=SIDE)
            i.place(x=round(18 * k), rely=0.5, anchor="w")
            i.bind("<Button-1>", lambda _, n=name: self.go(n))
            for event in ("<Enter>", "<Leave>"):
                b.bind(event, lambda _: root.after_idle(self._color_icons))
        self.area = ttk.Frame(root, padding=(round(26 * k), round(20 * k), round(14 * k), round(14 * k)))
        self.area.pack(side="left", fill="both", expand=True)

    def rebuild(self):
        """After the language of the app was changed: the same window, drawn again."""
        if not self.current:
            return
        page = self.current
        self.root.tip.hide()
        for part in (self.side, self.area):
            part.destroy()
        self.pages, self.current, self.watch = {}, None, []
        self._parts()
        self.go(page)

    def _color_icons(self):
        for name, i in self.icons.items():
            chosen, over = name == self.current, i.master.instate(["active"])
            i.configure(bg="#2b2110" if chosen else CARD if over else SIDE, fg=ACCENT if chosen else TEXT if over else MUTED)

    def go(self, name):
        self.root.tip.hide()
        if name not in self.pages:
            page = ttk.Frame(self.area)
            if name != "Chat":  # has its status there
                ttk.Label(page, text=t("Getting started") if name == "Guide" else t(name), style="Title.TLabel").pack(anchor="w", pady=(0, round(8 * self.k)))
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
        self.language = Pick(top, v, language_names(), lambda x: app.set("language", x), label=language_name)
        self.language.configure(style="Page.TButton")
        self.language.pack(side="right")
        to = ttk.Label(top, text=t("Translate to"), style="Muted.TLabel")
        to.pack(side="right", padx=round(10 * k))
        self.root.tip.add(t("Choose from 202 languages. Type to search. Gamer slang comes out best in English, German, Polish, Portuguese, Russian and Turkish."), to, self.language)
        ttk.Label(top, textvariable=app.status, font=(FONT, 13, "bold"), wraplength=round(320 * k), justify="left").pack(side="left")

        # only there when there is something to do
        notes = ttk.Frame(page)
        notes.pack(fill="x", padx=(0, round(10 * k)))
        ttk.Frame(notes, height=1).pack()  # an empty frame would keep its last height
        self.update_box = ttk.Frame(notes)
        self.update_button = ttk.Button(Card(self.update_box).row(t("A new version is ready"), "", t("Downloaded from GitHub and checked. Then the app closes, updates itself and starts again. Your settings are kept.")), style="Accent.TButton", command=app.get_update)
        self.update_button.pack()
        self.model_box = ttk.Frame(notes)
        m = Card(self.model_box)
        self.model_button = ttk.Button(m.row(t("Translation model"), t("Needed once. After that, translating works without internet."),
                                             t("NLLB-200 by Meta, for non-commercial use, from huggingface.co, and the language detector Lingua, from pypi.org. Both are checked. You can stop and go on later.")), command=app.get_model)
        self.model_button.pack()
        model_note = ttk.Label(m.box, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left")
        self.help_card = ttk.Frame(notes)
        h = Card(self.help_card)
        side = h.row(t("Turn on the chat log in CS2"), t("In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game."),
                     t("With -condebug, CS2 writes its console, including the chat, to a text file. The app only reads that file. It does not touch the game."))
        self.copy_button = ttk.Button(side, text=t("Copy  -condebug"), style="Accent.TButton", command=lambda: self._copy_option(self.copy_button))
        self.copy_button.pack()
        ttk.Label(h.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(8 * k)))
        self.lost_box = ttk.Frame(notes)
        ttk.Button(Card(self.lost_box).row(t("Counter-Strike 2 was not found"), t("Choose the folder it is installed in.")), text=t("Choose"), style="Accent.TButton", command=app.choose_game).pack()
        self.hidden_box = ttk.Frame(notes)
        ttk.Button(Card(self.hidden_box).row(t("The overlay is switched off")), text=t("Show it"), command=app.toggle_overlay).pack()

        self.history = HistoryPage(page, app)

        def refresh():
            text = app.said[0]  # in English
            dot["foreground"] = GOOD if text.startswith("Ready") else ACCENT if text.startswith(("Loading", "Downloading")) else BAD
            if app.new_version:
                self.update_button.configure(text=app.update_text or self._get(app.new_version), state="disabled" if app.update_text else "normal")
            self._model_button(self.model_button)
            if v.get() != app.settings["language"]:
                v.set(app.settings["language"])
            model_note["text"] = app.model_text
            model_note.pack(anchor="w", pady=(0, round(8 * k))) if app.model_text else model_note.pack_forget()
            for box, on in ((self.update_box, app.new_version), (self.model_box, app.model_state), (self.help_card, app.log_missing), (self.lost_box, not app.game_found), (self.hidden_box, not app.overlay.visible)):
                if bool(on) != bool(box.winfo_manager()):
                    box.pack(fill="x") if on else box.pack_forget()
            self.history.count()
        self.watch.append(("Chat", refresh))

    def key_refused(self, action, text):
        if "Settings" in self.pages:
            self.keys[action].say(t("{keys} is used by another program", keys=hotkeys.pretty(text)), BAD)

    def _get(self, new):
        return t("Update to {version}", version=new["version"])

    def _copy_option(self, button):
        self.root.clipboard_clear()
        self.root.clipboard_append("-condebug")
        button["text"] = t("Copied")
        self.root.after(1500, lambda: button.winfo_exists() and button.configure(text=t("Copy  -condebug")))

    def _guide(self, page):
        """Shown at the first start, and from Settings > About. Each step ticks itself off."""
        app, k, tick = self.app, self.k, "\u2713  "
        page = self._scroll(page)
        c = Card(page)
        v = tk.StringVar(self.root, value=app.settings["language"])
        self.guide_language = Pick(c.row("1.  " + t("Your language"), t("Chat in other languages is translated to this one.")), v, language_names(), lambda x: app.set("language", x), label=language_name)
        self.guide_language.pack()
        side = c.row("2.  " + t("Turn on the chat log in CS2"), t("In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game."),
                     t("With -condebug, CS2 writes its console, including the chat, to a text file. The app only reads that file. It does not touch the game."), words_width=365)
        self.guide_log = ttk.Button(side)
        log_done = ttk.Label(side, text=tick + t("Done"), style="Card.TLabel", foreground=GOOD)
        self.guide_model = ttk.Button(c.row("3.  " + t("Translation model"), t("Needed once. After that, translating works without internet."),
                                            t("NLLB-200 by Meta, for non-commercial use, from huggingface.co, and the language detector Lingua, from pypi.org. Both are checked. You can stop and go on later.")), command=app.get_model)
        model_done = ttk.Label(self.guide_model.master, style="Card.TLabel")
        note = ttk.Label(c.box, style="Card.Muted.TLabel", wraplength=round(560 * k), justify="left")
        c.row("4.  " + t("Fullscreen Windowed"), t("Choose this display mode in the video settings of CS2. Windows cannot show anything on top of real fullscreen."))
        self.guide_test = ttk.Button(c.row("5.  " + t("Try it"), t("Shows two example messages at the left side of your screen, translated.")), text=t("Show test message"), command=app.test)
        self.guide_test.pack()

        def finish():
            app.settings["guide_done"] = True
            app.save()
            self.go("Chat")
            self.root.after(300, app.ask_share_once)
        self.guide_finish = ttk.Button(page, text=t("Finish"), style="PageAccent.TButton", command=finish)
        self.guide_finish.pack(anchor="e", pady=round(8 * k))

        def put(button, label, done):
            shown, other = (label, button) if done else (button, label)
            if not shown.winfo_manager():
                other.pack_forget()
                shown.pack()

        def refresh():
            if v.get() != app.settings["language"]:
                v.set(app.settings["language"])
            if app.game_found:
                self.guide_log.configure(text=t("Copy  -condebug"), style="Accent.TButton", command=lambda: self._copy_option(self.guide_log))
            else:
                self.guide_log.configure(text=t("Choose the Counter-Strike 2 folder"), style="Accent.TButton", command=app.choose_game)
            put(self.guide_log, log_done, app.game_found and not app.log_missing)
            put(self.guide_model, model_done, not app.model_state)
            ready = app.said[0].startswith("Ready")
            model_done.configure(text=tick + t("Done") if ready else t("Loading…"), foreground=GOOD if ready else MUTED)
            self._model_button(self.guide_model)
            note["text"] = app.model_text
            note.pack(anchor="w", pady=(0, round(8 * k)), after=self.guide_model.master.master) if app.model_text else note.pack_forget()
            self.guide_test.configure(state="normal" if ready else "disabled")
        self.watch.append(("Guide", refresh))

    def _model_button(self, button):
        busy = self.app.model_state == "downloading"
        button.configure(text=t("Stop") if busy else t("Download again") if self.app.model_state == "failed" else t("Download ({size} MB)", size=model.left() // 1_000_000), style="TButton" if busy else "Accent.TButton")

    def _overlay(self, page):
        def extra(card, more):
            self._number(card, "seconds", t("Time on screen"), t("How long a message stays. Also used on your stream."), 3, 60, t("sec"))
            self._switch(card, "only_translated", t("Only show translated messages"), t("Turn this off to see the whole chat in the overlay, also messages that are already in your language."))
            self._number(more, "max_lines", t("Messages at once"), t("The oldest one goes when a new one comes in. Also used on your stream."), 1, 20, "")
        self.appearance = OverlayPage(page, self.app.settings, self.app.restyled, self.app.test, self.app.overlay, extra)

    def _stream(self, page):
        app, k = self.app, self.k
        c = Card(page)
        self.obs_button = ttk.Button(c.row(t("OBS plugin"), t("Shows the translated chat to your viewers."),
                                           t("OBS game capture does not record the overlay. The plugin adds the chat as its own layer called \"CS2 Chat Translation\" to every scene with a game or "
                                           "window capture. You can move, resize, hide or delete it like any source. Works with OBS 28 and newer. With display capture you do not need it: the "
                                           "overlay is already on stream.")), command=app.obs_plugin)
        self.obs_button.pack()
        note = ttk.Label(page, text=t("Keep this app open while you stream. Rude messages are translated too: mute a player to keep them off your stream."), style="Muted.TLabel",
                         wraplength=round(600 * k), justify="left")
        self.look = StreamLook(page, c, app.settings, app.restyled)
        note.pack(anchor="w", padx=round(4 * k), pady=(round(2 * k), round(8 * k)), after=c.box)
        self.watch.append(("Stream", lambda: self.obs_button.configure(text=t("Remove") if obs.installed() else t("Add to OBS"), style="TButton" if obs.installed() else "Accent.TButton")))

    def _settings(self, page):
        app, k, page = self.app, self.k, self._scroll(page)
        c = Card(page)
        v = tk.StringVar(self.root, value=app.settings["app_language"])
        self.app_language = Pick(c.row(t("App language"), tip=t("The language of the menus and buttons. The language that chat is translated to is on the Chat page.")), v, ["", *APP_LANGUAGES], app.set_app_language,
                                 label=lambda code: APP_LANGUAGES.get(code) or t("Same as Windows"))
        self.app_language.pack()
        v = tk.StringVar(self.root, value=app.settings["ignore_name"])
        ttk.Entry(c.row(t("My name in the game"), tip=t("Your own messages are left out. Write it exactly as it is in the game. Leave it empty to see your own messages as well.")), textvariable=v, width=24).pack()
        v.trace_add("write", lambda *_: app.set("ignore_name", v.get()))
        on = self.autostart = tk.BooleanVar(self.root, value=autostart.enabled())
        ttk.Checkbutton(c.row(t("Start with CS2"), tip=t("Opens in the tray when the game starts, and closes with it. A small helper starts with Windows and looks every few seconds whether CS2 is running. "
                              "Quit in the tray menu stops it until you open the app or start Windows again. Switching this off removes it. Steam and the game are not changed.")),
                        variable=on, style="Switch.TCheckbutton", command=lambda: on.set(app.set_autostart(on.get()))).pack()
        self._switch(c, "to_tray", t("Keep running when I close the window"), t("Translation goes on in the background. Click the icon next to the clock to open the window again, or right-click it to quit."))
        if update.repo():
            self._updates(c)

        self.shortcuts = f = Fold(page, t("Shortcuts"))
        self.keys = {action: KeyButton(f.row(t(text), tip=t(tip) + "\n\n" + t("To change the keys, click them and press the new ones. Choose keys you do not use in the game.")), app, action, text)
                     for action, text, tip in KEYS}
        self.reset_keys = ttk.Button(f.box, text=t("Reset shortcuts"), command=lambda: app.set_hotkeys(dict(hotkeys.DEFAULT)))
        f = Fold(page, t("Quick replies"))
        ttk.Label(f.box, text=t("Lines you use a lot, in your own language. Open the reply window and press the key next to a line: it is translated and copied, ready to paste in the game chat."), style="Card.Muted.TLabel",
                  wraplength=round(540 * k), justify="left").pack(anchor="w", pady=(round(8 * k), round(4 * k)))
        lines = ttk.Frame(f.box, style="In.TFrame")
        lines.pack(fill="x", pady=(0, round(8 * k)))
        lines.columnconfigure((1, 3), weight=1, uniform="half")
        self.quick, self.filling = [tk.StringVar(self.root) for _ in range(8)], True
        for n, line in enumerate(self.quick):
            ttk.Label(lines, text=f"F{n + 1}", style="Card.Muted.TLabel").grid(row=n % 4, column=n // 4 * 2, padx=(0 if n < 4 else round(16 * k), round(8 * k)))
            ttk.Entry(lines, textvariable=line).grid(row=n % 4, column=n // 4 * 2 + 1, sticky="ew", pady=round(3 * k))
            line.trace_add("write", lambda *_: self.filling or (app.set_quick([x.get()[:120] for x in self.quick]), self.sync()))
        self.reset_quick = ttk.Button(f.box, text=t("Reset quick replies"), command=lambda: (app.set_quick(None), self.sync()))
        self._phrases(Fold(page, t("Improve the translations")))

        f = Fold(page, t("Advanced"))
        side = f.row(t("Counter-Strike 2 folder"), tip=t("Found through Steam by itself. Choose the folder yourself if you have more than one installation. The app only reads the chat log in it."))
        self.auto_button = ttk.Button(side, text=t("Find it for me"), command=app.auto_game)
        self.auto_button.pack(side="left", padx=(0, round(8 * k)))
        ttk.Button(side, text=t("Change"), command=app.choose_game).pack(side="left")
        ttk.Label(f.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(10 * k)))
        if update.repo():
            self._switch(f, "check_updates", t("Look for new versions every day"), t("Asks GitHub for the newest version number. Nothing is installed until you click update."))
        if not app.game_found:
            f.toggle()
        f = Fold(page, t("About"))
        ttk.Button(f.row(t("Getting started")), text=t("Show"), command=lambda: self.go("Guide")).pack()
        if update.repo():
            ttk.Button(f.row(t("Something not working?"), t("Opens a form on GitHub with the app version and recent errors filled in. You see it first. No chat messages, no names.")), text=t("Report"), command=app.report_problem).pack()
        f.row(t("Private by design"), t("Translation happens on this PC. No Google, no AI service. The app reads CS2's own chat log and draws a normal window on top. It does not read the game's memory or change any game files."))
        f.row(t("Translation model"), t("NLLB-200 by Meta, 202 languages, for non-commercial use (CC BY-NC 4.0)."))

        for line, x in zip(self.quick, app.quick()):
            line.set(x)
        self.filling = False

        def refresh():
            self.auto_button.configure(state="normal" if app.settings["game_folder"] or not app.game_found else "disabled")
            for b in self.keys.values():
                b.refresh()
            if app.settings["quick"] is None:
                self.filling = True
                for line, x in zip(self.quick, app.quick()):
                    line.set(x)
                self.filling = False
            own = app.settings["quick"] is not None
            if own != bool(self.reset_quick.winfo_manager()):
                self.reset_quick.pack(anchor="w", pady=(0, round(8 * k))) if own else self.reset_quick.pack_forget()
            taken = [a for a in app.taken if app.settings["hotkeys"].get(a)]
            self.shortcuts.note["text"] = t("Used by another program") if taken else ""
            changed = app.settings["hotkeys"] != hotkeys.DEFAULT
            if changed != bool(self.reset_keys.winfo_manager()):
                self.reset_keys.pack(anchor="w", pady=round(8 * k)) if changed else self.reset_keys.pack_forget()
        self.watch.append(("Settings", refresh))

    def _updates(self, c):
        app = self.app
        self.check_button = ttk.Button(c.row(t("Version {version}", version=__version__)))
        self.check_button.pack()
        note = ttk.Label(c.box, style="Card.Muted.TLabel")

        def refresh():
            new, state = app.new_version, app.update_check
            if new:
                self.check_button.configure(text=app.update_text or self._get(new), command=app.get_update,
                                            style="Accent.TButton", state="disabled" if app.update_text else "normal")
            else:
                self.check_button.configure(text=t("Checking…") if state == "checking" else t("Check for updates"), command=app.check_now, state="disabled" if state == "checking" else "normal")
            text = t("Version {version} is available.", version=new['version']) if new else {"newest": t("This is the newest version."), "failed": t("Could not reach GitHub. Check your internet connection and try again.")}.get(state, "")
            note.configure(text=text, foreground=BAD if state == "failed" and not new else MUTED)
            note.pack(anchor="w", pady=(0, round(10 * self.k))) if text else note.pack_forget()
        self.watch.append(("Settings", refresh))

    def _phrases(self, c):
        app = self.app
        self._switch(c, "log_unknown", t("List messages the app may have misunderstood"), t("Saved on this PC with the app's own translation and how often it was seen. Player names are never saved."))
        side = c.row(t("The list"), tip=t("Opens in Excel or another spreadsheet program, with the most common phrases at the top. Close it again when you are done: while it is open, new phrases wait in memory."))
        self.unknown_button = ttk.Button(side, command=app.open_unknown)
        self.unknown_button.pack(side="right")
        self.watch.append(("Settings", lambda: self.unknown_button.configure(text=t("Open ({count})", count=len(app.unknown)))))
        if update.repo():
            side = c.row(t("Send it to the developers"), t("Opens GitHub with your phrases filled in. What you send there is public."),
                         t("You need a free GitHub account. Messages that seem to contain links, addresses, long numbers or the name of someone you just played with are left out, "
                         "but look through the list yourself too."))
            self.send_button = ttk.Button(side, text=t("Send"), command=self._send_list)
            self.send_button.pack()
        if app.sharer.url:
            self.share = self._switch(c, "share", t("Send automatically after each match"), t(app.ABOUT_SHARE))
            self.share.configure(command=lambda: app.set_share(self.share.variable.get()))
            self.watch.append(("Settings", lambda: self.share.variable.set(app.settings["share"])))
            ttk.Button(c.row(t("What is sent?")), text=t("Show"), command=app.show_share).pack()

    def _send_list(self):
        self.send_button["text"] = t("Opening…") if self.app.send_list() else t("Nothing to send")
        self.root.after(2500, lambda: self.send_button.configure(text=t("Send")))
