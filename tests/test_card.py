"""The cards zip (python3 -m mobiflight --cards, mobiflight/cards.py): each profile's card and cheat sheet for the
IFR-1 (mobiflight/ifr1_card.py) and their index, the same bytes each time; the command's errors, which leave no file
half written; and every page printed on one A4 sheet in landscape."""
import html
import os
import re
import zipfile
from html.parser import HTMLParser

import pytest

from mobiflight import __main__ as cli
from mobiflight import card, cards, ifr1, ifr1_card, ifr1_sheet, profile
from mobiflight.families import FAMILIES

FAMILY = pytest.mark.parametrize("key", sorted(FAMILIES))


@pytest.fixture(autouse=True)
def unstamped(monkeypatch):
    # the command line's default stamp is the commit of mobiflight/version.py, which git archive fills in: none, as
    # in a git checkout, so the cards read the same in an archive too
    monkeypatch.setattr(profile, "VERSION", None)


class Page(HTMLParser):
    """The tags of a page, checked to close in order, and its text"""
    VOID = {"meta", "br", "col"}

    def __init__(self):
        super().__init__()
        self.open, self.tags, self.text = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in self.VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        assert self.open.pop() == tag

    def handle_data(self, data):
        self.text.append(data)


def parse(text):
    page = Page()
    page.feed(text)
    page.close()
    assert not page.open
    return page


def test_the_command_writes_the_cards_of_every_profile(tmp_path):
    out, again = tmp_path / "cards.zip", tmp_path / "again.zip"
    cli.main(["--cards", str(out)])
    cli.main(["--cards", str(again)])
    assert out.read_bytes() == again.read_bytes()                 # the same profiles make the same zip
    with zipfile.ZipFile(out) as z:
        # each profile's card, then its cheat sheet, then the index of them all, the profiles in one order
        assert z.namelist() == [name for key in sorted(FAMILIES) for name in cards.files(key)] + ["index.html"]
        assert z.read("index.html").decode() == cards.index(dict(sorted(FAMILIES.items())))
        for key in FAMILIES:
            card_name, sheet_name = cards.files(key)
            one = ifr1.build(key)
            assert z.read(card_name).decode() == ifr1_card.page(one), key
            assert z.read(sheet_name).decode() == ifr1_card.page(one, words=True), key
            # the profiles' tables name the panel's docs in some reasons, which are not in this repository
            assert "docs/" not in z.read(card_name).decode() + z.read(sheet_name).decode(), key
            for name in (card_name, sheet_name):
                parse(z.read(name).decode())                     # every tag closed in order
        assert {info.date_time for info in z.infolist()} == {cli.STAMP}
        assert {info.external_attr >> 16 for info in z.infolist()} == {0o644}


def test_the_index_links_every_page_and_project_of_every_profile():
    page = cards.index(FAMILIES, "v1")
    for key, family in FAMILIES.items():
        assert html.escape(family.NAME) in page, key
        for name in cards.files(key):
            assert f'href="{name}"' in page, name
        project = ifr1.filename(key)                                 # the latest build's
        assert f'href="{cards.REPO}/releases/download/rolling/{project}"' in page, project
    assert "<title>Octavi IFR-1: cards and cheat sheets (v1)</title>" in page and "(v1)" not in cards.index(FAMILIES)
    parse(page)                                                 # every tag closed in order
    assert "\u2014" not in page and "\u2013" not in page
    assert f'href="{cards.REPO}/blob/main/README.md"' in page    # the docs


def test_a_releases_index_links_its_own_projects_and_docs(tmp_path):
    # the zip a tagged release carries: its projects and its docs, not the latest build's
    out = tmp_path / "cards.zip"
    cli.main(["--cards", str(out), "--tag", "v1.0"])
    with zipfile.ZipFile(out) as z:
        page = z.read("index.html").decode()
    assert f"{cards.REPO}/releases/download/v1.0/{ifr1.filename('g1000')}" in page and "/rolling/" not in page
    assert f"{cards.REPO}/blob/v1.0/README.md" in page and "/blob/main/" not in page
    assert "the MobiFlight project of the release v1.0." in " ".join(page.split())
    # a tag with characters a URL or HTML takes otherwise, as git allows them, reaches the links quoted and the page
    # escaped
    page = cards.index(FAMILIES, tag='v1#&"')
    assert f"{cards.REPO}/releases/download/v1%23%26%22/" in page and f"{cards.REPO}/blob/v1%23%26%22/README" in page
    assert 'v1#&"' not in page and "the release v1#&amp;&quot;." in page


def test_the_cards_take_the_stamp_as_the_profiles(tmp_path):
    out = tmp_path / "cards.zip"
    cli.main(["--cards", str(out), "--stamp", "test1"])
    card_name, sheet_name = cards.files("g1000")
    with zipfile.ZipFile(out) as z:
        assert z.read(card_name).decode() == ifr1_card.page(ifr1.build("g1000"), "test1")
        assert "(test1)" in z.read(sheet_name).decode() and "(test1)" in z.read("index.html").decode()


def test_a_failed_write_leaves_no_cards(tmp_path, monkeypatch):
    # as a project that fails to write: no zip with some cards
    real = ifr1_card.page

    def fail(one, version=None, words=False):
        if one.KEY == "gns":
            raise ValueError("no card")
        return real(one, version, words)
    monkeypatch.setattr(ifr1_card, "page", fail)
    with pytest.raises(ValueError):                                  # a bug, not a usage error: its traceback
        cli.main(["--cards", str(tmp_path / "cards.zip")])
    assert not os.listdir(tmp_path)


def test_any_failure_leaves_a_file_there_as_it_was(tmp_path, monkeypatch):
    # an error of any kind while the cards are made (a table without a button, say): the zip there stays, and no
    # new file is left
    out = tmp_path / "cards.zip"
    out.write_bytes(b"old")

    def fail(one, version=None, words=False):
        raise KeyError("FREQ_PUSH")
    monkeypatch.setattr(ifr1_card, "page", fail)
    with pytest.raises(KeyError):
        cli.main(["--cards", str(out)])
    assert os.listdir(tmp_path) == ["cards.zip"] and out.read_bytes() == b"old"


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="a read-only file is writable on Windows' terms here, and for root")
def test_a_read_only_file_there_is_refused_and_kept(tmp_path):
    out = tmp_path / "cards.zip"
    out.write_bytes(b"old")
    out.chmod(0o444)
    with pytest.raises(SystemExit):
        cli.main(["--cards", str(out)])
    assert os.listdir(tmp_path) == ["cards.zip"] and out.read_bytes() == b"old"


@FAMILY
def test_every_cheat_sheet_fits_its_height_unscaled(key):
    # the drawing is as wide as the page (283 mm) and at most 172 mm high (ifr1_card.STYLE): one that is higher is
    # scaled down, its words smaller, with nothing to say so
    drawing, _ = ifr1_sheet.svg(ifr1.build(key))
    [(width, height)] = re.findall(r'viewBox="0 0 (\d+) (\d+)"', drawing)
    assert "max-height: 172mm" in ifr1_card.STYLE and "width: 283mm" in card.PAGE_STYLE
    assert int(height) * 283 / int(width) <= 172, (key, height)


# ---------------- printed ----------------
CALL_MS = 60_000                 # a browser call that takes longer fails
SPARE_MM = 5                     # what a page must leave free at its bottom


# the lines of the cheat sheet's boxes (ifr1_sheet.Sheet.box(), the only rects with rx 6) that end past their box,
# as the browser sets them: their width is ifr1_sheet's estimate, which nothing else checks
SPILLS = """() => {
  const out = [];
  for (const box of document.querySelectorAll('figure svg rect[rx="6"]')) {
    const [x, y, w, h] = ["x", "y", "width", "height"].map(a => +box.getAttribute(a));
    for (const line of box.parentNode.querySelectorAll("text")) {
      const [lx, ly] = ["x", "y"].map(a => +line.getAttribute(a));
      const b = line.getBBox();
      if (lx > x && lx < x + w && ly > y && ly < y + h && b.x + b.width > x + w)
        out.push(`${line.textContent} (${(b.x + b.width - x - w).toFixed(1)} px out)`);
    }
  }
  return out;
}"""


@pytest.fixture(scope="module")
def pdf_pages(tmp_path_factory):
    """The pages a card prints on, A4 landscape by its own @page, in headless Chromium (Playwright), as found and
    with Arial for its condensed fonts, as on a PC that has none; and the lines of its boxes that spill out"""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        missing("no Playwright for Python")
    playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.launch(timeout=CALL_MS)
    except Error as e:
        playwright.stop()
        missing(f"Playwright for Python has no Chromium: {str(e).splitlines()[0]}")
    page, folder = browser.new_page(), tmp_path_factory.mktemp("cards")
    page.set_default_timeout(CALL_MS)                    # a hung Chromium fails the test, not the suite

    def pages(name, text, font=None):
        path = folder / name
        path.write_text(text, encoding="utf-8")
        page.goto(path.as_uri())
        if font:                                         # the drawing's own font-family attribute too
            page.add_style_tag(content=f"body, svg {{ font-family: {font} !important; }}")
        # 5 mm to spare at the bottom, for fonts that set a little wider than these (another browser's, hinting)
        page.add_style_tag(content=f"@page {{ margin: 7mm 7mm {7 + SPARE_MM}mm; }}")
        count = len(re.findall(rb"/Type\s*/Page[^s]", page.pdf(prefer_css_page_size=True)))
        return count, page.evaluate(SPILLS)
    yield pages
    browser.close()
    playwright.stop()


def missing(why):
    """a skip without a browser, a failure where the shell must have one"""
    if os.environ.get("REQUIRE_BROWSER"):
        pytest.fail(f"{why}, and REQUIRE_BROWSER is set")
    pytest.skip(why)


@FAMILY
def test_every_card_prints_on_one_page(pdf_pages, key):
    # the card and the cheat sheet, in their condensed fonts and in Arial: a long label or a profile of much text
    # (the Bonanza's) must not spill onto a second page, nor a line of the cheat sheet out of its box
    card_name, sheet_name = cards.files(key)
    one = ifr1.build(key)
    for name, text in ((card_name, ifr1_card.page(one, "v")), (sheet_name, ifr1_card.page(one, "v", words=True))):
        for font in (None, "Arial"):
            count, spills = pdf_pages(name, text, font)
            assert count == 1, (name, font)
            assert not spills, (name, font, spills)
