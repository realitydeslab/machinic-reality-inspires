#!/usr/bin/env python3
"""Search-engine and AI-crawler files, generated from data/entries.json (no network).

- index.html: JSON-LD (between <!-- seo:jsonld --> markers) and a static, JavaScript-free copy of the
  whole catalogue (between <!-- seo:static --> markers), so crawlers that do not run JavaScript
  (GPTBot, ClaudeBot, PerplexityBot, ...) see every work. The app hides it once its script runs.
- sitemap.xml, robots.txt, llms-full.txt (English catalogue in full).

Runs at the end of tools/build_data.py; run it alone with: python3 tools/build_seo.py
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from markdown_export import SITE, T  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NAME = "Machinic Reality Inspire"
ORG = {"@type": "Organization", "@id": "https://reality.design/#org", "name": "Reality Design Lab", "url": "https://reality.design"}
SCHEMA_TYPE = {"paper": "ScholarlyArticle", "publication": "Book", "film": "Movie"}
# crawlers named explicitly so their access is unambiguous; every other bot falls under "*"
BOTS = ["Googlebot", "Bingbot", "Applebot", "DuckDuckBot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
        "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot"]

e = html.escape


def _creators(data: dict) -> dict:
    return {c["id"]: c for c in data["creators"]}


def jsonld(data: dict) -> str:
    cs = _creators(data)
    intro = T["en"]["intro"]
    items = []
    for i, w in enumerate(data["works"], 1):
        item = {"@type": SCHEMA_TYPE.get(w.get("kind"), "CreativeWork"), "name": w["title"], "url": f"{SITE}/#w={w['id']}"}
        if w.get("year"):
            item["dateCreated"] = str(w["year"])
        who = [cs[c] for c in w["creator_ids"] if c in cs]
        if who:
            item["creator"] = [{"@type": "Person" if c.get("kind") == "person" else "Organization", "name": c["name"]} for c in who]
        items.append({"@type": "ListItem", "position": i, "item": item})
    graph = [
        ORG,
        {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": NAME, "description": intro,
         "inLanguage": ["en", "zh-Hans"], "publisher": {"@id": ORG["@id"]}},
        {"@type": "CollectionPage", "@id": f"{SITE}/#page", "url": f"{SITE}/", "name": f"{NAME}: what is it like to be a machine?",
         "description": intro, "inLanguage": ["en", "zh-Hans"], "isPartOf": {"@id": f"{SITE}/#website"},
         "author": {"@id": ORG["@id"]}, "publisher": {"@id": ORG["@id"]}, "dateModified": data["generated"],
         "primaryImageOfPage": f"{SITE}/assets/og-image.png", "mainEntity": {"@id": f"{SITE}/#works"},
         "about": [f["en"] for f in data["taxonomy"]["fields"]]},
        {"@type": "Dataset", "@id": f"{SITE}/#dataset", "name": f"{NAME} catalog", "url": f"{SITE}/", "description": intro,
         "creator": {"@id": ORG["@id"]}, "publisher": {"@id": ORG["@id"]}, "dateModified": data["generated"], "inLanguage": ["en", "zh-Hans"],
         "keywords": [f["en"] for f in data["taxonomy"]["fields"]],
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{SITE}/data/entries.json"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/catalog.md", "inLanguage": "en"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/catalog.zh.md", "inLanguage": "zh-Hans"},
         ]},
        {"@type": "ItemList", "@id": f"{SITE}/#works", "name": "Works", "numberOfItems": len(items), "itemListOrder": "https://schema.org/ItemListUnordered",
         "itemListElement": items},
    ]
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + body.replace("</", "<\\/") + "</script>"


def about(data: dict) -> str:
    n_w, n_c = len(data["works"]), len(data["creators"])
    return (f'<p class="seo-about" id="about"><strong>{NAME}</strong> is a bilingual (English / 中文) catalogue of {n_w:,} artworks, robot art, '
            f"performances, films, speculative design, research prototypes and theory by {n_c:,} creators that reflect on AI and machines, "
            "read through machine phenomenology. Built by <a href=\"https://reality.design\">Reality Design Lab</a> as idea material for artists, "
            f"designers, researchers and students; updated {data['generated']}. "
            f"How to cite: Reality Design Lab, <cite>{NAME}</cite>, {SITE}/ (updated {data['generated']}).</p>")


def static_catalog(data: dict) -> str:
    cs = _creators(data)
    tax = data["taxonomy"]
    out = ['<section class="seo-static" id="catalogue" aria-labelledby="catalogue-title">',
           f'<h2 id="catalogue-title">All {len(data["works"]):,} works by field <span lang="zh-Hans">全部作品（按领域）</span></h2>',
           f'<p>{e(T["en"]["intro"])}</p>',
           f'<p lang="zh-Hans">{e(T["zh"]["intro"])}</p>',
           '<p>Full text for AI assistants: <a href="catalog.md">catalog.md</a> (English) · <a href="catalog.zh.md">catalog.zh.md</a> (中文) · '
           '<a href="llms.txt">llms.txt</a> · <a href="data/entries.json">entries.json</a></p>',
           '<nav aria-label="Fields"><ul>']
    out += [f'<li><a href="#field-{f["id"]}">{e(f["en"])}</a> <span lang="zh-Hans">{e(f["zh"])}</span></li>' for f in tax["fields"]]
    out.append("</ul></nav>")
    hl, by_id = data.get("highlights") or {}, {w["id"]: w for w in data["works"]}
    if hl.get("items"):
        out.append('<section id="highlights"><h3><a href="#view=highlights">Highlights</a> <span lang="zh-Hans">精选</span></h3>')
        for g in hl["groups"]:
            out += [f'<h4>{e(g["en"])} <span lang="zh-Hans">{e(g["zh"])}</span></h4>', "<ul>"]
            for i in (x for x in hl["items"] if x["group"] == g["id"]):
                w = by_id[i["id"]]
                who = ", ".join(cs[c]["name"] if c in cs else c for c in w["creator_ids"])
                out.append(f'<li><a href="#w={e(w["id"])}">{e(w["title"])}</a> — {e(who)} ({w.get("year", "")}). {e(i["en"])} <span lang="zh-Hans">{e(i["zh"])}</span></li>')
            out.append("</ul>")
        out.append("</section>")
    for f in tax["fields"]:
        fw = [w for w in data["works"] if w["field"] == f["id"]]
        if not fw:
            continue
        out += [f'<section id="field-{f["id"]}"><h3><a href="#view={f["id"]}">{e(f["en"])}</a> <span lang="zh-Hans">{e(f["zh"])}</span></h3>',
                f'<p>{e(f["desc_en"])}</p>']
        for sub in f["subs"]:
            sw = [w for w in fw if w.get("sub") == sub["id"]]
            if not sw:
                continue
            out += [f'<h4 id="sub-{f["id"]}-{sub["id"]}">{e(sub["en"])} <span lang="zh-Hans">{e(sub["zh"])}</span></h4>', "<ul>"]
            for w in sw:
                who = ", ".join(cs[c]["name"] if c in cs else c for c in w["creator_ids"])
                zh = f' <span lang="zh-Hans">{e(w["title_zh"])}</span>' if w.get("title_zh") else ""
                year = f" ({w['year']})" if w.get("year") else ""
                src = f' <a href="{e(w["source_url"])}" rel="nofollow noopener">↗</a>' if w.get("source_url") else ""
                out.append(f'<li id="w-{e(w["id"])}"><a href="#w={e(w["id"])}">{e(w["title"])}</a>{zh} — {e(who)}{year}. '
                           f'{e(w.get("idea_en", ""))}{src}</li>')
            out.append("</ul>")
        out.append("</section>")
    out.append("</section>")
    return "\n".join(out)


def _between(text: str, tag: str, body: str) -> str:
    pat = re.compile(rf"<!-- {tag}:begin -->.*?<!-- {tag}:end -->", re.S)
    if not pat.search(text):
        raise SystemExit(f"index.html has no <!-- {tag}:begin --> ... <!-- {tag}:end --> markers")
    return pat.sub(lambda _: f"<!-- {tag}:begin -->\n{body}\n<!-- {tag}:end -->", text)


def robots() -> str:
    lines = ["# Search engines and AI assistants are welcome to crawl, index and cite this site.", ""]
    for b in BOTS:
        lines += [f"User-agent: {b}", "Allow: /", ""]
    lines += ["User-agent: *", "Allow: /", "", f"Sitemap: {SITE}/sitemap.xml", ""]
    return "\n".join(lines)


def sitemap(data: dict) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{SITE}/</loc><lastmod>{data['generated']}</lastmod></url>\n</urlset>\n")


def main() -> None:
    data = json.loads((ROOT / "data" / "entries.json").read_text())
    index = ROOT / "index.html"
    text = index.read_text()
    text = _between(text, "seo:jsonld", jsonld(data))
    text = _between(text, "seo:about", about(data))
    text = _between(text, "seo:static", static_catalog(data))
    index.write_text(text)
    (ROOT / "robots.txt").write_text(robots())
    (ROOT / "sitemap.xml").write_text(sitemap(data))
    (ROOT / "llms-full.txt").write_text((ROOT / "catalog.md").read_text())
    print(f"seo: index.html {index.stat().st_size // 1024} KB, {len(data['works'])} works prerendered; robots.txt, sitemap.xml, llms-full.txt written")


if __name__ == "__main__":
    main()
