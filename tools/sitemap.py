"""The list of all pages for search engines (sitemap.xml), and nothing a visitor ever sees. 1 January 2027, asked by Freegrass ("Can we boost our ranking on the search results?").
Run it after adding, renaming or removing a page, a story or a word of the glossary:  python3 tools/sitemap.py
It also writes the stories and the glossary as plain text in <noscript> on their pages (between the marks "plain"): many search engines and all AIs read no scripts, and saw empty pages there. The same words as on the page, nothing else.
Pages that only send people on are left out (they have a line with "canonical"), and so are the short links in story/."""
import datetime, html, json, pathlib, re
HOME = "https://asif-charts.github.io/"      # change it with the address of the site, here and in robots.txt
root = pathlib.Path(__file__).resolve().parent.parent
pages = [p.name for p in sorted(root.glob("*.html")) if "<title>" in p.read_text(encoding="utf-8") and 'rel="canonical"' not in p.read_text(encoding="utf-8")[:1500] and 'http-equiv="refresh"' not in p.read_text(encoding="utf-8")[:1500]]
pages = ["index.html"] + [p for p in pages if p not in ("index.html", "404.html")]
lines = "".join(f"  <url><loc>{HOME}{'' if p == 'index.html' else p}</loc></url>\n" for p in pages)
(root / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{lines}</urlset>\n', encoding="utf-8")
print(len(pages), "pages:", " ".join(pages))

e = lambda t: html.escape(str(t), quote=True)
def plain(page, after, text):
    p = root / page; s = re.sub(r"\n  <!-- plain -->.*?<!-- /plain -->", "", p.read_text(encoding="utf-8"), flags=re.S); assert s.count(after) == 1, page
    p.write_text(s.replace(after, f"{after}\n  <!-- plain --><noscript>{text}</noscript><!-- /plain -->"), encoding="utf-8")
S = json.loads((root / "data/stories.json").read_text(encoding="utf-8"))["stories"]; G = json.loads((root / "data/glossary.json").read_text(encoding="utf-8"))
plain("stories.html", '<div id="stories"></div>', "<ul>" + "".join(f'<li><a href="{e(x["href"])}">{e(x["title"])}</a>: {e(x["say"])}</li>' for x in S) + "</ul>")
plain("glossary.html", '<dl id="gl-list" class="gl-list"></dl>', "<dl>" + "".join(f"<dt>{e(x[1])}{': ' + e(x[2]) if x[2] else ''}</dt><dd>{e(x[3])}</dd>" for x in G) + "</dl>")
print(len(S), "stories and", len(G), "words as plain text")

# The data files of data.html with a label that Google Dataset Search reads (schema.org/Dataset): who made the data, which years, where the file is. Needs charts/downloads.json: first "bash tools/site.sh get". The institutes are the makers, never we
f = root / "charts/downloads.json"
if f.exists():
    OLD = str(datetime.date.today() - datetime.timedelta(days=200))      # a series that has stopped (PIOMAS) gets its last day
    D = [{"@type": "Dataset", "name": f"{g['title']}: {x['name']}", "description": f"{x['name']}. {x['what']} Source: {', '.join(q[0] for q in x['sources'])}. One CSV file, renewed automatically by ASIF Charts, the companion website of the Arctic Sea Ice Forum.", "url": HOME + "data.html", "isAccessibleForFree": True,
          "creator": [{"@type": "Organization", "name": q[0], "url": q[1]} for q in x["sources"]], "temporalCoverage": f"{x['first']}/{x['last'] if len(x['last']) > 4 and x['last'] < OLD else '..'}", "includedInDataCatalog": {"@type": "DataCatalog", "name": "ASIF Charts", "url": HOME + "data.html"},
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": HOME + "charts/" + x["file"]}]} for g in json.loads(f.read_text(encoding="utf-8"))["groups"] for x in g["files"] if x.get("file") and x.get("first")]
    p = root / "data.html"; s = re.sub(r"<!-- labels -->.*?<!-- /labels -->\n", "", p.read_text(encoding="utf-8"), flags=re.S); assert s.count("</head>") == 1
    p.write_text(s.replace("</head>", '<!-- labels --><script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": D}, ensure_ascii=False).replace("</", "<\\/") + "</script><!-- /labels -->\n</head>"), encoding="utf-8"); print(len(D), "data files with a label")
