"""Prints how every chat line in a console.log would be shown. Usage: try_log.py [console.log]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cs2trans.chatlog import find_console_log, parse_line
from cs2trans.translator import Translator
sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1] if len(sys.argv) > 1 else find_console_log()
tr, seen, n = Translator(), set(), 0
for line in open(path, encoding="utf-8", errors="replace"):
    m = parse_line(line)
    if not m: continue
    n += 1
    if m.text in seen: continue
    seen.add(m.text); t = time.time(); out = tr.translate(m.text)
    print(f"{(time.time()-t)*1000:4.0f}ms  {m.text}   =>  {out if out else '(unchanged)'}")
print(n, "chat messages")
