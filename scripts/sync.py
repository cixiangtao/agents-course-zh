"""Synchronize a fixed checkout of the English course; all publication is handled by CI."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from course_content import (
    apply_text,
    document,
    english_anchors,
    protected_content,
    rewrite_links,
    slots,
)
from translation import TERMS, fill_memory, missing_names

ROOT = Path(__file__).resolve().parents[1]


def read_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def write_json(path, value):
    data = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(data)
    tmp.replace(path)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def describe_chapter(soup, title, unit_title):
    paragraphs = []
    for paragraph in soup.find_all("p", recursive=False):
        text = " ".join(paragraph.get_text().split())
        text = re.sub(
            r"(?<=[\u3400-\u9fff]) (?=[\u3400-\u9fff。！？、，；：])", "", text
        )
        link = paragraph.find("a")
        if text and (
            link is None or paragraph.get_text(strip=True) != link.get_text(strip=True)
        ):
            paragraphs.append(text)
    if not paragraphs:
        return f"{unit_title} · {title}。Hugging Face 智能体课程简体中文译文。"

    excerpt = " ".join(paragraphs[:2])
    limit = 125
    if len(excerpt) <= limit and not excerpt.endswith(("：", ":")):
        return excerpt
    endings = list(re.finditer(r"[。！？!?]|\.(?=\s|$)", excerpt[:limit]))
    if endings and endings[-1].end() >= 40:
        return excerpt[: endings[-1].end()]
    return excerpt[: limit - 1].rstrip(" ：:") + "…"


def sync(upstream, target):
    base = upstream / "units/en"
    if git(upstream, "status", "--porcelain", "--", "units/en"):
        raise ValueError("The English source checkout has uncommitted changes")
    revision = git(upstream, "rev-parse", "HEAD")
    tree = git(upstream, "rev-parse", "HEAD:units/en")
    toc = yaml.safe_load((base / "_toctree.yml").read_text())
    reviewed_blocks = read_json(target / "reviewed-blocks.json", {})
    descriptions = read_json(target / "descriptions.json", {})
    pages = {}
    names = set()
    for group in toc:
        names.add(group["title"])
        for entry in group["sections"]:
            slug = entry["local"]
            if not re.fullmatch(r"[\w-]+(?:/[\w-]+)*", slug) or slug in pages:
                raise ValueError(f"Invalid or duplicate chapter path: {slug}")
            names.add(entry["title"])
            candidates = [base / (slug + suffix) for suffix in (".mdx", ".md")]
            files = [
                p
                for p in candidates
                if p.is_file() and p.resolve().is_relative_to(base.resolve())
            ]
            if len(files) != 1:
                raise ValueError(f"Expected exactly one source file for {slug}")
            source_path = files[0].relative_to(upstream).as_posix()
            source = files[0].read_text()
            soup = document(source)
            protected = protected_content(soup)
            original_blocks = [
                (tag, hashlib.sha256(str(tag).encode()).hexdigest())
                for tag in soup.children
                if tag.name
            ]
            english_anchors(soup)
            for block, key in original_blocks:
                if key in reviewed_blocks:
                    reviewed = BeautifulSoup(reviewed_blocks[key], "html.parser").find()
                    if block.has_attr("id"):
                        reviewed["id"] = block["id"]
                    reviewed["data-reviewed"] = ""
                    block.replace_with(reviewed)
            if protected_content(soup) != protected:
                raise ValueError(
                    f"Reviewed translation altered code, media or quiz answers in {slug}"
                )
            names.update(v for _, _, v in slots(soup))
            pages[slug] = (
                soup,
                hashlib.sha256(source.encode()).hexdigest(),
                entry["title"],
                source_path,
                group["title"],
            )

    memory_file = target / "memory.json"
    memory = {
        s: t for s, t in read_json(memory_file, {}).items() if not missing_names(s, t)
    } | TERMS
    corrected = read_json(target / "reviewed.json", {})
    memory.update(corrected)
    # Interrupted local runs can reuse translations; a runner only commits after build validation.
    count = fill_memory(
        names, memory, lambda m: write_json(memory_file, dict(sorted(m.items())))
    )
    write_json(
        memory_file,
        dict(
            sorted(
                (k, memory[k])
                for k in names
                if k in memory and k not in TERMS and k not in corrected
            )
        ),
    )

    for slug, (soup, digest, nav_title, source_path, unit_title) in pages.items():
        path = target / "pages" / (slug + ".json")
        previous = read_json(path, {})
        source_rev = (
            previous["revision"]
            if (previous.get("sourceHash"), previous.get("sourcePath"))
            == (digest, source_path)
            else revision
        )
        apply_text(soup, memory)
        for block in soup.select("[data-reviewed]"):
            del block["data-reviewed"]
        rewrite_links(soup, slug, pages)
        first = soup.find("h1")
        title = (
            first.get_text(" ", strip=True)
            if first
            else memory.get(nav_title, nav_title)
        )
        if first:
            first.name = "span"
            first.clear()  # Preserve the original heading anchor; Starlight provides the page title.
        headings = [
            {
                "depth": int(h.name[1:]),
                "slug": h["id"],
                "text": h.get_text(" ", strip=True),
            }
            for h in soup.find_all(re.compile("^h[2-6]$"))
        ]
        write_json(
            path,
            {
                "title": title,
                "description": descriptions.get(slug)
                or describe_chapter(soup, title, memory.get(unit_title, unit_title)),
                "revision": source_rev,
                "sourceHash": digest,
                "sourcePath": source_path,
                "headings": headings,
                "html": str(soup),
            },
        )
    for path in (target / "pages").rglob("*.json"):
        if path.relative_to(target / "pages").with_suffix("").as_posix() not in pages:
            path.unlink()
    groups = [
        {
            "label": memory.get(g["title"], g["title"]),
            "items": [
                {
                    "slug": item["local"],
                    "label": memory.get(item["title"], item["title"]),
                }
                for item in g["sections"]
            ],
        }
        for g in toc
    ]
    write_json(target / "navigation.json", groups)
    state = read_json(target / "state.json", {})
    if state.get("englishTree") != tree:
        write_json(
            target / "state.json",
            {"upstream": revision, "englishTree": tree, "pages": len(pages)},
        )
    print(
        f"{len(pages)} chapters, {count} translated segments, upstream {revision[:10]}",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "course")
    args = parser.parse_args()
    sync(args.upstream.resolve(), args.output.resolve())
