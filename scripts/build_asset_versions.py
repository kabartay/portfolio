"""Point every local CSS and JS reference in public/*.html at a copy named by the file's hash.

Pages load /src/css/style.css and friends. The CDN in front of the site caches each URL for a few
minutes and ignores the query string, so an earlier ?v=<hash> stamp did not give a changed file a
new cache entry: after a deploy a reader could get new HTML with old styles (the blog's Start here
box showed unstyled) until a reload. A different file name is a different cache entry, so each
page now links a copy such as /src/css/style.29703f17f2.css, written next to the source file.

Edit only the plain files (style.css, main.js, ...). The hashed copies are generated: this script
writes the current ones, keeps the previous one of each file, deletes older ones and rewrites
the page references.

Run from the repo root after any change to public/src/css or public/src/js, or to any page:
    python3 scripts/build_asset_versions.py
check_site.py runs it as a generator and fails when a page or copy is out of date.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import re

ROOT = Path(__file__).resolve().parent.parent / "public"
HASHED = re.compile(r"^(?P<stem>[\w-]+)\.(?P<hash>[0-9a-f]{10})\.(?P<ext>css|js)$")
# A reference to a source file, its hashed copy, or the old ?v= form.
REF = re.compile(r'((?:href|src)=")/(src/(?:css|js))/([\w-]+)(?:\.[0-9a-f]{10})?\.(css|js)(?:\?v=[0-9a-f]*)?"')


def digest(path: Path) -> str:
    """First 10 hex characters of the file's SHA-256: short, and changes with any edit."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def sources() -> list[Path]:
    """The hand-edited CSS and JS files (not the generated hashed copies)."""
    return [p for p in sorted((ROOT / "src").glob("*/*"))
            if p.suffix in (".css", ".js") and not HASHED.match(p.name)]


def write_copies(files: list[Path]) -> dict[str, str]:
    """Write each file's hashed copy, delete stale copies, and map 'src/css/style' to its hash."""
    hashes: dict[str, str] = {}
    keep: set[Path] = set()
    for p in files:
        h = digest(p)
        copy = p.with_name(f"{p.stem}.{h}{p.suffix}")
        if not copy.exists() or copy.read_bytes() != p.read_bytes():
            copy.write_bytes(p.read_bytes())
        keep.add(copy)
        hashes[f"{p.parent.relative_to(ROOT).as_posix()}/{p.stem}.{p.suffix[1:]}"] = h
    # Keep the newest previous copy of each file too: for a few minutes after a deploy the CDN can
    # still serve the old HTML, which links that copy. Older copies are deleted.
    stale: dict[tuple[Path, str, str], list[Path]] = {}
    for p in (ROOT / "src").glob("*/*"):
        m = HASHED.match(p.name)
        if m and p not in keep:
            stale.setdefault((p.parent, m["stem"], m["ext"]), []).append(p)
    for copies in stale.values():
        copies.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for p in copies[1:]:
            p.unlink()
    return hashes


def stamp(html: str, hashes: dict[str, str]) -> str:
    """Rewrite each local asset reference to the hashed copy of its file."""
    def repl(m: re.Match) -> str:
        key = f"{m.group(2)}/{m.group(3)}.{m.group(4)}"
        h = hashes.get(key)
        if h is None:
            raise SystemExit(f"page references a missing asset: /{key}")
        return f'{m.group(1)}/{m.group(2)}/{m.group(3)}.{h}.{m.group(4)}"'
    return REF.sub(repl, html)


def main() -> None:
    hashes = write_copies(sources())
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
