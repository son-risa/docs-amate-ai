# docs-amate-ai

The top page of https://docs.amate.ai/ .

- This repository holds the top page (`index.html`, Japanese in `ja/index.html`), its style (`top.css`), the light/dark switch (`top.js`) and the not-found page (`404.html`). req-tools' pages (son-risa/req-tools `site/`) use the same `top.css` and `top.js`.
- `/amate/`, `/apple/`, `/maynae/`, `/idp/` and `/req-tools/` are served from each product's own site. Do not put files under those paths here.
- Paths in pages are written from the root (`/maynae/`), because the pages are served at https://docs.amate.ai/ .
- GitHub Pages publishes the `main` branch as is.

## Generated parts

The failure patterns pages (`patterns/`, `ja/patterns/`) and every `<!--gen:NAME-->…<!--/gen-->` span (for example the pattern count on the top pages, and the bar at the top of every page, `<!--gen:bar-->`) are built by `tools/build.py`, from `data/patterns.json` for the patterns. Edit the data, then run `python3 tools/build.py`. CI runs `python3 tools/build.py --check` and fails if a generated file is out of date.

## Checks

`python3 tools/check.py` (also in CI) checks what needs no judgment: every page has its English or Japanese pair, the pair has the same card ids, links inside the site point at pages in this repo, every page has the head it needs (lang, title, description, canonical, hreflang), and every page has the bar and loads `/top.js`.

## Look

`top.css` follows the product sites (/amate/, /idp/, /apple/, /maynae/, built with Zensical): their colours (rust-idp's `site/overrides/assets/site.css`), a bar at the top with the language menu, the light/dark switch and the repository, a pill-shaped language link, cards and buttons. When the product sites' look changes, change `top.css` with it. req-tools copies the bar's markup from `bar()` in `tools/build.py` with its own paths and repository. `top.css` is served with a 4-hour max-age, so `tools/build.py` adds `?v=<content hash>` to every page's `/top.css` and `/top.js`, and the bar's icons carry their own width and height: after changing `top.css` or `top.js`, run `python3 tools/build.py` (CI fails otherwise) and copy the new `?v=` into req-tools' pages.

## Page templates

`data/page-types.json` holds the template of each kind of page (top, story (now only a moved notice), concepts, list): its parts in order, whether each part is required and why, and the pages it must link to. Each `<section>` carries `data-part="NAME"`. A new page must be added to one kind, or `tools/check.py` fails.

## License

MIT (see [`LICENSE`](LICENSE)). The icons in the bar (`ICONS` in `tools/build.py`) keep their own licenses:

- book-open, sun, languages: [Lucide](https://lucide.dev), ISC License, Copyright (c) 2026 Lucide Icons and Contributors.
- moon: Lucide's copy of a [Feather](https://feathericons.com) icon, MIT License, Copyright (c) 2013-present Cole Bemis.
- git: Font Awesome Free 7.3.1, icons under CC BY 4.0, Copyright 2026 Fonticons, Inc.; its notice stays inside the SVG on every page.

The full license texts are in [`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md).
