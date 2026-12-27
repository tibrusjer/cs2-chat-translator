"""Callouts in voice chat that a speech model writes as ordinary words: "Wanna go be?" is "Wanna go B?".

The rules come from what Parakeet and Whisper wrote for spoken callouts. Each one needs words around it that make the callout the likely meaning; "Go away" and
"Russia" stay, because nobody can tell them from "Go A" and "Rush A"."""
import difflib
import json
import os
import re
import threading
from pathlib import Path

from .corrections import key

END = r"(?=\s*(?:[.,!?;]|$))"
DO = (r"(?:go|goin|going|rush|rushing|push|pushing|rotate|rotating|smoke|smoking|fake|faking|play|playing|hold|holding|take|check|watch|cover|hit|plant|planting|stack|defend|execute)"
      r"(?: back)?(?: to| on| at)?")
COUNT = r"(?:\d|one|two|three|four|five)"
SOMEONE = rf"(?:{COUNT}|is|are|he's|they're|all|bomb|last|guys|enemy|enemies)"

ENGLISH = [(re.compile(pattern, re.I), new) for pattern, new in (
    (r"\b(g)obi\b", r"\1o B"),
    (rf"\b(?!going to )({DO}) (?:be|bee)\b(?=\s*(?:[.,!?;]|$)|,? (?:with me|guys|again|now|fast|please|together|and|or|bro)\b)", r"\1 B"),
    (rf"\b({SOMEONE} (?:on|at)) (?:be|bee|b){END}", r"\1 B"),
    (rf"\b({DO}|{COUNT}) (?:be|bee) (short|long|site|main|apps|apartments|doors|tunnels|ramp|halls)\b", r"\1 B \2"),
    (rf"(^|[,.!?;] )(?:be|bee) (site|main|apps|apartments|tunnels|halls){END}", r"\1B \2"),  # not "they could be apps": in the apartments
    (rf"\b({DO}|{COUNT}) belong{END}", r"\1 B long"),
    (rf"\b(is|are|he's|they're) beside{END}", r"\1 B site"),
    (rf"\b({COUNT})[ -]?([ab])[ -](site|side|sight|short|long|main)\b", lambda m: f"{m[1]} {m[2].upper()} {'site' if m[3].lower() in ('side', 'sight') else m[3]}"),
    (rf"\bb[ -](?:side|sight){END}", "B site"),
    (rf"(?<!what )\ba (?:site|sight){END}", "A site"),
    (rf"\b({DO}|(?:on|at)) a{END}", r"\1 A"),
    (rf"\bgo along{END}", "go A long"),
    (rf"\bcome (?:be|bee){END}", "come B"),  # not "come be with me"
    (rf"\b({COUNT}) amen{END}", r"\1 A main"),
    (rf"\bbomb along{END}", "bomb A long"),
    (r"\ba[ -]?(?:wp|v[ -]?p)\b", "AWP"),
    (rf"\bAWP[ -]?(?:mid|med){END}", "AWP mid"),
    (r"\bc t\b", "CT"),
    (r"\bt[ -]span\b", "T spawn"),
    (r"\becho(?= (?:round|this)\b)", "eco"),
    (rf"\b(full|force|let's|should|we|we're|another|on) echo{END}", r"\1 eco"),
    (r"\bdiffus(?=(?:e|es|ed|er|ing)\b)", "defus"),
    (r"^(?:does|dust) (?:two|too|to|tool)(?=\W*$)", "Dust 2"),
)]
B, A = r"(?:be|beh|bee|bé|bê)", r"(?:a|ah)"
OTHERS = {  # the name of the letter, after a word for "to" or "on"
    "Russian": [(re.compile(r"(?<!\w)бэ(?!\w)", re.I), "Б"), (re.compile(r"(?<!\w)(на|с|раш|пуш) (?:би|бе)(?!\w)", re.I), r"\1 Б")],
    "Polish": [(re.compile(rf"\b(na|z|rush) {B}{END}", re.I), r"\1 B")],
    "German": [(re.compile(rf"\b(auf|nach|zu|bei|rush) {B}{END}", re.I), r"\1 B")],
    "Portuguese": [(re.compile(rf"\b(no|pro|para o|ao|rush) {B}{END}", re.I), r"\1 B")],
}
OTHERS["Ukrainian"] = OTHERS["Russian"]
OTHERS["Spanish"] = [(re.compile(rf"\b(en|a|al|para|no|rush) {B}{END}", re.I), r"\1 B")]
UNCLEAR = [(re.compile(rf"\b(na) {B}{END}", re.I), r"\1 B"), (re.compile(rf"\b(no) (?:bé|bê){END}", re.I), r"\1 B")]  # too short to tell the language, but not English


def callouts(text, language):
    """What was probably said. language: its name, or None when it is not clear."""
    said = text
    for pattern, new in ENGLISH + UNCLEAR if language in ("English", None) else OTHERS.get(language, ()):
        text = pattern.sub(new, text)
    return text if text == said else text[:1].upper() + text[1:]


def _bare(word):
    return word.strip(".,!?;:\"").lower()


def differences(heard, said):
    """[(words as they were heard, as they were said)]. Each has the words before it too, back to one that is not tiny: "go be" says little, "wanna go be" enough.
    Empty when so much is different, or a word is missing, that only the whole line can be learned."""
    a, b, found = heard.split(), said.split(), []
    steps = [s for s in difflib.SequenceMatcher(None, [_bare(w) for w in a], [_bare(w) for w in b], autojunk=False).get_opcodes() if s[0] != "equal"]
    if len(a) < 3 or any(s[0] != "replace" for s in steps) or sum(s[2] - s[1] for s in steps) * 2 > len(a):
        return []
    for _, i, end, j, stop in steps:
        same = next((n for n in range(min(i, j) + 1) if n == min(i, j) or _bare(a[i - n - 1]) != _bare(b[j - n - 1])), 0)  # words before it that are the same in both
        back = next((n for n in range(1, min(same, 3) + 1) if len(_bare(a[i - n])) > 3), min(same, 3))
        after = 1 if not back and end < len(a) and stop < len(b) and _bare(a[end]) == _bare(b[stop]) else 0
        one, other = [_bare(w) for w in a[i - back:end + after]], [w.strip(".,!?;:\"") for w in b[j - back:stop + after]]
        if len(one) < 2 or not other:
            return []
        found.append((" ".join(one), " ".join(other)))
    return found


class Learned:
    """What the user corrected on the Voice page. Stays on this PC."""
    MOST = 500

    def __init__(self, path):
        self.path, self.rows, self.lock = Path(path), [], threading.Lock()  # {"heard", "said", "line"}: newest last; line: only when it is all that was said
        try:
            for r in json.loads(self.path.read_text("utf-8")):
                if isinstance(r["heard"], str) and r["heard"].strip() and isinstance(r["said"], str) and r["said"].strip():
                    self.rows.append({"heard": r["heard"], "said": r["said"], "line": bool(r["line"])})
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            try:
                os.replace(self.path, self.path.with_suffix(".damaged.json"))  # so that it is not overwritten
            except OSError:
                pass

    def __len__(self):
        with self.lock:
            return len(self.rows)

    def snapshot(self):
        with self.lock:
            return list(self.rows)

    def learn(self, heard, said):
        new = [{"heard": a, "said": b, "line": False} for a, b in differences(heard, said)] or [{"heard": heard, "said": said, "line": True}]
        with self.lock:
            known = {(key(r["heard"]), r["line"]) for r in new}
            self.rows = [*(r for r in self.rows if (key(r["heard"]), r["line"]) not in known), *new][-self.MOST:]
            self._save()

    def remove(self, row):
        with self.lock:
            self.rows = [r for r in self.rows if r != row]
            self._save()

    def _save(self):
        temp = self.path.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps(self.rows, ensure_ascii=False, indent=1), "utf-8")
            os.replace(temp, self.path)
        except OSError:
            temp.unlink(missing_ok=True)
            raise

    def fix(self, text):
        rows = self.snapshot()[::-1]
        whole = next((r["said"] for r in rows if r["line"] and key(r["heard"]) == key(text)), None)
        if whole:
            return whole
        for r in rows:
            if not r["line"]:
                words = r"[\s,]+".join(map(re.escape, r["heard"].split()))
                same = _bare(r["heard"].split()[0]) == _bare(r["said"].split()[0])  # that word stays as it is, capital or not
                text = re.sub(rf"(?<!\w){words}(?!\w)", lambda m: (m[0][0] if same or m[0][0].isupper() and r["said"][0].lower() == m[0][0].lower() else r["said"][0]) + r["said"][1:], text, flags=re.I)
        return text
