# Mukharbek Organokov · Portfolio

[![Website](https://img.shields.io/badge/website-organokov.com-1e3a8a)](https://www.organokov.com)
[![Release](https://img.shields.io/github/v/release/kabartay/portfolio?label=release)](https://github.com/kabartay/portfolio/releases)
[![Release workflow](https://github.com/kabartay/portfolio/actions/workflows/release.yml/badge.svg?event=push)](https://github.com/kabartay/portfolio/actions/workflows/release.yml)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)

The source of [www.organokov.com](https://www.organokov.com): a static portfolio and blog on AI, ML and MLOps work. Plain HTML, CSS and JavaScript, served by Render as a static site, with clean URLs, light and dark themes, a blog with generated share images and structured data, and a contact form handled by Formspree. There is no build step and no server code.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/home-dark.webp">
  <img alt="The home page: portrait, name, role, two buttons and social links on a blue gradient" src="docs/images/home-light.webp">
</picture>

## Contents

- [At a glance](#at-a-glance)
- [How the site works](#how-the-site-works)
- [Repository layout](#repository-layout)
- [Run it locally](#run-it-locally)
- [The blog](#the-blog)
- [Checks before every push](#checks-before-every-push)
- [Routing and clean URLs](#routing-and-clean-urls)
- [Theming](#theming)
- [Share images and icons](#share-images-and-icons)
- [Contact form](#contact-form)
- [Deployment](#deployment)
- [Documentation](#documentation)
- [Licence](#licence)

## At a glance

| | |
| --- | --- |
| Stack | HTML, CSS, vanilla JavaScript; Python 3 scripts for generated content and checks |
| Hosting | Render Static Site, deployed from `main` |
| Pages | Home, About, Experience, Education, Projects, Achievements, Blog, Contact, Privacy, 404 |
| Blog | One page per post at `/blog/<slug>`, an RSS feed, JSON-LD, a share image per post |
| Themes | Light and dark (follows the OS, with a toggle); two colour palettes, Cobalt by default |
| Contact | Formspree; no backend |
| Checks | `scripts/check_site.py`, run by a pre-push hook |

## How the site works

Every page is a standalone HTML file in `public/`. The home page is also a shell: `aggregate.js` fetches the other pages and mounts their main sections into one long page, so each section exists once and appears in two places.

```mermaid
flowchart LR
    V[Visitor] --> R[Render static site]
    R -->|"/about, /blog/slug<br/>(rewrites)"| P["public/*.html<br/>public/blog/*.html"]
    R -->|"/openunivcourses/*<br/>(dashboard rewrite)"| G[GitHub Pages:<br/>openunivcourses]
    P --> A["src/css: theme.css, style.css<br/>src/js: main.js, menu.js, ..."]
    H["index.html<br/>(home shell)"] -->|"aggregate.js fetches<br/>each page's sections"| P
```

Pages do not link `style.css` or `main.js` directly. `scripts/build_asset_versions.py` writes a copy of each CSS and JS file named by its content hash, such as `src/css/style.29703f17f2.css`, and points every page at it. A changed file gets a new name, so the CDN cannot pair a new page with an old stylesheet. Edit only the plain files and run the script; it keeps the previous copy of each file for pages the CDN still holds and deletes older ones.

## Repository layout

```text
├── README.md                     Project overview (this file)
├── LICENSE                       GNU GPL v3
├── docs/                         Developer documentation
│   ├── ARCHITECTURE.md           Dual-page model, home loader, theming, known quirks
│   ├── CONTRIBUTING.md           Local work, PR flow, how to add a page, post or palette
│   └── images/                   Screenshots used in this README
├── public/                       Everything served to the browser (the site root)
│   ├── index.html                Home page, also the shell for the section loader
│   ├── about.html, experience.html, education.html, projects.html, achievements.html
│   ├── blog.html                 Blog index: start-here posts, grid, "More posts", tag filter
│   ├── blog/                     One page per post, served at /blog/<slug>
│   ├── contact.html, privacy.html, 404.html
│   ├── robots.txt, sitemap.xml, feed.xml
│   ├── assets/
│   │   ├── favicon.svg           Favicon; PNG copies: favicon-48.png, apple-touch-icon.png
│   │   ├── og-site.jpg           Share card for the non-post pages (1200x630)
│   │   ├── og/                   One share card per post, plus manifest.json
│   │   ├── blog/<post>/          Downloads that belong to a post (labs, data)
│   │   ├── photo-*.webp/.jpg     Portrait
│   │   ├── cv.pdf
│   │   ├── logos/, projects/     Logos for Experience, Education and Projects
│   └── src/
│       ├── css/theme.css         Colour palettes, the single source of colour values
│       ├── css/style.css         Layout and components
│       ├── js/                   aggregate.js, main.js, menu.js, contact-form.js,
│       │                         blog-filter.js, theme-config.js
│       ├── fonts/                Inter, one file per script, and its licence
│       └── */<name>.<hash>.*     Generated copies that pages link; never edit them
├── scripts/                      Generators and checks (Python 3)
│   ├── build_blog_grid.py        Tag bar, newest posts in the grid, the rest behind "More posts"
│   ├── build_post_extras.py      Tags, table of contents, related posts, pager
│   ├── build_post_schema.py      BlogPosting and breadcrumb JSON-LD in each post
│   ├── build_feed.py             public/feed.xml
│   ├── build_sitemap.py          Post dates in sitemap.xml, from each post's JSON-LD
│   ├── build_og_images.py        Share card per post, from og_template.html
│   ├── build_brand_images.py     og-site.jpg and the PNG icons, from og_site.html
│   ├── build_asset_versions.py   Hashed CSS and JS copies and the page links to them
│   ├── posts.json                Tags per post and the three start-here posts
│   ├── check_site.py             Pre-merge checks
│   └── pre-push                  Runs check_site.py before every push
├── assets-src/logos/             Full-size logo originals (not deployed)
├── .github/workflows/release.yml Release with a zip of public/ on every v*.*.* tag
├── render.yml                    Render blueprint: clean-URL rewrites; intended headers (see Render settings)
├── serve.json                    Local config for `serve`
└── package.json                  `npm run dev`; no dependencies
```

## Run it locally

Requires Node 18 or later.

```bash
npm run dev        # fetches serve 14 with npx and serves public/ at http://localhost:3000
```

Any static server works, for example `python3 -m http.server -d public`, but `serve` also maps clean URLs such as `/about` to `about.html`, as Render's rewrites do. The Python scripts need Python 3 (tested on 3.11 and 3.13) and no packages for the checks; rendering share images also needs Google Chrome and Pillow.

## The blog

A post is a hand-written HTML page in `public/blog/`. Everything around it is generated, so titles, dates and tags are written once.

```mermaid
flowchart TD
    W["Write public/blog/slug.html<br/>add its card to blog.html<br/>tags to scripts/posts.json"] --> GEN
    subgraph GEN [Generators]
        direction LR
        g1[build_blog_grid.py] --> g2[build_post_extras.py] --> g3[build_og_images.py] --> g4[build_post_schema.py] --> g5[build_sitemap.py] --> g6[build_feed.py]
    end
    GEN --> C[check_site.py]
    C -->|pass| PR[Pull request, squash merge]
    PR --> D[Render deploys main]
```

| Script | Writes |
| --- | --- |
| `build_blog_grid.py` | The visible grid in `blog.html`; older cards move behind "More posts (N)" |
| `build_post_extras.py` | Tag chips, a contents list, three related posts and the previous/next pager in each post; the start-here block and card tags in `blog.html` |
| `build_og_images.py` | `assets/og/<slug>.png` and each post's `og:image` and `twitter:image`; unchanged cards are skipped |
| `build_post_schema.py` | BlogPosting and BreadcrumbList JSON-LD and article date tags in each post |
| `build_sitemap.py` | Each post's `<lastmod>` in `sitemap.xml`, from its JSON-LD dates; `/blog` gets the newest |
| `build_feed.py` | `feed.xml`, RSS 2.0, from the cards in `blog.html` |
| `build_asset_versions.py` | The hashed CSS and JS copies and every page's links to them; run it after any CSS or JS change too |

Run them from the repo root in the order above after adding or retitling a post. [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) has the full steps.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/blog-dark.webp">
  <img alt="The blog page: three start-here posts, the tag filter and the first row of post cards" src="docs/images/blog-light.webp">
</picture>

## Checks before every push

`scripts/pre-push` runs `scripts/check_site.py`, which prints one line per check and blocks the push if any fails:

| Check | What it catches |
| --- | --- |
| `html-balance` | Unclosed or mismatched tags |
| `internal-links` | Site links, files and `#fragments` that do not resolve, including clean URLs without a rewrite |
| `no-dashes` | Em and en dashes in page text (house style) |
| `json-ld` | Structured data that is not valid JSON |
| `generated-files` | Generated content that is out of date: every `build_*.py` must leave `public/` unchanged |
| `sitemap` | Indexable pages missing from `sitemap.xml`, or sitemap URLs that do not resolve |
| `meta` | Indexable pages without a title, description, canonical link or an existing `og:image` |
| `browser` | With `--browser URL`: console errors or failed same-origin requests on any page (needs Playwright) |

```bash
python3 scripts/check_site.py                                # static checks
python3 scripts/check_site.py --browser http://localhost:3000  # plus a browser pass
```

## Routing and clean URLs

Pages are separate files (`about.html`, `blog/<slug>.html`) served at clean paths (`/about`, `/blog/<slug>`) by rewrites in `render.yml`. A new page needs its own rewrite and, if public, a `sitemap.xml` entry. Use root-relative links such as `<a href="/about">`.

The home page's menu links point at the same clean paths (`/projects`, not `#projects`): a click scrolls to the section and the address bar shows `/projects`, the address of the standalone page, so a reload or a shared link opens that page. The address follows the scroll, and old `/#projects` links still scroll to the section and switch to the clean path (`aggregate.js`).

### Free ML Courses at `/openunivcourses`

[openunivcourses](https://github.com/kabartay/openunivcourses) is a separate site on GitHub Pages at `https://kabartay.github.io/openunivcourses/`. Render serves it under this domain with three rules set in the **Render dashboard** (portfolio service → Redirects/Rewrites), not in `render.yml`:

| Source | Destination | Action |
| --- | --- | --- |
| `/openunivcourses/*` | `https://kabartay.github.io/openunivcourses/*` | Rewrite |
| `/courses` | `/openunivcourses/` | Redirect (301) |
| `/openunivcourses` | `/openunivcourses/` | Redirect (301) |

The rewrite fetches each page from GitHub Pages while the address bar stays on organokov.com, so updates to the courses site appear here without touching this repo. The paths match because the courses site is built for `/openunivcourses`, and its canonical URL is the organokov.com address.

## Theming

Two independent settings on the root `<html>` element, both applied before first paint by an inline script and `theme-config.js` in every `<head>`, so there is no colour flash:

- **Light or dark**: `data-theme="dark"`, from the OS preference until the visitor uses the toggle; the choice is kept in `localStorage`.
- **Palette**: `data-palette="…"`, switched by the navbar swatch.

| File | Holds |
| --- | --- |
| `public/src/css/theme.css` | Colour values: one block per palette (`:root` is Indigo, `[data-palette="cobalt"]` is Cobalt, plus experimental greens the swatch does not offer), each with a dark-mode block. Every page links it before `style.css`. |
| `public/src/js/theme-config.js` | Behaviour: which palettes the swatch offers, the default, and whether the swatch is shown. |

```js
window.SITE_THEME = {
  palettes: [
    { key: 'cobalt', label: 'Cobalt', attr: 'cobalt' },
    { key: 'indigo', label: 'Indigo', attr: null },   // null = the :root palette
  ],
  defaultPalette: 'cobalt',     // shown to first-time visitors
  enablePaletteToggle: true,    // false hides the swatch
};
```

To add a palette, copy a block in `theme.css`, rename its selector, change the tokens and add a `{ key, label, attr }` entry above. Cobalt runs from `#1e3a8a` to `#0e7490`, Indigo from `#3730a3` to `#5b21b6`. Both are too dark for text on the dark background, so their dark-mode blocks switch text accents to a light tint. Every text colour passes WCAG AA (4.5:1) in both modes; check a new palette the same way.

## Share images and icons

| File | Used for | Made by |
| --- | --- | --- |
| `assets/og-site.jpg` | Link previews of the non-post pages | `build_brand_images.py` from `scripts/og_site.html` and the portrait |
| `assets/og/<slug>.png` | Link previews of each post | `build_og_images.py` from `scripts/og_template.html` |
| `assets/favicon.svg` | Browser tab icon | Hand-written, Cobalt gradient |
| `assets/favicon-48.png`, `assets/apple-touch-icon.png` | Browsers and search engines that need a PNG; iOS home screen | `build_brand_images.py` from `favicon.svg` |

Both scripts render with headless Chrome and skip images whose inputs have not changed. Search engines and social sites cache share images, sometimes for weeks; a new file name makes them fetch it again.

## Contact form

The form on `contact.html` posts to Formspree; there is no server code.

1. Create a form at Formspree and put its endpoint in the form's `action`: `<form id="contactForm" action="https://formspree.io/f/YOUR-KEY" method="POST">`.
2. Set the notification address in the form's settings, and optionally restrict submissions to your domain.
3. Check in DevTools → Network that the POST returns `200 {"ok":true}`; if no email arrives, check Formspree's submissions list and your spam folder.

The submit handler is in `public/src/js/contact-form.js`. It is bound once to `document` (guarded by `window.__contactDelegatedBound`) rather than to the form, because on the home page the form is injected after load. Do not rebind it to the element.

## Deployment

Render deploys `main` automatically after every merge. Nothing needs building: the dashboard's build command (`npm install; npm run build`) installs nothing and only prints a message, and only `public/` is published. Releases are tags (`v*.*.*`): the release workflow attaches a zip of `public/` to a GitHub release.

### Render settings

Render applies the settings in its dashboard; the deploy log shows the dashboard's build command, not the one in `render.yml`, and the headers below came into effect only when they were added there. `render.yml` keeps the clean-URL rewrites and a record of the intended headers, but the dashboard is the source of truth. As of 2 December 2026:

| Setting | Where | Value |
| --- | --- | --- |
| Build command | Dashboard → Settings | `npm install; npm run build` (installs nothing, prints a message) |
| Publish directory | Dashboard → Settings | `public` |
| Auto-deploy | Dashboard → Settings | On, from `main` |
| `X-Frame-Options` | Dashboard → Headers, path `/*` | `DENY` |
| `Referrer-Policy` | Dashboard → Headers, path `/*` | `strict-origin-when-cross-origin` |
| `Strict-Transport-Security` | Dashboard → Headers, path `/*` | `max-age=31536000; includeSubDomains` |
| `X-Content-Type-Options` | Already sent before the dashboard headers were added | `nosniff` |
| Cache | Live value, not set in this repo or the dashboard headers | `public, max-age=0, s-maxage=300`: browsers revalidate, the CDN keeps a copy of each URL for five minutes and ignores the query string |
| `/openunivcourses` rules | Dashboard → Redirects/Rewrites | See [Free ML Courses](#free-ml-courses-at-openunivcourses) |

`render.yml` also lists a `Permissions-Policy` header and one-hour and one-day cache lifetimes; none of them are live. Because the CDN ignores the query string, a `?v=` stamp does not refresh a file; the hashed file names do (see [How the site works](#how-the-site-works)). A deploy reaches visitors within five minutes, and until then a visitor may see the previous version of a page, with the styles it was built for. HSTS tells browsers to use HTTPS for organokov.com and every subdomain for a year; keep every subdomain on HTTPS.

Check the live headers with:

```bash
curl -sI https://www.organokov.com/ | grep -iE 'x-frame|referrer|strict-transport|nosniff|cache-control'
```

If an old file keeps being served after it was deleted from the repo, use **Manual Deploy → Clear build cache & deploy**.

**Domain.** `www.organokov.com` is a CNAME to the Render subdomain; the apex `organokov.com` points to Render with an A record (or ALIAS/ANAME). Render issues the TLS certificates.

**SEO.** Every page has a canonical link and share tags; `sitemap.xml` lists the canonical clean URLs; `robots.txt` points to the sitemap; `404.html` is marked `noindex`.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the site works, from the dual-page model and the home loader to theming and known quirks.
- [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md): local work, the branch and PR flow, and step-by-step guides for adding a page, a post or a palette.

## Licence

© 2025-2026 Mukharbek Organokov. Released under the [GNU General Public License v3.0](LICENSE).
