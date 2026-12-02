"""Render the site-wide share card and the PNG icons from their sources.

- public/assets/og-site.jpg: the 1200x630 share card for the non-post pages, from
  scripts/og_site.html with the portrait from public/assets/photo-640.jpg.
- public/assets/favicon-48.png and public/assets/apple-touch-icon.png: PNG versions of
  public/assets/favicon.svg, for browsers and search engines that do not use the SVG
  (the Apple icon is square and opaque; iOS rounds the corners itself).

Uses the same headless Chrome renderer as build_og_images.py. Rendering is skipped when the
template, the portrait, the favicon and this script are unchanged since the last run (a hash
is kept in scripts/brand_images.json), so check_site.py can rerun it without a diff. Run from
the repo root after changing any of them:
    python3 scripts/build_brand_images.py
"""
import base64
import hashlib
import json
from pathlib import Path
import shutil


from build_og_images import REPO, ROOT, render_page

ASSETS = ROOT / "assets"
FAVICON = (ASSETS / "favicon.svg").read_text()
TEMPLATE = REPO / "scripts" / "og_site.html"
PHOTO = ASSETS / "photo-640.jpg"
OUTPUTS = [ASSETS / "og-site.jpg", ASSETS / "favicon-48.png", ASSETS / "apple-touch-icon.png"]
STATE = REPO / "scripts" / "brand_images.json"


def inputs_hash() -> str:
    """Hash everything that shapes the images, so unchanged images are not re-rendered."""
    h = hashlib.sha256()
    for path in (TEMPLATE, PHOTO, ASSETS / "favicon.svg", Path(__file__)):
        h.update(path.read_bytes())
    return h.hexdigest()


def save_jpeg(raw: Path, target: Path) -> None:
    """Keep the portrait's tones: a photo does not survive 256-colour quantising."""
    from PIL import Image  # only needed when rendering
    with Image.open(raw) as img:
        img.convert("RGB").save(target, "JPEG", quality=88, optimize=True, progressive=True)


def save_png(raw: Path, target: Path) -> None:
    shutil.copyfile(raw, target)


def icon_page(size: int, square: bool) -> str:
    """The favicon at `size` pixels; `square` drops the rounded corners for the Apple icon."""
    svg = FAVICON.replace('rx="22" ', "") if square else FAVICON
    data = base64.b64encode(svg.encode()).decode()
    return (f'<!doctype html><html><body style="margin:0;background:transparent">'
            f'<img src="data:image/svg+xml;base64,{data}" width="{size}" height="{size}" style="display:block">'
            f"</body></html>")


def main() -> None:
    digest = inputs_hash()
    if STATE.exists() and json.loads(STATE.read_text()).get("inputs") == digest and all(p.exists() for p in OUTPUTS):
        print("brand images: up to date")
        return
    photo = base64.b64encode(PHOTO.read_bytes()).decode()
    card = TEMPLATE.read_text().replace("{{PHOTO}}", f"data:image/jpeg;base64,{photo}")
    render_page(card, OUTPUTS[0], save=save_jpeg)
    render_page(icon_page(48, square=False), OUTPUTS[1], 48, 48, save=save_png, transparent=True)
    render_page(icon_page(180, square=True), OUTPUTS[2], 180, 180, save=save_png)
    STATE.write_text(json.dumps({"inputs": digest}, indent=2) + "\n")
    print("brand images: og-site.jpg, favicon-48.png, apple-touch-icon.png")

if __name__ == "__main__":
    main()
