"""forum_data/translated.jsonl -> forum_data/russian_posts.html (searchable, opens in any browser)."""
import html, json
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "forum_data"
rows = list({json.loads(l)["url"]: json.loads(l) for l in open(OUT / "translated.jsonl", encoding="utf-8")}.values())
e = html.escape
body = "".join(f'<tr><td><a href="{e(r["url"])}">open</a><td>{e(r["english"])}<td>{e(r["text"])}' for r in rows)
(OUT / "russian_posts.html").write_text(f"""<!doctype html><meta charset="utf-8"><title>CS2 forum: Russian posts</title>
<style>body{{font:15px/1.45 "Segoe UI",sans-serif;margin:24px;background:#101418;color:#e8edf2}}input{{font:inherit;padding:8px;width:min(420px,90%);margin-bottom:14px}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}td{{padding:8px;border-top:1px solid #2a333c;vertical-align:top;white-space:pre-wrap;overflow-wrap:anywhere}}
td:first-child{{width:46px}}td:last-child{{color:#9fb0bf}}a{{color:#7ab8ff}}</style>
<h1>{len(rows)} Russian posts, machine translated</h1><input id=q placeholder="Search Russian or English"><table>{body}</table>
<script>const r=[...document.querySelectorAll("tr")];q.oninput=()=>{{const s=q.value.toLowerCase();r.forEach(x=>x.hidden=!x.textContent.toLowerCase().includes(s))}}</script>""", "utf-8")
print(len(rows), "posts exported")
