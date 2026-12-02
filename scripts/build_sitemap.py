"""Keep the <lastmod> dates in public/sitemap.xml in step with the blog posts.

Each post's <lastmod> becomes its dateModified, or its datePublished when it has no update,
read from the JSON-LD that build_post_schema.py writes. The /blog page gets the newest of
those dates. Other entries, and which URLs are listed, are left alone: check_site.py checks
that every indexable page is in the sitemap.

Run from the repo root after build_post_schema.py:
    python3 scripts/build_sitemap.py
"""
from __future__ import annotations

from pathlib import Path
import re

SITE = "https://www.organokov.com"
ROOT = Path(__file__).resolve().parent.parent / "public"
SITEMAP = ROOT / "sitemap.xml"
DATE = re.compile(r'"(datePublished|dateModified)":\s*"(\d{4}-\d{2}-\d{2})')


def post_date(html: str) -> str | None:
    """The post's latest date: dateModified if present, else datePublished."""
    dates = dict(m.groups() for m in DATE.finditer(html))
    return dates.get("dateModified") or dates.get("datePublished")


def set_lastmod(xml: str, loc: str, date: str) -> str:
    """Set the <lastmod> of the <url> whose <loc> is `loc`; stop if that entry is missing."""
    pattern = re.compile(rf"(<loc>{re.escape(loc)}</loc>\s*<lastmod>)[^<]*(</lastmod>)")
    if not pattern.search(xml):
        raise SystemExit(f"sitemap.xml: no <lastmod> entry for {loc}")
    return pattern.sub(lambda m: m.group(1) + date + m.group(2), xml, count=1)


def main() -> None:
    xml = SITEMAP.read_text()
    dates = {}
    for path in sorted((ROOT / "blog").glob("*.html")):
        date = post_date(path.read_text())
        if date is None:
            raise SystemExit(f"{path.name}: no datePublished; run build_post_schema.py first")
        dates[path.stem] = date
        xml = set_lastmod(xml, f"{SITE}/blog/{path.stem}", date)
    xml = set_lastmod(xml, f"{SITE}/blog", max(dates.values()))
    if xml != SITEMAP.read_text():
        SITEMAP.write_text(xml)
    print(f"sitemap: {len(dates)} post dates, /blog {max(dates.values())}")


if __name__ == "__main__":
    main()
