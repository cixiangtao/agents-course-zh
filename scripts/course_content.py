"""Render upstream Markdown as inert HTML; never evaluate upstream MDX."""

import re
from html import escape
from urllib.parse import urljoin, urlsplit

import json5
import nh3
from bs4 import BeautifulSoup, NavigableString
from markdown_it import MarkdownIt

SITE_BASE = "/agents-course-zh/"
COURSE = "https://huggingface.co/learn/agents-course/en/"
MD = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")
TAGS = {
    "a",
    "b",
    "blockquote",
    "br",
    "code",
    "del",
    "details",
    "div",
    "em",
    "figcaption",
    "figure",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "i",
    "iframe",
    "img",
    "kbd",
    "li",
    "ol",
    "p",
    "pre",
    "s",
    "span",
    "strong",
    "sub",
    "summary",
    "sup",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}
ATTRS = {
    "a": {"href", "title"},
    "img": {"alt", "src", "title"},
    "iframe": {"src", "title"},
    "details": {"open", "name"},
    "code": {"class"},
    "ol": {"start"},
    "th": {"colspan"},
    "td": {"colspan"},
}
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})", re.MULTILINE)
QUIZ = re.compile(r"<Question\b\s*choices\s*=\s*\{\s*(\[.*?\])\s*\}\s*/>", re.DOTALL)
BANNER = re.compile(
    r'<CourseFloatingBanner\b.*?notebooks\s*=\s*\{(\[.*?\])\s*\}(?:\s+askForHelpUrl="([^"]*)")?\s*/>',
    re.DOTALL,
)
ALIAS = re.compile(r"\s*\[\[([\w-]+)\]\]\s*$")


def quiz(match):
    choices = json5.loads(match[1])
    if not choices or not any(c.get("correct") is True for c in choices):
        raise ValueError("Quiz is missing the answer key")
    items = []
    for c in choices:
        label = "正确" if c.get("correct") is True else "错误"
        items.append(
            "<details><summary>"
            + escape(c["text"])
            + "</summary><p><b>"
            + label
            + "</b> · <span>"
            + escape(c["explain"])
            + "</span></p></details>"
        )
    return "\n\n<div>" + "".join(items) + "</div>\n\n"


def normalize_markup(text):
    def replace_markup(part):
        part = QUIZ.sub(quiz, part)

        def notebook(match):
            links = list(json5.loads(match[1]))
            if match[2]:
                links.append({"value": match[2], "label": "Discord"})
            return (
                "\n\n"
                + "\n".join(
                    '<p><a href="'
                    + escape(n["value"], quote=True)
                    + '">'
                    + escape(n["label"])
                    + "</a></p>"
                    for n in links
                )
                + "\n\n"
            )

        part = BANNER.sub(notebook, part)
        part = re.sub(r"<hfoptions\b[^>]*>|</hfoptions>", "\n", part)
        part = re.sub(
            r'<hfoption\s+id="([^"]+)"\s*>',
            lambda m: "\n\n<details><summary>" + escape(m[1]) + "</summary>\n\n",
            part,
        )
        part = part.replace("</hfoption>", "\n\n</details>\n\n")
        if re.search(r"<(?:Question|CourseFloatingBanner|hfoption)\b", part):
            raise ValueError("Unsupported course component syntax")
        return part

    rendered, start, fence = [], 0, None
    for m in FENCE.finditer(text):
        marker = m[1]
        if fence is None:
            rendered.append(replace_markup(text[start : m.start()]))
            start, fence = m.start(), marker
        elif marker.startswith(fence) and not text[m.end() :].split("\n", 1)[0].strip():
            rendered.append(text[start : m.end()])
            start, fence = m.end(), None
    rendered.append(text[start:] if fence else replace_markup(text[start:]))
    return "".join(rendered)


def document(text):
    html = MD.render(normalize_markup(text))
    safe = nh3.clean(
        html, tags=TAGS, attributes=ATTRS, url_schemes={"https", "http", "mailto"}
    )
    soup = BeautifulSoup(safe, "html.parser")
    for iframe in soup.find_all("iframe"):
        src = urlsplit(iframe.get("src", ""))
        host = src.hostname or ""
        if src.scheme != "https" or not (
            host.endswith(".hf.space")
            or host in {"www.youtube.com", "www.youtube-nocookie.com", "huggingface.co"}
        ):
            link = soup.new_tag("a", href=iframe.get("src", ""))
            link.string = "打开嵌入内容"
            iframe.replace_with(link)
        else:
            iframe["sandbox"] = (
                "allow-scripts allow-same-origin allow-forms allow-presentation"
            )
            iframe["loading"] = "lazy"
            iframe["title"] = iframe.get("title") or "课程互动内容"
    return soup


def protected_content(soup):
    return (
        [tag.get_text() for tag in soup.select("code, kbd")],
        [tag.get("src") for tag in soup.select("img, iframe")],
        [
            tag.get_text()
            for tag in soup.select("details > p > b")
            if tag.get_text() in {"正确", "错误"}
        ],
    )


def english_anchors(soup):
    used = set()
    for h in soup.find_all(re.compile("^h[1-6]$")):
        label = h.get_text()
        alias = ALIAS.search(label)
        if alias:
            last = h.find_all(string=True)[-1]
            last.replace_with(ALIAS.sub("", str(last)))
        raw = (
            alias[1]
            if alias
            else re.sub(r"\s+", "-", re.sub(r"[^\w\- ]", "", label.lower()).strip())
        )
        slug, i = raw or "section", 0
        while slug in used:
            i += 1
            slug = f"{raw}-{i}"
        h["id"] = slug
        used.add(slug)


def slots(soup):
    """Yield text slots only. Code, URLs, markup, answer keys and anchors remain structural."""
    for node in soup.find_all(string=True):
        if (
            node.find_parent(attrs={"data-reviewed": True})
            or node.find_parent(["pre", "code", "kbd"])
            or node.parent.name in ("script", "style")
        ):
            continue
        value = str(node).strip()
        if value and not re.fullmatch(r"(?:https?://|mailto:)\S+", value):
            yield node, None, value
    for node in soup.find_all(["img", "iframe", "a"]):
        if node.has_attr("data-reviewed") or node.find_parent(
            attrs={"data-reviewed": True}
        ):
            continue
        for attr in ("alt", "title"):
            if node.get(attr, "").strip():
                yield node, attr, node[attr].strip()


def apply_text(soup, memory):
    for node, attr, source in list(slots(soup)):
        translated = memory.get(source, source)
        if attr:
            node[attr] = translated
        elif translated != source:
            before = str(node)
            node.replace_with(
                NavigableString(
                    before[: len(before) - len(before.lstrip())]
                    + translated
                    + before[len(before.rstrip()) :]
                )
            )


def rewrite_links(soup, slug, routes):
    for a in soup.select("a[href]"):
        href = a["href"]
        if href.startswith("#"):
            continue
        url = urlsplit(urljoin(COURSE + slug, href))
        if url.hostname not in {"huggingface.co", "hf.co"}:
            continue
        match = re.match(r"^/learn/agents-course/(?:en/)?(.+?)/*$", url.path)
        route = match[1] if match else None
        if route in routes:
            a["href"] = (
                SITE_BASE
                + route
                + "/"
                + ("?" + url.query if url.query else "")
                + ("#" + url.fragment if url.fragment else "")
            )
        else:
            a["href"] = url.geturl()
