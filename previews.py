"""Build-time hover previews: the title and short snippet that assets/hover.js shows for a definition."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path

from postprocess import ARTICLE

WORD_LIMIT = 40
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# A block start tag closes an open p, as in the HTML parser the browser uses.
CLOSES_P = {"address", "article", "aside", "blockquote", "details", "div", "dl", "fieldset", "figcaption",
            "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "main", "menu",
            "nav", "ol", "p", "pre", "section", "table", "ul"}
P_BOUNDARY = {"button", "caption", "html", "marquee", "object", "table", "td", "template", "th"}
SKIP_TAGS = {"table", "pre"}
SKIP_CLASSES = {"highlight", "md-source-file", "backlinks", "admonition-title"}


class Node:
    def __init__(self, tag: str, parent: Node | None, classes: set[str] | None = None, text: str = "") -> None:
        self.tag = tag
        self.parent = parent
        self.classes = classes or set()
        self.children: list[Node] = []
        self.text = text


class Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.root = Node("#root", None)
        self.current = self.root

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in CLOSES_P:
            self.close_open_p()
        classes = set((dict(attrs).get("class") or "").split())
        node = Node(tag, self.current, classes)
        self.current.children.append(node)
        if tag not in VOID:
            self.current = node

    def close_open_p(self) -> None:
        node = self.current
        while node is not self.root and node.tag not in P_BOUNDARY:
            if node.tag == "p":
                self.current = node.parent
                return
            node = node.parent

    def handle_endtag(self, tag: str) -> None:
        node = self.current
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.current = node.parent

    def handle_data(self, data: str) -> None:
        self.current.children.append(Node("#text", self.current, text=data))


def descendants(node: Node):
    for child in node.children:
        if child.tag != "#text":
            yield child
            yield from descendants(child)


def text_of(node: Node) -> str:
    if node.tag == "#text":
        return node.text
    if "headerlink" in node.classes:
        return ""
    return "".join(text_of(child) for child in node.children)


def in_skip(node: Node | None) -> bool:
    while node is not None:
        if node.tag in SKIP_TAGS or node.classes & SKIP_CLASSES:
            return True
        if node.tag == "summary" and node.parent is not None and node.parent.tag == "details":
            return True
        node = node.parent
    return False


def has_ancestor(node: Node, tag: str) -> bool:
    node = node.parent
    while node is not None:
        if node.tag == tag:
            return True
        node = node.parent
    return False


def is_tag_line(node: Node) -> bool:
    return all(
        child.tag == "code" if child.tag != "#text" else not child.text.strip()
        for child in node.children
    )


def snippet(article: Node) -> str:
    parts: list[str] = []
    count = 0
    for element in descendants(article):
        if element.tag not in ("p", "li"):
            continue
        if in_skip(element) or (element.tag == "p" and has_ancestor(element, "li")) or is_tag_line(element):
            continue
        words = text_of(element).split()
        if not words:
            continue
        room = WORD_LIMIT - count
        parts.append(" ".join(words[:room]) + "..." if len(words) > room else " ".join(words))
        count += min(len(words), room)
        if count >= WORD_LIMIT:
            break
    return " · ".join(parts)


def preview(page_html: str) -> dict[str, str]:
    match = ARTICLE.search(page_html)
    if not match:
        return {"title": "", "body": ""}
    tree = Tree()
    tree.feed(match.group(2))
    tree.close()
    heading = next((node for node in descendants(tree.root) if node.tag == "h1"), None)
    return {
        "title": text_of(heading).strip() if heading else "",
        "body": snippet(tree.root),
    }


def write_all(site: Path) -> int:
    pages = sorted((site / "definitions").rglob("index.html"))
    for page in pages:
        (page.parent / "preview.json").write_text(json.dumps(preview(page.read_text()), ensure_ascii=False) + "\n")
    return len(pages)
