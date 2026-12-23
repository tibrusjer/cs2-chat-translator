"""Collects posts from the CS2 Steam forum. Keeps post text and link only, never usernames.

  forum_scan.py list    fetch the topic list      forum_scan.py posts   open threads (resumable)
  Results: russian_posts.jsonl (Cyrillic) or, with 'posts all', all_posts.jsonl (every language).
"""
import html, json, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "forum_data"
BASE = "https://steamcommunity.com"
RATE = 4.0  # requests per second, all threads together
CYR = re.compile(r"[\u0400-\u04ff]")
_lock, _next = threading.Lock(), [0.0]
_stop = threading.Event()


def get(url):
    for attempt in range(4):
        with _lock:
            wait = max(0, _next[0] - time.monotonic())
            _next[0] = max(_next[0], time.monotonic()) + 1 / RATE
        time.sleep(wait)
        if _stop.is_set():
            raise RuntimeError("stopped")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):  # Steam says slow down: pause everyone, give up if it persists
                if attempt == 2:
                    _stop.set()
                    raise RuntimeError(f"Steam refused with {e.code}")
                with _lock:
                    _next[0] = time.monotonic() + 30 * (attempt + 1)
            elif e.code == 404:
                return ""
        except OSError:
            time.sleep(2)
    raise RuntimeError("failed " + url)


def clean(fragment):
    fragment = re.sub(r"<blockquote.*?</blockquote>", " ", fragment, flags=re.S)  # quotes repeat other posts and names
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    text = re.sub(r"[ \t\r\xa0]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def listing():
    topics = {}
    for sub in (0, 1, 2):
        start = total = 0
        while start <= total:
            j = json.loads(get(f"{BASE}/forum/3381077/General/render/{sub}/?start={start}&count=50"))
            total = j.get("total_count", 0)
            for part in re.split(r'(?=<div[^>]*class="forum_topic )', j.get("topics_html", ""))[1:]:
                link = re.search(r'href="(https://steamcommunity\.com/app/730/discussions/\d+/(\d+)/)', part)
                if not link:
                    continue
                tip = html.unescape((re.search(r'data-tooltip-forum="(.*?)"', part, re.S) or ["", ""])[1])
                body = re.search(r'topic_hover_text">(.*?)</div>', tip, re.S)
                n = re.search(r'forum_topic_reply_count">.*?>\s*([\d,]+)\s*</div>', part, re.S)
                title = re.search(r'class="forum_topic_name[^"]*">(.*?)</div>', part, re.S)
                topics[link[2]] = {"url": link[1], "sub": sub, "replies": int(n[1].replace(",", "")) if n else -1,
                                   "title": clean(title[1]) if title else "", "preview": clean(body[1]) if body else ""}
            start += 50
        print(f"subforum {sub}: Steam says {total}, collected {sum(t['sub'] == sub for t in topics.values())}")
    (OUT / "topics.json").write_text(json.dumps(topics, ensure_ascii=False), "utf-8")
    return topics


def parse(page, url, first):
    posts = []
    if first:
        title = re.search(r'id="forum_op_topic_\d+">(.*?)</div>', page, re.S)
        op = re.search(r'id="forum_op_content_\d+">(.*?)<div class="forum_op_footer"', page, re.S)
        posts.append((url, "\n".join(clean(x[1]) for x in (title, op) if x)))
    for cid, body in re.findall(r'class="commentthread_comment_text" id="comment_content_(\d+)">(.*?)<div class="comment_footer_ctn"', page, re.S):
        posts.append((url + "#c" + cid, clean(body)))
    return posts


def posts(everything=False):
    topics = json.loads((OUT / "topics.json").read_text("utf-8"))
    done_file = OUT / ("done_all.txt" if everything else "done.txt")
    post_file = OUT / ("all_posts.jsonl" if everything else "russian_posts.jsonl")
    done = set(done_file.read_text().split()) if done_file.exists() else set()
    jobs = []
    for tid, t in topics.items():
        if not everything and t["replies"] == 0 and not CYR.search(t["title"] + t["preview"]):
            continue  # nothing Russian visible and no replies to look in
        jobs += [(f"{tid}:{p}", t["url"], p) for p in range(1, max(1, -(-t["replies"] // 15)) + 1)]
    todo = [j for j in jobs if j[0] not in done]
    print(f"{len(jobs)} pages, {len(todo)} to go", flush=True)
    stats, wl, began = {"pages": 0, "posts": 0, "ru": 0, "fail": 0}, threading.Lock(), time.time()

    def one(job):
        key, url, p = job
        if _stop.is_set():
            return
        try:
            found = parse(get(url + (f"?ctp={p}" if p > 1 else "")), url, p == 1)
        except RuntimeError as e:
            stats["fail"] += 1
            print(key, e, flush=True)
            return
        ru = [{"url": u, "text": x} for u, x in found if x and (everything or CYR.search(x))]
        with wl:
            with open(post_file, "a", encoding="utf-8") as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in ru)
            with open(done_file, "a") as f:
                f.write(key + "\n")
            stats["pages"] += 1; stats["posts"] += len(found); stats["ru"] += len(ru)
            if stats["pages"] % 200 == 0:
                print(stats, f"{time.time() - began:.0f}s", flush=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    print("finished", stats, f"{time.time() - began:.0f}s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    listing() if sys.argv[1] == "list" else posts("all" in sys.argv)
