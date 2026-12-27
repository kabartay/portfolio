"""Build public/feed.xml (RSS 2.0) from the blog cards in public/blog.html.

Run from the repo root after adding or retitling a post:
    python3 scripts/build_feed.py
"""
from datetime import datetime, timezone
from email.utils import format_datetime
from html import unescape
import json
from pathlib import Path
import re
from xml.sax.saxutils import escape

SITE = "https://www.organokov.com"
ROOT = Path(__file__).resolve().parent.parent / "public"
POSTS = json.loads((Path(__file__).resolve().parent / "posts.json").read_text())["posts"]
CARD = re.compile(
    r'<article class="blog-card.*?href="(?P<href>/blog/[^"]+)"[^>]*>(?P<title>.*?)</a>.*?'
    r'<p class="blog-excerpt[^"]*"[^>]*>(?P<excerpt>.*?)</p>.*?'
    r'<div class="blog-meta">\s*<span>(?P<date>[^<]+)</span>',
    re.S,
)


def text(fragment: str) -> str:
    """Strip tags and collapse whitespace, decoding HTML entities."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def main() -> None:
    posts = []
    for m in CARD.finditer((ROOT / "blog.html").read_text()):
        date = datetime.strptime(m["date"].strip(), "%b %d, %Y").replace(tzinfo=timezone.utc)
        posts.append((date, text(m["title"]), SITE + m["href"], text(m["excerpt"]), POSTS.get(m["href"].rsplit("/", 1)[1], {}).get("tags", [])))
    if not posts:
        raise SystemExit("no blog cards found in public/blog.html")
    posts.sort(key=lambda p: p[0], reverse=True)
    items = "".join(
        f"""
    <item>
      <title>{escape(title)}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <pubDate>{format_datetime(date)}</pubDate>
      <description>{escape(excerpt)}</description>{"".join(f"{chr(10)}      <category>{escape(t)}</category>" for t in tags)}
    </item>"""
        for date, title, url, excerpt, tags in posts
    )
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Mukharbek Organokov · Blog</title>
    <link>{SITE}/blog</link>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Posts on production ML, MLOps, LLM serving, and my own projects.</description>
    <language>en</language>
    <lastBuildDate>{format_datetime(posts[0][0])}</lastBuildDate>{items}
  </channel>
</rss>
"""
    (ROOT / "feed.xml").write_text(feed)
    print(f"feed.xml: {len(posts)} posts")


if __name__ == "__main__":
    main()
