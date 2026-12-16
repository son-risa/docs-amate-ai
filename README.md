# docs-amate-ai

The top page of https://docs.amate.ai/ .

- This repository holds the top page (`index.html`, Japanese in `ja/index.html`), its style (`top.css`) and the not-found page (`404.html`).
- `/amate/`, `/apple/`, `/maynae/`, `/idp/` and `/req-tools/` are served from each product's own site. Do not put files under those paths here.
- Paths in pages are written from the root (`/maynae/`), because the pages are served at https://docs.amate.ai/ .
- GitHub Pages publishes the `main` branch as is.

## Generated parts

The failure patterns pages (`patterns/`, `ja/patterns/`) and every `<!--gen:NAME-->…<!--/gen-->` span (for example the pattern count on the top pages) are built from `data/patterns.json`. Edit the data, then run `python3 tools/build.py`. CI runs `python3 tools/build.py --check` and fails if a generated file is out of date.

## Checks

`python3 tools/check.py` (also in CI) checks what needs no judgment: every page has its English or Japanese pair, the pair has the same card ids, links inside the site point at pages in this repo, and every page has the head it needs (lang, title, description, canonical, hreflang).

## Page templates

`data/page-types.json` holds the template of each kind of page (top, story, concepts, list): its parts in order, whether each part is required and why, and the pages it must link to. Each `<section>` carries `data-part="NAME"`. A new page must be added to one kind, or `tools/check.py` fails.
