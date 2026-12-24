"""Callouts in voice chat that a speech model writes as ordinary words: "Wanna go be?" is "Wanna go B?".

The rules come from what Parakeet and Whisper wrote for spoken callouts. Each one needs words around it that make the callout the likely meaning; "Go away" and
"Russia" stay, because nobody can tell them from "Go A" and "Rush A"."""
import re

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
    (r"\ba[ -]?wp\b", "AWP"),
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
OTHERS["Ukrainian"], OTHERS["Spanish"] = OTHERS["Russian"], OTHERS["Portuguese"]
UNCLEAR = [(re.compile(rf"\b(na) {B}{END}", re.I), r"\1 B"), (re.compile(rf"\b(no) (?:bé|bê){END}", re.I), r"\1 B")]  # too short to tell the language, but not English


def callouts(text, language):
    """What was probably said. language: its name, or None when it is not clear."""
    said = text
    for pattern, new in ENGLISH + UNCLEAR if language in ("English", None) else OTHERS.get(language, ()):
        text = pattern.sub(new, text)
    return text if text == said else text[:1].upper() + text[1:]
