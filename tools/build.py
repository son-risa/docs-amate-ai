#!/usr/bin/env python3
"""Build the pages that come from data/ (see data/patterns.json and data/counts.json).

  python3 tools/build.py          write the generated pages and counts
  python3 tools/build.py --check  write nothing; exit 1 if any file differs from what would be generated
"""
import hashlib, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = html.escape
DATA = json.loads((ROOT / "data/patterns.json").read_text())
PATS, GROUPS = DATA["patterns"], DATA["groups"]
COUNTS = json.loads((ROOT / "data/counts.json").read_text())
MONTHS = "January February March April May June July August September October November December".split()

T = {
 "ja": dict(title="失敗のパターン集 — docs.amate.ai", h1="AI エージェントの失敗のパターン",
  lead="私たちの AI エージェントの記録から集めた、どの AI エージェントにも起きる失敗のパターン {n} 個です。モデルが賢くなっても、形を変えて残ります。",
  note="「気づく仕組み」は、maynae の作法（スキル）・門（フック）・体（サブエージェント）のうち、そのパターンの一部か全部に気づくものです。「まだ無い」は、気づく仕組みがまだ無いパターンです。「公開版にはまだ無い」は、私たちの手元にだけ仕組みがあるパターンです。",
  mech="気づく仕組み", none="まだ無い", priv="公開版にはまだ無い", top="/ja/", toplabel="トップへ戻る", other="/patterns/", otherlabel="English", otherlang="en",
  desc="AI エージェントに長い仕事を任せたときに起きる失敗のパターンと、それに気づく maynae の仕組み。", path="/ja/patterns/"),
 "en": dict(title="Failure patterns — docs.amate.ai", h1="Failure patterns of AI agents",
  lead="{n} failure patterns that happen to any AI agent, collected from the records of our own agents. They stay, in other shapes, as models get smarter.",
  note='"Noticed by" lists the maynae manners (skills), gates (hooks) and bodies (subagents) that notice some or all of the pattern. "Nothing yet" means no mechanism notices it yet. "Not in the public version yet" means a mechanism exists only in our own setup.',
  mech="Noticed by", none="Nothing yet", priv="Not in the public version yet", top="/", toplabel="Back to the top", other="/ja/patterns/", otherlabel="日本語", otherlang="ja",
  desc="Failure patterns that happen when an AI agent is given a long task, and the maynae mechanisms that notice them.", path="/patterns/"),
}


ICONS = {'logo': '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" class="lucide lucide-book-open" viewBox="0 0 24 24"><path d="M12 5v16M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z"/></svg>', 'moon': '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" class="lucide lucide-moon" viewBox="0 0 24 24"><path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/></svg>', 'sun': '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" class="lucide lucide-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>', 'lang': '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" class="lucide lucide-languages" viewBox="0 0 24 24"><path d="m5 8 6 6M4 14l6-6 2-3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6"/></svg>', 'git': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 448 512"><!--! Font Awesome Free 7.3.1 by @fontawesome - https://fontawesome.com License - https://fontawesome.com/license/free (Icons: CC BY 4.0, Fonts: SIL OFL 1.1, Code: MIT License) Copyright 2026 Fonticons, Inc.--><path fill="currentColor" d="M439.6 236.1 244 40.5c-5.4-5.5-12.8-8.5-20.4-8.5s-15 3-20.4 8.4L162.5 81l51.5 51.5c27.1-9.1 52.7 16.8 43.4 43.7l49.7 49.7c34.2-11.8 61.2 31 35.5 56.7-26.5 26.5-70.2-2.9-56-37.3L240.3 199v121.9c25.3 12.5 22.3 41.8 9.1 55-6.4 6.4-15.2 10.1-24.3 10.1s-17.8-3.6-24.3-10.1c-17.6-17.6-11.1-46.9 11.2-56v-123c-20.8-8.5-24.6-30.7-18.6-45L142.6 101 8.5 235.1C3 240.6 0 247.9 0 255.5s3 15 8.5 20.4l195.6 195.7c5.4 5.4 12.7 8.4 20.4 8.4s15-3 20.4-8.4l194.7-194.7c5.4-5.4 8.4-12.8 8.4-20.4s-3-15-8.4-20.4"/></svg>'}

REPO = "https://github.com/son-risa/docs-amate-ai"


def sized(svg: str, px: int) -> str:
    """An icon with its size written on it, so it stays small even before /top.css arrives."""
    return svg.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)


def stamp(text: str) -> str:
    """Point /top.css and /top.js at their current content (?v=<sha256, 10 hex>), so a browser that
    kept an older copy (top.css is served with a 4-hour max-age) fetches the new one with the page."""
    for name in ("top.css", "top.js"):
        v = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]
        text = re.sub(rf'"/{re.escape(name)}(\?v=[0-9a-f]*)?"', f'"/{name}?v={v}"', text)
    return text


def bar(rel: str, repo: str = REPO, home: str = "", paths: tuple = ()) -> str:
    """The bar at the top of a page, shaped like the product sites' header: logo and name,
    light/dark switch, language menu, repository link. rel is the page's path in the site.
    paths gives the English and Japanese pages when they are not / and /ja/ (req-tools copies the
    bar with ("/req-tools/", "/req-tools/ja/") and its own repo)."""
    ja = rel.startswith("ja/")
    path = "/" + re.sub(r"(^|/)index\.html$", r"\1", rel)
    if rel == "404.html":
        en_path, ja_path = "/", "/ja/"
    else:
        en_path = path[3:] if ja else path
        ja_path = path if ja else "/ja" + path
    if paths:
        en_path, ja_path = paths
    home = home or ("/ja/" if ja else "/")
    cur = ' aria-current="page"'
    t = {"scheme": "明るい表示と暗い表示を切り替える", "lang": "言語を選ぶ", "repo": "リポジトリを開く"} if ja else \
        {"scheme": "Switch between light and dark", "lang": "Select language", "repo": "Go to repository"}
    return f"""<header class="bar"><nav class="bar-inner" aria-label="{'ヘッダー' if ja else 'Header'}">
  <a class="bar-logo" href="{home}">{sized(ICONS['logo'], 24)}<span class="bar-name">docs.amate.ai</span></a>
  <button class="bar-icon scheme-toggle" type="button" title="{t['scheme']}" aria-label="{t['scheme']}"><span class="scheme-light">{sized(ICONS['moon'], 22)}</span><span class="scheme-dark">{sized(ICONS['sun'], 22)}</span></button>
  <details class="bar-menu"><summary class="bar-icon" title="{t['lang']}" aria-label="{t['lang']}">{sized(ICONS['lang'], 22)}</summary>
    <ul><li><a href="{en_path}" hreflang="en" lang="en"{'' if ja else cur}>English</a></li><li><a href="{ja_path}" hreflang="ja" lang="ja"{cur if ja else ''}>日本語</a></li></ul></details>
  <a class="bar-repo" href="{repo}" title="{t['repo']}">{sized(ICONS['git'], 20)}<span>{E(repo.split("github.com/")[1])}</span></a>
</nav></header>"""


def patterns_page(lang: str) -> str:
    t = T[lang]
    o = [f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(t['title'])}</title>
<meta name="description" content="{E(t['desc'])}">
<link rel="canonical" href="https://docs.amate.ai{t['path']}">
<link rel="alternate" hreflang="en" href="https://docs.amate.ai/patterns/">
<link rel="alternate" hreflang="ja" href="https://docs.amate.ai/ja/patterns/">
<link rel="stylesheet" href="/top.css">
<script src="/top.js"></script>
</head>
<body>
<!--gen:bar-->{bar(t['path'][1:] + 'index.html')}<!--/gen-->
<main>
  <header class="hero">
    <p class="eyebrow"><a href="{t['top']}">docs.amate.ai</a> <a class="lang" href="{t['other']}" hreflang="{t['otherlang']}" lang="{t['otherlang']}">{t['otherlabel']}</a></p>
    <h1>{E(t['h1'])}</h1>
    <p class="lead">{E(t['lead'].format(n=len(PATS)))}</p>
  </header>
  <section data-part="intro">
    <p>{E(t['note'])}</p>
  </section>"""]
    for g in GROUPS:
        o.append(f"  <section data-part=\"group\">\n    <h2>{E(g[lang])}</h2>\n    <div class=\"grid\">")
        for p in PATS:
            if p["group"] != g["ja"]:
                continue
            m = ", ".join(p["noticed_by"]) if p["noticed_by"] else (t["priv"] if p["private_only"] else t["none"])
            o.append(f'      <article class="card" id="{p["id"].lower()}"><h3>{E(p["id"])} {E(p["name"][lang])}</h3><p>{E(p["what"][lang])}</p><p class="links">{E(t["mech"])}: {E(m)}</p></article>')
        o.append("    </div>\n  </section>")
    o.append(f"""  <section data-part="back">
    <p class="actions"><a class="button" href="{t['top']}">{E(t['toplabel'])}</a></p>
  </section>
</main>
</body>
</html>""")
    return "\n".join(o) + "\n"


def fill(text: str, values: dict) -> str:
    """Replace each <!--gen:NAME-->...<!--/gen--> span with values[NAME]; an unknown NAME is an error."""
    def one(m):
        if m.group(1) not in values:
            raise SystemExit(f"unknown gen marker: {m.group(1)}")
        return f"<!--gen:{m.group(1)}-->{values[m.group(1)]}<!--/gen-->"
    return re.sub(r"<!--gen:([a-z-]+)-->.*?<!--/gen-->", one, text, flags=re.S)


def group_cards(lang: str) -> str:
    """One card per group: its name and count, then the first three patterns linked to the patterns page."""
    t = T[lang]
    more = {"ja": "ほか {n} 個", "en": "and {n} more"}[lang]
    o = ['<div class="grid">']
    for g in GROUPS:
        ps = [p for p in PATS if p["group"] == g["ja"]]
        links = [f'<a href="{t["path"]}#{p["id"].lower()}">{E(p["name"][lang])}</a>' for p in ps[:3]]
        rest = more.format(n=len(ps) - 3) if len(ps) > 3 else ""
        if lang == "ja":
            o.append(f'      <article class="card"><h3>{E(g[lang])}（{len(ps)}）</h3><p>{"。".join(links)}。{rest}</p></article>')
        else:
            o.append(f'      <article class="card"><h3>{E(g[lang])} ({len(ps)})</h3><p>{". ".join(links)}.{" " + rest if rest else ""}</p></article>')
    o.append("    </div>")
    return "\n".join(o)


def promise_cell(lang: str, s: dict) -> str:
    """Active promises, then the retired and candidate ones and the total when there are any."""
    total = s["active"] + s["retired"] + s["candidate"]
    if lang == "ja":
        rest = [f"{w} {s[k]:,}" for k, w in (("retired", "引退"), ("candidate", "候補")) if s[k]]
        return f"有効 {s['active']:,}" + (f"（{'、'.join(rest)}、計 {total:,}）" if rest else "")
    rest = [f"{s[k]:,} {k}" for k in ("retired", "candidate") if s[k]]
    return f"{s['active']:,} active" + (f" ({', '.join(rest)}, {total:,} in all)" if rest else "")


def counts_rows(lang: str) -> str:
    """The rows of the counts table, from data/counts.json."""
    return "\n".join(
        f'      <tr><td><a href="https://github.com/{s["repo"]}/tree/main/.vicara/ledger">{E(s["name"])}</a></td>'
        f'<td>{E(s["keeps"][lang], quote=False)}</td><td>{promise_cell(lang, s)}</td><td>{s["with_target"]:,}</td><td>{s["targets"]:,}</td></tr>'
        for s in COUNTS["systems"])


def counted_on(lang: str, date: str) -> str:
    y, m, d = (int(x) for x in date.split("-"))
    return f"{y} 年 {m} 月 {d} 日" if lang == "ja" else f"{MONTHS[m - 1]} {d}, {y}"


def outputs() -> dict:
    out = {"patterns/index.html": stamp(patterns_page("en")), "ja/patterns/index.html": stamp(patterns_page("ja"))}
    for f in sorted(ROOT.glob("**/*.html")):
        rel = str(f.relative_to(ROOT))
        if rel in out:
            continue
        s = f.read_text()
        if "<!--gen:" in s:
            lang = "ja" if rel.startswith("ja/") else "en"
            out[rel] = stamp(fill(s, {"patterns-count": str(len(PATS)), "pattern-groups": group_cards(lang), "bar": bar(rel),
                                       "counts-rows": counts_rows(lang), "counts-date": counted_on(lang, COUNTS["counted"])}))
    return out


def main() -> int:
    check = "--check" in sys.argv[1:]
    bad = []
    for rel, want in outputs().items():
        f = ROOT / rel
        have = f.read_text() if f.exists() else None
        if have == want:
            continue
        bad.append(rel)
        if not check:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(want)
    if check and bad:
        print("out of date (run python3 tools/build.py): " + ", ".join(bad))
        return 1
    print(("would change: " if check else "wrote: ") + (", ".join(bad) or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
