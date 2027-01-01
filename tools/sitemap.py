"""The list of all pages for search engines (sitemap.xml), and nothing a visitor ever sees. 1 January 2027, asked by Freegrass ("Can we boost our ranking on the search results?").
Run it after adding, renaming or removing a page:  python3 tools/sitemap.py
Pages that only send people on are left out (they have a line with "canonical"), and so are the short links in story/."""
import pathlib
HOME = "https://asif-charts.github.io/"      # change it with the address of the site, here and in robots.txt
root = pathlib.Path(__file__).resolve().parent.parent
pages = [p.name for p in sorted(root.glob("*.html")) if 'rel="canonical"' not in p.read_text(encoding="utf-8")[:1500] and 'http-equiv="refresh"' not in p.read_text(encoding="utf-8")[:1500]]
pages = ["index.html"] + [p for p in pages if p not in ("index.html", "404.html")]
lines = "".join(f"  <url><loc>{HOME}{'' if p == 'index.html' else p}</loc></url>\n" for p in pages)
(root / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{lines}</urlset>\n', encoding="utf-8")
print(len(pages), "pages:", " ".join(pages))
