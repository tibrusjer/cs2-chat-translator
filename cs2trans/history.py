"""The chat of this session, its players, and the user's own translations, rendered in a fast QTextBrowser."""
import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextBlockFormat, QTextCursor
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .lang import name as language_name, names as language_names, t
from .style import TEAMS
from .widgets import ACCENT, FONT, MUTED, TEXT, Card, Pick, Scroll, Switch, Var, _clear_layout, set_kind

EDGE = 26


class ChatView(QTextBrowser):
    """Fast read-only rich text view with clickable links that highlight on hover."""

    link_clicked = Signal(str)

    def __init__(self, parent=None, font_size=11):
        super().__init__(parent)
        self.setObjectName("ChatView")
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFont(QFont(FONT, font_size))
        self.viewport().setMouseTracking(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.document().setDocumentMargin(4)
        self.anchorClicked.connect(lambda url: self.link_clicked.emit(url.toString()))
        self.highlighted.connect(self._on_hover)
        self._base_css = f"a {{ color: {MUTED}; text-decoration: none; }} a.on {{ color: {ACCENT}; }}"
        self.document().setDefaultStyleSheet(self._base_css)
        self.style_font = (FONT, font_size)

    def _on_hover(self, url):
        if url.isEmpty():
            self.viewport().setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseMoveEvent(self, event):
        anchor = self.anchorAt(event.position().toPoint())
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if anchor else Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def plain_text(self):
        return self.toPlainText()

    def add_first(self, content):
        """Puts one more entry at the top. Drawing the whole list again costs a lot once it is long. Someone who is reading further down is not moved."""
        bar = self.verticalScrollBar()
        value, most = bar.value(), bar.maximum()
        cur = QTextCursor(self.document())
        if not content.startswith("<table"):  # a table is apart from what follows by itself
            cur.insertBlock()
            cur.movePosition(QTextCursor.MoveOperation.Start)
            cur.setBlockFormat(QTextBlockFormat())
        cur.insertHtml(content)
        bar.setValue(0 if value <= 0 else max(0, value + bar.maximum() - most))

    def drop_last(self):
        """Takes away the oldest entry. Each one on the Text and Voice pages begins with a table."""
        tables = self.document().rootFrame().childFrames()
        if tables:
            cur = QTextCursor(self.document())
            cur.setPosition(max(f.firstPosition() for f in tables) - 1)
            cur.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            cur.removeSelectedText()


def chat_text(parent, _k=1.0):
    return ChatView(parent, font_size=11)


def _link(href, text, color=None):
    col = f" style='color:{color}; text-decoration:none;'" if color else " style='text-decoration:none;'"
    return f"<a href='{html.escape(href, quote=True)}'{col}>{html.escape(text)}</a>"


class VoiceList:
    """What was said in voice chat, on the Voice page."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = QWidget(parent)
        lay = QVBoxLayout(self.frame)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.shown = {}
        self.count = 0
        self.editing = None
        self.mine = False
        self.empty = True
        self._order = []  # newest first list of keys

        self.editor = QWidget(self.frame)
        ed_lay = QVBoxLayout(self.editor)
        ed_lay.setContentsMargins(0, 0, EDGE, 0)
        ed_lay.setSpacing(0)
        c = Card(self.editor)
        title_lbl = QLabel(t("What was really said?"), c.box)
        title_lbl.setContentsMargins(0, 8, 0, 6)
        c.box_layout.addWidget(title_lbl)

        row = QWidget(c.box)
        row_lay = QHBoxLayout(row)
        row_lay.setContentsMargins(0, 0, 0, 6)
        row_lay.setSpacing(8)
        self.text = Var("")
        self.entry = QLineEdit(row)
        self.text.on_change(lambda val: self.entry.text() != val and self.entry.setText(val))
        self.entry.textChanged.connect(lambda txt: self.text.set(txt))
        self.entry.returnPressed.connect(self.save)
        save_btn = QPushButton(t("Save"), row)
        set_kind(save_btn, "accent")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton(t("Cancel"), row)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.close)
        row_lay.addWidget(self.entry, 1)
        row_lay.addWidget(save_btn)
        row_lay.addWidget(cancel_btn)
        c.box_layout.addWidget(row)

        low = QWidget(c.box)
        low_lay = QHBoxLayout(low)
        low_lay.setContentsMargins(0, 0, 0, 8)
        low_lay.setSpacing(8)
        hint_lbl = QLabel(t("Write it in the language that was spoken. The app corrects the same words from now on. This stays on your PC."), low)
        hint_lbl.setObjectName("Muted")
        hint_lbl.setWordWrap(True)
        hint_lbl.setMaximumWidth(420)
        self.saved = QPushButton(low)
        self.saved.setCursor(Qt.CursorShape.PointingHandCursor)
        self.saved.clicked.connect(lambda: self.show(True))
        low_lay.addWidget(hint_lbl, 1)
        low_lay.addWidget(self.saved)
        c.box_layout.addWidget(low)
        self.editor.hide()
        lay.addWidget(self.editor)

        self.body = QWidget(self.frame)
        body_lay = QVBoxLayout(self.body)
        body_lay.setContentsMargins(0, 0, 10, 0)
        self.view = chat_text(self.body)
        self.view.link_clicked.connect(self._click_href)
        body_lay.addWidget(self.view)
        lay.addWidget(self.body, 1)

        self.show(False)

    def _entry_html(self, entry, name):
        if self.mine:
            kind = t("The whole sentence") if entry["line"] else t("These words")
            return (
                f"<table width='100%' cellspacing='0' cellpadding='0' style='margin-top:10px;'>"
                f"<tr><td style='font-size:9pt; color:{MUTED};'>{html.escape(kind)}</td>"
                f"<td align='right' style='font-size:9pt;'>{_link(f'rm:{name}', t('Remove'), MUTED)}</td></tr></table>"
                f"<div style='font-size:11pt; color:{TEXT};'>{html.escape(entry['said'])}</div>"
                f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(entry['heard'])}</div>"
            )
        text, result = entry["msg"].text, entry["result"]
        details = language_name(entry["language"]) if result else t(entry["why"] or "not shown: nothing to translate")
        detail_html = html.escape(details or "")
        if entry["msg"].name == "Discord":
            detail_html = f"Discord&nbsp;&nbsp;&nbsp;{detail_html}"
        orig = f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(text)}</div>" if result else ""
        return (
            f"<table width='100%' cellspacing='0' cellpadding='0' style='margin-top:10px;'>"
            f"<tr><td style='font-size:9pt; color:{MUTED};'>{html.escape(entry['time'])}&nbsp;&nbsp;&nbsp;{detail_html}</td>"
            f"<td align='right' style='font-size:9pt;'>{_link(f'edit:{name}', t('Misheard'), MUTED)}</td></tr></table>"
            f"<div style='font-size:11pt; color:{TEXT};'>{html.escape(result or text)}</div>{orig}"
        )

    def _render(self, keep_scroll=False):
        bar = self.view.verticalScrollBar()
        old_val = bar.value()
        old_max = bar.maximum()
        at_top = old_val <= 0
        if self.mine:
            back = f"<div align='right' style='font-size:9pt; margin-top:6px;'>{_link('back:', t('Back to voice chat'), MUTED)}</div>"
            content = "".join(self._entry_html(self.shown[n], n) for n in self._order) + back
        elif not self._order:
            content = f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(t('Nothing heard yet. What teammates say in the game shows up here and in the overlay.'))}</div>"
        else:
            content = "".join(self._entry_html(self.shown[n], n) for n in self._order)
        self.view.setHtml(content)
        if keep_scroll and not at_top:
            bar.setValue(max(0, old_val + (bar.maximum() - old_max)))
        else:
            bar.setValue(0)

    def show(self, mine):
        self.close()
        self.mine = mine
        self.shown = {}
        self._order = []
        source = self.app.misheard.snapshot() if mine else self.app.voices
        for entry in source:
            self.count += 1
            name = f"said{self.count}"
            self.shown[name] = entry
            self._order.insert(0, name)
        self.empty = not self._order
        self._render(keep_scroll=False)

    def _click_href(self, href):
        if href.startswith("back:"):
            self.show(False)
        elif href.startswith("rm:"):
            name = href[3:]
            if name in self.shown:
                self.app.misheard.remove(self.shown[name])
                self.show(True)
        elif href.startswith("edit:"):
            name = href[5:]
            if name in self.shown:
                self.edit(self.shown[name])

    def edit(self, entry):
        self.editing = entry
        self.text.set(entry["msg"].text)
        n = len(self.app.misheard)
        self.saved.setText(t("My corrections") + f" ({n})")
        self.saved.setVisible(bool(n))
        self.editor.show()
        self.entry.setFocus()
        self.entry.selectAll()

    def save(self):
        entry, s = self.editing, " ".join(self.text.get().split())[:300]
        self.close()
        if entry and s and s != entry["msg"].text:
            self.app.rehear(entry, s)

    def close(self):
        self.editing = None
        self.editor.hide()

    def changed(self, _entry):
        if not self.mine:
            self._render(keep_scroll=True)

    def added(self, entry):
        if self.mine:
            return
        if self.empty:
            self.show(False)
            return
        self.count += 1
        name = f"said{self.count}"
        self.shown[name] = entry
        self._order.insert(0, name)
        self.view.add_first(self._entry_html(entry, name))
        if len(self._order) > 200 and not self.editing:
            self.shown.pop(self._order.pop(), None)
            self.view.drop_last()


class HistoryPage:
    def __init__(self, page, app):
        self.app = app
        self.editing = None
        self.retrying = None
        self.shown = {}
        self._order = []
        self.names = None
        page_lay = page.layout()

        bar = QWidget(page)
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(0, 0, EDGE, 8)
        bar_lay.setSpacing(8)
        self.which = Var("chat")
        self.tabs = {}
        group = QButtonGroup(bar)
        group.setExclusive(True)
        for value in ("chat", "players", "mine"):
            b = QPushButton(bar)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            set_kind(b, "page-choice")
            b.setChecked(value == "chat")
            b.clicked.connect(lambda _=False, v=value: (self.which.set(v), self.refresh()))
            group.addButton(b)
            bar_lay.addWidget(b)
            self.tabs[value] = b
        self.which.on_change(lambda val: val in self.tabs and self.tabs[val].setChecked(True))
        self.tabs["chat"].setText(t("Messages"))
        self.tabs["players"].setText(t("Players"))
        bar_lay.addStretch(1)
        reply_btn = QPushButton(t("Write a reply"), bar)
        reply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        set_kind(reply_btn, "page")
        reply_btn.clicked.connect(app.reply.open)
        bar_lay.addWidget(reply_btn)
        page_lay.addWidget(bar)

        # inline translation correction card
        self.editor = QWidget(page)
        ed_lay = QVBoxLayout(self.editor)
        ed_lay.setContentsMargins(0, 0, EDGE, 8)
        ed_lay.setSpacing(0)
        c = Card(self.editor)
        self.original = QLabel(c.box)
        self.original.setWordWrap(True)
        self.original.setMaximumWidth(620)
        self.original.setContentsMargins(0, 8, 0, 6)
        c.box_layout.addWidget(self.original)

        row = QWidget(c.box)
        row_lay = QHBoxLayout(row)
        row_lay.setContentsMargins(0, 0, 0, 6)
        row_lay.setSpacing(8)
        self.text = Var("")
        self.entry = QLineEdit(row)
        self.text.on_change(lambda val: self.entry.text() != val and self.entry.setText(val))
        self.entry.textChanged.connect(lambda txt: self.text.set(txt))
        self.entry.returnPressed.connect(self.save)
        save_btn = QPushButton(t("Save"), row)
        set_kind(save_btn, "accent")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton(t("Cancel"), row)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.close)
        row_lay.addWidget(self.entry, 1)
        row_lay.addWidget(save_btn)
        row_lay.addWidget(cancel_btn)
        c.box_layout.addWidget(row)

        low = QWidget(c.box)
        low_lay = QHBoxLayout(low)
        low_lay.setContentsMargins(0, 0, 0, 8)
        low_lay.setSpacing(8)
        self.hint = QLabel(low)
        self.hint.setObjectName("Muted")
        self.hint.setWordWrap(True)
        self.hint.setMaximumWidth(420)
        self.send = QPushButton(t("Send my corrections too"), low)
        self.send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send.clicked.connect(self.ask_send)
        low_lay.addWidget(self.hint, 1)
        low_lay.addWidget(self.send)
        c.box_layout.addWidget(low)
        self.editor.hide()
        page_lay.addWidget(self.editor)

        # inline language retry card
        self.chooser = QWidget(page)
        self.chooser.unlisted = lambda: True
        ch_lay = QVBoxLayout(self.chooser)
        ch_lay.setContentsMargins(0, 0, EDGE, 8)
        ch_lay.setSpacing(0)
        c = Card(self.chooser)
        self.asked = QLabel(c.box)
        self.asked.setWordWrap(True)
        self.asked.setMaximumWidth(620)
        self.asked.setContentsMargins(0, 8, 0, 0)
        c.box_layout.addWidget(self.asked)
        self.right = Var("")
        r_side = c.row(t("Which language is this?"), t("It is translated again. The app remembers it for this message until you close the app."), words_width=300)
        r_pick = Pick(r_side, self.right, list(language_names()), self.retry, label=lambda n: language_name(n) or t("Choose"))
        r_cancel = QPushButton(t("Cancel"), r_side)
        r_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        r_cancel.clicked.connect(self.close)
        r_side.layout().addWidget(r_pick)
        r_side.layout().addWidget(r_cancel)
        self.chooser.hide()
        page_lay.addWidget(self.chooser)

        # players tab
        self.players = QWidget(page)
        self.players.unlisted = lambda: True
        p_lay = QVBoxLayout(self.players)
        p_lay.setContentsMargins(0, 0, 0, 0)
        p_scroll = Scroll(self.players)
        p_lay.addWidget(p_scroll)
        self.player_area = p_scroll.inside
        self.players.hide()
        page_lay.addWidget(self.players, 1)

        # chat / mine tab
        self.body = QWidget(page)
        b_lay = QVBoxLayout(self.body)
        b_lay.setContentsMargins(0, 0, 10, 0)
        self.view = chat_text(self.body)
        self.view.link_clicked.connect(self._click_href)
        b_lay.addWidget(self.view)
        page_lay.addWidget(self.body, 1)

        self.refresh()

    def _message_html(self, name, entry):
        msg, result = entry["msg"], entry["result"]
        details = ", ".join(x for x in (language_name(entry["language"]), t("your translation") if entry["fixed"] else "" if result else t(entry["why"])) if x)
        team_col = TEAMS.get(msg.channel, MUTED)
        links = []
        if self.app.settings["retry"] and not entry["fixed"]:
            links.append(_link(f"retry:{name}", t("Retry"), MUTED))
        unsure_on = self.app.unknown.marked(msg.text)
        links.append(_link(f"unsure:{name}", t("Unsure") + (" \u2713" if unsure_on else ""), ACCENT if unsure_on else MUTED))
        edit_label = t("Edit") if entry["fixed"] else t("Wrong?") if result else t("Translate")
        links.append(_link(f"edit:{name}", edit_label, MUTED))
        orig = f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(msg.text)}</div>" if result else ""
        return (
            f"<table width='100%' cellspacing='0' cellpadding='0' style='margin-top:10px;'>"
            f"<tr><td style='font-size:9pt; color:{MUTED};'>"
            f"{html.escape(entry['time'])}&nbsp;&nbsp;"
            f"<b style='color:{team_col};'>{html.escape(msg.name)}</b>"
            f"&nbsp;&nbsp;&nbsp;{html.escape(details)}</td>"
            f"<td align='right' style='font-size:9pt; white-space:nowrap;'>{'&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;'.join(links)}</td></tr></table>"
            f"<div style='font-size:11pt; color:{TEXT};'>{html.escape(result or msg.text)}</div>{orig}"
        )

    def _mine_html(self, name, row):
        lang_from = language_name(row["language"]) if row["language"] else t("Unknown language")
        head = f"{lang_from} \u2192 {language_name(row['target'])}"
        return (
            f"<table width='100%' cellspacing='0' cellpadding='0' style='margin-top:10px;'>"
            f"<tr><td style='font-size:9pt; color:{MUTED};'>{html.escape(head)}</td>"
            f"<td align='right' style='font-size:9pt;'>{_link(f'rm:{name}', t('Remove'), MUTED)}</td></tr></table>"
            f"<div style='font-size:11pt; color:{TEXT};'>{html.escape(row['translation'])}</div>"
            f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(row['message'])}</div>"
        )

    def _render(self, keep_scroll=False):
        bar = self.view.verticalScrollBar()
        old_val = bar.value()
        old_max = bar.maximum()
        at_top = old_val <= 0
        tab = self.which.get()
        if not self._order:
            msg = (
                t("No chat yet. Messages show up here as soon as someone writes in the game.")
                if tab == "chat"
                else t("Nothing here yet. If a translation is wrong, click Wrong? next to it and type a better one.")
            )
            self.view.setHtml(f"<div style='font-size:9pt; color:{MUTED};'>{html.escape(msg)}</div>")
        elif tab == "chat":
            self.view.setHtml("".join(self._message_html(n, self.shown[n]) for n in self._order))
        else:
            self.view.setHtml("".join(self._mine_html(n, self.shown[n]) for n in self._order))
        if keep_scroll and not at_top:
            bar.setValue(max(0, old_val + (bar.maximum() - old_max)))
        else:
            bar.setValue(0)

    def refresh(self):
        tab = self.which.get()
        if tab == "players":
            self.close()
            self.body.hide()
            self.players.show()
            self.show_players()
            return
        self.players.hide()
        self.body.show()
        self.shown = {}
        self._order = []
        if tab == "chat":
            for entry in self.app.history:
                name = f"entry{entry['id']}"
                self.shown[name] = entry
                self._order.insert(0, name)
        else:
            for i, row in enumerate(self.app.corrections.snapshot()):
                name = f"entry{i}"
                self.shown[name] = row
                self._order.insert(0, name)
        self._render(keep_scroll=False)
        self.count()

    def count(self):
        n = len(self.app.corrections)
        self.tabs["mine"].setText(t("My translations") + (f" ({n})" if n else ""))
        if self.which.get() == "players":
            self.show_players()

    def show_players(self):
        app, muted = self.app, self.app.settings["muted"]
        names = list(dict.fromkeys(muted[::-1] + [n for n in reversed(app.known_players()) if n not in muted]))[:max(40, len(muted))]
        state = [(n, n in muted) for n in names]
        if state == self.names:
            return
        self.names = state
        _clear_layout(self.player_area.layout())
        c = Card(self.player_area)
        if not names:
            c.row(t("Nobody has written anything yet"), t("Players show up here when they write in the chat."))
        for name, off in state:
            v = Var(not off)
            side = c.row(name[:50], t("Muted") if off else "")
            side.layout().addWidget(Switch(side, checked=v.get(), variable=v, command=lambda n=name, v=v: app.set_muted(n, not v.get())))

    def added(self, entry, gone):
        if self.which.get() != "chat":
            return
        if not self.shown:
            self.refresh()
            return
        name = f"entry{entry['id']}"
        self.shown[name] = entry
        self._order.insert(0, name)
        self.view.add_first(self._message_html(name, entry))
        if gone and (old := f"entry{gone['id']}") in self.shown:  # always the last one
            del self.shown[old]
            self._order.remove(old)
            self.view.drop_last()

    def _click_href(self, href):
        action, _, name = href.partition(":")
        if name not in self.shown:
            return
        if action == "rm":
            row = self.shown[name]
            self.app.uncorrect(row["message"], row["target"])
            self.refresh()
        elif action == "unsure":
            self.app.mark_unsure(self.shown[name])
            self._render(keep_scroll=True)
        elif action == "retry":
            self.ask_language(self.shown[name])
        elif action == "edit":
            self.edit(self.shown[name])

    def ask_language(self, entry):
        self.close()
        self.retrying = entry
        self.asked.setText(entry["msg"].text)
        self.right.set(entry["language"] or "")
        self.chooser.show()

    def retry(self, language):
        entry = self.retrying
        self.close()
        if entry:
            self.app.retry(entry, language)

    def changed(self, entry):
        name = f"entry{entry['id']}"
        if self.which.get() == "chat" and name in self.shown:
            self._render(keep_scroll=True)

    def edit(self, entry):
        self.close()
        self.editing = entry
        self.original.setText(entry["msg"].text)
        self.explain()
        self.text.set(entry["result"] or "")
        self.editor.show()
        self.entry.setFocus()
        self.entry.selectAll()

    def explain(self):
        app = self.app
        shared = bool(app.sharer.url and app.settings["share"])
        self.hint.setText(
            t("Your translation ({language}). The app will use it from now on.", language=language_name(self.editing["target"]))
            + ("\n" + t("It is also sent to the developers after this session, without names.") if shared else "")
        )
        self.send.setVisible(bool(app.sharer.url and not shared))

    def ask_send(self):
        self.app.ask_share()
        if self.editing:
            self.explain()

    def save(self):
        s = " ".join(self.text.get().split())[:300]
        if self.editing and s and s != self.editing["result"]:
            self.app.correct(self.editing, s)
        self.close()
        self.refresh()

    def close(self):
        self.editing = self.retrying = None
        self.editor.hide()
        self.chooser.hide()
