"""The cards zip (python3 -m mobiflight --cards, mobiflight/pages/home.py): each profile's card and cheat sheet for the
IFR-1 (mobiflight/pages/render.py) and their index, the same bytes each time; what the card and the index say; the
command's errors, which leave no file half written; and every page printed on one sheet of A4 or Letter in
landscape."""
import html
import os
import re
import zipfile
from html.parser import HTMLParser

import pytest

from mobiflight import __main__ as cli
from mobiflight import ifr1, pages
from mobiflight.families import FAMILIES, shared
from mobiflight.ifr1 import autopilots
from tests.common import FAMILY, PROFILES


class Page(HTMLParser):
    """The tags of a page, checked to close in order, and its text"""
    VOID = frozenset({"meta", "br", "col", "wbr"})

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
        assert z.namelist() == [name for key in sorted(FAMILIES) for name in pages.render.files(key)] + ["index.html"]
        assert z.read("index.html").decode() == pages.home.index(dict(sorted(FAMILIES.items())))
        for key in FAMILIES:
            card_name, sheet_name = pages.render.files(key)
            one = ifr1.build(key)
            assert z.read(card_name).decode() == pages.render.page(one), key
            assert z.read(sheet_name).decode() == pages.render.page(one, words=True), key
            # the profiles' tables name the panel's docs in some reasons, which are not in this repository
            assert "docs/" not in z.read(card_name).decode() + z.read(sheet_name).decode(), key
            for name in (card_name, sheet_name):
                parse(z.read(name).decode())                     # every tag closed in order
        assert {info.date_time for info in z.infolist()} == {cli.STAMP}
        assert {info.external_attr >> 16 for info in z.infolist()} == {0o644}


def test_the_index_links_every_page_and_project_of_every_profile():
    page = pages.home.index(FAMILIES, "v1")
    for key, family in FAMILIES.items():
        assert html.escape(family.NAME) in page, key
        for name in pages.render.files(key):
            assert f'href="{name}"' in page, name
        project = ifr1.filename(key)                                 # the latest build's
        assert f'href="{pages.home.REPO}/releases/download/rolling/{project}"' in page, project
    assert "<title>Octavi IFR-1: cards and cheat sheets (v1)</title>" in page
    assert "(v1)" not in pages.home.index(FAMILIES)
    parse(page)                                                 # every tag closed in order
    assert "\u2014" not in page and "\u2013" not in page
    assert f'href="{pages.home.REPO}/blob/main/README.md"' in page    # the docs


def test_a_releases_index_links_its_own_projects_and_docs(tmp_path):
    # the zip a tagged release carries: its projects and its docs, not the latest build's
    out = tmp_path / "cards.zip"
    cli.main(["--cards", str(out), "--tag", "v1.0"])
    with zipfile.ZipFile(out) as z:
        page = z.read("index.html").decode()
    assert f"{pages.home.REPO}/releases/download/v1.0/{ifr1.filename('g1000')}" in page and "/rolling/" not in page
    assert f"{pages.home.REPO}/blob/v1.0/README.md" in page and "/blob/main/" not in page
    assert "the MobiFlight project of the release v1.0." in " ".join(page.split())
    # a tag with characters a URL or HTML takes otherwise, as git allows them, reaches the links quoted and the page
    # escaped
    page = pages.home.index(FAMILIES, tag='v1#&"')
    assert f"{pages.home.REPO}/releases/download/v1%23%26%22/" in page
    assert f"{pages.home.REPO}/blob/v1%23%26%22/README" in page
    assert 'v1#&"' not in page and "the release v1#&amp;&quot;." in page


def test_the_cards_take_the_stamp_as_the_profiles(tmp_path):
    out = tmp_path / "cards.zip"
    cli.main(["--cards", str(out), "--stamp", "test1"])
    card_name, sheet_name = pages.render.files("g1000")
    with zipfile.ZipFile(out) as z:
        assert z.read(card_name).decode() == pages.render.page(ifr1.build("g1000"), "test1")
        assert "(test1)" in z.read(sheet_name).decode() and "(test1)" in z.read("index.html").decode()


def test_a_failed_write_leaves_no_cards(tmp_path, monkeypatch):
    # as a project that fails to write: no zip with some cards
    real = pages.render.page

    def fail(one, version=None, words=False):
        if one.KEY == "gns":
            raise ValueError("no card")
        return real(one, version, words)
    monkeypatch.setattr(pages.render, "page", fail)
    with pytest.raises(ValueError, match="no card"):                 # a bug, not a usage error: its traceback
        cli.main(["--cards", str(tmp_path / "cards.zip")])
    assert not os.listdir(tmp_path)


def test_any_failure_leaves_a_file_there_as_it_was(tmp_path, monkeypatch):
    # an error of any kind while the cards are made (a table without a button, say): the zip there stays, and no
    # new file is left
    out = tmp_path / "cards.zip"
    out.write_bytes(b"old")

    def fail(one, version=None, words=False):
        raise KeyError("FREQ_PUSH")
    monkeypatch.setattr(pages.render, "page", fail)
    with pytest.raises(KeyError):
        cli.main(["--cards", str(out)])
    assert os.listdir(tmp_path) == ["cards.zip"] and out.read_bytes() == b"old"


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="a read-only file is writable on Windows' terms here, and for root")
def test_a_read_only_file_there_is_refused_and_kept(tmp_path, capsys):
    out = tmp_path / "cards.zip"
    out.write_bytes(b"old")
    out.chmod(0o444)
    with pytest.raises(SystemExit):
        cli.main(["--cards", str(out)])
    assert capsys.readouterr().err.endswith(f"error: Permission denied: {out}\n")      # named as asked
    assert os.listdir(tmp_path) == ["cards.zip"] and out.read_bytes() == b"old"


@FAMILY
def test_every_cheat_sheet_fits_its_height_unscaled(key):
    # the drawing is as wide as the page and at most so high: one that is higher is scaled down, its words smaller,
    # with nothing to say so
    drawing, _ = pages.drawing.svg(ifr1.build(key))
    [(width, height)] = re.findall(r'viewBox="0 0 (\d+) (\d+)"', drawing)
    assert int(height) * pages.render.PAGE_W / int(width) <= pages.render.SHEET_H, (key, height)


def test_the_cards_take_the_vfr_code(tmp_path):
    # --vfr with --cards: the profiles squawk it, and the cheat sheets say so; the default changes nothing
    out, default, again = tmp_path / "1200.zip", tmp_path / "default.zip", tmp_path / "7000.zip"
    cli.main(["--cards", str(out), "--vfr", "1200"])
    cli.main(["--cards", str(default)])
    cli.main(["--cards", str(again), "--vfr", shared.VFR])
    assert default.read_bytes() == again.read_bytes()
    _, sheet_name = pages.render.files("gns")
    with zipfile.ZipFile(out) as z:
        sheet = z.read(sheet_name).decode()
        index = z.read("index.html").decode()
    assert sheet == pages.render.page(ifr1.build("gns", "1200"), words=True)
    assert "squawk 1200 and ALT" in sheet and f"squawk {shared.VFR}" not in sheet
    # the index links the release's projects, which squawk the default: it says so, and where to write another
    assert index == pages.home.index(dict(sorted(FAMILIES.items())), vfr="1200")
    assert f"name the VFR code 1200, but the projects linked here squawk {shared.VFR}" in " ".join(index.split())
    assert f'href="{pages.home.REPO}/blob/main/docs/setup.md#the-vfr-code"' in index
    assert "VFR code" not in pages.home.index(FAMILIES)
    assert pages.home.index(FAMILIES) == pages.home.index(FAMILIES, vfr=shared.VFR)


def test_a_pages_file_is_named_as_its_project():
    for key in FAMILIES:
        stem = ifr1.filename(key).removesuffix(".mfproj")
        assert pages.render.files(key) == (f"{stem}-card.html", f"{stem}-sheet.html")


# ---------------- what the card and the index say ----------------
@pytest.mark.parametrize(("entry", "said"), [
    ("(>K:AP_MASTER)", "AP_MASTER"),                                           # a code, sent on press
    ({"press": "(>K:A)", "release": "(>K:B)"}, "A; release: B"),               # what its release undoes, apart
    ({"press": "(>K:A)", "release": "(>K:A)"}, "A"),                           # the same, once
    ({"release": "(>K:A)", "long": "(>K:B)"}, "tap: A; hold: B"),              # a tap and a hold apart
    ({"press": "(>K:P)", "release": "(>K:A)", "long": "(>K:B)"}, "P; tap: A; hold: B"),
    ({"long": "(>K:B)"}, "hold: B"),                                           # a hold alone
    ("1000 (>K:A) 2 (>K:2:B) 4 (>A:C:1, Enum)", "1000\u00a0A, 2\u00a0B, 4\u00a0C:1"),  # each its own number
    ({"press": "2 (>K:A)", "release": "4 (>K:A)"}, "2\u00a0A; release: 4\u00a0A"),
    ("(A:X, number) (>K:A) 1 (>L:D) 1 (>H:E) 5 l0 (>K:F)", "A, D, E, F"),      # none that is no value of its own
])
def test_the_card_says_what_an_entry_sets(entry, said):
    assert pages.common.describe(entry) == said


@FAMILY
def test_the_card_tells_controls_apart_that_differ_in_a_number_alone(key):
    # wherever the two ways of a ring, a mode's two rings or a control in FMS1 and FMS2 send the same events with other
    # numbers, their texts differ: 1000 and 100 ft in AP, TDS's two GTNs and their volume up and down, MODE's modes
    grid, device = pages.grid.Grid(PROFILES[key]), PROFILES[key].USES
    pairs = [(f"{mode}_{a}", f"{mode}_{b}") for mode, _ in pages.grid.MODES
             for a, b in (("OI", "OD"), ("II", "ID"), ("OI", "II"), ("OD", "ID"))]
    pairs += [(b, b.replace("FMS1", "FMS2")) for b in (b.removeprefix("Button_") for b in device) if "FMS1" in b]
    told = set()
    for first, second in pairs:
        uses = [device[f"Button_{b}"] for b in (first, second)]
        for use in set(uses[0]) & set(uses[1]):
            one, other = (used[use] for used in uses)
            if one.entry is None or other.entry is None:
                continue
            numbers = [re.findall(r"(?<!\S)(-?[\d.]+) \(>([KA]:[^),]+)", ifr1.tapped(u.entry)) for u in (one, other)]
            if numbers[0] != numbers[1]:
                assert grid.text(one, at_once=True) != grid.text(other, at_once=True), (first, second, use)
                told.add((first, second, use))
    assert ("XPDR^_OI", "XPDR^_OD", "turn") in told
    assert (("AP_OI", "AP_II", "turn") in told) == bool(autopilots.AUTOPILOTS[PROFILES[key].AUTOPILOT].rings)
    assert ({("FMS1_DCT", "FMS2_DCT", "key"), ("FMS2_OI", "FMS2_OD", "held")} <= told) == (
        key in ("gtn", "black-square-bonanza"))


@FAMILY
def test_the_card_shows_baros_outer_ring_as_ten_steps(key):
    # ×10 in every profile, however its code takes them; the inner ring's cell without it, nor any other code of the
    # IFR-1's own
    profile = ifr1.build(key)
    grid = pages.grid.Grid(profile)
    outer, inner = grid.rings("COM2^")
    assert all(way.endswith("\u00a0×10") for way in outer.split(" / ")) and "×" not in inner, (outer, inner)
    for use in (use for uses in profile.USES.values() for use in uses.values()):
        if use.entry is not None and isinstance(use.source, ifr1.Own):
            ten = grid.text(use, at_once=True).endswith("\u00a0×10")
            assert ten == (use.source.name == ifr1.BARO_COARSE), use.source


def test_the_hold_rules_say_the_delays():
    assert pages.grid.hold_rules() == (
        "⇆ in FMS1, FMS2, AP and XPDR, held while turning a ring (press ⇆ first, then turn): the ring does what "
        "follows \"⇆ held\", and ⇆ sends nothing; otherwise ⇆ sends its tap when let go, however long it was held "
        "(in XPDR only within 0.7\u00a0s). A key with a hold sends its tap when let go, and its hold at once when "
        "held 0.7\u00a0s. ⇆ in COM1 and COM2 sends its hold when let go after 0.7\u00a0s, and its 2\u00a0s hold at "
        "once when held 2\u00a0s.")


def test_the_keys_on_the_right_share_one_cell_from_dct_down():
    page = pages.render.page(ifr1.build("gns"))
    rows = re.findall(r"<tr><th>([^<]*)</th>(.*?)</tr>", page)
    spans = [title for title, cells in rows if "rowspan" in cells]
    assert spans == ["D→"]
    assert f'<td rowspan="{len(ifr1.RIGHT_KEYS)}"' in dict(rows)["D→"]
    assert html.escape(pages.grid.like_text()) in dict(rows)["D→"]


def test_the_index_names_each_link_for_a_screen_reader():
    page = pages.home.index(FAMILIES)
    name = html.escape(FAMILIES["g1000"].NAME)
    card_name, sheet_name = pages.render.files("g1000")
    assert f'<a href="{sheet_name}" aria-label="{name}, cheat sheet">cheat sheet</a>' in page
    assert f'<a href="{card_name}" aria-label="{name}, card">card</a>' in page
    assert f'aria-label="{name}, project, download">project</a>' in page


def test_the_index_names_the_aircraft_a_profile_was_built_with():
    page = pages.home.index(FAMILIES)
    with open(os.path.join(os.path.dirname(__file__), "..", "README.md"), encoding="utf-8") as f:
        readme = f.read()
    built = {key: words.BUILT_WITH for key, words in pages.wording.WORDS.items() if words.BUILT_WITH}
    assert built
    for key, aircraft in built.items():
        assert f"built with the {html.escape(aircraft)}</span>" in page, key
        assert f"| {FAMILIES[key].NAME}, built with the {aircraft} |" in readme, key       # as the README says
    assert ("If you opened this page inside the zip, extract the zip first so that the links work."
            in " ".join(page.split()))


def test_the_pages_fit_a4_and_letter_and_name_the_device():
    # landscape on either paper at 100 %: the body no wider than Letter's 279.4 mm in 7 mm margins (the print test
    # prints them)
    assert pages.render.PAGE_W <= 279.4 - 2 * 7
    for words in (False, True):
        page = pages.render.page(ifr1.build("g3x"), "v", words)
        assert "<title>Octavi IFR-1: GFC 500 and G3X Touch, " in page and "<h1>Octavi IFR-1: GFC 500" in page
    assert "<title>Octavi IFR-1: cards" in pages.home.index(FAMILIES)


@FAMILY
def test_the_pages_link_to_each_other_and_each_section(key):
    one = ifr1.build(key)
    for words, other in zip((True, False), pages.render.files(key), strict=True):
        page = parse(pages.render.page(one, words=words))
        links = [attrs["href"] for tag, attrs in page.tags if tag == "a"]
        ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
        assert len(set(ids)) == len(ids)
        assert [link for link in links if not link.startswith("#")] == ["index.html", other]
        assert all(link[1:] in ids for link in links if link.startswith("#"))
        if words:
            assert {attrs["id"] for tag, attrs in page.tags if tag == "section"} == set(pages.drawing.ROUTES)


def texts_of(tag, page):
    """The text of each element of this tag (a pattern) in a page or a part of one, a screen reader's text too"""
    return [html.unescape(re.sub(r"<[^>]+>", "", inner)) for inner in re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}>", page)]


@FAMILY
def test_the_pages_name_themselves_and_head_their_columns_and_boxes(key):
    card, sheet = (pages.render.page(PROFILES[key], words=words) for words in (False, True))
    name = FAMILIES[key].NAME
    assert texts_of("title", card) == [f"Octavi IFR-1: {name}, card"]
    assert texts_of("title", sheet)[0] == f"Octavi IFR-1: {name}, cheat sheet"               # then the drawing's
    assert (texts_of("strong", card), texts_of("strong", sheet)) == (["Event card"], ["Cheat sheet"])
    assert [texts_of("a", page)[1] for page in (card, sheet)] == ["Cheat sheet", "Event card"]      # the other page
    assert [texts_of("th", head) for head in re.findall(r"<thead>(.*?)</thead>", card)] == [
        ["Mode", "Outer ring ↻ / ↺", "Inner ring ↻ / ↺", "Knob push", "⇆ (swap key)"],
        ["Key", "FMS1", "FMS2", "Every other mode"]]
    # the list of boxes for a screen: each box's title, then its rows' labels, as the drawing has them
    boxes, _ = pages.drawing.boxes_of(PROFILES[key])
    for section, (title, rows) in zip(re.findall(r"<section .*?</section>", sheet, re.S), boxes.values(), strict=True):
        heads = [text.replace("⇆", "⇆ (swap key)") for text in (title, *(label for label, *_ in rows if label))]
        assert texts_of("(?:h2|h3|b)", section) == heads and texts_of("h2", section) == heads[:1], title


def test_the_card_breaks_a_name_after_an_underscore():
    # an event's name is one word to a browser, wider than its cell: the card lets it break after each underscore,
    # in its text only; the cheat sheet's words keep theirs
    page = pages.render.page(ifr1.build("g1000"))
    assert "AP_<wbr>MASTER" in page and "AP_MASTER" not in page
    broken = '<td><span class="a_b">X_<wbr>Y</span></td>'
    assert pages.render.breakable('<td><span class="a_b">X_Y</span></td>') == broken
    assert "<wbr>" not in pages.render.page(ifr1.build("g1000"), words=True)


def test_the_sheets_drawing_has_a_title_and_prints_on_white():
    drawing, _ = pages.drawing.svg(ifr1.build("g3x"))
    label = "The Octavi IFR-1 with what each control does in the profile GFC 500 and G3X Touch"
    assert f'role="img" aria-label="{label}"' in drawing and f"<title>{label}</title>" in drawing
    assert '<rect class="paper"' in drawing and ".paper" in pages.render.SHEET_STYLE          # its grey, white in print


# ---------------- printed ----------------
CALL_MS = 60_000                 # a browser call that takes longer fails
SPARE_MM = 5                     # what a page must leave free at its bottom


# the lines of the cheat sheet's boxes (pages.drawing.Sheet.box(), the only rects with rx 6) that end past their box,
# as the browser sets them: their width is pages.drawing's estimate, which nothing else checks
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


# the paper in landscape, in pt (the PDF's MediaBox), and its width in mm
PAPERS = {"A4": ((842, 595), 297), "Letter": ((792, 612), 279.4)}
MARGIN_MM = 7                    # the page's margin (pages.common.PAGE_STYLE)


@pytest.fixture(scope="module")
def pdf_pages(tmp_path_factory):
    """The pages a card prints on, A4 or Letter in landscape by its own @page, in headless Chromium (Playwright), as
    found and with Arial or DejaVu Sans for its fonts, as on a PC that has none of the others (DejaVu Sans, where a
    browser has no Arial or Liberation Sans); and the lines of its boxes that spill out"""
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

    def pages(name, text, paper, font=None):
        path = folder / name
        path.write_text(text, encoding="utf-8")
        page.goto(path.as_uri())
        if paper == "A4" and font is None:
            page.emulate_media(media="screen")
            diagram = page.locator("#diagram")
            sheet = bool(diagram.count())
            for width in (360, 768, 1199, 1200, 1440, 1663, 1664, 1920):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth") == width, (name, width)
                if sheet:
                    assert diagram.is_visible() == (width >= 1664)
                rows = page.locator("section p, tbody td")
                assert rows.count() and rows.evaluate_all("""rows => rows.every(row =>
                    row.offsetWidth && row.scrollWidth <= row.clientWidth + 1 &&
                    parseFloat(getComputedStyle(row).fontSize) >= 14)"""), (name, width)
            if sheet:
                page.set_viewport_size({"width": 1200, "height": 900})
                page.locator('a[href="#diagram"]').click()
                assert diagram.is_visible()
                assert page.locator("figure svg").evaluate("svg => svg.clientWidth") >= 1600
                assert page.evaluate("document.documentElement.scrollWidth") == 1200
                page.locator('a[href="#COM1"]').click()
                assert diagram.is_hidden()
            page.set_viewport_size({"width": 1280, "height": 900})
        if font:                                         # the drawing's own font-family attribute too
            page.add_style_tag(content=f"body, svg {{ font-family: {font} !important; }}")
        # 5 mm to spare at the bottom, for fonts that set a little wider than these (another browser's, hinting)
        page.add_style_tag(content=f"@page {{ margin: {MARGIN_MM}mm {MARGIN_MM}mm {MARGIN_MM + SPARE_MM}mm; }}")
        page.emulate_media(media="print")
        # as wide as the paper takes it, which Chromium would shrink to fit, unseen, but at 100 %
        body_mm = page.evaluate("() => document.body.getBoundingClientRect().width") * 25.4 / 96
        page.emulate_media(media="null")                 # as page.pdf() takes it: print
        (box, paper_mm) = PAPERS[paper]
        assert body_mm <= paper_mm - 2 * MARGIN_MM, (name, paper, body_mm)
        pdf = page.pdf(format=paper, prefer_css_page_size=True)
        [media] = {tuple(float(n) for n in m) for m in re.findall(rb"/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)", pdf)}
        assert all(abs(a - b) < 2 for a, b in zip(media, box, strict=True)), (name, paper, media)   # in landscape
        return len(re.findall(rb"/Type\s*/Page[^s]", pdf)), page.evaluate(SPILLS)
    yield pages
    browser.close()
    playwright.stop()


def missing(why):
    """a skip without a browser, a failure where the shell must have one"""
    if os.environ.get("REQUIRE_BROWSER"):
        pytest.fail(f"{why}, and REQUIRE_BROWSER is set")
    pytest.skip(why)


@FAMILY
@pytest.mark.parametrize("paper", PAPERS)
@pytest.mark.parametrize("font", [None, "Arial", "DejaVu Sans"])
def test_every_card_prints_on_one_page(pdf_pages, key, paper, font):
    # the card and the cheat sheet, on A4 and Letter, in their own fonts, in Arial and in DejaVu Sans, which a browser
    # without Arial and Liberation Sans takes: a long label or a profile of much
    # text (the Bonanza's) must not spill onto a second page, nor a line of the cheat sheet out of its box
    card_name, sheet_name = pages.render.files(key)
    stamp = "2026-12-16, 4ad04d7"
    texts = (pages.render.page(PROFILES[key], stamp), pages.render.page(PROFILES[key], stamp, words=True))
    for name, text in zip((card_name, sheet_name), texts, strict=True):
        count, spills = pdf_pages(name, text, paper, font)
        assert count == 1, (name, paper, font)
        assert not spills, (name, paper, font, spills)
