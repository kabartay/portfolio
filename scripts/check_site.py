#!/usr/bin/env python3
"""Local pre-merge checks for the static portfolio site.

Usage (from anywhere):
    python3 scripts/check_site.py                 # static checks, no network
    python3 scripts/check_site.py --root DIR      # check a copy of the repo
    python3 scripts/check_site.py --browser [URL] # also load pages in a browser

Static checks print one PASS/FAIL line per check and the script exits 0 only
when every check passes. ``--browser`` needs Python Playwright; without it that
check prints SKIP and does not fail the run.

Clean URLs: locally ``serve`` (serve.json) maps /about to public/about.html by
default. In production only the rewrites in render.yml apply, so a clean URL
must exist in both to count as resolving.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag, urlparse

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
# Tags whose end tag HTML allows to be omitted.
OPTIONAL_END = {"p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody",
                "tfoot", "option", "optgroup", "colgroup", "caption", "html",
                "head", "body"}
SKIP_TEXT = {"pre", "code", "script", "style"}
DASHES = ("—", "–")
CAP = 8  # offending items printed per check

# Generators to run in check 5. Add a script path here to include it; any
# other scripts/build_*.py is picked up automatically as well.
GENERATORS = ["scripts/build_feed.py", "scripts/build_post_schema.py"]

# Paths served by another site under this domain (README: Free ML Courses is
# proxied by a Render rule outside render.yml), so they have no file in public/.
EXTERNAL_PREFIXES = ("/openunivcourses/",)

Issue = tuple[str, int, str]  # file (relative), line (0 if none), message


@dataclass
class Result:
    """Outcome of one check."""

    name: str
    issues: list[Issue] = field(default_factory=list)
    note: str = ""
    skipped: bool = False

    @property
    def ok(self) -> bool:
        """True when the check found nothing."""
        return not self.issues

    def line(self) -> str:
        """One printable status line."""
        if self.skipped:
            return f"SKIP  {self.name}: {self.note}"
        if self.ok:
            return f"PASS  {self.name}" + (f" ({self.note})" if self.note else "")
        shown = [f"{f}:{n}: {m}" if n else f"{f}: {m}" for f, n, m in self.issues[:CAP]]
        more = len(self.issues) - len(shown)
        tail = f" ... and {more} more" if more > 0 else ""
        return f"FAIL  {self.name} ({len(self.issues)}): " + "; ".join(shown) + tail


class Site:
    """Paths and cached file contents for the repo under check."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.public = root / "public"
        self._cache: dict[Path, str] = {}
        self._rewrites: dict[str, str] | None = None

    def html_files(self) -> list[Path]:
        """All HTML pages under public/."""
        return sorted(self.public.rglob("*.html"))

    def rel(self, path: Path) -> str:
        """Path relative to the repo root, for reports."""
        return str(path.relative_to(self.root))

    def read(self, path: Path) -> str:
        """Read a text file once and cache it."""
        if path not in self._cache:
            self._cache[path] = path.read_text(encoding="utf-8")
        return self._cache[path]

    def rewrites(self) -> dict[str, str]:
        """Rewrite sources to destinations declared in render.yml."""
        if self._rewrites is None:
            text = (self.root / "render.yml").read_text(encoding="utf-8")
            self._rewrites = dict(
                re.findall(r"source:\s*(\S+)\s*\n\s*destination:\s*(\S+)", text))
        return self._rewrites

    def resolve(self, url_path: str) -> Path | None:
        """Map a site path to a file in public/, or None.

        Rules: an exact file; a directory with index.html; or a clean URL
        (/x -> x.html) that render.yml rewrites in production.
        """
        p = unquote(url_path)
        rel = p.lstrip("/")
        target = self.public / rel
        if rel == "" or p.endswith("/"):
            idx = target / "index.html"
            return idx if idx.is_file() else None
        if target.is_file():
            return target
        html = self.public / (rel + ".html")
        if html.is_file() and self.rewrites().get("/" + rel) == "/" + rel + ".html":
            return html
        return None


class Scan(HTMLParser):
    """One pass over a page: tag balance, ids, links, visible text, JSON-LD."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int]] = []
        self.problems: list[tuple[int, str]] = []
        self.ids: set[str] = set()
        self.links: list[tuple[int, str, str]] = []  # line, attr, value
        self.text: list[tuple[int, str]] = []
        self.jsonld: list[tuple[int, str]] = []
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.title = ""
        self._skip = 0
        self._ld_line: int | None = None
        self._ld_buf: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        line = self.getpos()[0]
        a = {k: (v or "") for k, v in attrs}
        for key in ("id", "name"):
            if a.get(key):
                self.ids.add(a[key])
        for key in ("href", "src"):
            if key in a:
                self.links.append((line, key, a[key]))
        if tag == "meta":
            k = a.get("name") or a.get("property")
            if k:
                self.meta[k.lower()] = a.get("content", "")
        if tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canonical = a.get("href", "")
        if tag == "title":
            self._in_title = True
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._ld_line, self._ld_buf = line, []
        if tag in SKIP_TEXT:
            self._skip += 1
        if tag not in VOID:
            self.stack.append((tag, line))

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        # Self-closing syntax: record links/ids, then undo the push.
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()
            if tag in SKIP_TEXT:
                self._skip -= 1

    def handle_endtag(self, tag: str) -> None:
        line = self.getpos()[0]
        if tag in VOID:
            return
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._ld_line is not None:
            self.jsonld.append((self._ld_line, "".join(self._ld_buf)))
            self._ld_line = None
        if tag in SKIP_TEXT:
            self._skip = max(0, self._skip - 1)
        if tag not in [t for t, _ in self.stack]:
            self.problems.append((line, f"stray </{tag}>"))
            return
        while self.stack[-1][0] != tag:
            t, ln = self.stack.pop()
            if t not in OPTIONAL_END:
                self.problems.append((ln, f"unclosed <{t}>"))
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        line = self.getpos()[0]
        if self._ld_line is not None:
            self._ld_buf.append(data)
        if self._in_title:
            self.title += data
        if not self._skip and data.strip():
            self.text.append((line, data))

    def close(self) -> None:
        """Finish parsing and report tags left open."""
        super().close()
        for t, ln in self.stack:
            if t not in OPTIONAL_END:
                self.problems.append((ln, f"unclosed <{t}>"))


def scan(site: Site, path: Path) -> Scan:
    """Parse one page."""
    s = Scan()
    s.feed(site.read(path))
    s.close()
    return s


def page_url(site: Site, path: Path) -> str:
    """Canonical-style site path of a page file."""
    rel = path.relative_to(site.public).as_posix()
    return "/" if rel == "index.html" else "/" + rel[: -len(".html")]


def is_indexable(s: Scan, path: Path) -> bool:
    """Not the 404 page and not marked noindex."""
    return path.name != "404.html" and "noindex" not in s.meta.get("robots", "").lower()


# ---- checks -------------------------------------------------------------

def check_html_balance(site: Site) -> Result:
    """1. Every page parses with no unclosed or stray tags."""
    r = Result("html-balance")
    for p in site.html_files():
        for ln, msg in scan(site, p).problems:
            r.issues.append((site.rel(p), ln, msg))
    return r


def _is_internal(value: str) -> bool:
    """True for site paths and fragments; false for URLs, mailto, tel, data."""
    v = value.strip()
    if not v or v.startswith("//"):
        return False
    return v.startswith("#") or urlparse(v).scheme == ""


def check_internal_links(site: Site) -> Result:
    """2. Site-path href/src values resolve; fragments exist on their target."""
    r = Result("internal-links")
    scans = {p: scan(site, p) for p in site.html_files()}
    for p, s in scans.items():
        for ln, attr, raw in s.links:
            v = raw.strip()
            if not _is_internal(v):
                continue
            path_part, frag = urldefrag(v)
            path_part = urlparse(path_part).path
            if path_part == "":
                target: Path | None = p
            else:
                if not path_part.startswith("/"):
                    base = "/" + p.parent.relative_to(site.public).as_posix()
                    path_part = base.rstrip("/") + "/" + path_part
                if path_part.startswith(EXTERNAL_PREFIXES):
                    continue
                target = site.resolve(path_part)
                if target is None:
                    r.issues.append((site.rel(p), ln, f"{attr}={raw} does not resolve"))
                    continue
            if frag and target.suffix == ".html":
                ids = scans[target].ids if target in scans else scan(site, target).ids
                if frag not in ids:
                    r.issues.append((site.rel(p), ln, f"#{frag} not found in {site.rel(target)}"))
    return r


def _text_files(site: Site) -> list[Path]:
    files = site.html_files() + [site.public / "feed.xml", site.root / "README.md"]
    files += sorted((site.root / "docs").glob("*.md"))
    return [f for f in files if f.is_file()]


def check_dashes(site: Site) -> Result:
    """3. No em or en dashes in visible text, feed or markdown docs."""
    r = Result("no-dashes")
    for p in _text_files(site):
        rel = site.rel(p)
        if p.suffix == ".html":
            for ln, data in scan(site, p).text:
                for off, chunk in enumerate(data.split("\n")):
                    if any(d in chunk for d in DASHES):
                        r.issues.append((rel, ln + off, "dash in text"))
        elif p.suffix == ".md":
            fenced = False
            for i, line in enumerate(site.read(p).splitlines(), 1):
                if line.lstrip().startswith(("```", "~~~")):
                    fenced = not fenced
                elif not fenced and any(d in re.sub(r"`[^`]*`", "", line) for d in DASHES):
                    r.issues.append((rel, i, "dash in text"))
        else:
            for i, line in enumerate(site.read(p).splitlines(), 1):
                if any(d in line for d in DASHES):
                    r.issues.append((rel, i, "dash in text"))
    return r


def check_jsonld(site: Site) -> Result:
    """4. Every JSON-LD block is valid JSON."""
    r = Result("json-ld")
    n = 0
    for p in site.html_files():
        for ln, body in scan(site, p).jsonld:
            n += 1
            try:
                json.loads(body)
            except ValueError as e:
                r.issues.append((site.rel(p), ln, f"invalid JSON ({e})"))
    r.note = f"{n} blocks"
    return r


def _snapshot(site: Site) -> dict[Path, bytes]:
    """Bytes of every text file under public/ (the tree is small)."""
    exts = {".html", ".xml", ".txt", ".json", ".css", ".js", ".md"}
    return {p: p.read_bytes() for p in site.public.rglob("*")
            if p.is_file() and p.suffix in exts}


def generator_list(site: Site) -> list[str]:
    """Configured generators plus any scripts/build_*.py, without repeats."""
    found = sorted(p.relative_to(site.root).as_posix()
                   for p in (site.root / "scripts").glob("build_*.py"))
    return list(dict.fromkeys(GENERATORS + found))


def check_generated(site: Site) -> Result:
    """5. Generators leave public/ unchanged; the tree is always restored."""
    r = Result("generated-files")
    for gen in generator_list(site):
        if not (site.root / gen).is_file():
            r.issues.append((gen, 0, "generator missing"))
            continue
        before = _snapshot(site)
        proc = subprocess.run([sys.executable, str(site.root / gen)], cwd=site.root,
                              capture_output=True, text=True)
        after = _snapshot(site)
        changed = sorted({p for p in before if after.get(p) != before[p]}
                         | (set(after) - set(before)))
        for p in changed:
            if p in before:
                p.write_bytes(before[p])
            else:
                p.unlink()
        site._cache.clear()
        if proc.returncode != 0:
            r.issues.append((gen, 0, f"exited {proc.returncode}: {proc.stderr.strip()[-120:]}"))
        for p in changed:
            r.issues.append((site.rel(p), 0, f"out of date, rerun {gen}"))
    return r


def check_sitemap(site: Site) -> Result:
    """6. Indexable pages are in the sitemap; sitemap URLs resolve."""
    r = Result("sitemap")
    sm = site.public / "sitemap.xml"
    if not sm.is_file():
        r.issues.append(("public/sitemap.xml", 0, "missing"))
        return r
    paths = set()
    for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", site.read(sm)):
        path = urlparse(loc).path or "/"
        paths.add(path)
        if site.resolve(path) is None:
            r.issues.append(("public/sitemap.xml", 0, f"{loc} does not resolve"))
    for p in site.html_files():
        if is_indexable(scan(site, p), p) and page_url(site, p) not in paths:
            r.issues.append((site.rel(p), 0, f"{page_url(site, p)} not in sitemap"))
    return r


def check_meta(site: Site) -> Result:
    """7. Indexable pages have title, description, canonical and a real og:image."""
    r = Result("meta")
    for p in site.html_files():
        s = scan(site, p)
        if not is_indexable(s, p):
            continue
        rel = site.rel(p)
        if not s.title.strip():
            r.issues.append((rel, 0, "no <title>"))
        if not s.meta.get("description", "").strip():
            r.issues.append((rel, 0, "no meta description"))
        if not s.canonical:
            r.issues.append((rel, 0, "no canonical link"))
        img = s.meta.get("og:image", "")
        if not img:
            r.issues.append((rel, 0, "no og:image"))
        elif not (site.public / urlparse(img).path.lstrip("/")).is_file():
            r.issues.append((rel, 0, f"og:image {urlparse(img).path} not in public/"))
    return r


def check_browser(site: Site, base: str) -> Result:
    """Optional. Load every page; fail on console errors or same-origin request failures."""
    r = Result("browser")
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        r.skipped = True
        r.note = "python playwright not installed (pip install playwright && playwright install chromium)"
        return r
    origin = urlparse(base).netloc
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:  # bundled binary missing: try the installed Chrome
            try:
                browser = pw.chromium.launch(channel="chrome")
            except Exception as e:
                r.skipped = True
                r.note = f"no browser ({str(e).splitlines()[0]}); run: playwright install chromium"
                return r
        for p in site.html_files():
            rel = site.rel(p)
            page = browser.new_page()

            def add(msg: str, rel: str = rel) -> None:
                r.issues.append((rel, 0, msg))

            page.on("console", lambda m: m.type == "error" and add(f"console: {m.text[:80]}"))
            page.on("requestfailed", lambda q: urlparse(q.url).netloc == origin
                    and add(f"request failed: {q.url}"))
            page.on("response", lambda q: urlparse(q.url).netloc == origin
                    and q.status >= 400 and add(f"HTTP {q.status}: {q.url}"))
            try:
                page.goto(base.rstrip("/") + page_url(site, p),
                          wait_until="networkidle", timeout=20000)
            except Exception as e:
                add(f"load failed: {str(e).splitlines()[0][:80]}")
            page.close()
        browser.close()
    return r


def main(argv: list[str] | None = None) -> int:
    """Run the checks; return 0 only if none failed."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                    help="repo root containing public/ (default: this repo)")
    ap.add_argument("--browser", nargs="?", const="http://localhost:3047", metavar="URL",
                    help="also run the browser check (default URL http://localhost:3047)")
    args = ap.parse_args(argv)
    site = Site(args.root.resolve())
    checks = [check_html_balance, check_internal_links, check_dashes, check_jsonld,
              check_generated, check_sitemap, check_meta]
    results = [c(site) for c in checks]
    if args.browser:
        results.append(check_browser(site, args.browser))
    for res in results:
        print(res.line())
    return 0 if all(res.ok or res.skipped for res in results) else 1


if __name__ == "__main__":
    sys.exit(main())
