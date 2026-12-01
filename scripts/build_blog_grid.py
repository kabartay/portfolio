"""Keep the newest posts in the /blog grid and move the rest behind "More posts (N)".

Run from the repo root after adding a post (check_site.py runs it and fails if it changes anything):
    python3 scripts/build_blog_grid.py

The grid shows VISIBLE cards, newest first: three rows of three on wide screens. Every older
card goes into the <details class="blog-more"> grid, keeping its order, and the summary's count
follows. Grid cards keep the fade-in animation; cards behind the disclosure do not, as before.
"""
from pathlib import Path
import re

VISIBLE = 9
PAGE = Path(__file__).resolve().parent.parent / "public" / "blog.html"

MAIN_OPEN = '            <div class="blog-grid">\n'
MORE_OPEN = '                <div class="blog-grid blog-grid--more">\n'
ARTICLE = re.compile(r'^[ \t]*<article class="blog-card[^"]*">.*?</article>\n', re.S | re.M)


def cards(fragment: str) -> list[str]:
    """Article blocks with their own leading indentation removed."""
    out = []
    for block in ARTICLE.findall(fragment):
        lines = block.rstrip("\n").split("\n")
        pad = len(lines[0]) - len(lines[0].lstrip())
        out.append("\n".join(line[pad:] if line[:pad].strip() == "" else line.lstrip() for line in lines))
    return out


def place(card: str, indent: str, fade: bool) -> str:
    """Indent a card block and set its first-line class for the grid it joins."""
    head, _, rest = card.partition("\n")
    head = re.sub(r'class="blog-card[^"]*"', 'class="blog-card fade-in"' if fade else 'class="blog-card"', head, count=1)
    body = "\n".join(indent + line if line.strip() else line for line in rest.split("\n"))
    return indent + head + "\n" + body + "\n"


def main() -> None:
    page = PAGE.read_text()
    m_start = page.index(MAIN_OPEN) + len(MAIN_OPEN)
    m_end = page.index('            </div>\n\n            <details class="blog-more">', m_start)
    x_start = page.index(MORE_OPEN, m_end) + len(MORE_OPEN)
    x_end = page.index("                </div>\n            </details>", x_start)

    every = cards(page[m_start:m_end]) + cards(page[x_start:x_end])
    shown, hidden = every[:VISIBLE], every[VISIBLE:]

    main_html = "".join(place(c, " " * 16, True) for c in shown)
    more_html = "".join(place(c, " " * 20, False) for c in hidden)
    page = page[:m_start] + main_html + page[m_end:x_start] + more_html + page[x_end:]
    page = re.sub(r'(<span class="blog-more-open">More posts \()\d+(\)</span>)', rf"\g<1>{len(hidden)}\g<2>", page)
    PAGE.write_text(page)


if __name__ == "__main__":
    main()
