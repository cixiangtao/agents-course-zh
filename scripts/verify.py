"""Check the built Pages site, including base paths, all course links and source references."""

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BASE = "/agents-course-zh/"
HOST = "https://cixiangtao.github.io"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.lang = None

    def handle_starttag(self, tag, pairs):
        a = dict(pairs)
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])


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
        f"{len(slugs)} published chapters verified, including internal links, anchors and search assets"
    )


if __name__ == "__main__":
    main()
