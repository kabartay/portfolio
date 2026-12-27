# Contributing

A practical guide to working on this site. It's a static HTML/CSS/JS project
with **no build step**, so the loop is fast: edit a file, refresh the browser.

- [Prerequisites](#prerequisites)
- [Local development](#local-development)
- [Branch & PR workflow](#branch--pr-workflow)
- [Commit conventions](#commit-conventions)
- [Common tasks](#common-tasks)
  - [Add a new page](#add-a-new-page)
  - [Add a blog post](#add-a-blog-post)
  - [Add or change a colour palette](#add-or-change-a-colour-palette)
  - [Edit content that appears on the homepage](#edit-content-that-appears-on-the-homepage)
- [Pre-merge checklist](#pre-merge-checklist)

If you haven't yet, skim [ARCHITECTURE.md](ARCHITECTURE.md) first; most tasks
below make more sense once you know the dual-page / aggregate-loader model.

---

## Prerequisites

- **Node 18+** (only used to run a static file server)
- `git` and the **GitHub CLI** (`gh`) if you want the one-line PR flow below

---

## Local development

```bash
npm run dev               # fetches serve 14 with npx; serves public/ at http://localhost:3000
```

Any static server works just as well:

```bash
npx --yes serve@14 public -l 3000
python3 -m http.server -d public 3000
```

There is no compile step: what's in `public/` is exactly what ships. Edit and
hard-refresh (⌘⇧R) to bypass the browser cache during development.

---

## Branch & PR workflow

Work on a short-lived branch and merge via a squashed PR (keeps `main` linear).

```bash
git checkout main && git pull
git checkout -b <type>/<short-description>      # e.g. fix/education-dark-borders

# …make changes…

git add -A
git commit -m "<type>(<scope>): <summary>"
git push -u origin HEAD

gh pr create --fill --base main                 # or pass --title/--body
gh pr merge --squash --delete-branch
```

Merging to `main` automatically triggers a **Render deploy**; no manual steps
needed (Render watches `main` directly).

> **Heads-up on squash merges.** Because PRs are squash-merged, a feature branch's
> individual commits won't exist on `main`. If you keep working on an old branch
> after its PR merged, git history diverges and GitHub reports phantom conflicts.
> The fix is to start fresh: `git checkout main && git pull && git checkout -b new/branch`.

---

## Commit conventions

[Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <summary>`:

| Type | Use for |
| --- | --- |
| `feat` | a new user-facing capability |
| `fix` | a bug fix |
| `docs` | documentation only |
| `style` | formatting / CSS-only visual tweaks |
| `refactor` | code change that neither fixes a bug nor adds a feature |
| `chore` | tooling, deps, housekeeping |

Examples from this repo: `fix(dark): hide education card separator lines in dark mode`,
`feat(theme): 7-palette cycler, live swatch, per-palette dark mode`.

---

## Common tasks

### Add a new page

1. **Create the file** `public/<name>.html`. Copy an existing page (e.g.
   [about.html](../public/about.html)) so you inherit the `<head>` boilerplate:
   charset/viewport, Open Graph + Twitter meta, `canonical`, favicon,
   `theme-color`, the stylesheet link, the dark-mode IIFE, and `theme-config.js`.
2. Put the real content inside a single `<main><section>…</section></main>`,
   the aggregate loader extracts exactly this.
3. **Add a Render rewrite** in [render.yml](../render.yml):

   ```yaml
   - { type: rewrite, source: /<name>, destination: /<name>.html }
   ```

4. **Link it** from the navbar (`.nav-links`) and footer on the other pages,
   using a root-relative href: `<a href="/<name>">Name</a>`.
5. If it should appear in search results, add it to
   [public/sitemap.xml](../public/sitemap.xml).
6. To make it part of the **homepage** scroll, also add it to the `pages` array
   in [aggregate.js](../public/src/js/aggregate.js) (see
   [the note below](#edit-content-that-appears-on-the-homepage)).

### Add a blog post

Each post is a card in [blog.html](../public/blog.html) plus its own page in
[public/blog/](../public/blog/). To add one:

1. Copy an existing `public/blog/<slug>.html`, rename it, and edit the title, meta
   tags (description, canonical, og/twitter), date, read time (words ÷ 200, rounded
   up) and body paragraphs.
2. Copy a `.blog-card` in `blog.html`: point its `.blog-card-link` title and the
   `Read post →` link at `/blog/<slug>`. The title link covers the whole card, so a
   click anywhere opens the post; links inside the excerpt stay clickable.
3. The Newer/Older links (`.post-pager`) are generated from the card order by
   `scripts/build_post_extras.py` (step 8); do not edit them by hand.
4. Add a rewrite to `render.yml` (`/blog/<slug>` → `/blog/<slug>.html`) and an entry
   to `sitemap.xml`; its `<lastmod>` is filled in by `scripts/build_sitemap.py` after
   the schema step.
5. Give every `target="_blank"` link `rel="noopener noreferrer"`.
6. Rebuild the RSS feed from the cards: `python3 scripts/build_feed.py` writes
   `public/feed.xml`. New post pages keep the `rel="alternate"` feed link from the
   page they were copied from.
   Share images: `python3 scripts/build_og_images.py` renders
   `public/assets/og/<slug>.png` (1200x630, from `scripts/og_template.html`) for each post
   and points its `og:image` and `twitter:image` at it. Run it when adding a post or
   changing a title, before the schema step below. It needs Google Chrome and network
   access for the font, and skips cards whose title is unchanged.
7. Rebuild the article schema: `python3 scripts/build_post_schema.py` rewrites the
   generated `POST-SCHEMA` block (BlogPosting and BreadcrumbList JSON-LD, article dates)
   in every post from its title, description, canonical URL and `.post-meta` dates.
   Rerun it after changing a post's title, description or dates, then run
   `python3 scripts/build_sitemap.py` to copy the post dates into `sitemap.xml`.
8. Add the post to `scripts/posts.json` with its tags (reuse existing tags where one
   fits; `start_here` lists the three posts in the Start here box), then run
   `python3 scripts/build_post_extras.py`. It rewrites the generated tag chips, Contents,
   Related posts and Start here blocks, adds ids to `h2` headings that lack one, and is
   safe to rerun. Rerun `build_feed.py` afterwards, since the feed carries the tags as
   categories.

A post in Russian has `<html lang="ru">`, a date such as `27 декабря 2026` and a `N мин чтения`
span. The generators read the language from the page and take their labels from
`scripts/post_language.py`; to add another language, add its labels and month names there.
On the card in `blog.html`, keep the English date and read time and put `lang="ru"` on the
title, excerpt and kicker.

### Add or change a colour palette

Two files, in this order:

1. **Colours**: in [theme.css](../public/src/css/theme.css), copy the
   `[data-palette="alt"]` block, rename the selector (e.g. `[data-palette="ocean"]`),
   and edit the tokens. You mainly need the `--*-rgb` channel triples; gradients
   and tints derive from them. Add a matching
   `[data-theme="dark"][data-palette="ocean"]` block for dark-mode backgrounds.
2. **Behaviour**: in [theme-config.js](../public/src/js/theme-config.js), add an
   entry to `window.SITE_THEME.palettes`:

   ```js
   { key: 'ocean', label: 'Ocean', attr: 'ocean' },   // attr = the data-palette value; null = :root
   ```

To **lock the site to one colour**, set `enablePaletteToggle: false`. To set the
default for new visitors, change `defaultPalette`.

### Edit content that appears on the homepage

Remember the [dual-page model](ARCHITECTURE.md#the-dual-page-model): the homepage
is assembled from the standalone pages at runtime. So:

- Editing `about.html` updates **both** `/about` and the About section of `/`.
- A **new** section won't show on the homepage until it's in the `pages` array in
  [aggregate.js](../public/src/js/aggregate.js).
- Content injected into the homepage is added **after** load, any new JS that
  manipulates it must use event delegation or run inside `setupInteractions()`,
  otherwise it won't see the injected markup.

---

## Checks before merging

Run the static checks from the repo root:

```bash
python3 scripts/check_site.py
```

It prints one PASS or FAIL line per check, with `file:line` for each problem, and
exits 0 only when everything passes. The checks are: HTML tag balance, internal
links and `#fragment` targets (clean URLs must be in [render.yml](../render.yml)
and the file must exist), no em or en dashes in visible text, `feed.xml` and the
docs, valid JSON-LD, generated files up to date, the sitemap, and per-page meta
(title, description, canonical, `og:image`).

The generated-files check runs each `scripts/build_*.py`, fails if it changed
anything under `public/`, and restores the files, so it never leaves the tree
modified. To fix a failure, run the named generator yourself and commit the result.
A new generator is picked up automatically; to list one that does not follow the
`build_*.py` name, add it to `GENERATORS` in the script.

Optional browser check (needs `pip install playwright` and `playwright install
chromium`; prints SKIP if Playwright is missing):

```bash
npx serve public -l 3047 -c ../serve.json &
python3 scripts/check_site.py --browser            # http://localhost:3047
python3 scripts/check_site.py --browser http://localhost:PORT
```

`scripts/pre-push` runs the static checks and blocks a push when they fail. The
global git pre-push hook hands off to a repo's `scripts/pre-push` automatically,
so there is nothing to install.

---

## Pre-merge checklist

- [ ] `python3 scripts/check_site.py` passes.

- [ ] Page works **standalone** (`/about`) **and** on the **homepage** (`/#about`).
- [ ] **Light and dark** mode both look right (toggle the 🌙 button).
- [ ] **Both palettes** look right (click the colour swatch).
- [ ] **Mobile** layout works (narrow the window; check the ☰ menu).
- [ ] No new console errors; the network tab shows each section fetched `200`.
- [ ] New colours use **CSS variables**, not hard-coded hex (so they theme correctly).
- [ ] If you touched a global behaviour, you updated **both** `main.js` and
      `aggregate.js`.
- [ ] New/changed routes added to [render.yml](../render.yml) and, if public, to
      [sitemap.xml](../public/sitemap.xml).
