"""The cheat sheet's drawing (mobiflight/pages/drawing.py) and the grid both pages print (mobiflight/pages/grid.py):
every line drawn fits its box in Arial and in DejaVu Sans by the width estimate, and says what the sheet's words say;
the layout of the device is written once; the grid's fallbacks; the VFR code and the panel's words as the sheet takes
them; and what the cells of the card and the cheat sheet say."""
import html
import itertools
import re
from types import SimpleNamespace

import pytest

from mobiflight import ifr1, pages
from mobiflight.families import FAMILIES, shared
from mobiflight.ifr1 import sources
from tests.common import BONANZA_IFR1, FAMILY, OTHER_MODES, PROFILES, said


def drawn(key):
    sheet = pages.drawing.Sheet(PROFILES[key])
    return sheet, sheet.svg()


@FAMILY
def test_every_line_drawn_fits_its_box(key):
    # by the estimate in the wider of Arial and DejaVu Sans, a bold run wider still; the print test measures the
    # lines in a browser (tests/test_card.py)
    sheet, drawing = drawn(key)
    for callout, lines in sheet.drawn.items():
        _, _, w, _ = sheet.boxes[callout]
        for line, weight, px in lines:
            estimate = sum(pages.drawing.width(text, px, weight == "bold" or style in pages.drawing.BOLD)
                           for text, style in line)
            assert estimate <= w - 2 * pages.drawing.PAD, (key, callout, "".join(t for t, _ in line))
    [head] = re.findall(r'<text x="[\d.]+" y="18"[^>]*>([^<]*)</text>', drawing)
    assert pages.drawing.width(html.unescape(head), pages.drawing.HEAD_PX) <= pages.drawing.W - 2 * pages.drawing.MARGIN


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
    # each box's lines, as drawn, are its title and rows (pages.drawing.plain(), which has a space for a no-break
    # space), broken where a space was, and no line starts or ends with a space or has two together
    sheet, drawing = drawn(key)
    said = pages.drawing.plain(PROFILES[key])
    boxes = boxes_drawn(drawing)
    assert len(boxes) == len(sheet.boxes)
    for callout, lines in zip(sheet.boxes, boxes, strict=True):
        assert " ".join(lines).replace(pages.grid.NBSP, " ") == " ".join(said[callout]), (key, callout)
        for line in lines:
            assert line == line.strip() and "  " not in line.replace(pages.grid.NBSP, " "), (key, callout, line)


def test_a_box_breaks_its_rows_as_wide_as_it_is():
    narrow, wide = (pages.drawing.wrap(pages.drawing.runs("tap: COM 1 flip-flop; hold: listen, on or off"), room)
                    for room in (60, 1000))
    assert len(wide) == 1 and len(narrow) > 2
    for line in narrow:
        assert sum(pages.drawing.width(t, pages.drawing.TEXT_PX) for t, _ in line) <= 60 or len(line) == 1, line


# the wider of Liberation Sans's (Arial's metrics) and DejaVu Sans's advances, in em, as a browser measures them
WIDER = [("%", False, 0.95), ("m", False, 0.974), ("0", False, 0.636), (":", True, 0.4), (";", True, 0.4),
         ("→", False, 1.0), ("heading bug", False, 6.264), ("heading bug", True, 7.043), ("VNAV", True, 3.159),
         ("5 %", False, 1.904), ("COM1:", True, 3.675), ("D→", False, 1.722), ("O", False, 0.787), ("O", True, 0.85),
         ("D", False, 0.77), ("n", False, 0.634), ("n", True, 0.712), ("&", True, 0.872)]


@pytest.mark.parametrize(("text", "bold", "em"), WIDER)
def test_the_estimate_takes_the_wider_font(text, bold, em):
    # a little over the wider, so a line the estimate fits fits in either; the print test measures whole sheets
    assert em <= pages.drawing.width(text, 1, bold) <= em * 1.1


def test_the_device_is_laid_out_once():
    # the bottom row's white and blue legends, the keys on the right and the shifted modes, from ifr1's names
    assert pages.grid.BOTTOM == (("AP", "CDI"), ("HDG", "OBS"), ("NAV", "MSG"), ("APR", "FPL"), ("ALT", "VNAV"),
                                ("VS", "PROC"))
    assert pages.drawing.BOTTOM is pages.grid.BOTTOM and pages.drawing.RIGHT_KEYS is ifr1.RIGHT_KEYS
    assert [k[1] for k in pages.grid.KEYS] == list(ifr1.FMS_KEYS)
    assert [k[2] for k in pages.grid.KEYS] == [None] * len(ifr1.RIGHT_KEYS) + list(ifr1.AP_ROW)
    assert dict(pages.grid.MODES)["NAV1^"] == "CRS1 (NAV1 shifted)" and set(pages.grid.SHIFTS) == set(ifr1.SHIFTED)
    assert [m for m, _ in pages.grid.MODES] == [*ifr1.MODES, *(f"{m}^" for m in ifr1.SHIFTED)]
    for side, axis in (("left", 1), ("right", 1), ("top", 0), ("bottom", 0)):          # in the order they leave
        ends = [pages.drawing.ROUTES[c][1][-1][axis] for c in pages.drawing.SIDES[side]]
        assert ends == sorted(ends), side


def test_the_grid_names_the_modes_and_their_rings():
    grid = pages.grid.Grid(PROFILES["cows-da40"])
    assert grid.title("FMS1") == "FMS1: PFD" and grid.title("FMS2") == "FMS2: MFD"
    assert grid.title("COM2^") == "BARO (COM2 shifted)" and grid.title("AP") == "AP"
    outer, inner = grid.rings("COM1")
    assert (outer, inner) == ("COM_RADIO_WHOLE_INC / COM_RADIO_WHOLE_DEC", "COM_RADIO_FRACT_INC / COM_RADIO_FRACT_DEC")


def overlap(a, b, gap=0):
    (ax, ay, aw, ah), (bx, by, bw, bh) = a, b
    return ax < bx + bw + gap and bx < ax + aw + gap and ay < by + bh + gap and by < ay + ah + gap


def cross(p, q, r, s):
    """whether the segments pq and rs cross (touching ends do not count)"""
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = turn(r, s, p), turn(r, s, q), turn(p, q, r), turn(p, q, s)
    return d1 * d2 < 0 and d3 * d4 < 0


@FAMILY
def test_the_drawing_has_a_box_and_a_line_for_every_control_apart_from_each_other(key):
    sheet = pages.drawing.Sheet(PROFILES[key])
    drawing = sheet.svg()
    height = float(re.search(r'viewBox="0 0 \d+ ([\d.]+)"', drawing)[1])
    assert set(sheet.boxes) == set(sheet.leads) == set(pages.drawing.ROUTES)
    device = (sheet.x0, sheet.y0, pages.drawing.BODY[0] * pages.drawing.S, pages.drawing.BODY[1] * pages.drawing.S)
    for name, box in sheet.boxes.items():
        x, y, w, h = box
        assert x >= 0 and x + w <= pages.drawing.W and y >= 0 and y + h <= height, name
        assert not overlap(box, device, 8), name
        for other, second in sheet.boxes.items():
            assert name == other or not overlap(box, second), (name, other)
    for (a, pa), (b, pb) in itertools.combinations(sheet.leads.items(), 2):
        for p, q in itertools.pairwise(pa):
            for r, s in itertools.pairwise(pb):
                assert not cross(p, q, r, s), (a, b)
    # no line passes through a box but its own
    for name, points in sheet.leads.items():
        for (x0, y0), (x1, y1) in itertools.pairwise(points):
            for t in (i / 100 for i in range(101)):
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                for other, (bx, by, bw, bh) in sheet.boxes.items():
                    assert other == name or not (bx < x < bx + bw and by < y < by + bh), (name, other)
    # each line starts on its box's edge and ends on its control, inside the device
    for name, points in sheet.leads.items():
        x, y, w, h = sheet.boxes[name]
        (sx, sy), (ex, ey) = points[0], points[-1]
        assert x - 0.1 <= sx <= x + w + 0.1 and y - 0.1 <= sy <= y + h + 0.1, name
        assert sx in (x, x + w) or sy in (y, y + h), name
        assert device[0] < ex < device[0] + device[2] and device[1] < ey < device[1] + device[3], name


def test_the_routes_inside_the_device_keep_clear_of_the_keys_knob_and_each_other():
    s = pages.drawing
    rects = {**{m: s._edges(*s._mode_key(m)) for row in s.MODE_GRID for m in row},
             **{k: s._edges(s.RIGHT_COL, y) for k, y in zip(s.RIGHT_KEYS, s.ROWS, strict=True)},
             **{f"B_{w}": s._edges(x, s.BOTTOM_ROW, *s.BOTTOM_KEY) for (w, _), x in zip(s.BOTTOM, s.BOTTOM_COLS,
                                                                                        strict=True)},
             "SWAP": s._edges(*s.SWAP)}
    for name, (_, points) in s.ROUTES.items():
        for (x0, y0), (x1, y1) in itertools.pairwise(points):
            assert x0 == x1 or y0 == y1, name                          # across and up or down only
            for t in (i / 50 for i in range(1, 50)):                     # a point along the segment
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                assert (x - s.KNOB[0]) ** 2 + (y - s.KNOB[1]) ** 2 > (s.KNOB[2] + 0.5) ** 2 or name == "KNOB", name
                for other, (left, top, right, bottom) in rects.items():
                    inside = left - 0.4 < x < right + 0.4 and top - 0.4 < y < bottom + 0.4
                    assert other == name or not inside, (name, other)          # a line leaves its own key
    for (a, (_, pa)), (b, (_, pb)) in itertools.combinations(s.ROUTES.items(), 2):
        for p, q in itertools.pairwise(pa):
            for r, t in itertools.pairwise(pb):
                assert not cross(p, q, r, t), (a, b)


def test_the_sheet_page_draws_the_ifr1():
    page = pages.render.page(BONANZA_IFR1, words=True)
    assert page.count("<svg") == 1 and "<table>" not in page and "<footer>" not in page
    assert ">COM1</text>" in page and ">-D→</text>" in page and ">PROC</text>" in page


# ---------------- the grid's fallbacks, with stand-in profiles ----------------
def stand_in(uses, unmapped=None):
    return SimpleNamespace(KEY="g1000", USES=uses, UNMAPPED=unmapped or {})


A, B, C = ifr1.Panel(1, "A"), ifr1.Panel(1, "B"), ifr1.Panel(1, "C")


def test_a_ring_that_sends_nothing_for_one_reason_says_it_once():
    grid = pages.grid.Grid(stand_in({"Button_X_OI": {}, "Button_X_OD": {}},
                                   {"Button_X_OI": "no such knob", "Button_X_OD": "no such knob"}))
    assert grid.knob(["Button_X_OI", "Button_X_OD"]) == ('<span class="off">nothing<sup><a href="#reason-1">1</a></sup>'
                                                         '</span>')
    assert grid.reasons == {"no such knob": 1}
    grid = pages.grid.Grid(stand_in({"Button_X_OI": {}, "Button_X_OD": {}},
                                   {"Button_X_OI": "one reason", "Button_X_OD": "another"}))
    assert grid.knob(["Button_X_OI", "Button_X_OD"]) == "nothing" and not grid.reasons


@pytest.mark.parametrize("hold", [sources.Use(None, None, "no hold"), sources.Use(A, "(>K:A)", None)])
def test_the_longer_hold_stands_in_for_a_hold_that_sends_nothing_more(hold):
    # a hold that sends nothing, or what the tap sends: the longer hold is the key's hold (ifr1.hold_codes())
    used = {"key": sources.Use(A, "(>K:A)", None), "hold": hold, "long_hold": sources.Use(B, "(>K:B)", None)}
    assert pages.grid.Grid(stand_in({"Button_K": used})).key("Button_K") == "<i>tap:</i> A; <i>hold:</i> B"


def test_a_bezel_use_that_sends_nothing_is_none():
    used = {"key": sources.Use(A, "(>K:A)", None), "bezel": sources.Use(C, None, "no GTN")}
    assert pages.grid.Grid(stand_in({"Button_K": used})).key("Button_K") == "A"
    used["bezel"] = sources.Use(C, {"press": "(>K:C)", "release": "(>K:D)"}, None)
    held = "<i>tap:</i> A; <i>as long as held:</i> C, D"
    assert pages.grid.Grid(stand_in({"Button_K": used})).key("Button_K") == held


# ---------------- the words ----------------
def test_the_sheet_names_the_vfr_code_the_profile_squawks():
    def xpdr(one):
        return [row for row in pages.drawing.plain(one)["XPDR"] if "squawk " in row and "digit" not in row]
    assert all(f"squawk {shared.VFR} " in row for row in xpdr(PROFILES["g1000"]))
    assert PROFILES["g1000"].VFR == shared.VFR
    us = ifr1.build("g1000", "1200")
    assert us.VFR == "1200" and ifr1.build("gns", "0400").VFR == "0400"
    assert len(xpdr(us)) == 2 and all("squawk 1200 " in row and shared.VFR not in row for row in xpdr(us))
    sheet = pages.render.page(PROFILES["g1000"], words=True)
    assert pages.render.page(ifr1.build("g1000", shared.VFR), words=True) == sheet


@FAMILY
def test_the_sheet_says_no_panel_unit(key):
    # the panel's words name its unit 1 (pages/wording.py); the IFR-1's boxes say FMS1 and FMS2
    said = pages.drawing.plain(PROFILES[key])
    assert not any(re.search(r"\(unit \d\)|, unit \d\)", row) for rows in said.values() for row in rows), key
    if key == "gns":
        assert "FMS1 VNAV: VNAV (GNS 530)" in said["B_ALT"]


def test_the_edm_800s_long_press_says_whose():
    said = pages.drawing.plain(PROFILES["black-square-bonanza"])
    assert said["CLR"][1] == "FMS1: tap: EDM 800 STEP; hold: EDM 800 long press"


def test_a_number_keeps_its_unit_on_its_line():
    rules = pages.grid.hold_rules()
    assert f"0.7{pages.grid.NBSP}s" in rules and f"2{pages.grid.NBSP}s" in rules and " 0.7 s" not in rules
    assert pages.grid.unbroken("for 5 s after 100 ft and 5 kt, 2 steps, 5 %") == (
        "for 5\u00a0s after 100\u00a0ft and 5\u00a0kt, 2 steps, 5\u00a0%")
    sheet = pages.render.page(PROFILES["g1000"], words=True)
    assert f"for 5{pages.grid.NBSP}s" in sheet and "selected altitude 100\u00a0ft" in sheet


def test_the_knob_box_reads_without_stacked_colons():
    knob = pages.drawing.plain(PROFILES["g1000"])["KNOB"]
    assert knob[1].startswith("Its rings and push do what each mode key's box says.") and "::" not in knob[1]
    assert not re.search(r":[^.;]*:[^.;]*:", knob[1])


# ---------------- the cells of the card and the cheat sheet ----------------
@pytest.mark.parametrize(("key", "button", "tap"), [
    ("gns", "Button_AP_HDG", "KAP140_HDG_PRESS, KAP140_Push_HDG, KAP140_HDG_RELEASE"),
    ("gtn", "Button_AP_APR", "KAP140_APR_PRESS, KAP140_Push_APR, KAP140_APR_RELEASE"),
])
def test_a_key_with_a_hold_names_its_tap_at_once(key, button, tap):
    # a key with a hold sends its whole tap on release (tapped()): the card names the panel key's press and release
    # together, as one tap, not a press and then a release
    cell = pages.grid.Grid(PROFILES[key]).key(button)
    assert cell.startswith(f"<i>tap:</i> {tap}; <i>hold:</i> ") and "release:" not in cell, cell


@FAMILY
@pytest.mark.parametrize("words", [False, True])
def test_a_page_lists_every_reason_and_names_the_profile(key, words):
    page = pages.render.page(PROFILES[key], "v", words)
    assert f"IFR-1: {FAMILIES[key].NAME}" in page and ifr1.filename(key) in page
    p = PROFILES[key]
    shown = set(p.UNMAPPED.values())
    # and the reasons of uses that send nothing on a mapped button: a tap or ⇆'s tap the profile leaves unmapped
    shown |= {u.reason for b, used in p.USES.items() if b in p.DEVICE and not b.endswith("SHIFT_SW")
              for use, u in used.items() if u.reason and use in ("key", "tap", "turn")}
    shown |= {u.reason for b, used in p.USES.items() if ifr1.mode(b) == "XPDR"
              for use, u in used.items() if use == "held" and u.reason}
    for reason in shown:
        assert html.escape(reason) in page, reason
    assert ("<footer>" in page) == bool(shown)


@FAMILY
def test_every_mapped_use_has_words(key):
    # what the cheat sheet says comes from the panel's words; a use that sends something has some (Grid.say)
    words = pages.grid.words_of(key)
    for used in PROFILES[key].USES.values():
        for u in used.values():
            source = u.source.panel if isinstance(u.source, (ifr1.Plus, ifr1.Times)) else u.source
            if isinstance(source, ifr1.Panel) and u.entry is not None:
                assert words[source.device, source.button], source


def test_the_card_names_the_units_of_fms1_and_fms2():
    page = pages.render.page(PROFILES["cows-da40"])
    assert "FMS1: PFD" in page and "FMS2: MFD" in page
    assert "FMS1: GNS 530" in pages.render.page(PROFILES["gns"])


def test_the_cells_say_what_the_controls_do():
    da40 = said("cows-da40")
    assert ("⇆: tap: COM 1 flip-flop; hold: COM 1 receive on or off (stays on while transmitting on COM 1); hold 2 s: "
            "talk on, hear COM 1") in da40["COM1"]
    assert {"push: tap: in VS or FLC: rings on the rate or speed for 5 s, or back to the altitude; hold: VNAV",
            "⇆: only held while turning a ring"} <= set(da40["AP"])
    assert "other modes: tap: VS mode; hold: FLC mode" in da40["B_VS"]
    assert ("inner: selected altitude 100 ft; ⇆ held: VS up, IAS faster or pitch up / VS down, IAS "
            "slower or pitch down") in da40["AP"]
    assert ("outer: selected altitude 1000 ft; ⇆ held: VS up or IAS faster ×5, or pitch up / VS down or "
            "IAS slower ×5, or pitch down; for 5 s after VS or FLC engages or a tap of the knob push, the rings "
            "swap: the rate or speed without ⇆, the altitude with it; each turn restarts the 5 s") in da40["AP"]
    assert said("black-square-bonanza")["AP"][2].startswith("inner: selected altitude 100 ft; ⇆ held: rocker")
    assert {"outer: COM 2 MHz", "inner: COM 2 kHz",
            ("⇆: tap: COM 2 flip-flop; hold: COM 2 receive on or off (stays on while transmitting on COM 2); hold 2 s: "
             "talk on, hear COM 2")} <= set(da40["COM2"])
    assert da40["NAV1"][da40["NAV1"].index("CRS1 (NAV1 shifted)") + 1] == \
        "outer: course of the CDI (PFD CRS knob) 10°"
    assert "outer: NAV 2 course 10°" in da40["NAV2"]
    assert "⇆: tap: NAV 2 flip-flop; hold: listen to the NAV 2 ident" in da40["NAV2"]
    assert {"outer: heading bug 10°", "inner: heading bug 1°"} <= set(da40["COM1"])
    assert {"MODE (XPDR shifted)", "rings: transponder to ALT / to standby"} <= set(da40["XPDR"])
    assert ("outer: selects the squawk digit, 1 to 4 (stops at both ends); ⇆ held: panel lights, 5 % steps"
            in da40["XPDR"])
    assert "inner: steps the squawk digit selected; ⇆ held: glareshield lights, 5 % steps" in da40["XPDR"]
    assert "its hold at once when held 0.7 s" in da40["SWAP"][1]
    card = pages.render.page(PROFILES["cows-da40"]).replace("<wbr>", "")         # the card breaks names at _
    assert ('<td data-label="⇆"><span><i>tap:</i> COM1_RADIO_SWAP; <i>hold:</i> COM1_RECEIVE_SELECT; '
            "<i>hold 2\u00a0s:</i> 0\u00a0PILOT_TRANSMITTER_SET, 0\u00a0COPILOT_TRANSMITTER_SET, 1\u00a0"
            "COM1_RECEIVE_SELECT</span></td>") in card
    assert "<span><i>tap:</i> AP_APR_HOLD; <i>hold:</i> AP_BC_HOLD</span>" in card
    assert "FMS1: PFD" in pages.render.page(PROFILES["g3x"]) and "FMS2: MFD" in pages.render.page(PROFILES["g3x"])
    bonanza = said("black-square-bonanza")
    assert ("FMS2 CDI: tap: CDI (GNS 430, PMS50 GTN): GPS or VLOC; hold: fuel boost pump: off → low → high → off"
            in bonanza["B_AP"])
    assert not any("course of the CDI" in row for rows in bonanza.values() for row in rows)
    assert "⇆: only held while turning a ring" in bonanza["AP"]
    assert bonanza["AP"][1].endswith("for 5 s after VS engages or a tap of the knob push, the rings swap: the rate "
                                     "without ⇆, the altitude with it; each turn restarts the 5 s")
    assert "Knob" in bonanza["KNOB"][0] and "XPDR to MODE" in bonanza["KNOB"][1] and bonanza["DCT"][0] == "D→"
    c182t = said("carenado-c182t")
    assert any("only held while turning a ring" in row for rows in c182t.values() for row in rows)


@pytest.mark.parametrize("key", ["carenado-c182t", "gns", "gtn"])
def test_the_kap_140s_sheets_say_what_vs_and_its_rings_do_to_the_altitude_held(key):
    # VS leaves ALT hold, and UP and DN, which ⇆ held sends whatever the mode, step the altitude held in ALT hold
    sheet = said(key)
    assert "other modes: VS mode (AP on, not on glideslope); rings on the rate for 5 s" in sheet["B_VS"]
    held = "⇆ held: VS rate up (ALT hold: altitude){0} / VS rate down (ALT hold: altitude){0}"
    assert f"inner: selected altitude 100 ft; {held.format('')}" in sheet["AP"]
    assert any(held.format(" ×5") in row for row in sheet["AP"])


@pytest.mark.parametrize("key", ["g1000", "cows-da40"])
def test_the_sheet_says_that_tmr_ref_needs_the_pfds_top_softkeys(key):
    # its softkey is STD Baro in the PFD's PFD Opt menu
    assert "other modes: tap: ALT hold; hold: PFD top menu only: Tmr/Ref window (minimums)" in said(key)["B_ALT"]


def test_the_g3x_sheet_says_what_the_right_knob_does_on_a_full_screen_pfd():
    # BARO and the course on the PFD, FMS1; FMS2's display is the MFD
    sheet = said("g3x")
    assert [row for row in sheet["FMS1"] if "right knob" in row] == [
        "outer: right knob, outer (full-screen PFD: BARO)", "inner: right knob, inner (full-screen PFD: course)",
        "push: right knob push (full-screen PFD: centres the course)"]
    assert [row for row in sheet["FMS2"] if "right knob" in row] == [
        "outer: right knob, outer (selects the page)", "inner: right knob, inner (map page: zoom, clockwise in)",
        "push: right knob push"]
    assert sheet["FMS2"][0] == "FMS2: MFD (none in the XCub)"
    assert "⇆: tap: STD; again: the setting before; hold: pitot heat on or off" in sheet["COM2"]


def test_the_words_are_escaped(monkeypatch):
    words = pages.grid.words_of("cows-da40")
    monkeypatch.setattr(pages.grid, "words_of", lambda key: {**words, (1, "NAV_SWAP"): "<b>a & b</b>"})
    page = pages.render.page(PROFILES["cows-da40"], words=True)
    assert "&lt;b&gt;a &amp; b&lt;/b&gt;" in page and "<b>a & b</b>" not in page


def test_the_card_says_where_the_keys_on_the_right_do_what():
    page = pages.render.page(PROFILES["gns"])
    assert '<td rowspan="4" data-label="Every other mode (all four keys)">' in page
    assert page.count(html.escape(pages.grid.like_text())) == 1 and "only in FMS1 and FMS2" not in page
    assert said("gns")["DCT"][-1] == OTHER_MODES


def test_the_gtn_sheet_says_which_key_is_home():
    sheet = said("gtn")
    assert sheet["MENU"][1:3] == ["FMS1: GTN 750 HOME (held 2 s: the map)", "FMS2: GTN HOME (held 2 s: the map)"]
    assert sheet["FMS1"][1] == "outer: large knob; ⇆ held: GTN 750 volume"
    assert sheet["FMS2"][:2] == ["FMS2: TDS GTN 650Xi or second GTN 750Xi", "outer: large knob; ⇆ held: GTN volume"]


def test_the_sheets_name_the_autopilot_and_the_reasons_as_they_are():
    # the GNS and GTN profiles' autopilot is the KAP 140, whatever autopilot the aircraft has; the G3X loads approaches
    for key in ("gns", "gtn"):
        assert pages.wording.WORDS[key].BUILT_WITH.endswith("the KAP 140")
        assert "other modes: KAP 140 on or off" in said(key)["B_AP"], key
        assert "newer KAP 140's KAP140_ARM_PRESS is not mapped" in PROFILES[key].USES["Button_AP_ALT"]["hold"].reason
    assert "touchscreen, from the flight plan page" in PROFILES["g3x"].USES["Button_FMS1_PROC"]["key"].reason


def test_the_hold_rules_name_the_modes_in_words():
    assert pages.grid.listed(["XPDR"]) == "XPDR" and pages.grid.listed(["A", "B", "C"]) == "A, B and C"
    rules = pages.grid.hold_rules()
    assert f"held (in {pages.grid.listed(ifr1.QUICK)} only within" in rules and "( and" not in rules


@FAMILY
def test_a_cheat_sheet_says_each_rule_once_and_the_reasons_only_where_there_are(key):
    page = pages.render.page(PROFILES[key], words=True)
    diagram, controls = page.split("</figure>")
    for view in (diagram, controls):
        assert view.count("A ring") == 1 and view.count(f"only within {pages.grid.seconds(ifr1.HOLD_MS)}") == 1
    assert ("for the reason below" in page) == ('<li id="reason-1" value="1">' in page)    # the first of the reasons


@FAMILY
def test_the_card_shows_crs2_and_crs1_ten_steps_alike_and_a_hold_without_its_panel_key(key):
    page, sheet = pages.render.page(PROFILES[key]).replace("<wbr>", ""), pages.render.page(PROFILES[key], words=True)
    assert "VOR2_OBI_INC\u00a0×10" in page and "VOR2_OBI_DEC\u00a0×10" in page  # CRS2's outer ring, as CRS1's
    assert "hold: CLR held" not in html.unescape(re.sub(r"<[^>]+>", "", sheet))  # the panel's amber legend's words
    for button, reason in PROFILES[key].UNMAPPED.items():
        assert button not in PROFILES[key].DEVICE, (button, reason)
    offered = {u.reason for b, used in PROFILES[key].USES.items() if b in PROFILES[key].DEVICE
               for u in used.values() if u.reason}
    assert not any(r.endswith("free for your own mapping") for r in offered)     # a mapped button is not free


def test_the_pages_speak_of_the_ifr1s_keys_and_both_units_alike():
    page = pages.render.page(PROFILES["g1000"])
    assert "<th>D→</th>" in page and "<th>DCT</th>" not in page
    gns = said("gns")
    assert "clockwise zooms out" in gns["FMS1"][2] and "clockwise zooms out" in gns["FMS2"][2]
    assert any(row.startswith("push: tap: ") and "hold: VNV, " in row for row in said("gns")["AP"])
