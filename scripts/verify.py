"""Check the built Pages site, including links, search assets, and metadata."""

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
BASE = "/agents-course-zh/"
HOST = "https://cixiangtao.github.io"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.lang = None
        self.in_head = False
        self.title_text = None
        self.titles = []
        self.canonicals = []
        self.meta = {}

    def handle_starttag(self, tag, pairs):
        a = dict(pairs)
        if tag == "head":
            self.in_head = True
        if self.in_head:
            if tag == "title":
                self.title_text = []
            elif tag == "meta" and (key := a.get("name") or a.get("property")):
                self.meta.setdefault(key, []).append(a.get("content"))
            elif tag == "link" and a.get("rel") == "canonical":
                self.canonicals.append(a.get("href"))
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        elif tag == "title" and self.title_text is not None:
            self.titles.append("".join(self.title_text))
            self.title_text = None

    def handle_data(self, data):
        if self.title_text is not None:
            self.title_text.append(data)


def verify_metadata(site, routes):
    for route, page in routes.items():
        canonical = HOST + route
        assert page.canonicals == [canonical], route
        assert page.meta.get("og:url") == [canonical], route
        assert len(page.titles) == 1 and page.titles[0].strip(), route
        (description,) = page.meta.get("description", [])
        assert description and description.strip(), route
        assert page.meta.get("og:description") == [description], route
        assert page.meta.get("og:locale") == ["zh_CN"], route
        (image,) = page.meta.get("og:image", [])
        assert urlsplit(image).scheme == "https", route

    error_page = Page()
    error_page.feed((site / "404.html").read_text())
    assert error_page.meta.get("robots") == ["noindex"]
    assert not error_page.canonicals

    def locations(file):
        return [node.text for node in ElementTree.parse(file).findall(".//{*}loc")]

    sitemap = []
    for child in locations(site / "sitemap-index.xml"):
        url = urlsplit(child)
        assert f"{url.scheme}://{url.netloc}" == HOST and url.path.startswith(BASE), (
            child
        )
        sitemap.extend(locations(site / url.path.removeprefix(BASE)))
    assert {HOST + route for route in routes}.issubset(sitemap)
    assert all(
        not urlsplit(url).path.rstrip("/").endswith(("/404", "/404.html"))
        for url in sitemap
    )


def main():
    site = ROOT / "dist"
    state = json.loads((ROOT / "course/state.json").read_text())
    groups = json.loads((ROOT / "course/navigation.json").read_text())
    slugs = [e["slug"] for g in groups for e in g["items"]]
    assert len(set(slugs)) == len(slugs) == state["pages"] > 0
    routes = {}
    for slug in ["", *slugs]:
        page = Page()
        page.feed((site / slug / "index.html").read_text())
        assert page.lang.lower() == "zh-cn", slug
        routes[BASE + (slug + "/" if slug else "")] = page
        if slug:
            info = json.loads((ROOT / "course/pages" / f"{slug}.json").read_text())
            assert (
                f"https://github.com/huggingface/agents-course/blob/{info['revision']}/{info['sourcePath']}"
                in page.links
            ), slug
    verify_metadata(site, routes)
    for route, page in routes.items():
        for href in page.links:
            url = urlsplit(urljoin(HOST + route, href))
            if url.netloc != "cixiangtao.github.io":
                continue
            path = unquote(url.path)
            assert path.startswith(BASE), (route, href)
            if path not in routes:
                assert (site / path.removeprefix(BASE)).is_file(), (route, href)
            elif url.fragment:
                assert unquote(url.fragment) in routes[path].ids, (route, href)
    assert (site / "pagefind/pagefind.js").is_file()
    index = json.loads((site / "pagefind/pagefind-entry.json").read_text())
    assert index["languages"]["zh-cn"]["page_count"] >= len(slugs)
    print(
        f"{len(slugs)} published chapters verified, including links, search assets, and SEO metadata"
    )


if __name__ == "__main__":
    main()
