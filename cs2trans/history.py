"""The chat of this session, its players, and the user's own translations. The chat is one text field, so that hundreds of messages stay fast."""
import tkinter as tk
from tkinter import ttk

from .lang import name as language_name, names as language_names, t
from .style import TEAMS
from .widgets import ACCENT, BACK, FONT, LINE, MUTED, TEXT, Card, Pick, Scroll


EDGE = 26  # free space at the right on every page: where the scroll bar is on pages that have one


def chat_text(parent, k):
    """The text field that messages are written in, newest at the top."""
    view = tk.Text(parent, bg=BACK, fg=TEXT, font=(FONT, 11), wrap="word", borderwidth=0, highlightthickness=0, padx=round(4 * k), pady=round(4 * k), cursor="arrow",
                   selectbackground=LINE, selectforeground=TEXT, insertwidth=0, state="disabled", width=10, height=5)
    bar = ttk.Scrollbar(parent, command=view.yview)
    view.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    view.pack(side="left", fill="both", expand=True, padx=(0, round(10 * k)))
    view.bind("<Configure>", lambda e: view.configure(tabs=(e.width - round(12 * k), "right")))
    view.tag_configure("head", font=(FONT, 9), foreground=MUTED, spacing1=round(10 * k))
    view.tag_configure("small", font=(FONT, 9), foreground=MUTED)
    return view


class VoiceList:
    """What was said in voice chat, on the Voice page."""

    def __init__(self, parent, app):
        self.app, self.frame, self.shown, self.count, self.editing, self.mine = app, ttk.Frame(parent), {}, 0, None, False
        k = parent._root().k
        # shown while a line is being corrected
        self.editor = ttk.Frame(self.frame)
        c = Card(self.editor)
        c.box.pack_configure(padx=(0, round(EDGE * k)))
        ttk.Label(c.box, text=t("What was really said?"), style="Card.TLabel").pack(anchor="w", pady=(round(8 * k), round(6 * k)))
        row = ttk.Frame(c.box, style="In.TFrame")
        row.pack(fill="x", pady=(0, round(6 * k)))
        self.text = tk.StringVar(parent)
        ttk.Button(row, text=t("Cancel"), command=self.close).pack(side="right")
        ttk.Button(row, text=t("Save"), style="Accent.TButton", command=self.save).pack(side="right", padx=round(8 * k))
        self.entry = ttk.Entry(row, textvariable=self.text)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _: self.save())
        self.entry.bind("<Escape>", lambda _: self.close())
        low = ttk.Frame(c.box, style="In.TFrame")
        low.pack(fill="x", pady=(0, round(8 * k)))
        self.saved = ttk.Button(low, command=lambda: self.show(True))
        ttk.Label(low, text=t("Write it in the language that was spoken. The app corrects the same words from now on. This stays on your PC."), style="Card.Muted.TLabel", wraplength=round(420 * k), justify="left").pack(side="left")
        self.body = ttk.Frame(self.frame)
        self.body.pack(fill="both", expand=True)
        view = self.view = chat_text(self.body, k)
        view.tag_configure("link", foreground=MUTED)
        view.tag_configure("hot", foreground=ACCENT)
        view.tag_bind("link", "<Enter>", self._over)
        view.tag_bind("link", "<Leave>", self._over)
        view.tag_bind("link", "<ButtonRelease-1>", self._click)
        self.show(False)

    def _over(self, event):
        view = self.view
        view.tag_remove("hot", "1.0", "end")
        view["cursor"] = "arrow"
        if "Enter" in str(event.type) and (word := view.tag_prevrange("link", "current +1c")):
            view.tag_add("hot", *word)
            view["cursor"] = "hand2"

    def show(self, mine):
        """What was said, or the user's own corrections."""
        self.close()
        self.mine, self.shown = mine, {}
        self.view["state"] = "normal"
        self.view.delete("1.0", "end")
        for name in self.view.tag_names():
            if name.startswith("said"):
                self.view.tag_delete(name)
        self.view["state"] = "disabled"
        for entry in self.app.misheard.snapshot() if mine else self.app.voices:
            self._add(entry)
        self.empty = not self.shown
        if mine:
            self.shown["saidback"] = None
            self._write([("\t", "head"), (t("Back to voice chat"), "head", "link", "saidback"), ("\n", "head")])
        elif self.empty:
            self._write([(t("Nothing heard yet. What teammates say in the game shows up here and in the overlay."), "small")])
        self.view.yview_moveto(0)

    def _click(self, event):
        name = next((n for n in self.view.tag_names(f"@{event.x},{event.y}") if n in self.shown), None)
        if name == "saidback":
            self.show(False)
        elif name and self.mine:
            self.app.misheard.remove(self.shown[name])
            self.show(True)
        elif name:
            self.edit(self.shown[name])

    def edit(self, entry):
        self.editing = entry
        self.text.set(entry["msg"].text)
        n = len(self.app.misheard)
        self.saved["text"] = t("My corrections") + f" ({n})"
        self.saved.pack(side="right") if n else self.saved.pack_forget()
        self.editor.pack(fill="x", before=self.body)
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def save(self):
        entry, said = self.editing, " ".join(self.text.get().split())[:300]
        self.close()
        if entry and said and said != entry["msg"].text:
            self.app.rehear(entry, said)

    def close(self):
        self.editing = None
        self.editor.pack_forget()

    def changed(self, entry):
        """A line that was corrected, in the place where it is."""
        name = next((n for n, e in self.shown.items() if e is entry), None)
        if name and not self.mine:
            start, end = (str(self.view.tag_ranges(name)[i]) for i in (0, -1))
            self.view["state"] = "normal"
            self.view.delete(start, end)
            self._write(self._line(entry, name), start)

    def _write(self, parts, at="1.0"):
        self.view["state"] = "normal"
        self.view.insert(at, *[x for text, *tags in parts for x in (text, tuple(tags))])
        self.view["state"] = "disabled"

    def _add(self, entry):
        self.count += 1
        name = f"said{self.count}"
        self.shown[name] = entry
        self._write(self._line(entry, name))

    def _line(self, entry, name):
        if self.mine:
            return [(t("The whole sentence") if entry["line"] else t("These words"), "head", name), ("\t", "head", name), (t("Remove"), "head", "link", name), ("\n", "head", name), (entry["said"] + "\n", name), (entry["heard"] + "\n", "small", name)]
        text, result = entry["msg"].text, entry["result"]
        details = language_name(entry["language"]) if result else t(entry["why"] or "not shown: nothing to translate")
        if entry["msg"].name == "Discord":
            details = f"Discord   {details or ''}"
        return [(f"{entry['time']}   {details or ''}", "head", name), ("\t", "head", name), (t("Misheard"), "head", "link", name), ("\n", "head", name), ((result or text) + "\n", name), *([(text + "\n", "small", name)] if result else [])]

    def added(self, entry):
        if self.mine:
            return
        if self.empty or int(self.view.index("end").split(".")[0]) > 2000 and not self.editing:  # now and then only the last ones again
            self.show(False)
            return
        at_top = self.view.yview()[0] <= 0
        self._add(entry)
        if at_top:
            self.view.yview_moveto(0)


class HistoryPage:
    def __init__(self, page, app):
        self.app, self.root, self.editing, self.shown = app, page._root(), None, {}
        k = self.root.k
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=(0, round(8 * k)))
        self.which = tk.StringVar(page, value="chat")
        self.tabs = {}
        for value, tip in (("chat", t("The last 200 messages since the app was started, newest first. They are not saved, and are gone when you close the app. Click Wrong? to correct a translation, or Unsure to put the message in the list of phrases to translate later.")),
                           ("players", t("Mute players: everything they write is hidden, on screen and on your stream.")),
                           ("mine", t("Translations you corrected. The app uses them instead of its own."))):
            b = self.tabs[value] = ttk.Radiobutton(bar, value=value, variable=self.which, style="PageChoice.TRadiobutton", command=self.refresh)
            b.pack(side="left", padx=(0, round(8 * k)))
            self.root.tip.add(tip, b)
        self.tabs["chat"]["text"], self.tabs["players"]["text"] = t("Messages"), t("Players")
        for text, do, tip in ((t("Write a reply"), app.reply.open, t("Type in your own language. The translation is copied, so you can paste it in the game chat with Ctrl+V.")),):
            b = ttk.Button(bar, text=text, style="Page.TButton", command=do)
            b.pack(side="right", padx=(round(8 * k), round(EDGE * k)))
            self.root.tip.add(tip, b)
        # shown while a translation is being corrected
        self.editor = ttk.Frame(page)
        c = Card(self.editor)
        c.box.pack_configure(padx=(0, round(EDGE * k)))
        self.original = ttk.Label(c.box, style="Card.TLabel", wraplength=round(620 * k), justify="left")
        self.original.pack(anchor="w", pady=(round(8 * k), round(6 * k)))
        row = ttk.Frame(c.box, style="In.TFrame")
        row.pack(fill="x", pady=(0, round(6 * k)))
        self.text = tk.StringVar(page)
        ttk.Button(row, text=t("Cancel"), command=self.close).pack(side="right")
        ttk.Button(row, text=t("Save"), style="Accent.TButton", command=self.save).pack(side="right", padx=round(8 * k))
        self.entry = ttk.Entry(row, textvariable=self.text)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _: self.save())
        self.entry.bind("<Escape>", lambda _: self.close())
        low = ttk.Frame(c.box, style="In.TFrame")
        low.pack(fill="x", pady=(0, round(8 * k)))
        self.send = ttk.Button(low, text=t("Send my corrections too"), command=self.ask_send)
        self.hint = ttk.Label(low, style="Card.Muted.TLabel", wraplength=round(420 * k), justify="left")
        self.hint.pack(side="left")

        # shown while the language of a message is being corrected
        self.chooser, self.retrying, self.right = ttk.Frame(page), None, tk.StringVar(page)
        self.chooser.unlisted = lambda: True  # not a setting, so not in the search
        c = Card(self.chooser)
        c.box.pack_configure(padx=(0, round(EDGE * k)))
        self.asked = ttk.Label(c.box, style="Card.TLabel", wraplength=round(620 * k), justify="left")
        self.asked.pack(anchor="w", pady=(round(8 * k), 0))
        side = c.row(t("Which language is this?"), t("It is translated again. The app remembers it for this message until you close the app."), words_width=300)
        Pick(side, self.right, list(language_names()), self.retry, label=lambda n: language_name(n) or t("Choose")).pack(side="left", padx=(0, round(8 * k)))
        ttk.Button(side, text=t("Cancel"), command=self.close).pack(side="left")

        self.players, self.names = ttk.Frame(page), None
        self.players.unlisted = lambda: True
        self.player_area = Scroll(self.players)
        self.player_area.pack(fill="both", expand=True)
        self.player_area = self.player_area.inside
        self.body = ttk.Frame(page)
        self.body.pack(fill="both", expand=True)
        view = self.view = chat_text(self.body, k)
        view.tag_configure("name", font=(FONT, 9, "bold"))
        for channel, color in TEAMS.items():
            view.tag_configure("team" + channel, foreground=color)
        view.tag_configure("link", foreground=MUTED)
        view.tag_configure("on", foreground=ACCENT)
        view.tag_configure("hot", foreground=ACCENT)
        view.tag_bind("link", "<Enter>", self._over)
        view.tag_bind("link", "<Leave>", self._over)
        view.tag_bind("link", "<ButtonRelease-1>", self._click)
        self.refresh()

    def _write(self, at, name, parts):
        """parts: (text, tags). name marks the whole entry, so that a click and the clean-up can find it."""
        view = self.view
        view["state"] = "normal"
        view.insert(at, *[x for text, *tags in parts for x in (text, (*tags, name))])
        view["state"] = "disabled"

    def _message(self, entry):
        msg, result = entry["msg"], entry["result"]
        details = ", ".join(x for x in (language_name(entry["language"]), t("your translation") if entry["fixed"] else "" if result else t(entry["why"])) if x)
        parts = [(f"{entry['time']}  ", "head"), (msg.name, "head", "name", "team" + msg.channel), (f"   {details}", "head"), ("\t", "head"),
                 *([(t("Retry"), "head", "link", "retry"), ("     ", "head")] if self.app.settings["retry"] and not entry["fixed"] else []), self._unsure(entry), ("     ", "head"), (t("Edit") if entry["fixed"] else t("Wrong?") if result else t("Translate"), "head", "link"), ("\n", "head"), ((result or msg.text) + "\n",)]
        return parts + ([(msg.text + "\n", "small")] if result else [])

    def _unsure(self, entry):
        on = self.app.unknown.marked(entry["msg"].text)
        return (t("Unsure") + (" \u2713" if on else ""), "head", "link", "unsure", *(["on"] if on else []))

    def _mark(self, entry):
        """Changes only the word itself, everywhere this message is shown, so the list does not move."""
        self.app.mark_unsure(entry)
        view, same = self.view, entry["msg"].text.lower()
        view["state"] = "normal"
        for name, e in self.shown.items():
            if e["msg"].text.lower() == same:
                word = view.tag_nextrange("unsure", *(view.tag_ranges(name)[i] for i in (0, -1)))
                text, *tags = self._unsure(e)
                view.delete(*word)
                view.insert(word[0], text, (*tags, name))
        view["state"] = "disabled"

    def _over(self, event):
        """The word under the mouse lights up. Quiet otherwise, as there is one for every message."""
        view = self.view
        view.tag_remove("hot", "1.0", "end")
        view["cursor"] = "arrow"
        if "Enter" in str(event.type) and (word := view.tag_prevrange("link", "current +1c")):
            view.tag_add("hot", *word)
            view["cursor"] = "hand2"

    def refresh(self):
        players = self.which.get() == "players"
        if players:
            self.close()
            self.body.pack_forget()
            self.players.pack(fill="both", expand=True)
            self.show_players()
            return
        self.players.pack_forget()
        self.body.pack(fill="both", expand=True)
        self.view["state"] = "normal"
        self.view.delete("1.0", "end")
        for name in self.view.tag_names():
            if name.startswith("entry"):
                self.view.tag_delete(name)
        self.view["state"] = "disabled"
        self.shown = {}
        if self.which.get() == "chat":
            for entry in self.app.history:
                self.shown[f"entry{entry['id']}"] = entry
                self._write("1.0", f"entry{entry['id']}", self._message(entry))
            if not self.shown:
                self._write("1.0", "entry", [(t("No chat yet. Messages show up here as soon as someone writes in the game."), "small")])
        else:
            for i, row in enumerate(self.app.corrections.snapshot()):
                self.shown[f"entry{i}"] = row
                self._write("1.0", f"entry{i}", [(f"{language_name(row['language']) if row['language'] else t('Unknown language')} → {language_name(row['target'])}", "head"), ("\t", "head"), (t("Remove"), "head", "link"), ("\n", "head"),
                                                 (row["translation"] + "\n",), (row["message"] + "\n", "small")])
            if not self.shown:
                self._write("1.0", "entry", [(t("Nothing here yet. If a translation is wrong, click Wrong? next to it and type a better one."), "small")])
        self.count()
        self.view.yview_moveto(0)

    def count(self):
        n = len(self.app.corrections)
        self.tabs["mine"]["text"] = t("My translations") + (f" ({n})" if n else "")
        if self.which.get() == "players":
            self.show_players()

    def show_players(self):
        app, muted = self.app, self.app.settings["muted"]
        names = list(dict.fromkeys(muted[::-1] + [n for n in reversed(app.known_players()) if n not in muted]))[:max(40, len(muted))]
        state = [(n, n in muted) for n in names]
        if state == self.names:
            return
        self.names = state
        for w in self.player_area.winfo_children():
            w.destroy()
        c = Card(self.player_area)
        if not names:
            c.row(t("Nobody has written anything yet"), t("Players show up here when they write in the chat."))
        for name, off in state:
            v = tk.BooleanVar(self.root, value=not off)
            b = ttk.Checkbutton(c.row(name[:50], t("Muted") if off else ""), variable=v, style="Switch.TCheckbutton", command=lambda n=name, v=v: app.set_muted(n, not v.get()))
            b.variable = v
            b.pack()

    def added(self, entry, gone):
        """A new chat message. Someone who is reading further down is not moved."""
        if self.which.get() != "chat":
            return
        if not self.shown:
            self.refresh()
            return
        at_top = self.view.yview()[0] <= 0
        name = f"entry{entry['id']}"
        self.shown[name] = entry
        self._write("1.0", name, self._message(entry))
        if gone and (old := f"entry{gone['id']}") in self.shown:
            self.view["state"] = "normal"
            self.view.delete(*self.view.tag_ranges(old)[::len(self.view.tag_ranges(old)) - 1])
            self.view["state"] = "disabled"
            self.view.tag_delete(old)
            del self.shown[old]
        if at_top:
            self.view.yview_moveto(0)

    def _click(self, event):
        name = next((n for n in self.view.tag_names(f"@{event.x},{event.y}") if n in self.shown), None)
        if not name:
            return
        if self.which.get() == "mine":
            row = self.shown[name]
            self.app.uncorrect(row["message"], row["target"])
            self.refresh()
        elif "unsure" in self.view.tag_names(f"@{event.x},{event.y}"):
            self._mark(self.shown[name])
        elif "retry" in self.view.tag_names(f"@{event.x},{event.y}"):
            self.ask_language(self.shown[name])
        else:
            self.edit(self.shown[name])

    def ask_language(self, entry):
        self.close()
        self.retrying = entry
        self.asked["text"] = entry["msg"].text
        self.right.set(entry["language"] or "")
        self.chooser.pack(fill="x", before=self.body)

    def retry(self, language):
        entry = self.retrying
        self.close()
        if entry:
            self.app.retry(entry, language)

    def changed(self, entry):
        """A message that was translated again, in the place where it is."""
        name, view = f"entry{entry['id']}", self.view
        if self.which.get() != "chat" or name not in self.shown:
            return
        start, end = (str(view.tag_ranges(name)[i]) for i in (0, -1))
        view["state"] = "normal"
        view.delete(start, end)
        self._write(start, name, self._message(entry))

    def edit(self, entry):
        self.close()
        self.editing = entry
        self.original["text"] = entry["msg"].text
        self.explain()
        self.text.set(entry["result"] or "")
        self.editor.pack(fill="x", before=self.body)
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def explain(self):
        """Under the field: what happens with a correction."""
        app, shared = self.app, self.app.sharer.url and self.app.settings["share"]
        self.hint["text"] = t("Your translation ({language}). The app will use it from now on.", language=language_name(self.editing["target"])) + (
            "\n" + t("It is also sent to the developers after this session, without names.") if shared else "")
        self.send.pack(side="right") if app.sharer.url and not shared else self.send.pack_forget()

    def ask_send(self):
        self.app.ask_share()  # says what is sent, and asks
        if self.editing:
            self.explain()

    def save(self):
        text = " ".join(self.text.get().split())[:300]
        if self.editing and text and text != self.editing["result"]:
            self.app.correct(self.editing, text)
        self.close()
        self.refresh()

    def close(self):
        self.editing = self.retrying = None
        self.editor.pack_forget()
        self.chooser.pack_forget()
