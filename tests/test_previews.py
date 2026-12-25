#!/usr/bin/env python3
"""Checks for the build-time hover preview snippet."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import previews  # noqa: E402


def article(inner: str) -> str:
    return f'<html><body><article class="md-content__inner md-typeset">{inner}</article></body></html>'


class PreviewTests(unittest.TestCase):
    def test_title_drops_headerlink(self) -> None:
        html = article('<h1>Title<a class="headerlink" href="#t">&para;</a></h1><p>One two.</p>')
        self.assertEqual(previews.preview(html), {"title": "Title", "body": "One two."})

    def test_code_only_line_and_blocks_skipped(self) -> None:
        html = article("<p><code>x</code></p><table><tr><td><p>cell</p></td></tr></table><p>Real text.</p>")
        self.assertEqual(previews.preview(html)["body"], "Real text.")

    def test_block_after_text_closes_paragraph(self) -> None:
        html = article('<p><code>memo</code>: For components<div class="highlight"><pre>const x</pre></div></p><p>Next.</p>')
        self.assertEqual(previews.preview(html)["body"], "memo: For components · Next.")

    def test_snippet_stops_at_word_limit(self) -> None:
        words = " ".join(f"w{i}" for i in range(45))
        expected = " ".join(f"w{i}" for i in range(40)) + "..."
        self.assertEqual(previews.preview(article(f"<p>{words}</p>"))["body"], expected)

    def test_missing_article_gives_empty_preview(self) -> None:
        self.assertEqual(previews.preview("<html><body><p>No article</p></body></html>"), {"title": "", "body": ""})


if __name__ == "__main__":
    unittest.main()
