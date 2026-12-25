"""The app window: a sidebar with pages. A page is built when it is first opened. The work itself is done by App."""
import os
import time
import tkinter as tk
from tkinter import ttk

from . import __version__, autostart, hotkeys, model, obs, rude, update, voice
from .find import Finder
from .overlay import only_gathering, silent
from .history import EDGE, HistoryPage, VoiceList
from .lang import APP_LANGUAGES, mark, name as language_name, names as language_names, t
from .style import OverlayPage, StreamLook, filter_row
from .widgets import ACCENT, BAD, CARD, FONT, GOOD, ICONS, INFO, MUTED, SIDE, TEXT, Card, Fold, Pick, PickMany, Scroll, apply_theme, dark_title

PAGES = ((mark("Text"), "\ue8bd"), (mark("Voice"), "\ue720"), (mark("Overlay"), "\ue7f4"), (mark("Stream"), "\ue714"), (mark("Settings"), "\ue713"))  # the last one sits at the bottom
ABOUT = {"Text": mark("Chat and players"), "Voice": mark("What is said"), "Overlay": mark("Look and position"), "Stream": mark("OBS and viewers"), "Settings": mark("Shortcuts and more")}  # what is on each page
KEYS = (("mute", mark("Mute the last player"), mark("Hides everyone's messages from whoever wrote the last message on screen. Undo it on the Text page, under Players.")),
        ("reply", mark("Write a reply"), mark("Type in your language and get it translated and copied, ready to paste in the game chat.")),
        ("overlay", mark("Show or hide the overlay"), mark("Messages are still translated while the overlay is hidden.")),
        ("move", mark("Move the overlay"), mark("Drag the box to any place on any screen, then click Done or press the keys again. During a match, open the CS2 menu with Esc first to get a mouse pointer. Afterwards, clicks go straight through to the game.")),
        ("panic", mark("Hide the chat from your stream"), mark("Clears text and voice chat from your stream at once. Press it again to go on. Only works while the OBS plugin is installed.")))

BESIDE = 350  # room for the words of a row that has a button and a switch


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
        root.bind("<Control-f>", lambda _: self.finder.entry.focus_set())
        self.go("Text" if self.app.settings["guide_done"] else "Guide")
        dark_title(root)

    def _parts(self):
        k, root = self.k, self.root
        side = self.side = tk.Frame(root, bg=SIDE, width=round(190 * k), padx=round(12 * k), pady=round(18 * k))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CS2 Chat\nTranslator", bg=SIDE, fg="#f1f3f6", font=(FONT, 14, "bold"), justify="left").pack(anchor="w", padx=round(10 * k), pady=(0, round(14 * k)))
        self.power_on = tk.BooleanVar(root, value=self.app.settings["on"])
        self.power = ttk.Checkbutton(side, variable=self.power_on, style="Power.TCheckbutton", command=lambda: self.app.set_on(self.power_on.get()))
        self.power.pack(fill="x", pady=(0, round(14 * k)))
        root.tip.add(t("Switches everything on or off. Off: the chat is not read, translated, shown or sent, and voice chat is not listened to. It stays off until you switch it on again.") + "\n\n" +
                     t("Green: translating. Blue: only gathering data. Orange: not ready yet. Red: off."), self.power)
        self.chosen = tk.StringVar(root)
        self.finder = Finder(self, side)
        self.icons, self.dots, self.subs, self._nav_parts, self._nav_over = {}, {}, {}, {}, None
        for name, icon in PAGES:
            b = ttk.Radiobutton(side, text=t(name), value=name, variable=self.chosen, style="Nav.TRadiobutton", command=lambda n=name: self.go(n))
            b.pack(fill="x", pady=round(2 * k), side="bottom" if name == "Settings" else "top")
            i = self.icons[name] = tk.Label(b, text=icon, font=(ICONS, 12), bg=SIDE)
            i.place(x=round(18 * k), rely=0.5, anchor="w")
            i.bind("<Button-1>", lambda _, n=name: self.go(n))
            about = self.subs[name] = tk.Label(b, text=t(ABOUT[name]), font=(FONT, 8), bg=SIDE, fg=MUTED, bd=0, padx=0, pady=0)
            about.place(x=round(52 * k), rely=1, y=-round(6 * k), anchor="sw")
            about.bind("<Button-1>", lambda _, n=name: self.go(n))
            if name in ("Voice", "Overlay", "Stream"):
                d = self.dots[name] = tk.Label(b, text="\u25cf", font=(FONT, 9), bg=SIDE)
                d.place(relx=1, x=-round(12 * k), y=round(17 * k), anchor="e")  # beside the name, so that the words below it have room
                d.bind("<Button-1>", lambda _, n=name: self.go(n))
            parts = (b, i, about, *([d] if name in self.dots else ()))
            self._nav_parts[name] = parts
            for event in ("<FocusIn>", "<FocusOut>"):
                b.bind(event, lambda _: root.after_idle(self._color_icons))
            for w in parts:
                w.bind("<Enter>", lambda _, w=w: self._nav_enter(w))
                w.bind("<Leave>", lambda _, w=w: self._nav_leave(w))
        self.area = ttk.Frame(root, padding=(round(26 * k), round(20 * k), round(14 * k), round(14 * k)))
        self.area.pack(side="left", fill="both", expand=True)

    def rebuild(self):
        """After the language of the app was changed: the same window, drawn again."""
        if not self.current:
            return
        page = self.current
        self.root.tip.hide()
        self.finder.unpoint()
        for part in (self.side, self.area):
            part.destroy()
        self.pages, self.current, self.watch, self.root.rows = {}, None, [], []
        self._parts()
        self.go(page)

    def _nav_enter(self, widget):
        self._nav_over = widget
        self.root.after_idle(self._sync_nav)

    def _nav_leave(self, widget):
        if self._nav_over is widget:
            self._nav_over = None
        self.root.after_idle(self._sync_nav)

    def _sync_nav(self):
        for name, parts in self._nav_parts.items():
            b = parts[0]
            if b.winfo_exists():
                b.state(["active"] if self._nav_over in parts else ["!active"])
        self._color_icons()

    def _color_icons(self):
        for name, i in self.icons.items():
            if not i.winfo_exists():
                continue
            b = i.master
            chosen = name == self.current
            lit = b.instate(["active"]) or b.instate(["focus"])
            back = "#2b2110" if chosen else CARD if lit else SIDE
            i.configure(bg=back, fg=ACCENT if chosen else TEXT if lit else MUTED)
            self.subs[name].configure(bg=back)
            if name in self.dots:
                self.dots[name].configure(bg=back)

    def _menu_state(self):
        """The colours in the menu. Dots: green is working, orange needs the user, grey is off."""
        app, s = self.app, self.app.settings
        said, gathering = app.said[0], only_gathering(s)
        waiting = s["on"] and not said.startswith(("Ready", "Gathering", "Off"))
        self.power_on.set(s["on"])
        self.power.state(["user1" if gathering and not waiting else "!user1", "user2" if waiting else "!user2"])
        self.power["text"] = t("Off") if not s["on"] else (t("Loading…") if said.startswith(("Loading", "Downloading")) else t("Not ready")) if waiting else t("Gathering") if gathering else t("Translating")
        voice_state, quiet = app.voice.state, silent(s)
        for name, color in (("Voice", MUTED if not voice_state else GOOD if voice_state in ("waiting", "listening") else ACCENT),
                            ("Overlay", GOOD if app.overlay.visible and not quiet else MUTED),
                            ("Stream", MUTED if quiet or not obs.installed() else ACCENT if app.feed.hidden else GOOD)):
            self.dots[name]["fg"] = color

    def make_all(self, most=9):
        """Every page, for the search: a page is only built when it is first needed. Returns whether there were any left to build."""
        todo = [name for name, _ in PAGES if name not in self.pages][:most]
        for name in todo:
            self._make(name)
        return bool(todo)

    def _make(self, name):
        if name not in self.pages:
            page = ttk.Frame(self.area)
            if name not in ("Text", "Voice"):  # have their status there
                ttk.Label(page, text=t("Getting started") if name == "Guide" else t(name), style="Title.TLabel").pack(anchor="w", pady=(0, round(8 * self.k)))
            getattr(self, "_" + name.lower())(page)
            self.pages[name] = page

    def go(self, name):
        self.root.tip.hide()
        self._make(name)
        self.finder.close(False)
        self.finder.text.set("")  # puts the results away
        if self.current:
            self.pages[self.current].pack_forget()
        self.current = name
        self.chosen.set(name)
        self._color_icons()
        self.sync()
        self.pages[name].pack(fill="both", expand=True)

    def sync(self):
        """Brings everything that can change by itself up to date: the menu and the open page."""
        if self.current:
            self._menu_state()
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
    def _switch(self, card, key, title, tip, about="", words_width=430):
        v = tk.BooleanVar(self.root, value=self.app.settings[key])
        b = ttk.Checkbutton(card.row(title, about, tip, words_width=words_width), variable=v, style="Switch.TCheckbutton", command=lambda: self.app.set(key, v.get()))
        b.variable = v
        b.pack()
        return b

    def _number(self, card, key, title, tip, low, high, unit):
        side = card.row(title, tip=tip, wide=True)
        shown = ttk.Label(side, style="Card.TLabel", anchor="e")

        def slid(x):
            n = round(float(x))
            shown["text"] = f"{n} {unit}"
            if n != self.app.settings[key]:
                self.app.set(key, n)
        slider = ttk.Scale(side, from_=low, to=high, value=self.app.settings[key], command=slid)
        slider.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        shown.grid(row=0, column=1, sticky="e")
        slid(self.app.settings[key])
        return slider

    def _my_name(self, card, page, number=""):
        """The name field, filled in with the name on Steam until the user types another one."""
        app = self.app
        v = tk.StringVar(self.root, value=app.my_name())
        field = ttk.Entry(card.row(number + t("My name in the game"), tip=t("Taken from Steam, so that the app knows which messages are yours. If you use another name in the game, write it here exactly as it is there. Empty the field to use the name from Steam again. Your name is never sent anywhere.")), textvariable=v, width=24)
        field.pack()
        v.trace_add("write", lambda *_: v.get().strip() != app.my_name() and app.set_my_name(v.get()))

        def refresh():
            if v.get().strip() != app.my_name() and self.root.focus_get() is not field:
                v.set(app.my_name())
        field.bind("<FocusOut>", lambda _: self.root.after_idle(refresh))
        self.watch.append((page, refresh))
        return field

    def _start_with_game(self, card, page, number=""):
        on = tk.BooleanVar(self.root, value=autostart.enabled())
        ttk.Checkbutton(card.row(number + t("Start with CS2"), tip=t("Opens in the tray when the game starts, and closes with it. A small helper starts with Windows and looks every few seconds whether CS2 is running. "
                              "Quit in the tray menu stops it until you open the app or start Windows again. Switching this off removes it. Steam and the game are not changed.")),
                        variable=on, style="Switch.TCheckbutton", command=lambda: on.set(self.app.set_autostart(on.get()))).pack()
        self.watch.append((page, lambda: on.set(autostart.enabled())))
        return on

    # ---- pages ----
    def _text(self, page):
        app, k = self.app, self.k
        top = ttk.Frame(page)
        top.pack(fill="x", pady=(0, round(12 * k)), padx=(0, round(EDGE * k)))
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
        notes.pack(fill="x", padx=(0, round(EDGE * k)))
        notes.unlisted = lambda: True  # not in the search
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
        ttk.Button(Card(self.hidden_box).row(t("The overlay is switched off")), text=t("Show it"), style="Go.TButton", command=app.toggle_overlay).pack()
        self.gather_box = ttk.Frame(notes)
        ttk.Button(Card(self.gather_box).row(t("Only gather data"), t("No overlay in the game, nothing on your stream, and no translating.")), text=t("Resume translating"), style="Go.TButton", command=lambda: app.gather(False)).pack()
        self.off_box = ttk.Frame(notes)
        ttk.Button(Card(self.off_box).row(t("The app is switched off"), t("The chat is not read, translated or sent.")), text=t("Switch on"), style="Go.TButton", command=lambda: app.set_on(True)).pack()

        self.history = HistoryPage(page, app)

        def refresh():
            text = app.said[0]  # in English
            dot["foreground"] = GOOD if text.startswith("Ready") else INFO if text.startswith("Gathering") else ACCENT if text.startswith(("Loading", "Downloading")) else BAD
            if app.new_version:
                self.update_button.configure(text=app.update_text or self._get(app.new_version), state="disabled" if app.update_text else "normal")
            self._model_button(self.model_button)
            if v.get() != app.settings["language"]:
                v.set(app.settings["language"])
            model_note["text"] = app.model_text
            model_note.pack(anchor="w", pady=(0, round(8 * k))) if app.model_text else model_note.pack_forget()
            for box, on in ((self.update_box, app.new_version), (self.model_box, app.model_state), (self.help_card, app.log_missing), (self.lost_box, not app.game_found), (self.hidden_box, not app.overlay.visible and not silent(app.settings)), (self.off_box, not app.settings["on"]), (self.gather_box, only_gathering(app.settings))):
                if bool(on) != bool(box.winfo_manager()):
                    box.pack(fill="x") if on else box.pack_forget()
            self.history.count()
        self.watch.append(("Text", refresh))

    def key_refused(self, action, text):
        if "Settings" in self.pages:
            self.keys[action].say(t("{keys} is used by another program", keys=hotkeys.pretty(text)), BAD)

    def _get(self, new):
        return t("Update to {version}", version=new["version"])

    def _copy_option(self, button, steam=False):
        """steam: also opens the page of Steam where it is pasted."""
        if steam:
            try:
                os.startfile("steam://gameproperties/730")
            except OSError:
                pass  # the steps are written next to the button
        self.root.clipboard_clear()
        self.root.clipboard_append("-condebug")
        button._copied = True
        button["text"] = t("Copied")

        def reset():
            if button.winfo_exists():
                button._copied = False
                button.configure(text=t("Copy and open Steam") if steam else t("Copy  -condebug"))
        self.root.after(1500, reset)

    def _guide(self, page):
        """Shown at the first start, and from Settings > About. One page for everything the app needs. Each step ticks itself off."""
        app, k, tick = self.app, self.k, "\u2713  "
        page = self._scroll(page)
        c = Card(page)
        v = tk.StringVar(self.root, value=app.settings["language"])
        self.guide_language = Pick(c.row("1.  " + t("Your language"), t("Chat in other languages is translated to this one.")), v, language_names(), lambda x: app.set("language", x), label=language_name)
        self.guide_language.pack()
        self.guide_name = self._my_name(c, "Guide", "2.  ")
        side = c.row("3.  " + t("Turn on the chat log in CS2"), t("In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game."),
                     t("With -condebug, CS2 writes its console, including the chat, to a text file. The app only reads that file. It does not touch the game."), words_width=365)
        self.guide_log = ttk.Button(side)
        log_done = ttk.Label(side, text=tick + t("Done"), style="Card.TLabel", foreground=GOOD)
        self.guide_model = ttk.Button(c.row("4.  " + t("Translation model"), t("Needed once. After that, translating works without internet."),
                                            t("NLLB-200 by Meta, for non-commercial use, from huggingface.co, and the language detector Lingua, from pypi.org. Both are checked. You can stop and go on later.")), command=app.get_model)
        model_done = ttk.Label(self.guide_model.master, style="Card.TLabel")
        note = ttk.Label(c.box, style="Card.Muted.TLabel", wraplength=round(560 * k), justify="left")
        c.row("5.  " + t("Fullscreen Windowed"), t("Choose this display mode in the video settings of CS2. Windows cannot show anything on top of real fullscreen."))
        side = c.row("6.  " + t("Place the overlay"), t("Drag it anywhere, on any screen. A test message shows what it looks like."), words_width=300)
        self.guide_test = ttk.Button(side, text=t("Show test message"), command=app.test)
        self.guide_test.pack(side="left", padx=(0, round(8 * k)))
        self.guide_move = ttk.Button(side, text=t("Move"), command=lambda: app.overlay.moving or app.overlay.toggle_move())
        self.guide_move.pack(side="left")
        self._start_with_game(c, "Guide", "7.  ")

        def finish():
            app.settings["guide_done"] = True
            app.save()
            self.go("Text")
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
                if not getattr(self.guide_log, "_copied", False):
                    self.guide_log.configure(text=t("Copy and open Steam"), style="Accent.TButton", command=lambda: self._copy_option(self.guide_log, True))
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
        def extra(card):
            self._switch(card, "only_translated", t("Only show translated messages"), t("Turn this off to see the whole chat in the overlay, also messages that are already in your language."))
            self.filter = filter_row(card, self.app.settings, "filter", self.app.set_filter)
            v = tk.IntVar(self.root, value=self.app.settings["auto_mute"])
            self.auto_mute = Pick(card.row(t("Mute automatically"), t("Also on your stream."), t("Hides everything from a player who writes this many slurs in one match. Undo it on the Text page, under Players. Only for text chat: with voice chat, nobody can tell who is speaking.")),
                                  v, list(rude.AUTO_MUTE), lambda n: self.app.set("auto_mute", n), width=26, label=lambda n: t("Off") if not n else t("After the first slur") if n == 1 else t("After {count} slurs", count=n))
            self.auto_mute.pack()
            self._number(card, "seconds", t("Time on screen"), t("How long a message stays. Also used on your stream."), 3, 60, t("sec"))
            self._number(card, "max_lines", t("Messages at once"), t("The oldest one goes when a new one comes in. Also used on your stream."), 1, 20, "")
        self.appearance = OverlayPage(page, self.app.settings, self.app.restyled, lambda: self.app.test(voice=True), self.app.overlay, extra, self.app.set_voice_apart)

    def _stream(self, page):
        app, k = self.app, self.k
        c = Card(page)
        c.box.pack_configure(padx=(0, round(EDGE * k)))
        self.obs_button = ttk.Button(c.row(t("OBS plugin"), t("Shows the translated chat to your viewers."),
                                           t("OBS game capture does not record the overlay. The plugin adds the chat as its own layer called \"CS2 Chat Translation\" to every scene with a game or "
                                           "window capture. You can move, resize, hide or delete it like any source. Works with OBS 28 and newer. With display capture you do not need it: the "
                                           "overlay is already on stream.")), command=app.obs_plugin)
        self.obs_button.pack()
        note = ttk.Label(page, text=t("Keep this app open while you stream. Rude messages are translated too: mute a player to keep them off your stream."), style="Muted.TLabel",
                         wraplength=round(600 * k), justify="left")
        side = c.row(t("Hide the chat now"), " ", t("Clears text and voice chat from your stream at once, also while you are live. Nothing that was there comes back. After a restart of this app the chat is shown again."))
        about_panic = side.master.winfo_children()[0].winfo_children()[1]
        self.panic = ttk.Button(side, command=app.hide_stream)
        self.panic.pack()

        def panic():
            keys, off = app.settings["hotkeys"]["panic"], app.feed.hidden
            about_panic["text"] = t("Your viewers see no chat.") if off else t("Or press {keys}.", keys=hotkeys.pretty(keys)) if keys else t("You can set a shortcut for this in Settings.")
            self.panic.configure(text=t("Show it again") if off else t("Hide"), style="Accent.TButton" if off else "TButton", state="normal" if obs.installed() or off else "disabled")
        self.watch.append(("Stream", panic))
        self.look = StreamLook(page, c, app.settings, app.restyled, obs.refresh, app.set_filter)
        note.pack(anchor="w", padx=round(4 * k), pady=(round(2 * k), round(8 * k)), after=c.box)
        self.watch.append(("Stream", lambda: self.obs_button.configure(text=t("Remove") if obs.installed() else t("Add to OBS"), style="TButton" if obs.installed() else "Accent.TButton")))

    def _settings(self, page):
        app, k, page = self.app, self.k, self._scroll(page)
        c = Card(page)
        if app.sharer.url:
            self.gather = self._switch(c, "gather_only", t("Only gather data"), t("The app only reads the chat and sends it for training. It explains what is sent and asks you first. The translation model is taken out of memory, so the game has as much of the PC as possible. Messages still show up on the Text page, without a translation.") + "\n\n" +
                                       t("Voice chat in the game is transcribed too, if you have downloaded a speech model on the Voice page. That uses your processor while someone talks, and may hurt the performance of your game. You can switch it off on the Voice page. If it was off before, it goes off again when you stop gathering."),
                                       t("Helps to train a better translation model. No overlay, nothing on your stream and no translating."))
            self.gather.configure(command=lambda: app.gather(self.gather.variable.get()))
            self.watch.append(("Settings", lambda: self.gather.variable.set(app.settings["gather_only"])))
        v = tk.StringVar(self.root, value=app.settings["app_language"])
        self.app_language = Pick(c.row(t("App language"), tip=t("The language of the menus and buttons. The language that chat is translated to is on the Text page.")), v, ["", *APP_LANGUAGES], app.set_app_language,
                                 label=lambda code: APP_LANGUAGES.get(code) or t("Same as Windows"))
        self.app_language.pack()
        self.autostart = self._start_with_game(c, "Settings")
        self._switch(c, "to_tray", t("Keep running when I close the window"), t("Translation goes on in the background. Click the icon next to the clock to open the window again, or right-click it to quit."))
        if update.repo():
            self._updates(c)

        f = Fold(page, t("Chat"), t("Your name, second screen, retry"))
        self._my_name(f, "Settings")
        self._switch(f, "show_own", t("Show my own messages"), t("Off: what you write yourself is left out everywhere in the app."))
        v2 = tk.BooleanVar(self.root, value=app.settings["chat_window"])
        self.chat_switch = ttk.Checkbutton(f.row(t("Chat in its own window"), t("For a second screen."), t("A normal window with the whole chat and what was said, so that nothing has to cover the game. Drag it to any screen; it opens there again the next time. The letters are as large as in the overlay. "
                                           "If you do not want the overlay any more, switch it off with its shortcut.")), variable=v2, style="Switch.TCheckbutton", command=lambda: app.set_chat_window(v2.get()))
        self.chat_switch.pack()
        v3 = tk.BooleanVar(self.root, value=app.settings["retry"])
        self.retry_switch = ttk.Checkbutton(f.row(t("Retry with another language"), t("For short messages the app misjudged."), t("Puts a Retry button next to each message on the Text page. Choose the right language, and the message is translated again.")),
                                            variable=v3, style="Switch.TCheckbutton", command=lambda: app.set_retry(v3.get()))
        self.retry_switch.pack()
        self.shortcuts = f = Fold(page, t("Shortcuts"), t("Overlay, reply, mute, stream"))
        self.keys = {action: KeyButton(f.row(t(text), tip=t(tip) + "\n\n" + t("To change the keys, click them and press the new ones. Choose keys you do not use in the game.")), app, action, text)
                     for action, text, tip in KEYS}
        self.reset_keys = ttk.Button(f.box, text=t("Reset shortcuts"), command=lambda: app.set_hotkeys(dict(hotkeys.DEFAULT)))
        f = Fold(page, t("Quick replies"), t("Your own lines, ready to send"))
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
        self._phrases(Fold(page, t("Improve the translations"), t("New slang, help train the model")))

        f = Fold(page, t("Advanced"), t("Game folder, update check"))
        side = f.row(t("Counter-Strike 2 folder"), tip=t("Found through Steam by itself. Choose the folder yourself if you have more than one installation. The app only reads the chat log in it."))
        self.auto_button = ttk.Button(side, text=t("Find it for me"), command=app.auto_game)
        self.auto_button.pack(side="left", padx=(0, round(8 * k)))
        ttk.Button(side, text=t("Change"), command=app.choose_game).pack(side="left")
        ttk.Label(f.box, textvariable=app.log_status, style="Card.Muted.TLabel", wraplength=round(600 * k), justify="left").pack(anchor="w", pady=(0, round(10 * k)))
        if update.repo():
            self._switch(f, "check_updates", t("Look for new versions every day"), t("Asks GitHub for the newest version number. Nothing is installed until you click update."))
        if not app.game_found:
            f.toggle()
        f = Fold(page, t("About"), t("Getting started, report a problem"))
        ttk.Button(f.row(t("Getting started")), text=t("Show"), command=lambda: self.go("Guide")).pack()
        if update.repo():
            ttk.Button(f.row(t("Something not working?"), t("Opens a form on GitHub with the app version and recent errors filled in. You see it first. No chat messages, no names.")), text=t("Report"), command=app.report_problem).pack()
        f.row(t("Private by design"), t("Translation happens on this PC. No Google, no AI service. The app reads CS2's own chat log and draws a normal window on top. It does not read the game's memory or change any game files."))
        f.row(t("Translation model"), t("NLLB-200 by Meta, 202 languages, for non-commercial use (CC BY-NC 4.0)."))

        for line, x in zip(self.quick, app.quick()):
            line.set(x)
        self.filling = False

        def refresh():
            v2.set(app.settings["chat_window"])  # the window has an X, too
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
            self.shortcuts.say(t("Used by another program") if taken else "")
            changed = app.settings["hotkeys"] != hotkeys.DEFAULT
            if changed != bool(self.reset_keys.winfo_manager()):
                self.reset_keys.pack(anchor="w", pady=round(8 * k)) if changed else self.reset_keys.pack_forget()
        self.watch.append(("Settings", refresh))

    def _voice(self, page):
        """Voice chat: the switch, the speech model, and what was said. The models have what was measured with them: 12 read sentences for each language with the sound of CS2 behind them, through this app."""
        app, k = self.app, self.k
        top = ttk.Frame(page)
        top.pack(fill="x", pady=(0, round(12 * k)), padx=(0, round(EDGE * k)))
        dot = ttk.Label(top, text="\u25cf", font=(FONT, 15))
        dot.pack(side="left", padx=(0, round(10 * k)))
        status = ttk.Label(top, font=(FONT, 13, "bold"), wraplength=round(360 * k), justify="left")
        status.pack(side="left")
        on = tk.BooleanVar(self.root, value=app.settings["voice"])
        self.voice_switch = ttk.Checkbutton(top, variable=on, style="PageSwitch.TCheckbutton", command=lambda: on.set(app.ask_voice(on.get())))
        self.voice_switch.pack(side="right")
        label = ttk.Label(top, text=t("Translate voice chat"), style="Muted.TLabel")
        label.pack(side="right", padx=round(10 * k))
        self.root.tip.add(t("Listens only to the sound of CS2, and to Discord if you switch that on. Never to your microphone or other programs. Everything happens on this PC, and nothing is recorded. It cannot tell who is speaking."), label, self.voice_switch)
        c = Card(page)
        c.box.pack_configure(padx=(0, round(EDGE * k)))
        side = c.row(t("Speech model"), " ")
        about_model = side.master.winfo_children()[0].winfo_children()[1]
        self.voice_change = ttk.Button(side, command=lambda: choose(not self.voice_choosing))
        v = tk.BooleanVar(self.root, value=app.settings["voice_discord"])
        side = c.row(t("Also listen to Discord"), " ", t("Also translates what others say in a Discord call. It hears everything Discord plays, also a stream you watch there, but not you. The processor has more to do when people talk in both. "
                                              "It is shown on your stream as well, unless you switch off voice chat on the Stream page."), words_width=360)
        about_discord = side.master.winfo_children()[0].winfo_children()[1]
        self.discord_switch = ttk.Checkbutton(side, variable=v, style="Switch.TCheckbutton", command=lambda: app.set_discord(v.get()))
        self.discord_switch.pack(side="right")
        program = tk.StringVar(self.root, value=app.settings["voice_program"])

        def programs():
            now = app.settings["voice_program"]
            return ["", *sorted({*autostart.open_programs(), *([now] if now else [])})]
        self.discord_program = Pick(side, program, programs, app.set_voice_program, label=lambda exe: exe or t("Find it for me"))
        self.root.tip.add(t("The app finds Discord and Vesktop by itself. If you use something else, open it and choose it here. In a browser, the sound of all its tabs is heard."), self.discord_program)
        side = c.row(t("Languages to leave out"), " ", t("What is said in these languages is not translated or shown: not here, not in the overlay and not on your stream. Choose as many as you like. Text chat is not changed. "
                                               "A very short sentence can be taken for another language, and is shown when its language is not clear."), words_width=400)
        about_hidden = side.master.winfo_children()[0].winfo_children()[1]
        self.voice_hidden = PickMany(side, app.settings["voice_hidden"], language_names(), app.set_voice_hidden, t("Choose languages"), label=language_name)
        self.voice_hidden.pack()
        self.voices = VoiceList(page, app)
        models = self.voice_models = Scroll(page)
        c, self.voice_choosing, last = Card(models.inside), False, None

        def choose(open_it):
            self.voice_choosing = open_it
            self.sync()
        models.inside.where = t("Speech model"), lambda: choose(True)
        numbers = lambda wrong, delay, memory: t("Wrong words: {wrong} of 100. Delay: {delay} s. Memory: {memory} MB.", wrong=wrong, delay=delay, memory=memory)
        about = lambda first, good, bad: f"{first}\n+  {good}\n\u2013  {bad}"
        tip = lambda source: t("Measured with read sentences in Russian, Polish and German and the sound of the game behind them. Real voice chat is harder. The delay starts when someone stops talking.") + "\n\n" + source
        measured = {"vosk-ru": 25, "vosk-pl": 23, "vosk-de": 42, "vosk-tr": 46}
        vosk = lambda key: about(numbers(measured[key], "0.3", 650) if key in measured else t("Not measured in this language. Delay: {delay} s. Memory: {memory} MB.", delay="0.3", memory=650),
                                 t("A small download, and light on the processor."), t("Understands only the language you choose. Everything else, also English, becomes nonsense."))
        versions = {  # one row for each model: its versions with their name and what there is to say, and where it comes from
            "Parakeet": ({"parakeet": ("v3", about(numbers(10, "0.3", 1000), t("The best choice for most people. Finds the language by itself."), t("25 European languages, not Turkish. A large download."))),
                          "parakeet-ultra": ("Ultra", about(numbers(11, "0.6", 1050), t("Makes fewer mistakes in Russian than v3, and finds the language by itself."), t("Slower than v3, and weaker in Polish and German. 25 European languages, not Turkish.")))},
                         "Parakeet TDT 0.6B v3, NVIDIA; Ultra: Moondream. CC BY 4.0 (huggingface.co)"),
            "GigaAM": ({"gigaam": ("v4", about(numbers(f"6 ({language_name('Russian')})", "0.2", 400), t("The most accurate one for Russian, and light on the processor."), t("Understands only Russian and English. Everything else becomes nonsense.")))},
                       "GigaAM v4, MIT (huggingface.co)"),
            "Whisper": ({"whisper-tiny": ("tiny", about(numbers("70+", "0.5", 400), t("Uses the least memory, and knows 99 languages."), t("Most sentences come out wrong. Only for a weak PC."))),
                         "whisper-base": ("base", about(numbers(40, "0.8", 650), t("Knows 99 languages, also Turkish, and finds the language by itself."), t("Weak in Polish and Turkish."))),
                         "whisper-small": ("small", about(numbers(24, "3", 1300), t("Knows 99 languages, also Turkish, and finds the language by itself."), t("Too slow for a fast match: the text comes about {seconds} seconds late, and the processor works hard.", seconds=3))),
                         "whisper-turbo": ("turbo", about(numbers(9, "4", 2000), t("The most accurate Whisper, and the best one here for Turkish. Knows 99 languages."), t("Too slow for a fast match: the text comes about {seconds} seconds late, and the processor works hard.", seconds=4)))},
                        "Whisper, OpenAI, MIT (huggingface.co)"),
            "Omnilingual": ({"omnilingual": ("300M", about(numbers(34, "0.8", 700), t("Knows 1600 languages, also Turkish and rare ones, and finds the language by itself."), t("Every third word is wrong, and sometimes it writes in the wrong alphabet.")))},
                            "Omnilingual ASR 300M, Meta, Apache 2.0 (github.com)"),
            "Vosk": ({key: (language_name(language), vosk(key)) for key, language in sorted(voice.VOSK_LANGUAGES.items(), key=lambda x: language_name(x[1]))}, "Vosk, Alpha Cephei, Apache 2.0 (alphacephei.com)")}
        first = {"Whisper": "whisper-base", "Vosk": "vosk-ru"}
        self.voice_buttons, self.voice_versions, notes, texts, titles = {}, {}, {}, {}, {}

        def add_note(family, side):
            notes[family] = ttk.Label(c.box, style="Card.Muted.TLabel", wraplength=round(560 * k), justify="left")
            notes[family].row = side.master
        for family, (kinds, source) in versions.items():
            titles.update({key: f"{family} {label}" if len(kinds) > 1 else family for key, (label, _) in kinds.items()})
            now = app.settings["voice_model"]
            chosen = self.voice_versions[family] = tk.StringVar(self.root, value=now if now in kinds else first.get(family, next(iter(kinds))))
            side = c.row(family, " ", tip(source), words_width=400)
            texts[family] = side.master.winfo_children()[0].winfo_children()[1]
            if len(kinds) > 1:
                Pick(side, chosen, list(kinds), lambda _: self.sync(), width=20, label=lambda key, kinds=kinds: kinds[key][0]).pack(fill="x", pady=(0, round(6 * k)))
            self.voice_buttons[family] = ttk.Button(side, width=20, command=lambda chosen=chosen: app.pick_voice(chosen.get()))
            self.voice_buttons[family].pack(anchor="e", fill="x")
            add_note(family, side)
        side = c.row(t("Your own model"), " ", t("Works with models for sherpa-onnx (Whisper, Parakeet and other transducers, NeMo CTC, SenseVoice, Omnilingual, Zipformer CTC, Qwen3-ASR) and with Vosk models. Unpack them first. The app does not change the files."), words_width=400)
        texts["own"] = side.master.winfo_children()[0].winfo_children()[1]
        self.voice_own = ttk.Button(side, width=20, text=t("Choose folder…"), command=app.choose_own_voice)
        self.voice_own.pack(fill="x")
        self.voice_versions["own"] = tk.StringVar(self.root, value="own")
        self.voice_buttons["own"] = ttk.Button(side, width=20, command=lambda: app.pick_voice("own"))
        add_note("own", side)

        pid_cache, left_cache, getting_was = (None, 0.0, 0), {}, ""

        def refresh():
            nonlocal last, pid_cache, getting_was
            if app.voice_getting != getting_was:
                left_cache.clear()
                getting_was = app.voice_getting
            v, now = app.voice, app.settings["voice_model"]
            folder = str(app.settings["voice_folder"])

            def left_for(key):
                if key == "own" and not folder:
                    return 0
                if app.voice_getting:
                    if key not in left_cache:
                        left_cache[key] = voice.left(app.voice_name(key))
                    return left_cache[key]
                return voice.left(app.voice_name(key))

            def own_valid():
                if not folder:
                    return False
                if app.voice_getting:
                    if ("own_ok", folder) not in left_cache:
                        left_cache[("own_ok", folder)] = bool(voice.kind_of(folder))
                    return left_cache[("own_ok", folder)]
                return bool(voice.kind_of(folder))

            own_ok = own_valid()
            there = (now != "own" or own_ok) and not left_for(now)
            if last != (now, there):  # picked or downloaded: back to what is said
                last, self.voice_choosing = (now, there), False
            line = {"missing": t("Download a speech model to start"), "waiting": t("Ready - waiting for CS2"), "loading": t("Loading the speech model…"), "listening": t("Listening to CS2"),
                    "failed": t("Voice chat stopped: {error}", error=v.error)}.get(v.state) or (t("Voice chat is off") if app.settings["on"] else t("The app is switched off"))
            status["text"], dot["foreground"] = line, {"missing": BAD, "failed": BAD, "loading": ACCENT, "": MUTED}.get(v.state, GOOD)
            on.set(app.settings["voice"])
            about_hidden["text"] = ", ".join(map(language_name, app.settings["voice_hidden"])) or t("None: every language is shown.")
            listens = app.settings["voice_discord"]
            self.discord_program.pack(side="left", padx=(0, round(12 * k))) if listens else self.discord_program.pack_forget()
            pid_key = (listens, app.settings["voice_program"])
            if listens:
                now_t = time.monotonic()
                if pid_cache[0] != pid_key or now_t - pid_cache[1] >= 2.0:
                    pid_cache = (pid_key, now_t, autostart.discord_pid(app.settings["voice_program"]))
                found = pid_cache[2]
            else:
                pid_cache, found = (pid_key, 0.0, 0), 0
            about_discord["text"] = t("While CS2 runs.") if not listens else t("Found.") if found else t("Not open right now. It is heard as soon as it is.")
            name = os.path.basename(folder) or folder if now == "own" else titles[now]
            about_model["text"] = name if there else t("Choose one below. It is downloaded once.")
            self.voice_change["text"] = t("Done") if self.voice_choosing else t("Change")
            self.voice_change.pack() if there else self.voice_change.pack_forget()
            show, hide = (models, self.voices.frame) if self.voice_choosing or not there else (self.voices.frame, models)
            if not show.winfo_manager():
                hide.pack_forget()
                show.pack(fill="both", expand=True)
            texts["own"]["text"] = folder or t("Use a speech model that you already have, from a folder on this PC.")
            self.voice_own["state"] = "disabled" if app.voice_getting else "normal"
            self.voice_buttons["own"].pack(fill="x", pady=(round(6 * k), 0)) if folder else self.voice_buttons["own"].pack_forget()
            for family, button in self.voice_buttons.items():
                key = self.voice_versions[family].get()
                if family != "own":
                    texts[family]["text"] = versions[family][0][key][1]
                left = left_for(key)
                getting, used = app.voice_getting == key, not left and now == key and (key != "own" or own_ok)
                button.configure(text=t("Stop") if getting else t("Download ({size} MB)", size=round(left / 1_000_000)) if left else t("In use") if used else t("Use"),
                                 state="disabled" if used or app.voice_getting and not getting else "normal", style="Accent.TButton" if left and key == "parakeet" and not getting else "TButton")
                said = app.voice_text.get(key, "")
                notes[family]["text"] = said
                notes[family].pack(anchor="w", pady=(0, round(10 * k)), after=notes[family].row) if said else notes[family].pack_forget()
        self.watch.append(("Voice", refresh))

    def _updates(self, c):
        app = self.app
        self.check_button = ttk.Button(c.row(t("Version {version}", version=__version__)), text=t("Check for updates"))
        self.check_button.pack()
        note = ttk.Label(c.box, style="Card.Muted.TLabel", wraplength=round(600 * self.k), justify="left")

        def refresh():
            new, state = app.new_version, app.update_check
            if new:
                self.check_button.configure(text=app.update_text or self._get(new), command=app.get_update,
                                            style="Accent.TButton", state="disabled" if app.update_text else "normal")
            else:
                self.check_button.configure(text=t("Checking…") if state == "checking" else t("Check for updates"), command=app.check_now, state="disabled" if state == "checking" else "normal")
            text = t("Version {version} is available.", version=new['version']) if new else {"newest": t("This is the newest version."), "failed": t("Could not reach GitHub. Check your internet connection and try again."),
                "limit": t("GitHub allows only a few checks an hour from one internet connection. Try again after {time}.", time=app.update_again), "error": t("GitHub has a problem right now. Try again later.")}.get(state, "")
            note.configure(text=text, foreground=BAD if state in ("failed", "error") and not new else MUTED)
            note.pack(anchor="w", pady=(0, round(10 * self.k))) if text else note.pack_forget()
        self.watch.append(("Settings", refresh))

    def _phrases(self, c):
        app, k = self.app, self.k

        def beside(switch, text, do):
            """A button to the left of a switch, in the same row."""
            switch.pack_configure(side="right")
            b = ttk.Button(switch.master, text=text, command=do)
            b.pack(side="right", padx=(0, round(14 * k)))
            return b
        if update.repo():
            self._switch(c, "update_lists", t("Get new slang every day"), t("Downloads new and corrected slang from this project's page on GitHub once a day, so you do not have to wait for a new version. Nothing about you or your chat is sent."))
        self.unknown_button = beside(self._switch(c, "log_unknown", t("List messages the app may have misunderstood"), t("Saved on this PC with the app's own translation and how often it was seen. Player names are never saved.") + "\n\n" +
                                     t("Opens in Excel or another spreadsheet program, with the most common phrases at the top. Close it again when you are done: while it is open, new phrases wait in memory."), words_width=BESIDE), "", app.open_unknown)
        self.watch.append(("Settings", lambda: self.unknown_button.configure(text=t("Open ({count})", count=len(app.unknown)))))
        if update.repo():
            side = c.row(t("Send it to the developers"), t("Opens GitHub with your phrases filled in. What you send there is public."),
                         t("You need a free GitHub account. Messages that seem to contain links, addresses, long numbers or the name of someone you just played with are left out, "
                         "but look through the list yourself too."))
            self.send_button = ttk.Button(side, text=t("Send"), command=self._send_list)
            self.send_button.pack()
        if app.sharer.url:
            self.share = self._switch(c, "share", t("Send automatically after each session"), t(app.ABOUT_SHARE), words_width=BESIDE)
            self.share.configure(command=lambda: app.set_share(self.share.variable.get()))
            beside(self.share, t("What is sent?"), app.show_share)
            self.train = self._switch(c, "train", t("Send chat and voice transcripts to train the model"), t(app.ABOUT_TRAIN), t("Used to train a custom model for translation and localization. Off until you agree."), BESIDE)
            self.train.configure(command=lambda: self.train.variable.set(app.set_train(self.train.variable.get())))
            beside(self.train, t("What is sent?"), lambda: app.show_share(True))

            def refresh():
                for b, key in ((self.share, "share"), (self.train, "train")):
                    b.variable.set(app.settings[key])
            self.watch.append(("Settings", refresh))

    def _send_list(self):
        self.send_button["text"] = t("Opening…") if self.app.send_list() else t("Nothing to send")
        self.root.after(2500, lambda b=self.send_button: b.winfo_exists() and b.configure(text=t("Send")))
