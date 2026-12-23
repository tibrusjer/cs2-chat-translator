"""The user's own translations. They win over the slang lists and the model."""
import json
import os
import re
import threading
from pathlib import Path


def key(text):
    """The same message in another way of typing: capitals, "нууууб", smileys and full stops do not matter. A question mark does."""
    text = re.sub(r"([^\W\d_])\1{2,}", r"\1", " ".join(text.lower().replace("ё", "е").split()))
    return re.sub(r"[\s.,!()]+$", "", text) or text


class Corrections:
    def __init__(self, path):
        self.path, self.rows, self.lock = Path(path), {}, threading.Lock()  # (target language, key) -> row
        try:
            for r in json.loads(self.path.read_text("utf-8")):
                if all(isinstance(r[k], str) for k in ("target", "message", "translation")):
                    self.rows[r["target"], key(r["message"])] = {"language": "", **r}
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
            return list(self.rows.values())

    def find(self, message, target):
        with self.lock:
            return self.rows.get((target, key(message)))

    def set(self, message, language, translation, target):
        with self.lock:
            self.rows.pop((target, key(message)), None)  # newest last
            self.rows[target, key(message)] = {"target": target, "language": language or "", "message": message, "translation": translation}
            self._save()

    def remove(self, message, target):
        with self.lock:
            self.rows.pop((target, key(message)), None)
            self._save()

    def _save(self):
        temp = self.path.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps(list(self.rows.values()), ensure_ascii=False, indent=1), "utf-8")
            os.replace(temp, self.path)
        except OSError:
            temp.unlink(missing_ok=True)
            raise
