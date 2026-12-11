"""The cheat sheet's drawing (mobiflight/ifr1_sheet.py) and the grid both pages print (mobiflight/ifr1_grid.py): every
line drawn fits its box in Arial and in DejaVu Sans by the width estimate, and says what the sheet's words say; the
layout of the device is written once; the grid's fallbacks; the VFR code and the panel's words as the sheet takes
them."""
import html
import re
from types import SimpleNamespace

import pytest

from mobiflight import ifr1, ifr1_card, ifr1_grid, ifr1_sheet
from mobiflight.families import FAMILIES, parts

FAMILY = pytest.mark.parametrize("key", sorted(FAMILIES))
PROFILES = {key: ifr1.build(key) for key in FAMILIES}


def drawn(key):
    sheet = ifr1_sheet.Sheet(PROFILES[key])
    return sheet, sheet.svg()


@FAMILY
def test_every_line_drawn_fits_its_box(key):
    # by the estimate in the wider of Arial and DejaVu Sans, a bold run wider still; the print test measures the
    # lines in a browser (tests/test_card.py)
    sheet, drawing = drawn(key)
    for callout, lines in sheet.drawn.items():
        _, _, w, _ = sheet.boxes[callout]
        for line, weight, px in lines:
            estimate = sum(ifr1_sheet.width(text, px, weight == "bold" or style in ifr1_sheet.BOLD)
                           for text, style in line)
            assert estimate <= w - 2 * ifr1_sheet.PAD, (key, callout, "".join(t for t, _ in line))
    [head] = re.findall(r'<text x="[\d.]+" y="18"[^>]*>([^<]*)</text>', drawing)
    assert ifr1_sheet.width(html.unescape(head), ifr1_sheet.HEAD_PX) <= ifr1_sheet.W - 2 * ifr1_sheet.MARGIN


def boxes_drawn(drawing):
    """[[line]] of each box of a drawing, in the order drawn: each line its runs' text joined"""
    out = []
    for element in re.findall(r'<rect [^>]*rx="6"[^>]*/>|<text [^>]*>.*?</text>', drawing):
        if element.startswith("<rect"):
            out.append([])
        elif out and "<tspan" in element:
            out[-1].append(html.unescape("".join(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", element))))
    return out


@FAMILY
def test_the_drawing_says_what_the_sheet_says(key):
    # each box's lines, as drawn, are its title and rows (ifr1_sheet.plain(), which has a space for a no-break space),
    # broken where a space was, and no line starts or ends with a space or has two together
    sheet, drawing = drawn(key)
    said = ifr1_sheet.plain(PROFILES[key])
    boxes = boxes_drawn(drawing)
    assert len(boxes) == len(sheet.boxes)
    for callout, lines in zip(sheet.boxes, boxes, strict=True):
        assert " ".join(lines).replace(ifr1_grid.NBSP, " ") == " ".join(said[callout]), (key, callout)
        for line in lines:
            assert line == line.strip() and "  " not in line.replace(ifr1_grid.NBSP, " "), (key, callout, line)


def test_a_box_breaks_its_rows_as_wide_as_it_is():
    narrow, wide = (ifr1_sheet.wrap(ifr1_sheet.runs("tap: COM 1 flip-flop; hold: listen, on or off"), room)
                    for room in (60, 1000))
    assert len(wide) == 1 and len(narrow) > 2
    for line in narrow:
        assert sum(ifr1_sheet.width(t, ifr1_sheet.TEXT_PX) for t, _ in line) <= 60 or len(line) == 1, line


# the wider of Liberation Sans's (Arial's metrics) and DejaVu Sans's advances, in em, as a browser measures them
WIDER = [("%", False, 0.95), ("m", False, 0.974), ("0", False, 0.636), (":", True, 0.4), (";", True, 0.4),
         ("→", False, 1.0), ("heading bug", False, 6.264), ("heading bug", True, 7.043), ("VNAV", True, 3.159),
         ("5 %", False, 1.904), ("COM1:", True, 3.675), ("D→", False, 1.722), ("O", False, 0.787), ("O", True, 0.85),
         ("D", False, 0.77), ("n", False, 0.634), ("n", True, 0.712), ("&", True, 0.872)]


@pytest.mark.parametrize(("text", "bold", "em"), WIDER)
def test_the_estimate_takes_the_wider_font(text, bold, em):
    # a little over the wider, so a line the estimate fits fits in either; the print test measures whole sheets
    assert em <= ifr1_sheet.width(text, 1, bold) <= em * 1.1


def test_the_device_is_laid_out_once():
    # the bottom row's white and blue legends, the keys on the right and the shifted modes, from ifr1's names
    assert ifr1_grid.BOTTOM == (("AP", "CDI"), ("HDG", "OBS"), ("NAV", "MSG"), ("APR", "FPL"), ("ALT", "VNAV"),
                                ("VS", "PROC"))
    assert ifr1_sheet.BOTTOM is ifr1_grid.BOTTOM and ifr1_sheet.RIGHT_KEYS is ifr1.RIGHT_KEYS
    assert [k[1] for k in ifr1_grid.KEYS] == list(ifr1.FMS_KEYS)
    assert [k[2] for k in ifr1_grid.KEYS] == [None] * len(ifr1.RIGHT_KEYS) + list(ifr1.AP_ROW)
    assert dict(ifr1_grid.MODES)["NAV1^"] == "CRS1 (NAV1 shifted)" and set(ifr1_grid.SHIFTS) == set(ifr1.SHIFTED)
    assert [m for m, _ in ifr1_grid.MODES] == [*ifr1.MODES, *(f"{m}^" for m in ifr1.SHIFTED)]
    for side, axis in (("left", 1), ("right", 1), ("top", 0), ("bottom", 0)):          # in the order they leave
        ends = [ifr1_sheet.ROUTES[c][1][-1][axis] for c in ifr1_sheet.SIDES[side]]
        assert ends == sorted(ends), side


def test_the_grid_names_the_modes_and_their_rings():
    grid = ifr1_grid.Grid(PROFILES["cows-da40"])
    assert grid.title("FMS1") == "FMS1: PFD" and grid.title("FMS2") == "FMS2: MFD"
    assert grid.title("COM2^") == "BARO (COM2 shifted)" and grid.title("AP") == "AP"
    outer, inner = grid.rings("COM1")
    assert (outer, inner) == ("COM_RADIO_WHOLE_INC / COM_RADIO_WHOLE_DEC", "COM_RADIO_FRACT_INC / COM_RADIO_FRACT_DEC")


# ---------------- the grid's fallbacks, with stand-in profiles ----------------
def stand_in(uses, unmapped=None):
    return SimpleNamespace(KEY="g1000", USES=uses, UNMAPPED=unmapped or {})


A, B, C = ifr1.Panel(1, "A"), ifr1.Panel(1, "B"), ifr1.Panel(1, "C")


def test_a_ring_that_sends_nothing_for_one_reason_says_it_once():
    grid = ifr1_grid.Grid(stand_in({"Button_X_OI": {}, "Button_X_OD": {}},
                                   {"Button_X_OI": "no such knob", "Button_X_OD": "no such knob"}))
    assert grid.knob(["Button_X_OI", "Button_X_OD"]) == '<span class="off">nothing<sup>1</sup></span>'
    assert grid.reasons == {"no such knob": 1}
    grid = ifr1_grid.Grid(stand_in({"Button_X_OI": {}, "Button_X_OD": {}},
                                   {"Button_X_OI": "one reason", "Button_X_OD": "another"}))
    assert grid.knob(["Button_X_OI", "Button_X_OD"]) == "nothing" and not grid.reasons


@pytest.mark.parametrize("hold", [ifr1.Use(None, None, "no hold"), ifr1.Use(A, "(>K:A)", None)])
def test_the_longer_hold_stands_in_for_a_hold_that_sends_nothing_more(hold):
    # a hold that sends nothing, or what the tap sends: the longer hold is the key's hold (ifr1.holds())
    used = {"key": ifr1.Use(A, "(>K:A)", None), "hold": hold, "long_hold": ifr1.Use(B, "(>K:B)", None)}
    assert ifr1_grid.Grid(stand_in({"Button_K": used})).key("Button_K") == "<i>tap:</i> A; <i>hold:</i> B"


def test_a_bezel_use_that_sends_nothing_is_none():
    used = {"key": ifr1.Use(A, "(>K:A)", None), "bezel": ifr1.Use(C, None, "no GTN")}
    assert ifr1_grid.Grid(stand_in({"Button_K": used})).key("Button_K") == "A"
    used["bezel"] = ifr1.Use(C, {"press": "(>K:C)", "release": "(>K:D)"}, None)
    assert ifr1_grid.Grid(stand_in({"Button_K": used})).key("Button_K") == "<i>tap:</i> A; <i>as long as held:</i> C, D"


# ---------------- the words ----------------
def test_the_sheet_names_the_vfr_code_the_profile_squawks():
    def xpdr(one):
        return [row for row in ifr1_sheet.plain(one)["XPDR"] if "squawk " in row and "digit" not in row]
    assert all(f"squawk {parts.VFR} " in row for row in xpdr(PROFILES["g1000"]))
    assert ifr1_grid.vfr_code(PROFILES["g1000"]) == parts.VFR
    us = ifr1.build("g1000", "1200")
    assert ifr1_grid.vfr_code(us) == "1200" and ifr1_grid.vfr_code(ifr1.build("gns", "0400")) == "0400"
    assert len(xpdr(us)) == 2 and all("squawk 1200 " in row and parts.VFR not in row for row in xpdr(us))
    assert ifr1_card.page(ifr1.build("g1000", parts.VFR), words=True) == ifr1_card.page(PROFILES["g1000"], words=True)


@FAMILY
def test_the_sheet_says_no_panel_unit(key):
    # the panel's words name its unit 1 (sheet_text.py); the IFR-1's boxes say FMS1 and FMS2
    said = ifr1_sheet.plain(PROFILES[key])
    assert not any(re.search(r"\(unit \d\)|, unit \d\)", row) for rows in said.values() for row in rows), key
    if key == "gns":
        assert "FMS1 VNAV: VNAV (GNS 530)" in said["B_ALT"]


def test_the_edm_800s_long_press_says_whose():
    said = ifr1_sheet.plain(PROFILES["black-square-bonanza"])
    assert said["CLR"][1] == "FMS1: tap: EDM 800 STEP; hold: EDM 800 long press"


def test_a_number_keeps_its_unit_on_its_line():
    rules = ifr1_grid.hold_rules()
    assert f"0.7{ifr1_grid.NBSP}s" in rules and f"2{ifr1_grid.NBSP}s" in rules and " 0.7 s" not in rules
    assert ifr1_grid.unbroken("for 5 s after 100 ft and 5 kt, 2 steps, 5 %") == (
        "for 5\u00a0s after 100\u00a0ft and 5\u00a0kt, 2 steps, 5\u00a0%")
    sheet = ifr1_card.page(PROFILES["g1000"], words=True)
    assert f"for 5{ifr1_grid.NBSP}s" in sheet and "selected altitude 100\u00a0ft" in sheet


def test_the_knob_box_reads_without_stacked_colons():
    knob = ifr1_sheet.plain(PROFILES["g1000"])["KNOB"]
    assert knob[1].startswith("Its rings and push do what each mode key's box says.") and "::" not in knob[1]
    assert not re.search(r":[^.;]*:[^.;]*:", knob[1])
