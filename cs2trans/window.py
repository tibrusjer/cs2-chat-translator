"""The app window: a sidebar with lazy-built Qt pages. The work itself is done by App."""
import os
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from . import __version__, autostart, hotkeys, model, obs, rude, update, voice
from .find import Finder
from .history import EDGE, HistoryPage, VoiceList
from .lang import APP_LANGUAGES, mark, name as language_name, names as language_names, t
from .overlay import only_gathering, silent
from .style import OverlayPage, StreamLook, filter_row
from .widgets import (
    ACCENT,
    BAD,
    FONT,
    GOOD,
    INFO,
    MUTED,
    Card,
    Fold,
    NavButton,
    Pick,
    PickMany,
    PowerSwitch,
    Scroll,
    Switch,
    Var,
    clipboard_set,
    dark_title,
    set_kind,
)

PAGES = ((mark("Text"), "\ue8bd"), (mark("Voice"), "\ue720"), (mark("Overlay"), "\ue7f4"), (mark("Stream"), "\ue714"), (mark("Settings"), "\ue713"))
ABOUT = {"Text": mark("Chat and players"), "Voice": mark("What is said"), "Overlay": mark("Look and position"), "Stream": mark("OBS and viewers"), "Settings": mark("Shortcuts and more")}
KEYS = (("mute", mark("Mute the last player"), mark("Mutes whoever sent the last message. Undo on the Text page under Players.")),
        ("reply", mark("Write a reply"), mark("Translates what you type and copies it to paste into game chat.")),
        ("overlay", mark("Show or hide the overlay"), mark("Messages are still translated while the overlay is hidden.")),
        ("move", mark("Move the overlay"), mark("Drag the overlay anywhere, then click Done. In a match, press Esc first to get a mouse pointer.")),
        ("panic", mark("Hide the chat from your stream"), mark("Clears stream chat right away; press again to resume. Needs the OBS plugin.")))

BESIDE = 350


class KeyButton(QPushButton):
    """Shows a shortcut. Click it and press other keys to change it."""

    def __init__(self, parent, app, action, title):
        super().__init__(parent)
        self.app = app
        self.action = action
        self.title = title
        self.listening = False
        self.found = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(168)
        self.note = QLabel(parent)
        self.note.setObjectName("Muted")
        self.note.setWordWrap(True)
        self.note.setMaximumWidth(190)
        self.note.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        parent.layout().addWidget(self.note)
        parent.layout().addWidget(self)
        self.clicked.connect(self.listen)

    def refresh(self):
        if not self.listening:
            text = self.app.settings["hotkeys"][self.action]
            self.setText(hotkeys.pretty(text))
            if self.action in self.app.taken and text:
                self.say(t("Used by another program"), BAD)
            elif self.note.text() == t("Used by another program"):
                self.say("")

    def say(self, text, color=MUTED):
        self.note.setText(text)
        self.note.setStyleSheet(f"color: {color}; font-size: 9pt; background: transparent;")

    def listen(self):
        if self.listening:
            return
        self.listening = True
        self.found = None
        self.setFocus()
        self.app.pause_hotkeys(True)
        self.setText(t("Press the new keys"))
        self.say(t("Backspace: switch off   Esc: cancel"))

    def stop(self, new=None):
        self.listening = False
        self.say("")
        if new is None:
            self.app.pause_hotkeys(False)
        else:
            self.app.set_hotkeys({self.action: new})
        self.refresh()

    def _pressed(self, mods, code):
        if not self.listening:
            return False
        if code in (0x10, 0x11, 0x12):
            mods |= {0x10: 4, 0x11: 2, 0x12: 1}[code]
            self.setText(" + ".join([m for m, bit in hotkeys.MODS.items() if mods & bit] + ["…"]))
        elif not mods and code == 0x1B:
            self.stop()
        elif not mods and code in (0x08, 0x2E):
            self.stop("")
        else:
            text, wrong = hotkeys.name(mods, code), hotkeys.problem(mods, code)
            used = next((title for a, title, _ in KEYS if a != self.action and text and self.app.settings["hotkeys"][a] == text), None)
            wrong = wrong or (t("Already used for: {action}", action=t(used)) if used else "")
            self.found = None if wrong else text
            self.setText(hotkeys.pretty(text) if text else t("Press the new keys"))
            self.say(wrong, BAD)
        return True

    def _released(self):
        if self.listening and self.found:
            self.stop(self.found)
            return True
        return self.listening

    def _qt_mods(self, qt_mods):
        return (
            (2 if qt_mods & Qt.KeyboardModifier.ControlModifier else 0)
            | (1 if qt_mods & Qt.KeyboardModifier.AltModifier else 0)
            | (4 if qt_mods & Qt.KeyboardModifier.ShiftModifier else 0)
        )

    def keyPressEvent(self, event):
        if self.listening:
            self._pressed(self._qt_mods(event.modifiers()), int(event.nativeVirtualKey()))
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if self.listening:
            self._released()
            event.accept()
            return
        super().keyReleaseEvent(event)

    def focusOutEvent(self, event):
        if self.listening and not self.app.closing:
            self.stop()
        super().focusOutEvent(event)


class Window:
    def __init__(self, app):
        self.app = app
        self.root = app.root
        self.k = 1.0
        self.pages = {}
        self.current = None
        self.watch = []
        self._root_layout = QHBoxLayout(self.root)
        self._root_layout.setContentsMargins(0, 0, 0, 0)
        self._root_layout.setSpacing(0)
        self._find_shortcut = None
        self.side = None
        self.area = None

    def build(self):
        root = self.root
        self._parts()
        screen = QApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else root.geometry()
        w, h = 920, min(700, geo.height() - 90)
        root.setMinimumSize(860, 520)
        root.resize(w, h)
        root.move(geo.left() + (geo.width() - w) // 2, geo.top() + max(0, (geo.height() - h) // 2 - 20))
        self._find_shortcut = QShortcut(QKeySequence("Ctrl+F"), root)
        self._find_shortcut.activated.connect(lambda: isValid(self.finder.entry) and self.finder.entry.setFocus())
        self.go("Text" if self.app.settings["guide_done"] else "Guide")
        dark_title(root)

    def _parts(self):
        root = self.root
        side = self.side = QWidget(root)
        side.setObjectName("Sidebar")
        side.setFixedWidth(190)
        side_lay = QVBoxLayout(side)
        side_lay.setContentsMargins(12, 18, 12, 18)
        side_lay.setSpacing(4)

        title = QLabel("CS2 Chat\nTranslator", side)
        title.setObjectName("SideTitle")
        title.setContentsMargins(10, 0, 0, 10)
        side_lay.addWidget(title)

        self.power_on = Var(self.app.settings["on"])
        self.power = PowerSwitch(side, command=lambda: self.app.set_on(not self.app.settings["on"]))
        side_lay.addWidget(self.power)
        side_lay.addSpacing(10)
        root.tip.add(t("Pauses all text and voice translation.\n\nGreen: translating. Blue: gathering data. Orange: not ready. Red: off."), self.power)

        self.finder = Finder(self, side_lay)
        side_lay.addSpacing(8)

        self.nav_group = QButtonGroup(side)
        self.nav_group.setExclusive(True)
        self.nav_buttons = {}
        self.icons, self.dots, self.subs = {}, {}, {}
        settings_btn = None
        for name, icon in PAGES:
            b = NavButton(side, t(name), icon, t(ABOUT[name]), has_dot=(name in ("Voice", "Overlay", "Stream")))
            b.clicked.connect(lambda _=False, n=name: self.go(n))
            self.nav_group.addButton(b)
            self.nav_buttons[name] = b
            self.icons[name] = b.icon_label
            self.subs[name] = b.sub_label
            if b.dot_label is not None:
                self.dots[name] = b.dot_label
            if name == "Settings":
                settings_btn = b
            else:
                side_lay.addWidget(b)
        side_lay.addStretch(1)
        if settings_btn is not None:
            side_lay.addWidget(settings_btn)

        self.area = QWidget(root)
        self.area.setObjectName("Area")
        self.area_layout = QVBoxLayout(self.area)
        self.area_layout.setContentsMargins(26, 20, 14, 14)
        self.area_layout.setSpacing(0)

        self._root_layout.addWidget(side)
        self._root_layout.addWidget(self.area, 1)

    def rebuild(self):
        if not self.current:
            return
        page = self.current
        self.root.tip.hide()
        self.finder.unpoint()
        for part in (self.side, self.area):
            if part is not None and isValid(part):
                self._root_layout.removeWidget(part)
                part.hide()
                part.deleteLater()
        self.pages, self.current, self.watch, self.root.rows = {}, None, [], []
        self._parts()
        self.go(page)

    def _menu_state(self):
        app, s = self.app, self.app.settings
        said, gathering = app.said[0], only_gathering(s)
        waiting = s["on"] and not said.startswith(("Ready", "Gathering", "Off"))
        self.power_on.set(s["on"])
        label = (
            t("Off") if not s["on"]
            else (t("Loading…") if said.startswith(("Loading", "Downloading")) else t("Not ready")) if waiting
            else t("Gathering") if gathering
            else t("Translating")
        )
        self.power.set_mode(s["on"], gathering and not waiting, waiting, label)
        voice_state, quiet = app.voice.state, silent(s)
        colors = (
            ("Voice", MUTED if not voice_state else GOOD if voice_state in ("waiting", "listening") else ACCENT),
            ("Overlay", GOOD if app.overlay.visible and not quiet else MUTED),
            ("Stream", MUTED if quiet or not obs.installed() else ACCENT if app.feed.hidden else GOOD),
        )
        for name, color in colors:
            self.nav_buttons[name].set_dot_color(color)

    def make_all(self, most=9):
        todo = [name for name, _ in PAGES if name not in self.pages][:most]
        for name in todo:
            self._make(name)
        return bool(todo)

    def _make(self, name):
        if name not in self.pages:
            page = QWidget(self.area)
            page.setObjectName("Page")
            lay = QVBoxLayout(page)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)
            if name not in ("Text", "Voice"):
                title = QLabel(t("Getting started") if name == "Guide" else t(name), page)
                title.setObjectName("Title")
                title.setContentsMargins(0, 0, 0, 8)
                lay.addWidget(title)
            getattr(self, "_" + name.lower())(page)
            page.hide()
            self.area_layout.addWidget(page)
            self.pages[name] = page

    def go(self, name):
        self.root.tip.hide()
        self._make(name)
        self.finder.close(False)
        self.finder.text.set("")
        if self.current and self.current in self.pages:
            self.pages[self.current].hide()
        self.current = name
        if name in self.nav_buttons:
            self.nav_buttons[name].setChecked(True)
        else:
            self.nav_group.setExclusive(False)  # or the last one stays chosen
            for b in self.nav_buttons.values():
                b.setChecked(False)
            self.nav_group.setExclusive(True)
        self.sync()
        self.pages[name].show()

    def sync(self):
        if self.current:
            self._menu_state()
        for page, update_it in self.watch:
            if page == self.current:
                update_it()

    def _scroll(self, page):
        s = Scroll(page)
        page.layout().addWidget(s, 1)
        return s.inside

    # ---- rows that belong to a setting ----
    def _switch(self, card, key, title, tip="", about="", words_width=430):
        v = Var(bool(self.app.settings[key]))
        side = card.row(title, about, tip, words_width=words_width)
        b = Switch(side, checked=v.get(), variable=v, command=lambda: self.app.set(key, v.get()))
        side.layout().addWidget(b)
        return b

    def _number(self, card, key, title, about, low, high, unit, tip=""):
        side = card.row(title, about, tip, wide=True)
        grid = side.layout()
        shown = QLabel(side)
        shown.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        slider = QSlider(Qt.Orientation.Horizontal, side)
        slider.setRange(low, high)
        slider.setValue(int(self.app.settings[key]))

        def slid(x):
            n = int(x)
            shown.setText(f"{n} {unit}")
            if n != self.app.settings[key]:
                self.app.set(key, n)

        slider.valueChanged.connect(slid)
        grid.addWidget(slider, 0, 0)
        grid.addWidget(shown, 0, 1)
        slid(self.app.settings[key])
        return slider

    def _my_name(self, card, page, number=""):
        app = self.app
        v = Var(app.my_name())
        side = card.row(number + t("My name in the game"), tip=t("Filled from Steam so the app knows your messages. Clear it to reset. Your name is never sent anywhere."))
        field = QLineEdit(side)
        field.setFixedWidth(200)
        field.setText(v.get())
        side.layout().addWidget(field)
        v.on_change(lambda val: field.text() != val and field.setText(val))

        def on_edit(txt):
            v.set(txt)
            if txt.strip() != app.my_name():
                app.set_my_name(txt)

        field.textChanged.connect(on_edit)

        def refresh():
            if v.get().strip() != app.my_name() and not field.hasFocus():
                v.set(app.my_name())

        self.watch.append((page, refresh))
        return field

    def _start_with_game(self, card, page, number=""):
        on = Var(autostart.enabled())
        side = card.row(number + t("Start with CS2"), tip=t("Opens in the tray when CS2 starts and closes with it. Uses a light Windows check; CS2 is never modified."))
        sw = Switch(side, checked=on.get(), variable=on, command=lambda: on.set(self.app.set_autostart(on.get())))
        side.layout().addWidget(sw)
        self.watch.append((page, lambda: on.set(autostart.enabled())))
        return sw

    # ---- pages ----
    def _text(self, page):
        app = self.app
        page_lay = page.layout()
        top = QWidget(page)
        top_lay = QHBoxLayout(top)
        top_lay.setContentsMargins(0, 0, EDGE, 12)
        top_lay.setSpacing(10)
        dot = QLabel("\u25cf", top)
        dot.setFont(QFont(FONT, 15))
        top_lay.addWidget(dot)
        status_lbl = QLabel(app.status.get(), top)
        status_lbl.setFont(QFont(FONT, 13, QFont.Weight.Bold))
        status_lbl.setWordWrap(True)
        app.status.on_change(lambda val: isValid(status_lbl) and status_lbl.setText(val))
        top_lay.addWidget(status_lbl, 1)

        to = QLabel(t("Translate to"), top)
        to.setObjectName("Muted")
        top_lay.addWidget(to)
        v = Var(app.settings["language"])
        self.language = Pick(top, v, language_names(), lambda x: app.set("language", x), label=language_name)
        set_kind(self.language, "page")
        top_lay.addWidget(self.language)
        self.root.tip.add(t("202 languages; type to search. Best slang support in English, German, Polish, Portuguese, Russian and Turkish."), to, self.language)
        page_lay.addWidget(top)

        notes = QWidget(page)
        notes.unlisted = lambda: True
        notes_lay = QVBoxLayout(notes)
        notes_lay.setContentsMargins(0, 0, EDGE, 8)
        notes_lay.setSpacing(6)

        def note_box():
            box = QWidget(notes)
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(0)
            notes_lay.addWidget(box)
            return box

        self.update_box = note_box()
        u_side = Card(self.update_box).row(t("A new version is ready"))
        self.update_button = QPushButton(u_side)
        set_kind(self.update_button, "accent")
        self.update_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_button.clicked.connect(app.get_update)
        u_side.layout().addWidget(self.update_button)

        self.model_box = note_box()
        m = Card(self.model_box)
        m_side = m.row(
            t("Translation model"),
            t("Needed once. After that, translating works without internet."),
            t("Downloads Meta's NLLB-200 and Lingua, both verified. You can pause and resume the download."),
        )
        self.model_button = QPushButton(m_side)
        self.model_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.model_button.clicked.connect(app.get_model)
        m_side.layout().addWidget(self.model_button)
        model_note = QLabel(m.box)
        model_note.setObjectName("Muted")
        model_note.setWordWrap(True)
        model_note.setContentsMargins(0, 0, 0, 8)
        m.box_layout.addWidget(model_note)

        self.help_card = note_box()
        h = Card(self.help_card)
        h_side = h.row(
            t("Turn on the chat log in CS2"),
            t("In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game."),
            t("Makes CS2 write console chat to a text file. The app only reads it and never touches CS2."),
        )
        self.copy_button = QPushButton(t("Copy  -condebug"), h_side)
        set_kind(self.copy_button, "accent")
        self.copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_button.clicked.connect(lambda: self._copy_option(self.copy_button))
        h_side.layout().addWidget(self.copy_button)
        log_lbl = QLabel(app.log_status.get(), h.box)
        log_lbl.setObjectName("Muted")
        log_lbl.setWordWrap(True)
        log_lbl.setContentsMargins(0, 0, 0, 8)
        app.log_status.on_change(lambda val: isValid(log_lbl) and log_lbl.setText(val))
        h.box_layout.addWidget(log_lbl)

        self.lost_box = note_box()
        l_side = Card(self.lost_box).row(t("Counter-Strike 2 was not found"), t("Choose the folder it is installed in."))
        l_btn = QPushButton(t("Choose"), l_side)
        set_kind(l_btn, "accent")
        l_btn.clicked.connect(app.choose_game)
        l_side.layout().addWidget(l_btn)

        self.hidden_box = note_box()
        hi_side = Card(self.hidden_box).row(t("The overlay is switched off"))
        hi_btn = QPushButton(t("Show it"), hi_side)
        set_kind(hi_btn, "go")
        hi_btn.clicked.connect(app.toggle_overlay)
        hi_side.layout().addWidget(hi_btn)

        self.gather_box = note_box()
        g_side = Card(self.gather_box).row(t("Only gather data"), t("No overlay in the game, nothing on your stream, and no translating."))
        g_btn = QPushButton(t("Resume translating"), g_side)
        set_kind(g_btn, "go")
        g_btn.clicked.connect(lambda: app.gather(False))
        g_side.layout().addWidget(g_btn)

        self.off_box = note_box()
        o_side = Card(self.off_box).row(t("The app is switched off"), t("The chat is not read, translated or sent."))
        o_btn = QPushButton(t("Switch on"), o_side)
        set_kind(o_btn, "go")
        o_btn.clicked.connect(lambda: app.set_on(True))
        o_side.layout().addWidget(o_btn)

        page_lay.addWidget(notes)
        self.history = HistoryPage(page, app)

        def refresh():
            text = app.said[0]
            col = GOOD if text.startswith("Ready") else INFO if text.startswith("Gathering") else ACCENT if text.startswith(("Loading", "Downloading")) else BAD
            dot.setStyleSheet(f"color: {col}; background: transparent;")
            if app.new_version:
                self.update_button.setText(app.update_text or self._get(app.new_version))
                self.update_button.setEnabled(not app.update_text)
            self._model_button(self.model_button)
            if v.get() != app.settings["language"]:
                v.set(app.settings["language"])
            model_note.setText(app.model_text)
            model_note.setVisible(bool(app.model_text))
            for box, on in (
                (self.update_box, app.new_version),
                (self.model_box, app.model_state),
                (self.help_card, app.log_missing),
                (self.lost_box, not app.game_found),
                (self.hidden_box, not app.overlay.visible and not silent(app.settings)),
                (self.off_box, not app.settings["on"]),
                (self.gather_box, only_gathering(app.settings)),
            ):
                box.setVisible(bool(on))
            self.history.count()

        self.watch.append(("Text", refresh))

    def key_refused(self, action, text):
        if "Settings" in self.pages:
            self.keys[action].say(t("{keys} is used by another program", keys=hotkeys.pretty(text)), BAD)

    def _get(self, new):
        return t("Update to {version}", version=new["version"])

    def _copy_option(self, button, steam=False):
        if steam:
            try:
                os.startfile("steam://gameproperties/730")
            except OSError:
                pass
        clipboard_set("-condebug")
        button._copied = True
        button.setText(t("Copied"))

        def reset():
            if isValid(button):
                button._copied = False
                button.setText(t("Copy and open Steam") if steam else t("Copy  -condebug"))

        self.root.after(1500, reset)

    def _guide(self, page):
        app, tick = self.app, "\u2713  "
        inside = self._scroll(page)
        c = Card(inside)
        v = Var(app.settings["language"])
        lang_side = c.row("1.  " + t("Your language"), t("Chat in other languages is translated to this one."))
        self.guide_language = Pick(lang_side, v, language_names(), lambda x: app.set("language", x), label=language_name)
        lang_side.layout().addWidget(self.guide_language)
        self.guide_name = self._my_name(c, "Guide", "2.  ")
        side = c.row(
            "3.  " + t("Turn on the chat log in CS2"),
            t("In Steam: right-click Counter-Strike 2, Properties, and paste this under Launch options. Then start the game."),
            t("Makes CS2 write console chat to a text file. The app only reads it and never touches CS2."),
            words_width=365,
        )
        self.guide_log = QPushButton(side)
        self.guide_log.setCursor(Qt.CursorShape.PointingHandCursor)
        self.guide_log.clicked.connect(lambda: self._guide_log_click())
        log_done = QLabel(tick + t("Done"), side)
        log_done.setStyleSheet(f"color: {GOOD}; background: transparent;")
        side.layout().addWidget(self.guide_log)
        side.layout().addWidget(log_done)

        m_side = c.row(
            "4.  " + t("Translation model"),
            t("Needed once. After that, translating works without internet."),
            t("Downloads Meta's NLLB-200 and Lingua, both verified. You can pause and resume the download."),
        )
        self.guide_model = QPushButton(m_side)
        self.guide_model.setCursor(Qt.CursorShape.PointingHandCursor)
        self.guide_model.clicked.connect(app.get_model)
        model_done = QLabel(m_side)
        m_side.layout().addWidget(self.guide_model)
        m_side.layout().addWidget(model_done)
        note = QLabel(c.box)
        note.setObjectName("Muted")
        note.setWordWrap(True)
        note.setContentsMargins(0, 0, 0, 8)
        c.box_layout.addWidget(note)

        c.row("5.  " + t("Fullscreen Windowed"), t("Choose this display mode in the video settings of CS2. Windows cannot show anything on top of real fullscreen."))
        p_side = c.row("6.  " + t("Place the overlay"), t("Drag it anywhere, on any screen. A test message shows what it looks like."), words_width=300)
        self.guide_test = QPushButton(t("Show test message"), p_side)
        self.guide_test.setCursor(Qt.CursorShape.PointingHandCursor)
        self.guide_test.clicked.connect(app.test)
        self.guide_move = QPushButton(t("Move"), p_side)
        self.guide_move.setCursor(Qt.CursorShape.PointingHandCursor)
        self.guide_move.clicked.connect(lambda: app.overlay.moving or app.overlay.toggle_move())
        p_side.layout().addWidget(self.guide_test)
        p_side.layout().addWidget(self.guide_move)
        self._start_with_game(c, "Guide", "7.  ")

        def finish():
            app.settings["guide_done"] = True
            app.save()
            self.go("Text")
            self.root.after(300, app.ask_share_once)

        self.guide_finish = QPushButton(t("Finish"), inside)
        set_kind(self.guide_finish, "page-accent")
        self.guide_finish.setCursor(Qt.CursorShape.PointingHandCursor)
        self.guide_finish.clicked.connect(finish)
        inside.layout().addWidget(self.guide_finish, 0, Qt.AlignmentFlag.AlignRight)

        def refresh():
            if v.get() != app.settings["language"]:
                v.set(app.settings["language"])
            if app.game_found:
                if not getattr(self.guide_log, "_copied", False):
                    self.guide_log.setText(t("Copy and open Steam"))
                    set_kind(self.guide_log, "accent")
            else:
                self.guide_log.setText(t("Choose the Counter-Strike 2 folder"))
                set_kind(self.guide_log, "accent")
            log_ok = app.game_found and not app.log_missing
            self.guide_log.setVisible(not log_ok)
            log_done.setVisible(log_ok)
            self.guide_model.setVisible(bool(app.model_state))
            model_done.setVisible(not app.model_state)
            ready = app.said[0].startswith("Ready")
            model_done.setText(tick + t("Done") if ready else t("Loading…"))
            model_done.setStyleSheet(f"color: {GOOD if ready else MUTED}; background: transparent;")
            self._model_button(self.guide_model)
            note.setText(app.model_text)
            note.setVisible(bool(app.model_text))
            self.guide_test.setEnabled(ready)

        self.watch.append(("Guide", refresh))

    def _guide_log_click(self):
        if self.app.game_found:
            self._copy_option(self.guide_log, True)
        else:
            self.app.choose_game()

    def _model_button(self, button):
        busy = self.app.model_state == "downloading"
        button.setText(
            t("Stop") if busy
            else t("Download again") if self.app.model_state == "failed"
            else t("Download ({size} MB)", size=model.left() // 1_000_000)
        )
        set_kind(button, "default" if busy else "accent")

    def _overlay(self, page):
        def extra(card):
            self._switch(card, "only_translated", t("Only show translated messages"), t("Off: also shows messages already in your language."))
            self.filter = filter_row(card, self.app.settings, "filter", self.app.set_filter)
            v = Var(self.app.settings["auto_mute"])
            side = card.row(t("Mute automatically"), t("Also on your stream."), t("Text chat only (voice has no speaker names). Undo on the Text page under Players."))
            self.auto_mute = Pick(
                side, v, list(rude.AUTO_MUTE), lambda n: self.app.set("auto_mute", n), width=26,
                label=lambda n: t("Off") if not n else t("After the first slur") if n == 1 else t("After {count} slurs", count=n),
            )
            side.layout().addWidget(self.auto_mute)
            self._number(card, "seconds", t("Time on screen"), t("Also on your stream."), 3, 60, t("sec"))
            self._number(card, "max_lines", t("Messages at once"), t("Also on your stream."), 1, 20, "")

        self.appearance = OverlayPage(page, self.app.settings, self.app.restyled, lambda: self.app.test(voice=True), self.app.overlay, extra, self.app.set_voice_apart)

    def _stream(self, page):
        app = self.app
        c = Card(page)
        obs_side = c.row(
            t("OBS plugin"),
            t("Shows the translated chat to your viewers."),
            t('Adds a "CS2 Chat Translation" source for OBS 28+ game/window capture. Not needed with display capture.'),
        )
        self.obs_button = QPushButton(obs_side)
        self.obs_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.obs_button.clicked.connect(app.obs_plugin)
        obs_side.layout().addWidget(self.obs_button)

        side = c.row(t("Hide the chat now"), " ", t("Clears text and voice chat immediately; cleared lines won't return. Resets on app restart."))
        about_panic = side.row_widget.about_label
        self.panic = QPushButton(side)
        self.panic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.panic.clicked.connect(app.hide_stream)
        side.layout().addWidget(self.panic)

        note = QLabel(t("Keep this app open while you stream. Rude messages are translated too: mute a player to keep them off your stream."), page)
        note.setObjectName("Muted")
        note.setWordWrap(True)
        note.setContentsMargins(4, 2, 4, 8)
        self.look = StreamLook(page, c, app.settings, app.restyled, obs.refresh, app.set_filter)
        page.layout().insertWidget(page.layout().indexOf(c.box) + 1, note)
        page.layout().addStretch(0)  # keeps everything at the top while the look is hidden

        def panic():
            keys, off = app.settings["hotkeys"]["panic"], app.feed.hidden
            about_panic.setText(
                t("Your viewers see no chat.") if off
                else t("Or press {keys}.", keys=hotkeys.pretty(keys)) if keys
                else t("You can set a shortcut for this in Settings.")
            )
            self.panic.setText(t("Show it again") if off else t("Hide"))
            set_kind(self.panic, "accent" if off else "default")
            self.panic.setEnabled(bool(obs.installed() or off))

        self.watch.append(("Stream", panic))
        self.watch.append(("Stream", lambda: (
            self.obs_button.setText(t("Remove") if obs.installed() else t("Add to OBS")),
            set_kind(self.obs_button, "default" if obs.installed() else "accent"),
        )))

    def _settings(self, page):
        app = self.app
        inside = self._scroll(page)
        c = Card(inside)
        if app.sharer.url:
            self.gather = self._switch(
                c, "gather_only", t("Only gather data"),
                t("Unloads the translation model to save memory and asks before sending. Also transcribes voice chat if a speech model is installed."),
                t("Helps to train a better translation model. No overlay, nothing on your stream and no translating."),
            )
            self.gather.set_command(lambda: app.gather(self.gather.variable.get()))
            self.watch.append(("Settings", lambda: self.gather.variable.set(app.settings["gather_only"])))
        v = Var(app.settings["app_language"])
        lang_side = c.row(t("App language"))
        self.app_language = Pick(lang_side, v, ["", *APP_LANGUAGES], app.set_app_language, label=lambda code: APP_LANGUAGES.get(code) or t("Same as Windows"))
        lang_side.layout().addWidget(self.app_language)
        self.autostart = self._start_with_game(c, "Settings")
        self._switch(c, "to_tray", t("Keep running when I close the window"), t("Stays in the system tray when closed. Click the tray icon to reopen, or right-click to quit."))
        if update.repo():
            self._updates(c)

        f = Fold(inside, t("Chat"), t("Your name, second screen, retry"))
        self._my_name(f, "Settings")
        self._switch(f, "show_own", t("Show my own messages"))
        v2 = Var(bool(app.settings["chat_window"]))
        cs_side = f.row(t("Chat in its own window"), t("For a second screen."), t("Shows text and voice chat in a movable window and remembers its position. Hide the overlay with its shortcut."))
        self.chat_switch = Switch(cs_side, checked=v2.get(), variable=v2, command=lambda: app.set_chat_window(v2.get()))
        cs_side.layout().addWidget(self.chat_switch)

        v3 = Var(bool(app.settings["retry"]))
        rs_side = f.row(t("Retry with another language"), t("For short messages the app misjudged."), t("Adds a Retry link next to messages on the Text page to pick another language."))
        self.retry_switch = Switch(rs_side, checked=v3.get(), variable=v3, command=lambda: app.set_retry(v3.get()))
        rs_side.layout().addWidget(self.retry_switch)

        self.shortcuts = f = Fold(inside, t("Shortcuts"), t("Overlay, reply, mute, stream"))
        self.keys = {action: KeyButton(f.row(t(text), tip=t(tip)), app, action, text) for action, text, tip in KEYS}
        self.reset_keys = QPushButton(t("Reset shortcuts"), f.box)
        self.reset_keys.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_keys.clicked.connect(lambda: app.set_hotkeys(dict(hotkeys.DEFAULT)))
        f.box_layout.addWidget(self.reset_keys, 0, Qt.AlignmentFlag.AlignLeft)

        f = Fold(inside, t("Quick replies"), t("Your own lines, ready to send"))
        ql_lbl = QLabel(
            t("Lines you use a lot, in your own language. Open the reply window and press the key next to a line: it is translated and copied, ready to paste in the game chat."),
            f.box,
        )
        ql_lbl.setObjectName("Muted")
        ql_lbl.setWordWrap(True)
        ql_lbl.setContentsMargins(0, 8, 0, 4)
        f.box_layout.addWidget(ql_lbl)

        grid_w = QWidget(f.box)
        grid = QGridLayout(grid_w)
        grid.setContentsMargins(0, 0, 0, 8)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        self.quick = [Var("") for _ in range(8)]
        self.filling = True
        for n, line in enumerate(self.quick):
            col_off = (n // 4) * 2
            lbl = QLabel(f"F{n + 1}", grid_w)
            lbl.setObjectName("Muted")
            ent = QLineEdit(grid_w)
            line.on_change(lambda val, e=ent: e.text() != val and e.setText(val))
            ent.textChanged.connect(lambda txt, lv=line: (lv.set(txt), self.filling or (app.set_quick([x.get()[:120] for x in self.quick]), self.sync())))
            grid.addWidget(lbl, n % 4, col_off)
            grid.addWidget(ent, n % 4, col_off + 1)
        f.box_layout.addWidget(grid_w)
        self.reset_quick = QPushButton(t("Reset quick replies"), f.box)
        self.reset_quick.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_quick.clicked.connect(lambda: (app.set_quick(None), self.sync()))
        f.box_layout.addWidget(self.reset_quick, 0, Qt.AlignmentFlag.AlignLeft)

        self._phrases(Fold(inside, t("Improve the translations"), t("New slang, help train the model")))

        f = Fold(inside, t("Advanced"), t("Game folder, update check"))
        adv_side = f.row(t("Counter-Strike 2 folder"), tip=t("Auto-detected from Steam; change only if needed. Only reads the chat log."))
        self.auto_button = QPushButton(t("Find it for me"), adv_side)
        self.auto_button.clicked.connect(app.auto_game)
        adv_chg = QPushButton(t("Change"), adv_side)
        adv_chg.clicked.connect(app.choose_game)
        adv_side.layout().addWidget(self.auto_button)
        adv_side.layout().addWidget(adv_chg)
        log_lbl = QLabel(app.log_status.get(), f.box)
        log_lbl.setObjectName("Muted")
        log_lbl.setWordWrap(True)
        log_lbl.setContentsMargins(0, 0, 0, 10)
        app.log_status.on_change(lambda val: isValid(log_lbl) and log_lbl.setText(val))
        f.box_layout.addWidget(log_lbl)
        if update.repo():
            self._switch(f, "check_updates", t("Look for new versions every day"))
        if not app.game_found:
            f.toggle()

        f = Fold(inside, t("About"), t("Getting started, report a problem"))
        g_side = f.row(t("Getting started"))
        g_btn = QPushButton(t("Show"), g_side)
        g_btn.clicked.connect(lambda: self.go("Guide"))
        g_side.layout().addWidget(g_btn)
        if update.repo():
            rp_side = f.row(t("Something not working?"), t("Opens a form on GitHub with the app version and recent errors filled in. You see it first. No chat messages, no names."))
            rp_btn = QPushButton(t("Report"), rp_side)
            rp_btn.clicked.connect(app.report_problem)
            rp_side.layout().addWidget(rp_btn)
        f.row(t("Private by design"), t("Translation happens on this PC. No Google, no AI service. The app reads CS2's own chat log and draws a normal window on top. It does not read the game's memory or change any game files."))
        f.row(t("Translation model"), t("NLLB-200 by Meta, 202 languages, for non-commercial use (CC BY-NC 4.0)."))

        for line, x in zip(self.quick, app.quick()):
            line.set(x)
        self.filling = False

        def refresh():
            v2.set(app.settings["chat_window"])
            self.auto_button.setEnabled(bool(app.settings["game_folder"] or not app.game_found))
            for b in self.keys.values():
                b.refresh()
            if app.settings["quick"] is None:
                self.filling = True
                for line, x in zip(self.quick, app.quick()):
                    line.set(x)
                self.filling = False
            self.reset_quick.setVisible(app.settings["quick"] is not None)
            taken = [a for a in app.taken if app.settings["hotkeys"].get(a)]
            self.shortcuts.say(t("Used by another program") if taken else "")
            self.reset_keys.setVisible(app.settings["hotkeys"] != hotkeys.DEFAULT)

        self.watch.append(("Settings", refresh))

    def _voice(self, page):
        app = self.app
        page_lay = page.layout()
        top = QWidget(page)
        top_lay = QHBoxLayout(top)
        top_lay.setContentsMargins(0, 0, EDGE, 12)
        top_lay.setSpacing(10)
        dot = QLabel("\u25cf", top)
        dot.setFont(QFont(FONT, 15))
        status = QLabel(top)
        status.setFont(QFont(FONT, 13, QFont.Weight.Bold))
        status.setWordWrap(True)
        label = QLabel(t("Translate voice chat"), top)
        label.setObjectName("Muted")
        on = Var(bool(app.settings["voice"]))
        self.voice_switch = Switch(top, checked=on.get(), variable=on, command=lambda: on.set(app.ask_voice(on.get())))
        top_lay.addWidget(dot)
        top_lay.addWidget(status, 1)
        top_lay.addWidget(label)
        top_lay.addWidget(self.voice_switch)
        self.root.tip.add(t("Listens only to CS2 (and Discord if enabled), never your mic. Processed locally; nothing is recorded."), label, self.voice_switch)
        page_lay.addWidget(top)

        c = Card(page)
        m_side = c.row(t("Speech model"), " ")
        about_model = m_side.row_widget.about_label
        self.voice_change = QPushButton(m_side)
        self.voice_change.clicked.connect(lambda: choose(not self.voice_choosing))
        m_side.layout().addWidget(self.voice_change)

        v = Var(bool(app.settings["voice_discord"]))
        d_side = c.row(t("Also listen to Discord"), " ", t("Hears all Discord audio (including streams, not your mic). Uses extra CPU when people talk in both."), words_width=360)
        about_discord = d_side.row_widget.about_label
        program = Var(app.settings["voice_program"])

        def programs():
            now = app.settings["voice_program"]
            return ["", *sorted({*autostart.open_programs(), *([now] if now else [])})]

        self.discord_program = Pick(d_side, program, programs, app.set_voice_program, label=lambda exe: exe or t("Find it for me"))
        self.discord_switch = Switch(d_side, checked=v.get(), variable=v, command=lambda: app.set_discord(v.get()))
        d_side.layout().addWidget(self.discord_program)
        d_side.layout().addWidget(self.discord_switch)
        self.root.tip.add(t("Finds Discord and Vesktop automatically. Picking a browser captures audio from all its tabs."), self.discord_program)

        h_side = c.row(t("Languages to leave out"), " ", t("Skips these spoken languages everywhere (text chat is unaffected). Very short phrases may still appear."), words_width=400)
        about_hidden = h_side.row_widget.about_label
        self.voice_hidden = PickMany(h_side, app.settings["voice_hidden"], language_names(), app.set_voice_hidden, t("Choose languages"), label=language_name)
        h_side.layout().addWidget(self.voice_hidden)

        page_lay.addSpacing(8)
        self.voices = VoiceList(page, app)
        models = self.voice_models = Scroll(page)
        page_lay.addWidget(self.voices.frame, 1)
        page_lay.addWidget(models, 1)

        mc = Card(models.inside)
        self.voice_choosing, last = False, None

        def choose(open_it):
            self.voice_choosing = open_it
            self.sync()

        models.inside.where = (t("Speech model"), lambda: choose(True))
        numbers = lambda wrong, delay, memory: t("Wrong words: {wrong} of 100. Delay: {delay} s. Memory: {memory} MB.", wrong=wrong, delay=delay, memory=memory)
        about = lambda first, good, bad: f"{first}\n+  {good}\n\u2013  {bad}"
        tip = lambda source: t("Tested on read speech over CS2 audio; real voice chat is harder.") + "\n\n" + source
        measured = {"vosk-ru": 25, "vosk-pl": 23, "vosk-de": 42, "vosk-tr": 46}
        vosk = lambda key: about(
            numbers(measured[key], "0.3", 650) if key in measured else t("Not measured in this language. Delay: {delay} s. Memory: {memory} MB.", delay="0.3", memory=650),
            t("A small download, and light on the processor."),
            t("Understands only the language you choose. Everything else, also English, becomes nonsense."),
        )
        versions = {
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
            "Vosk": ({key: (language_name(language), vosk(key)) for key, language in sorted(voice.VOSK_LANGUAGES.items(), key=lambda x: language_name(x[1]))}, "Vosk, Alpha Cephei, Apache 2.0 (alphacephei.com)"),
        }
        first = {"Whisper": "whisper-base", "Vosk": "vosk-ru"}
        self.voice_buttons, self.voice_versions, notes, texts, titles = {}, {}, {}, {}, {}

        def add_note(family):
            lbl = QLabel(mc.box)
            lbl.setObjectName("Muted")
            lbl.setWordWrap(True)
            lbl.setContentsMargins(0, 0, 0, 10)
            lbl.hide()
            mc.box_layout.addWidget(lbl)
            notes[family] = lbl

        for family, (kinds, source) in versions.items():
            titles.update({key: f"{family} {label}" if len(kinds) > 1 else family for key, (label, _) in kinds.items()})
            now = app.settings["voice_model"]
            chosen = self.voice_versions[family] = Var(now if now in kinds else first.get(family, next(iter(kinds))))
            side = mc.row(family, " ", tip(source), words_width=400)
            texts[family] = side.row_widget.about_label
            col = QWidget(side)
            col_lay = QVBoxLayout(col)
            col_lay.setContentsMargins(0, 0, 0, 0)
            col_lay.setSpacing(6)
            if len(kinds) > 1:
                pick = Pick(col, chosen, list(kinds), lambda _: self.sync(), width=20, label=lambda key, kinds=kinds: kinds[key][0])
                col_lay.addWidget(pick)
            btn = QPushButton(col)
            btn.setMinimumWidth(168)
            btn.clicked.connect(lambda _=False, chosen=chosen: app.pick_voice(chosen.get()))
            col_lay.addWidget(btn)
            side.layout().addWidget(col)
            self.voice_buttons[family] = btn
            add_note(family)

        own_side = mc.row(t("Your own model"), " ", t("Supports unpacked sherpa-onnx (Whisper, Parakeet, NeMo, SenseVoice, etc.) and Vosk folders."), words_width=400)
        texts["own"] = own_side.row_widget.about_label
        own_col = QWidget(own_side)
        own_lay = QVBoxLayout(own_col)
        own_lay.setContentsMargins(0, 0, 0, 0)
        own_lay.setSpacing(6)
        self.voice_own = QPushButton(t("Choose folder…"), own_col)
        self.voice_own.setMinimumWidth(168)
        self.voice_own.clicked.connect(app.choose_own_voice)
        own_lay.addWidget(self.voice_own)
        self.voice_versions["own"] = Var("own")
        self.voice_buttons["own"] = QPushButton(own_col)
        self.voice_buttons["own"].setMinimumWidth(168)
        self.voice_buttons["own"].clicked.connect(lambda: app.pick_voice("own"))
        own_lay.addWidget(self.voice_buttons["own"])
        own_side.layout().addWidget(own_col)
        add_note("own")

        pid_cache, left_cache, getting_was = (None, 0.0, 0), {}, ""

        def refresh():
            nonlocal last, pid_cache, getting_was
            if app.voice_getting != getting_was:
                left_cache.clear()
                getting_was = app.voice_getting
            v_obj, now = app.voice, app.settings["voice_model"]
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
            if last != (now, there):
                last, self.voice_choosing = (now, there), False
            line = {
                "missing": t("Download a speech model to start"),
                "waiting": t("Ready - waiting for CS2"),
                "loading": t("Loading the speech model…"),
                "listening": t("Listening to CS2"),
                "failed": t("Voice chat stopped: {error}", error=v_obj.error),
            }.get(v_obj.state) or (t("Voice chat is off") if app.settings["on"] else t("The app is switched off"))
            status.setText(line)
            dot_col = {"missing": BAD, "failed": BAD, "loading": ACCENT, "": MUTED}.get(v_obj.state, GOOD)
            dot.setStyleSheet(f"color: {dot_col}; background: transparent;")
            on.set(app.settings["voice"])
            about_hidden.setText(", ".join(map(language_name, app.settings["voice_hidden"])) or t("None: every language is shown."))
            listens = app.settings["voice_discord"]
            self.discord_program.setVisible(listens)
            pid_key = (listens, app.settings["voice_program"])
            if listens:
                now_t = time.monotonic()
                if pid_cache[0] != pid_key or now_t - pid_cache[1] >= 2.0:
                    pid_cache = (pid_key, now_t, autostart.discord_pid(app.settings["voice_program"]))
                found = pid_cache[2]
            else:
                pid_cache, found = (pid_key, 0.0, 0), 0
            about_discord.setText(t("While CS2 runs.") if not listens else t("Found.") if found else t("Not open right now. It is heard as soon as it is."))
            name = os.path.basename(folder) or folder if now == "own" else titles[now]
            about_model.setText(name if there else t("Choose one below. It is downloaded once."))
            self.voice_change.setText(t("Done") if self.voice_choosing else t("Change"))
            self.voice_change.setVisible(there)
            show_models = self.voice_choosing or not there
            models.setVisible(show_models)
            self.voices.frame.setVisible(not show_models)
            texts["own"].setText(folder or t("Use a speech model that you already have, from a folder on this PC."))
            self.voice_own.setEnabled(not app.voice_getting)
            self.voice_buttons["own"].setVisible(bool(folder))
            for family, button in self.voice_buttons.items():
                key = self.voice_versions[family].get()
                if family != "own":
                    texts[family].setText(versions[family][0][key][1])
                left = left_for(key)
                getting = app.voice_getting == key
                used = not left and now == key and (key != "own" or own_ok)
                button.setText(
                    t("Stop") if getting
                    else t("Download ({size} MB)", size=round(left / 1_000_000)) if left
                    else t("In use") if used
                    else t("Use")
                )
                button.setEnabled(not (used or (app.voice_getting and not getting)))
                set_kind(button, "accent" if (left and key == "parakeet" and not getting) else "default")
                said = app.voice_text.get(key, "")
                notes[family].setText(said)
                notes[family].setVisible(bool(said))

        self.watch.append(("Voice", refresh))

    def _updates(self, c):
        app = self.app
        u_side = c.row(t("Version {version}", version=__version__))
        self.check_button = QPushButton(t("Check for updates"), u_side)
        self.check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        u_side.layout().addWidget(self.check_button)
        note = QLabel(c.box)
        note.setObjectName("Muted")
        note.setWordWrap(True)
        note.setContentsMargins(0, 0, 0, 10)
        note.hide()
        c.box_layout.addWidget(note)
        action = [app.check_now]
        self.check_button.clicked.connect(lambda: action[0]())

        def refresh():
            new, state = app.new_version, app.update_check
            if new:
                self.check_button.setText(app.update_text or self._get(new))
                set_kind(self.check_button, "accent")
                self.check_button.setEnabled(not app.update_text)
                action[0] = app.get_update
            else:
                self.check_button.setText(t("Checking…") if state == "checking" else t("Check for updates"))
                set_kind(self.check_button, "default")
                self.check_button.setEnabled(state != "checking")
                action[0] = app.check_now
            text = (
                t("Version {version} is available.", version=new["version"]) if new
                else {
                    "newest": t("This is the newest version."),
                    "failed": t("Could not reach GitHub. Check your internet connection and try again."),
                    "limit": t("GitHub allows only a few checks an hour from one internet connection. Try again after {time}.", time=app.update_again),
                    "error": t("GitHub has a problem right now. Try again later."),
                }.get(state, "")
            )
            note.setText(text)
            note.setStyleSheet(f"color: {BAD if state in ('failed', 'error') and not new else MUTED}; font-size: 9pt; background: transparent;")
            note.setVisible(bool(text))

        self.watch.append(("Settings", refresh))

    def _phrases(self, c):
        app = self.app

        def beside(switch, text, do):
            b = QPushButton(text, switch.parentWidget())
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(do)
            lay = switch.parentWidget().layout()
            lay.insertWidget(0, b)
            return b

        if update.repo():
            self._switch(c, "update_lists", t("Get new slang every day"), t("Downloads updated slang lists from GitHub daily. Nothing is sent."))
        self.unknown_button = beside(
            self._switch(c, "log_unknown", t("List messages the app may have misunderstood"), t("Saved locally without player names. Close the file after viewing so new phrases can be written."), words_width=BESIDE),
            "", app.open_unknown,
        )
        self.watch.append(("Settings", lambda: self.unknown_button.setText(t("Open ({count})", count=len(app.unknown)))))
        if update.repo():
            side = c.row(
                t("Send it to the developers"),
                t("Opens GitHub with your phrases filled in. What you send there is public."),
                t("Needs a free GitHub account. Private details are filtered, but review the list before posting."),
            )
            self.send_button = QPushButton(t("Send"), side)
            self.send_button.clicked.connect(self._send_list)
            side.layout().addWidget(self.send_button)
        if app.sharer.url:
            self.share = self._switch(c, "share", t("Send automatically after each session"), t('Sends misunderstood chat phrases in the main menu without names. Click "What is sent?" for details.'), words_width=BESIDE)
            self.share.set_command(lambda: app.set_share(self.share.variable.get()))
            beside(self.share, t("What is sent?"), app.show_share)
            self.train = self._switch(c, "train", t("Send chat and voice transcripts to train the model"), t('Sends anonymised game chat and voice transcripts in the main menu. Click "What is sent?" for details.'), t("Used to train a custom model for translation and localization. Off until you agree."), BESIDE)
            self.train.set_command(lambda: self.train.variable.set(app.set_train(self.train.variable.get())))
            beside(self.train, t("What is sent?"), lambda: app.show_share(True))

            def refresh():
                for b, key in ((self.share, "share"), (self.train, "train")):
                    b.variable.set(app.settings[key])

            self.watch.append(("Settings", refresh))

    def _send_list(self):
        self.send_button.setText(t("Opening…") if self.app.send_list() else t("Nothing to send"))
        self.root.after(2500, lambda b=self.send_button: isValid(b) and b.setText(t("Send")))
