"""Sending the list of unknown phrases by hand: a new issue on the app's GitHub page, filled in, which the user checks and submits."""
import csv
import io
from urllib.parse import urlencode

from . import __version__
from .lang import mark, t
from .share import safe_to_share
from .unknown import first
from .update import repo

FIELDS = ["times_seen", "language", "message", "app_translation", "why", "better_translation"]
ROWS, LINK = 300, 7000  # browsers and GitHub refuse very long links
PASTE = mark("Click in this box, press Ctrl+A and then Ctrl+V: the list is on your clipboard.")


def make(rows, target, names=()):
    """(number of phrases, text for the clipboard, link). Messages that seem to contain personal details are left out."""
    chosen = [r for r in sorted(rows, key=first) if all(safe_to_share(str(r.get(k, "")).removeprefix("'"), names) for k in ("message", "better_translation"))][:ROWS]
    out = io.StringIO()
    w = csv.DictWriter(out, FIELDS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows({k: str(r.get(k, "")).replace("`", "'")[:400] for k in FIELDS} for r in chosen)
    text = f"Phrases the app did not understand. Translated to {target}, app version {__version__}.\n\n```csv\n{out.getvalue()}```\n"
    link = lambda body: f"https://github.com/{repo()}/issues/new?" + urlencode({"title": f"Unknown phrases ({len(chosen)})", "body": body})
    return len(chosen), text, link(text) if len(link(text)) <= LINK else link(t(PASTE))


def read(body):
    """The rows in an issue that was made this way."""
    found = []
    for part in body.replace("\r\n", "\n").split("```csv\n")[1:]:
        found += [r for r in csv.DictReader(io.StringIO(part.split("```")[0])) if r.get("message") and None not in r]
    return found
