#!/usr/bin/env python3
"""Build the pages that come from data/ (see data/patterns.json).

  python3 tools/build.py          write the generated pages and counts
  python3 tools/build.py --check  write nothing; exit 1 if any file differs from what would be generated
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = html.escape
DATA = json.loads((ROOT / "data/patterns.json").read_text())
PATS, GROUPS = DATA["patterns"], DATA["groups"]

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
</head>
<body>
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


def outputs() -> dict:
    out = {"patterns/index.html": patterns_page("en"), "ja/patterns/index.html": patterns_page("ja")}
    for f in sorted(ROOT.glob("**/*.html")):
        rel = str(f.relative_to(ROOT))
        if rel in out:
            continue
        s = f.read_text()
        if "<!--gen:" in s:
            lang = "ja" if rel.startswith("ja/") else "en"
            out[rel] = fill(s, {"patterns-count": str(len(PATS)), "pattern-groups": group_cards(lang)})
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
