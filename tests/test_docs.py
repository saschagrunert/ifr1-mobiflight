"""README.md and docs/: every relative link reaches a file of the repository, and its anchor, if any, a heading of
that file (GitHub's anchors); every reference link has its definition. The lint workflow checks the rest."""
import glob
import os
import re

import pytest

from conftest import ROOT

PAGES = sorted(os.path.relpath(p, ROOT) for p in [os.path.join(ROOT, "README.md"),
                                                  *glob.glob(os.path.join(ROOT, "docs", "*.md"))])
LINK = re.compile(r"\]\(([^)\s]+)\)")            # [text](target)
REFERENCE = re.compile(r"\]\[([^\]]+)\]")         # [text][label]
DEFINITION = re.compile(r"^\[([^\]]+)\]: (\S+)$", re.M)


def text(page):
    with open(os.path.join(ROOT, page), encoding="utf-8") as f:
        return re.sub(r"```.*?```", "", f.read(), flags=re.S)       # code blocks hold no links


def anchors(page):
    """GitHub's anchors of a page's headings: lower case, without punctuation, spaces as hyphens"""
    return {re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-")
            for line in text(page).splitlines() if line.startswith("#")}


def test_there_are_pages():
    assert "README.md" in PAGES and len(PAGES) > 1


@pytest.mark.parametrize("page", PAGES)
def test_every_relative_link_reaches_its_file_and_heading(page):
    content = text(page)
    targets = LINK.findall(content) + [t for _, t in DEFINITION.findall(content)]
    for target in targets:
        if re.match(r"[a-z]+:", target):                                 # a web link: not checked here
            continue
        path, _, anchor = target.partition("#")
        linked = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
        assert os.path.exists(os.path.join(ROOT, linked)), (page, target)
        if anchor:
            assert anchor in anchors(linked), (page, target)


@pytest.mark.parametrize("page", PAGES)
def test_every_reference_link_has_its_definition(page):
    content = text(page)
    defined = {label.lower() for label, _ in DEFINITION.findall(content)}
    for label in REFERENCE.findall(content):
        assert label.lower() in defined, (page, label)
