"""Validate the static CompTIA training solution route contract."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ("it-foundations-support", "cyber-defence-academy", "cloud-systems", "data-ai-readiness")
DOMAIN = "https://comptia.skunkworksacademy.com"

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.anchors, self.canonicals, self.titles, self.h1s = [], [], 0, 0
        self.anchor_depth = 0
        self.feed(path.read_text(encoding="utf-8"))
        assert self.anchor_depth == 0, path

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            assert self.anchor_depth == 0, "Nested anchor"
            self.anchor_depth += 1
            self.anchors.append(attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "title":
            self.titles += 1
        if tag == "h1":
            self.h1s += 1

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor_depth -= 1
            assert self.anchor_depth == 0, "Unmatched closing anchor"

home = Page(ROOT / "index.html")
tiles = [a for a in home.anchors if "solution-tile" in a.get("class", "").split()]
assert len(tiles) == len(SLUGS)
assert {a["href"] for a in tiles} == {f"/solutions/{slug}/" for slug in SLUGS}

for slug in SLUGS:
    base = f"/solutions/{slug}/"
    routes = {base, base + "support/", base + "documentation/"}
    for route in routes:
        path = ROOT / route.strip("/") / "index.html"
        page = Page(path)
        assert page.canonicals == [DOMAIN + route], path
        assert page.titles == page.h1s == 1, path
        assert len([a for a in page.anchors if a.get("aria-current") == "page" and a.get("href") == route]) == 1, path
        assert routes <= {a.get("href") for a in page.anchors}, path
        for anchor in page.anchors:
            url = urlsplit(anchor.get("href", ""))
            if not url.scheme and url.path.startswith("/"):
                target = ROOT / url.path.lstrip("/")
                if target.is_dir():
                    target /= "index.html"
                assert target.is_file(), (path, anchor)
        assert (ROOT / "assets/solutions.css").is_file()
print("PASS: 4 homepage tiles, 12 programme pages, canonical URLs, navigation and internal destinations")


PATHWAYS = ("tech-plus", "a-plus", "network-plus", "security-plus")
FOUNDATIONS = "/solutions/it-foundations-support/"
overview = Page(ROOT / FOUNDATIONS.strip("/") / "index.html")
pathway_tiles = [a for a in overview.anchors if "pathway-tile" in a.get("class", "").split()]
assert len(pathway_tiles) == len(PATHWAYS)
assert {a["href"] for a in pathway_tiles} == {FOUNDATIONS + slug + "/" for slug in PATHWAYS}
overview_links = {a.get("href") for a in overview.anchors}
for slug in PATHWAYS:
    base = FOUNDATIONS + slug + "/"
    routes = {base, base + "support/", base + "documentation/"}
    assert routes <= overview_links
    for route in routes:
        path = ROOT / route.strip("/") / "index.html"
        page = Page(path)
        assert page.canonicals == [DOMAIN + route], path
        assert page.titles == page.h1s == 1, path
        assert len([a for a in page.anchors if a.get("aria-current") == "page" and a.get("href") == route]) == 1, path
        hrefs = {a.get("href") for a in page.anchors}
        assert routes <= hrefs and FOUNDATIONS in hrefs, path
        for anchor in page.anchors:
            url = urlsplit(anchor.get("href", ""))
            if not url.scheme and url.path.startswith("/"):
                target = ROOT / url.path.lstrip("/")
                if target.is_dir():
                    target /= "index.html"
                assert target.is_file(), (path, anchor)
        assert "academy-navigation.js" in path.read_text(encoding="utf-8"), path
    for category in ("support", "documentation"):
        programme_page = Page(ROOT / FOUNDATIONS.strip("/") / category / "index.html")
        assert base + category + "/" in {a.get("href") for a in programme_page.anchors}
css = (ROOT / "assets/solutions.css").read_text(encoding="utf-8")
assert "prefers-reduced-motion:no-preference" in css
assert "prefers-reduced-motion:reduce" in css
assert ".pathway-tile:focus-visible" in css
print("PASS: 4 clickable pathway cards, 12 pathway pages, direct support/documentation links, SEO, navigation, and motion rules")
