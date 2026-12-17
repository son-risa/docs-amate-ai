#!/usr/bin/env python3
"""Checks that need no judgment, run in CI.

  1. Every English page has a Japanese page at ja/<same path>, and the other way round (404.html excepted).
  2. A page and its pair have the same card ids (id="...") in the same order.
  4. Every page (404.html excepted) has the head every page needs: <html lang> that matches its folder, a <title>, a
     meta description, a canonical link to its own URL, and hreflang links to both the English and the Japanese page.
  5. Every page (404.html excepted) belongs to one kind in data/page-types.json and follows its template: each <section>
     has a data-part the kind defines, in the kind's order; required parts are there; only "repeat" parts appear more than
     once; and the page links to the pages the kind lists (the Japanese page to the ja/ ones).
  3. Every link inside the site (href="/...") points at a page or file in this repo. Paths the router sends to other
     products (/idp/, /apple/, /maynae/, /amate/, /req-tools/, /vicara/) are skipped: they are not in this repo.
  6. Every page, 404.html too, has the bar at the top (<!--gen:bar-->, filled by tools/build.py) and loads /top.js (build.py adds ?v=<content hash> to /top.css and /top.js).
  7. Links that lead on from a section are buttons in <p class="actions">: plain <p class="links"> is only for the
     small links at the foot of a card (<article class="card">).
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OTHER = ("/idp/", "/apple/", "/maynae/", "/amate/", "/req-tools/", "/vicara/")
SKIP = {"404.html"}


def pages() -> list:
    return sorted(str(p.relative_to(ROOT)) for p in ROOT.glob("**/*.html") if not any(x.startswith(".") for x in p.parts))


def exists(href: str) -> bool:
    path = href.split("#", 1)[0].split("?", 1)[0]
    if not path or path == "/":
        return (ROOT / "index.html").exists()
    f = ROOT / path.lstrip("/")
    return (f / "index.html").exists() if path.endswith("/") else f.exists()


def has_class(name: str) -> str:
    """A regex for a class attribute whose value holds the class name (quoted with " or ', or bare)."""
    n = re.escape(name)
    return rf"""class\s*=\s*(?:"[^"]*\b{n}\b[^"]*"|'[^']*\b{n}\b[^']*'|{n}(?=[\s>]))"""


def main() -> int:
    bad = []
    ps = pages()
    en = [p for p in ps if not p.startswith("ja/") and p not in SKIP]
    ja = [p for p in ps if p.startswith("ja/")]
    for p in en:
        if "ja/" + p not in ps:
            bad.append(f"no Japanese pair: {p}")
    for p in ja:
        if p[3:] not in ps:
            bad.append(f"no English pair: {p}")
    for p in en:
        q = "ja/" + p
        if q in ps:
            a = re.findall(r'<article[^>]* id="([^"]+)"', (ROOT / p).read_text())
            b = re.findall(r'<article[^>]* id="([^"]+)"', (ROOT / q).read_text())
            if a != b:
                bad.append(f"card ids differ: {p} {len(a)} / {q} {len(b)}")
    for p in ps:
        for href in re.findall(r'href="(/[^"]*)"', (ROOT / p).read_text()):
            if href.startswith(OTHER) or href.startswith("//"):
                continue
            if not exists(href):
                bad.append(f"broken link in {p}: {href}")
    for p in ps:
        t = (ROOT / p).read_text()
        if "<!--gen:bar-->" not in t or not re.search(r'<script src="/top\.js(\?v=[0-9a-f]+)?"></script>', t):
            bad.append(f"no bar or no /top.js: {p}")
        outside = re.sub(r"<!--.*?-->", "", t, flags=re.S)
        outside = re.sub(r"<article\b[^>]*\b" + has_class("card") + r"[^>]*>.*?</article>", "", outside, flags=re.S | re.I)
        if re.search(r"<[a-z]+\b[^>]*\b" + has_class("links"), outside, flags=re.I):
            bad.append(f"links outside a card (make them buttons in <p class=\"actions\">): {p}")
    for p in ps:
        if p in SKIP:
            continue
        s = (ROOT / p).read_text()
        url = "https://docs.amate.ai/" + p.removesuffix("index.html")
        enp = p[3:] if p.startswith("ja/") else p
        en_url = "https://docs.amate.ai/" + enp.removesuffix("index.html")
        ja_url = "https://docs.amate.ai/ja/" + enp.removesuffix("index.html")
        want = {
            "lang": f'<html lang="{"ja" if p.startswith("ja/") else "en"}"',
            "title": "<title>",
            "description": '<meta name="description" content="',
            "canonical": f'<link rel="canonical" href="{url}">',
            "hreflang en": f'<link rel="alternate" hreflang="en" href="{en_url}">',
            "hreflang ja": f'<link rel="alternate" hreflang="ja" href="{ja_url}">',
        }
        for k, v in want.items():
            if v not in s:
                bad.append(f"head without {k}: {p}")
    kinds = json.loads((ROOT / "data/page-types.json").read_text())["types"]
    owner = {}
    for kn, k in kinds.items():
        for p in k["pages"]:
            owner[p] = kn
            owner["ja/" + p] = kn
    for p in ps:
        if p in SKIP:
            continue
        if p not in owner:
            bad.append(f"page of no kind (add it to data/page-types.json): {p}")
            continue
        k = kinds[owner[p]]
        s = (ROOT / p).read_text()
        sections = re.findall(r"<section([^>]*)>", s)
        got = [re.search(r'data-part="([^"]+)"', a).group(1) if "data-part=" in a else "" for a in sections]
        order = [x["name"] for x in k["parts"]]
        for g in got:
            if g not in order:
                bad.append(f"part not in the template of {owner[p]}: {p} {g or '(no data-part)'}")
        idx = [order.index(g) for g in got if g in order]
        if idx != sorted(idx):
            bad.append(f"parts out of order: {p} {got}")
        for x in k["parts"]:
            n = got.count(x["name"])
            if x["required"] and n == 0:
                bad.append(f"required part missing: {p} {x['name']}")
            if n > 1 and not x.get("repeat"):
                bad.append(f"part repeated: {p} {x['name']}")
        base = "/ja/" if p.startswith("ja/") else "/"
        hrefs = set(re.findall(r'href="([^"#]*)', s))
        for l in k["links"]:
            if base + l not in hrefs:
                bad.append(f"missing link: {p} -> {base + l}")
    for b_ in bad:
        print(b_)
    print(f"{len(ps)} pages, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
