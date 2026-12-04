"""Stamp every local CSS and JS reference in public/*.html with a hash of the file it loads.

Pages link /src/css/style.css and friends by a fixed URL. A browser or CDN that still holds an
older copy then pairs new HTML with old styles, and a block added since (the blog's Start here
box, for example) shows unstyled until the reader reloads. With ?v=<hash> on the URL, a changed
file gets a new URL, so new pages always fetch the styles and scripts they were written for.

Run from the repo root after any change to public/src/css or public/src/js, or to any page:
    python3 scripts/build_asset_versions.py
check_site.py runs it as a generator and fails when a page carries a stale or missing hash.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import re

ROOT = Path(__file__).resolve().parent.parent / "public"
REF = re.compile(r'((?:href|src)="/(src/(?:css|js)/[\w.-]+\.(?:css|js)))(?:\?v=[0-9a-f]*)?"')


def digest(path: Path) -> str:
    """First 10 hex characters of the file's SHA-256: short, and changes with any edit."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def stamp(html: str, hashes: dict[str, str]) -> str:
    """Rewrite each local asset reference to carry its file's current hash."""
    def repl(m: re.Match) -> str:
        h = hashes.get(m.group(2))
        if h is None:
            raise SystemExit(f"page references a missing asset: /{m.group(2)}")
        return f'{m.group(1)}?v={h}"'
    return REF.sub(repl, html)


def main() -> None:
    hashes = {p.relative_to(ROOT).as_posix(): digest(p)
              for p in sorted((ROOT / "src").glob("*/*")) if p.suffix in (".css", ".js")}
    changed = 0
    for page in sorted(ROOT.rglob("*.html")):
        old = page.read_text(encoding="utf-8")
        new = stamp(old, hashes)
        if new != old:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"asset versions: {len(hashes)} files, {changed} pages updated")


if __name__ == "__main__":
    main()
