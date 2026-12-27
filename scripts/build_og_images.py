"""Render one 1200x630 share image per blog post and point each post's meta tags at it.

For every public/blog/<slug>.html this writes public/assets/og/<slug>.png from
scripts/og_template.html (the title from <h1 class="post-title"> and the reading time from
.post-meta), then sets og:image, twitter:image and any image alt/size tags in the post's
<head> to https://www.organokov.com/assets/og/<slug>.png. A card is skipped when its
title, reading time and the template are unchanged since the last run (hashes are kept in
public/assets/og/manifest.json), so reruns leave no diff.

Rendering uses headless Google Chrome with its own throwaway profile directory. The web font
loads from Google Fonts, so the first render needs network access. PNGs are quantised with
Pillow when it is importable, to stay small.

Run from the repo root after adding a post or changing its title, then rebuild the schema:
    python3 scripts/build_og_images.py
    python3 scripts/build_post_schema.py
"""
from html import escape, unescape
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Callable

SITE = "https://www.organokov.com"
REPO = Path(__file__).resolve().parent.parent
ROOT = REPO / "public"
TEMPLATE = REPO / "scripts" / "og_template.html"
OUT = ROOT / "assets" / "og"
MANIFEST = OUT / "manifest.json"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def text(fragment: str) -> str:
    """Strip tags and collapse whitespace, decoding HTML entities."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def read_post(path: Path, html: str) -> tuple[str, str]:
    """Return (title, reading time) of a post; the reading time is "" when absent."""
    m = re.search(r'<h1 class="post-title">(.*?)</h1>', html, re.S)
    if not m:
        raise SystemExit(f"{path.name}: no post title found")
    meta = re.search(r'<div class="post-meta">(.*?)</div>', html, re.S)
    spans = [text(s) for s in re.findall(r"<span>(.*?)</span>", meta.group(1))] if meta else []
    minutes = next((s for s in spans if s.endswith(("min read", "мин чтения"))), "")
    return text(m.group(1)), minutes


def card_hash(template: str, title: str, minutes: str) -> str:
    """Hash everything that shapes a card, so unchanged cards can be skipped."""
    return hashlib.sha256("\x00".join([template, title, minutes]).encode()).hexdigest()


def shrink(raw: Path, target: Path) -> None:
    """Quantise `raw` to a 256-colour PNG at `target` when Pillow is available, else copy it."""
    try:
        from PIL import Image
    except ImportError:
        shutil.copyfile(raw, target)
        return
    with Image.open(raw) as img:
        img.convert("RGB").quantize(
            colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
        ).save(target, optimize=True)


def render_page(page: str, target: Path, width: int = 1200, height: int = 630,
                save: Callable[[Path, Path], None] = shrink, transparent: bool = False) -> None:
    """Screenshot an HTML page with headless Chrome at the given size; `save` writes it to `target`.

    With `transparent`, the page background outside the content is left transparent.
    """
    with tempfile.TemporaryDirectory(prefix="og-render-") as tmp:
        src, raw = Path(tmp) / "card.html", Path(tmp) / "card.png"
        src.write_text(page)
        flags = ["--default-background-color=00000000"] if transparent else []
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", *flags,
             f"--user-data-dir={Path(tmp) / 'profile'}", f"--window-size={width},{height}",
             "--virtual-time-budget=10000", f"--screenshot={raw}", src.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
        if not raw.exists():
            raise SystemExit(f"{target.name}: Chrome produced no screenshot")
        save(raw, target)


def render(template: str, title: str, minutes: str, target: Path) -> None:
    """Render one post card from the template and write it to `target` as a PNG."""
    time_html = f'<div class="time">{escape(minutes)}</div>' if minutes else ""
    render_page(template.replace("{{TITLE}}", escape(title)).replace("{{TIME}}", time_html), target)


def set_meta(html: str, attr: str, name: str, content: str) -> str:
    """Set the content of an existing <meta {attr}="{name}"> tag; stop if it is missing."""
    pattern = re.compile(rf'(<meta {attr}="{re.escape(name)}" content=")[^"]*(")')
    if not pattern.search(html):
        raise SystemExit(f"no {name} tag to update")
    value = escape(content, quote=True)
    return pattern.sub(lambda m: m.group(1) + value + m.group(2), html, count=1)


def update_meta(html: str, slug: str, title: str) -> str:
    """Point og:image, twitter:image and the optional size and alt tags at the post's card."""
    url = f"{SITE}/assets/og/{slug}.png"
    html = set_meta(html, "property", "og:image", url)
    html = set_meta(html, "name", "twitter:image", url)
    html = set_meta(html, "name", "twitter:card", "summary_large_image")
    optional = (
        ("property", "og:image:width", "1200"),
        ("property", "og:image:height", "630"),
        ("property", "og:image:alt", title),
        ("name", "twitter:image:alt", title),
    )
    for attr, name, value in optional:
        if f'<meta {attr}="{name}"' in html:
            html = set_meta(html, attr, name, value)
    return html


def main() -> None:
    """Render stale cards, refresh the manifest and update every post's meta tags."""
    posts = sorted((ROOT / "blog").glob("*.html"))
    if not posts:
        raise SystemExit("no posts found in public/blog/")
    template = TEMPLATE.read_text()
    OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    manifest: dict[str, str] = {}
    rendered = 0
    for path in posts:
        slug = path.stem
        html = path.read_text()
        title, minutes = read_post(path, html)
        digest = card_hash(template, title, minutes)
        target = OUT / f"{slug}.png"
        if old.get(slug) != digest or not target.exists():
            render(template, title, minutes, target)
            rendered += 1
        manifest[slug] = digest
        updated = update_meta(html, slug, title)
        if updated != html:
            path.write_text(updated)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"og images: {len(posts)} posts, {rendered} rendered")


if __name__ == "__main__":
    main()
