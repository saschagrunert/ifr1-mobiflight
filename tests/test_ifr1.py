"""The Octavi IFR-1's profiles (mobiflight/ifr1.py) and their cards and cheat sheets (mobiflight/ifr1_card.py): the
buttons are MobiFlight's, every one is mapped or unmapped with a reason, every use sends its panel source's code, the
new code (squawk pairs, NAV 2's course, the ⇆ modifier, the lights) does what it says when run as the simulator's
RPN, and the project and the command line write what MobiFlight reads."""
import html
import itertools
import json
import os
import re
import subprocess
import sys
import uuid

import pytest

from mobiflight import __main__ as cli
from mobiflight import cards, ifr1, ifr1_card, ifr1_grid, ifr1_sheet, profile
from mobiflight.families import FAMILIES, aircraft, navigators, parts
from mobiflight.families.part import compose
from tests import rpn
from tests.rpn import READ, TOKEN, every_path, run, sets, well_formed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS_ZIP = "avionics-panel-ifr1-cards.zip"          # as the build names it (.github/workflows/build.yml)
PAGES = "https://saschagrunert.de/ifr1-mobiflight/"   # the repository's GitHub Pages, under the owner's domain
FAMILY = pytest.mark.parametrize("key", sorted(FAMILIES))
PROFILES = {key: ifr1.build(key) for key in FAMILIES}
EXTRA = {key: ifr1.EXTRA.get(key, dict)() for key in FAMILIES}       # each profile's uses over the panel's

# the 140 buttons as MobiFlight 11.3.1.5's OctaviHandler makes them, in its order, written out from its constructor
# (OctaviHandler.cs, octavi.joystick.json's five shifted modes), each "Button_" and this: the keys on the right of the
# modes other than FMS1 and FMS2 last, as 11.3.1.5 adds them
HANDLER = """
SHIFT_SW UNSHIFT_SW COM1_OI COM1_OD COM1_II COM1_ID COM1_TOG COM2_OI COM2_OD COM2_II COM2_ID COM2_TOG NAV1_OI
NAV1_OD NAV1_II NAV1_ID NAV1_TOG NAV2_OI NAV2_OD NAV2_II NAV2_ID NAV2_TOG FMS1_OI FMS1_OD FMS1_II FMS1_ID
FMS1_TOG FMS1_CRSR FMS1_DCT FMS1_MENU FMS1_CLR FMS1_ENT FMS1_CDI FMS1_OBS FMS1_MSG FMS1_FPL FMS1_VNAV FMS1_PROC
FMS2_OI FMS2_OD FMS2_II FMS2_ID FMS2_TOG FMS2_CRSR FMS2_DCT FMS2_MENU FMS2_CLR FMS2_ENT FMS2_CDI FMS2_OBS
FMS2_MSG FMS2_FPL FMS2_VNAV FMS2_PROC AP_OI AP_OD AP_II AP_ID AP_TOG AP_CRSR AP_AP AP_HDG AP_NAV AP_APR AP_ALT
AP_VS XPDR_OI XPDR_OD XPDR_II XPDR_ID XPDR_TOG COM1^_OI COM1^_OD COM1^_II COM1^_ID COM1^_TOG COM2^_OI COM2^_OD
COM2^_II COM2^_ID COM2^_TOG NAV1^_OI NAV1^_OD NAV1^_II NAV1^_ID NAV1^_TOG NAV2^_OI NAV2^_OD NAV2^_II NAV2^_ID
NAV2^_TOG XPDR^_OI XPDR^_OD XPDR^_II XPDR^_ID XPDR^_TOG COM1_DCT COM1_MENU COM1_CLR COM1_ENT COM2_DCT COM2_MENU
COM2_CLR COM2_ENT NAV1_DCT NAV1_MENU NAV1_CLR NAV1_ENT NAV2_DCT NAV2_MENU NAV2_CLR NAV2_ENT AP_DCT AP_MENU AP_CLR
AP_ENT XPDR_DCT XPDR_MENU XPDR_CLR XPDR_ENT COM1^_DCT COM1^_MENU COM1^_CLR COM1^_ENT COM2^_DCT COM2^_MENU COM2^_CLR
COM2^_ENT NAV1^_DCT NAV1^_MENU NAV1^_CLR NAV1^_ENT NAV2^_DCT NAV2^_MENU NAV2^_CLR NAV2^_ENT XPDR^_DCT XPDR^_MENU
XPDR^_CLR XPDR^_ENT
"""


def codes(key):
    """(button, event, code) for every code of an IFR-1 profile, as its items send them (the let-go of the held keys
    in pieces, ifr1.pieces())"""
    return [(button, event, piece) for button, entry in PROFILES[key].DEVICE.items()
            for event, code in profile.actions(entry).items()
            for piece in (ifr1.pieces(code) if button.endswith("SHIFT_SW") else [code])]


def test_the_buttons_are_mobiflights():
    assert tuple(f"Button_{name}" for name in HANDLER.split()) == ifr1.BUTTONS


def test_the_tables_name_what_there_is():
    # a key no profile, part or button has would be read by nothing: the tables by profile name profiles, those by
    # part the parts the profiles are made of, TABLE the IFR-1's buttons and the panel's
    for table in (ifr1.EXTRA, ifr1.BARO_STEPS, ifr1.AIRCRAFT):
        assert set(table) <= set(FAMILIES), table
    pieces = {f"{p.KIND}-{p.KEY}" for family in FAMILIES.values() for p in family.PIECES}
    assert {f"autopilot-{key}" for key in ifr1.AUTOPILOTS} == {p for p in pieces if p.startswith("autopilot-")}
    assert set(ifr1.FMS_UNITS) <= pieces
    buttons = set(ifr1.BUTTONS)
    for name, keys in ifr1.TABLE.items():
        for key, uses in keys.items():
            assert f"Button_{name}_{key}" in buttons, (name, key)
            for use, source in uses.items():
                panel = getattr(source, "panel", source)                    # a Times or Plus source's panel button
                if isinstance(panel, ifr1.Panel):
                    assert panel.button in ifr1.BM.DEVICE[panel.device], (name, key, use)
    assert set(ifr1.HOLDS) <= buttons and set(ifr1.SHIFT_BUTTONS) <= buttons


@FAMILY
def test_every_button_is_mapped_or_unmapped_with_a_reason(key):
    p = PROFILES[key]
    assert not set(p.DEVICE) & set(p.UNMAPPED)
    assert set(p.DEVICE) | set(p.UNMAPPED) == set(ifr1.BUTTONS)
    assert all(isinstance(r, str) and r for r in p.UNMAPPED.values())
    assert "Button_SHIFT_SW" in p.DEVICE and "Button_UNSHIFT_SW" in p.DEVICE


@FAMILY
def test_codes_are_well_formed(key):
    # as the panel's (test_mobiflight.test_codes_are_well_formed): known tokens, closed blocks, something set, no
    # "@", room in MobiFlight's 1024-byte message, and the stack as found down every way of its blocks
    for *_, code in codes(key):
        well_formed(code)
        every_path(code)
    for code in PROFILES[key].LEDS.values():         # a light's code leaves its value: stored here to be checked
        well_formed(f"{code} (>L:Out)")
        every_path(f"{code} (>L:Out)")


# the L: variables a key on the right goes down on, once (ifr1._shared() is linear in the buttons)
KEY_DOWN = frozenset(f"L:{ifr1._key_down(b)}" for b in ifr1.BUTTONS if ifr1._shared(b))


def unit_of(variable):
    """The unit a variable is read in: as the tables' (rpn.unit()), the IFR-1's own state a flag, as a key that is
    down, but its squawk digit, its AP rings' window and mode and the keys on the right's shared flags, numbers"""
    if variable == f"L:{ifr1.SQUAWK_DIGIT}":
        return "number"                                  # the IFR-1's squawk digit selected, 0 to 3
    if variable in (f"L:{ifr1.AP_WINDOW}", f"L:{ifr1.AP_MODE}", f"L:{ifr1.STANDBY_FOLLOW}"):
        return "number"                                  # the sim's time a window closes at; a mode
    if variable in KEY_DOWN or variable == "L:AvPanelIFR1_AP_CRSR":
        return "number"                                  # the button a key on the right went down on (ifr1._key_mark)
    if ifr1.STATE in variable:
        return "bool"
    return rpn.unit(variable)


@FAMILY
def test_reads_use_the_unit_of_their_kind(key):
    # as the panel's (test_mobiflight.unit()): the squawk as its digits, a course in degrees, a flag as a bool
    reads = [code for *_, code in codes(key)] + list(PROFILES[key].LEDS.values())
    for code in reads:
        for token in TOKEN.findall(code):
            read = READ.fullmatch(token)
            if read and not read[3]:
                variable = read[1].split(":")[0] if read[1] else read[2] or read[4]
                assert token.rsplit(", ", 1)[1][:-1].lower() == unit_of(variable), token


def sent_by(p, button, use):
    """What an IFR-1 button sends for one of its uses, run as MobiFlight sends its events (every variable 1): a
    detent alone or with ⇆ held, a key pressed and let go, held, or held TALK_MS; None where its entry has no event
    for it"""
    entry, state = p.DEVICE[button], {}
    if ifr1.is_ring(button) and ifr1.mode(button) == "AP":
        state[f"L:{ifr1.AP_MODE}"] = {"kap140": 0, "kfc150": 1}.get(p.AUTOPILOT, 3)
    if use == "held":            # ⇆ held (a window of SWAPPED reads 0 here: closed, so its rings are not swapped)
        state[f"L:{ifr1._var(ifr1.mode(button))}"] = 1
    if isinstance(entry, str):
        return press(state, entry, default=1)
    out = press(state, entry, default=1)
    event = {"key": "release", "tap": "release", "hold": "long" if button in p.HOLD_DELAYS else "hold",
             "long_hold": "hold", "bezel": "release"}[use]
    if event not in entry:
        return None
    out += press(state, entry, event, default=1)
    if use == "hold" and isinstance(p.USES[button][use].entry, dict) and button == "Button_AP_CRSR":
        out += press(state, entry, "long", default=1)
    return out


def bezel_press(p, button):
    """What a key's press sends after its flag for the GTN key it holds down as long as it is held (a bezel use:
    its own flag, then the key-down), "" for a key with none"""
    bezel = p.USES[button].get("bezel")
    if bezel is None or bezel.entry is None:
        return ""
    return f" 1 (>L:{ifr1._key_down(button)}_Bezel) {bezel.entry['press']}"


def bezel_events(p, button):
    """The events of a key's bezel use (its GTN key's down and up), which a press and any release send beside its
    other uses"""
    bezel = p.USES[button].get("bezel")
    return [] if bezel is None or bezel.entry is None else press({}, ifr1.tapped(bezel.entry), default=1)


@FAMILY
def test_every_use_sends_its_panel_sources_code(key):
    # a Panel source sends what the panel button sends in the profile, whole, or carries its reason; a Plus the
    # panel button's code at once, then the IFR-1's own; and the button sends each use's code, run, on its event
    family, p = FAMILIES[key], PROFILES[key]
    for button, used in p.USES.items():
        for use, u in used.items():
            if isinstance(u.source, ifr1.Panel):
                table, rest = family.DEVICE[u.source.device], family.UNMAPPED[u.source.device]
                if u.source.button in table:
                    assert u.entry == table[u.source.button] and u.reason is None, (button, use)
                else:
                    reason = ifr1.own_words(rest[u.source.button])     # not free where the button sends
                    reason = ifr1.taken(reason) if button in p.DEVICE else reason
                    assert u.entry is None and u.reason == reason, (button, use)
            elif isinstance(u.source, ifr1.Own):
                assert u.entry == u.source.code, (button, use)
            elif isinstance(u.source, ifr1.Plus):
                panel = family.DEVICE[u.source.panel.device][u.source.panel.button]
                assert u.entry == f"{ifr1.tapped(panel)} {u.source.own.code}", (button, use)
            elif isinstance(u.source, ifr1.Times):           # each event of the panel's code, so many times over
                inner = u.source.panel                       # a Panel, or the IFR-1's own (Autopilot.rings)
                panel = ifr1.tapped(inner.code if isinstance(inner, ifr1.Own) else
                                    family.DEVICE[inner.device][inner.button])
                for event in set(re.findall(r"\(>[^)]+\)", panel)):
                    assert u.entry.count(event) == u.source.count * panel.count(event), (button, use, event)
                assert re.findall(r"\(A:[^)]+\)", u.entry) == re.findall(r"\(A:[^)]+\)", panel)  # each test once
            else:
                assert u.source is None and u.entry is None, (button, use)
            if u.entry is None or button.endswith("SHIFT_SW"):
                continue
            want = press({}, ifr1.tapped(u.entry), default=1)
            if use == "hold" and button == "Button_AP_CRSR" and isinstance(u.entry, dict):
                want = press({}, u.entry, default=1) + press({}, u.entry, "release", default=1)
            if isinstance(u.entry, dict) and set(u.entry) == {"press", "release"} and use in ("key", "bezel"):
                want = press({}, u.entry, default=1) + press({}, u.entry, "release", default=1)   # a GTN key-up
            got = sent_by(p, button, use)
            if use != "bezel" and (bezel := bezel_events(p, button)):
                # a key that holds a GTN key down sends its down on press and its up on any release, beside the use
                # (a hold here is not let go: test_a_key_held_sends_its_hold_at_once_and_nothing_when_let_go)
                assert got[0] == bezel[0] and (use == "hold" or bezel[1] in got), (button, use)
                got = [e for e in got if e not in bezel]
            elif use == "bezel":
                got = [e for e in got if e in want]
            assert got == want, (button, use)


# the rows every profile takes from the panel alike: (IFR-1 button, use) -> (device, panel button)
ROWS = {
    **{(f"Button_{m}_{r}", "turn"): (d, f"{kind}_{step}_{way}") for m, d, kind in (
        ("COM1", 1, "COM"), ("COM2", 2, "COM"), ("NAV1", 1, "NAV"), ("NAV2", 2, "NAV"))
       for r, step, way in (("OI", "MHZ", "UP"), ("OD", "MHZ", "DN"), ("II", "KHZ", "UP"), ("ID", "KHZ", "DN"))},
    ("Button_COM1_TOG", "key"): (1, "COM_SWAP"), ("Button_COM1_TOG", "hold"): (1, "COM1"),
    ("Button_COM1_TOG", "long_hold"): (1, "MIC1"),
    ("Button_COM2_TOG", "key"): (2, "COM_SWAP"), ("Button_COM2_TOG", "hold"): (1, "COM2"),
    ("Button_COM2_TOG", "long_hold"): (1, "MIC2"),
    ("Button_NAV1_TOG", "key"): (1, "NAV_SWAP"), ("Button_NAV2_TOG", "key"): (2, "NAV_SWAP"),
    ("Button_COM1^_OI", "turn"): (1, "HDG_10_UP"), ("Button_COM1^_OD", "turn"): (1, "HDG_10_DN"),
    ("Button_COM1^_II", "turn"): (1, "HDG_1_UP"), ("Button_COM1^_ID", "turn"): (1, "HDG_1_DN"),
    ("Button_COM1^_TOG", "key"): (1, "HDG_SYNC"),
    ("Button_COM2^_II", "turn"): (1, "BARO_UP"), ("Button_COM2^_ID", "turn"): (1, "BARO_DN"),
    ("Button_COM2^_TOG", "key"): (1, "BARO_STD"),
    ("Button_NAV1^_OI", "turn"): (1, "CRS_10_UP"), ("Button_NAV1^_OD", "turn"): (1, "CRS_10_DN"),
    ("Button_NAV1^_II", "turn"): (1, "CRS_1_UP"), ("Button_NAV1^_ID", "turn"): (1, "CRS_1_DN"),
    ("Button_NAV1^_TOG", "key"): (1, "CRS_CTR"),
    ("Button_XPDR_OI", "held"): (1, "PANEL_LT_UP"), ("Button_XPDR_OD", "held"): (1, "PANEL_LT_DN"),
    ("Button_XPDR_II", "held"): (1, "FLOOD_LT_UP"), ("Button_XPDR_ID", "held"): (1, "FLOOD_LT_DN"),
    ("Button_XPDR^_TOG", "key"): (1, "VFR"), ("Button_XPDR^_TOG", "hold"): (1, "CABIN_LT"),
    ("Button_AP_OI", "turn"): (1, "ALT_1000_UP"), ("Button_AP_OD", "turn"): (1, "ALT_1000_DN"),
    ("Button_AP_II", "turn"): (1, "ALT_100_UP"), ("Button_AP_ID", "turn"): (1, "ALT_100_DN"),
    ("Button_AP_CRSR", "hold"): (1, "VNV"),
    ("Button_XPDR_TOG", "tap"): (1, "VFR"),
    ("Button_AP_AP", "key"): (1, "AP"), ("Button_AP_HDG", "key"): (1, "HDG"), ("Button_AP_NAV", "key"): (1, "NAV"),
    ("Button_AP_APR", "key"): (1, "APR"), ("Button_AP_APR", "hold"): (1, "BC"),
    ("Button_AP_ALT", "key"): (1, "ALT"), ("Button_AP_ALT", "hold"): (1, "ARM"),
}


def test_the_10_degree_rings_step_ten_times_and_the_g3x_course_keeps_its_10_degree_step():
    for key in FAMILIES:
        used = PROFILES[key].USES
        assert used["Button_COM1^_OI"]["turn"].source == ifr1.Times(ifr1.Panel(1, "HDG_1_UP"), 10), key
        crs = used["Button_NAV1^_OI"]["turn"].source
        assert crs == (ifr1.Panel(1, "CRS_10_UP") if key == "g3x" else ifr1.Times(ifr1.Panel(1, "CRS_1_UP"), 10)), key
    assert press({}, PROFILES["gns"].DEVICE["Button_COM1^_OD"]) == [("K:HEADING_BUG_DEC", None)] * 10


@FAMILY
def test_hdg_held_syncs_the_heading_bug_and_a_tap_engages_hdg_on_release(key):
    p, family = PROFILES[key], FAMILIES[key]
    entry, state = p.DEVICE["Button_AP_HDG"], {"AUTOPILOT HEADING LOCK DIR:1": 90, "HEADING INDICATOR:1": 270}
    assert press(state, entry, default=0) == []
    held = press(state, entry, "hold", default=0)
    assert held[0] == ("K:HEADING_BUG_SET", 270), key
    assert held[1:] == ([("K:VOR1_SET", 270)] if key == "black-square-bonanza" else []), key    # and the HSI's course
    press(state, entry, default=0)
    assert press(state, entry, "release", default=0) == run(ifr1.tapped(family.DEVICE[1]["HDG"])), key


@pytest.mark.parametrize("key", ["g1000", "g3x", "cows-da40"])
def test_the_modifier_held_in_hdg_is_lvl_on_garmins_autopilots(key):
    # ⇆ in HDG held: the panel's LVL, wings and pitch level, which engages the autopilot; its tap stays the bug's sync
    p = PROFILES[key]
    used = p.USES["Button_COM1^_TOG"]
    assert used["hold"].source == ifr1.Panel(1, "LVL") and used["key"].source != ifr1.Panel(1, "LVL")
    state = {}
    press(state, p.DEVICE["Button_COM1^_TOG"])
    assert events(press(state, p.DEVICE["Button_COM1^_TOG"], "hold")) == [
        ("K:AP_WING_LEVELER_ON", None), ("K:AP_PITCH_LEVELER_ON", None), ("K:AUTOPILOT_ON", None)]
    assert "hold" not in PROFILES["gns"].USES["Button_COM1^_TOG"]          # the KAP 140 has no LVL


def test_the_bonanzas_yaw_damper_and_bc_holds():
    device, family = BONANZA.DEVICE, FAMILIES["black-square-bonanza"]
    for button, want in (("Button_COM1^_TOG", "YD"), ("Button_FMS1_CDI", "BC")):
        state = {}
        press(state, device[button])
        assert press(state, device[button], "hold") == run(family.DEVICE[1][want]), button
        assert press(state, device[button], "release") == [], button             # nothing more when let go


def test_the_bonanzas_fms1_keys_hold_what_the_bottom_row_holds_in_their_position():
    # FMS1 is where the Bonanza is mostly flown: OBS, MSG and FPL, over HDG, NAV and APR, hold the same as those
    used, device = BONANZA.USES, BONANZA.DEVICE
    assert ifr1.FMS1_HOLDS == {"HDG": "FMS1_OBS", "NAV": "FMS1_MSG", "APR": "FMS1_FPL"}
    for ap, fms1 in ifr1.FMS1_HOLDS.items():
        assert used[f"Button_{fms1}"]["hold"].entry == used[f"Button_AP_{ap}"]["hold"].entry, fms1
        assert used[f"Button_{fms1}"]["key"].source == ifr1.Panel(1, fms1.removeprefix("FMS1_")), fms1   # taps kept
    state = {}
    press(state, device["Button_FMS1_FPL"])
    assert press(state, device["Button_FMS1_FPL"], "hold") == [("K:AUTO_THROTTLE_TO_GA", None)]
    assert press(state, device["Button_FMS1_FPL"], "release") == []
    assert "hold" not in PROFILES["gtn"].USES["Button_FMS1_FPL"] and "FMS1_VNAV" not in ifr1.FMS1_HOLDS.values()


def test_the_bonanzas_apr_held_is_the_go_around():
    entry = BONANZA.DEVICE["Button_AP_APR"]
    state = {}
    press(state, entry)
    assert press(state, entry, "hold") == [("K:AUTO_THROTTLE_TO_GA", None)]
    press(state, entry)
    assert press(state, entry, "release") == [("K:AP_APR_HOLD", None)]
    assert PROFILES["gtn"].USES["Button_AP_APR"]["hold"].source == ifr1.Panel(1, "BC")     # elsewhere still BC


@FAMILY
def test_each_row_takes_its_panel_button(key):
    used = PROFILES[key].USES
    for (button, use), (device, name) in ROWS.items():
        source = used[button][use].source
        if isinstance(source, ifr1.Own) and (button, use) in EXTRA[key]:     # the profile's own in place of it
            continue
        if (button, name) in ifr1.TENFOLD and isinstance(source, ifr1.Times):    # 10° as ten 1° steps
            source, name = source.panel, ifr1.TENFOLD[button, name]
        if isinstance(source, ifr1.Plus) and (button, use) in EXTRA[key]:     # the panel's, and the profile's own
            source = source.panel
        assert source == ifr1.Panel(device, name), (button, use)
    vs = ifr1.kap140_vs() if PROFILES[key].AUTOPILOT == "kap140" else ifr1.Panel(1, "VS")
    assert used["Button_AP_VS"]["key"].source == vs
    up, down = ifr1.AUTOPILOTS[PROFILES[key].AUTOPILOT].rings or (ifr1.Panel(1, "UP"), ifr1.Panel(1, "DN"))
    assert used["Button_AP_OI"]["held"].source == ifr1.Times(up, ifr1.AP_COARSE)
    assert used["Button_AP_OD"]["held"].source == ifr1.Times(down, ifr1.AP_COARSE)
    assert (used["Button_AP_II"]["held"].source, used["Button_AP_ID"]["held"].source) == (up, down)
    for ring, own in ifr1.NAV2_COURSE.items():
        assert used[f"Button_NAV2^_{ring}"]["key" if ring == "TOG" else "turn"].source == own
    table = profile.tables(FAMILIES[key])
    for ring, own in (("OI", ifr1.squawk_select(1)), ("OD", ifr1.squawk_select(-1)),
                      ("II", ifr1.squawk_digit(table, "UP")), ("ID", ifr1.squawk_digit(table, "DN"))):
        assert used[f"Button_XPDR_{ring}"]["turn"].source == own
    for button in ("Button_AP_TOG", "Button_XPDR_TOG", "Button_FMS1_TOG", "Button_FMS2_TOG"):
        assert used[button]["hold"].source is None, button               # a modifier has no hold
    assert used["Button_AP_CRSR"]["key"].source == ifr1.window_toggle(ifr1.part(FAMILIES[key], "autopilot"))


@FAMILY
def test_fms1_and_fms2_take_their_units_keys_and_knob(key):
    used, p = PROFILES[key].USES, PROFILES[key]
    keys = {"DCT": "DIRECT", "MENU": "MENU", "CLR": "CLR", "ENT": "ENT", "CDI": "CDI", "OBS": "OBS", "MSG": "MSG",
            "FPL": "FPL", "VNAV": "VNAV", "PROC": "PROC", "CRSR": "FMS_CRSR"}
    rings = {"OI": "FMS_OUTER_CW", "OD": "FMS_OUTER_CCW", "II": "FMS_INNER_CW", "ID": "FMS_INNER_CCW"}
    for mode, unit in zip(("FMS1", "FMS2"), p.UNITS, strict=True):
        tds = ifr1.tds_gtn(FAMILIES[key], unit)
        for ifr1_key, panel in {**keys, **rings}.items():
            use = "key" if ifr1_key in keys else "turn"
            source = used[f"Button_{mode}_{ifr1_key}"][use].source
            if (f"Button_{mode}_{ifr1_key}", use) in EXTRA[key]:          # the profile's own, over the panel's
                assert source == EXTRA[key][f"Button_{mode}_{ifr1_key}", use], (mode, ifr1_key)
                source = getattr(source, "panel", ifr1.Panel(unit, panel))
            elif tds and ifr1_key == "MENU":                              # TDS's GTN: its HOME
                assert source.code == FAMILIES[key].DEVICE[unit]["HOME"], mode
                continue
            elif tds and ifr1_key == "ENT":                               # and its volume knob's push
                continue
            elif ifr1_key == "VNAV" and key in ("g1000", "cows-da40", "g3x"):   # the GFC 700's and GFC 500's VNV
                assert source == ifr1.Panel(1, "VNV"), mode
                continue
            assert source == ifr1.Panel(unit, panel), (mode, ifr1_key)
        assert used[f"Button_{mode}_TOG"]["tap"].source == ifr1.Panel(unit, "HOME")
        shift = "S_" if unit == 2 else ""
        for ring, way in (("II", "CW"), ("ID", "CCW")):
            assert used[f"Button_{mode}_{ring}"]["held"].source == ifr1.Panel(1, f"{shift}RANGE_{way}")


@pytest.mark.parametrize(("key", "held"), [
    ("g1000", "FLC"), ("cows-da40", "FLC"), ("g3x", "FLC"), ("gns", None), ("gtn", None), ("carenado-c182t", None),
    ("black-square-bonanza", "FD")])
def test_the_modifier_in_ap_only_modifies_and_vs_held_is_flc_or_fd(key, held):
    used = PROFILES[key].USES["Button_AP_TOG"]
    assert used["tap"].source is None and used["hold"].source is None
    vs = PROFILES[key].USES["Button_AP_VS"]
    assert vs.get("hold") is None if held is None else vs["hold"].source == ifr1.Panel(1, held)
    for name in ifr1.MODIFIED:                    # let go after a hold as after a tap: its tap (but QUICK's: nothing),
        entry = PROFILES[key].DEVICE.get(f"Button_{name}_TOG")       # and it leaves its layer
        long = f"0 (>L:{ifr1._var(name)})" if name in ifr1.QUICK else entry and entry["release"]
        assert entry is None or (entry["long"] == long and entry["long"].endswith(f"0 (>L:{ifr1._var(name)})")), name


@FAMILY
def test_the_ifr1_keeps_its_state_apart_from_the_panels(key):
    # every L: variable a code sets beyond the panel codes it sends is one of the IFR-1's own (the squawk pairs
    # forget the code VFR kept, as the panel's digits do, and VFR keeps it in L:AvionicsPanel_Squawk)
    p = PROFILES[key]
    for button, entry in p.DEVICE.items():
        code = " ".join(profile.actions(entry).values())
        for u in p.USES[button].values():
            if isinstance(u.source, ifr1.Panel) and u.entry is not None:
                code = code.replace(ifr1.tapped(u.entry), "")
            elif isinstance(u.source, ifr1.Own) and u.source in EXTRA[key].values():   # the aircraft's own state
                for part in (u.entry.values() if isinstance(u.entry, dict) else (u.entry,)):
                    code = code.replace(part, "")
        for name in re.findall(r"\(>L:([A-Za-z0-9_]+)\)", code):
            # and VNV's own (parts.follow); BARO's outer ring forgets the setting STD kept, as the panel's steps do
            ok = ("AvionicsPanel_Squawk_Kept", "AvionicsPanel_Squawk", parts.KEPT_BARO, "AvionicsPanel_Standby_Baro")
            assert name.startswith(("AvPanelIFR1_", "AvPanel_VNV")) or name in ok, (button, name)


# ---------------- what the codes do ----------------
DIGIT = f"L:{ifr1.SQUAWK_DIGIT}"


@pytest.mark.parametrize(("digit", "step", "want"), [(0, 1, 1), (1, 1, 2), (2, 1, 3), (3, 1, 3), (3, -1, 2),
                                                      (1, -1, 0), (0, -1, 0)])
def test_the_xpdr_outer_ring_selects_the_digit_and_stops_at_both_ends(digit, step, want):
    # as the panel's outer ring (its docs/using/controls.md): digit 1 to 4, stopping at 1 and 4, nothing sent
    assert run(ifr1.squawk_select(step).code, {DIGIT: digit}) == [(DIGIT, want)]


@FAMILY
@pytest.mark.parametrize("way", ["UP", "DN"])
def test_the_xpdr_inner_ring_steps_the_digit_selected_as_the_panels_digits(key, way):
    p, family = PROFILES[key], FAMILIES[key]
    ring = "II" if way == "UP" else "ID"
    for digit in range(4):
        want = run(family.DEVICE[1][f"SQK_D{digit + 1}_{way}"])
        assert press({DIGIT: digit}, p.DEVICE[f"Button_XPDR_{ring}"], default=0) == want, digit
        assert want[0] == (f"K:XPNDR_{1000 // 10 ** digit}_{'INC' if way == 'UP' else 'DEC'}", None)


@FAMILY
def test_a_change_of_mode_starts_the_squawk_entry_at_digit_1_again(key):
    state = {DIGIT: 3}
    press(state, PROFILES[key].DEVICE["Button_SHIFT_SW"], default=1)        # into MODE and back: no new entry yet
    assert state[DIGIT] == 3
    press(state, PROFILES[key].DEVICE["Button_UNSHIFT_SW"], default=1)
    assert state[DIGIT] == 0


def test_crs2_turns_and_centres_nav_2():
    # 10° as ten 1° steps, which read nothing, so a fast spin loses no detent (ifr1.TENFOLD)
    def code(source):
        return ifr1.resolve(None, None, source).entry
    assert run(code(ifr1.NAV2_COURSE["OI"])) == [("K:VOR2_OBI_INC", None)] * 10
    assert run(code(ifr1.NAV2_COURSE["OD"])) == [("K:VOR2_OBI_DEC", None)] * 10
    assert run(ifr1.NAV2_COURSE["II"].code) == [("K:VOR2_OBI_INC", None)]
    assert run(ifr1.NAV2_COURSE["ID"].code) == [("K:VOR2_OBI_DEC", None)]
    assert run(ifr1.NAV2_COURSE["TOG"].code, {"NAV HAS LOCALIZER:2": 0, "NAV HAS NAV:2": 1, "NAV RADIAL:2": 90}) \
        == [("K:VOR2_SET", 270)]


def press(state, entry, event="press", default=None):
    """Runs an entry's code of this event ("press", "release", "long", "hold"; a code alone is a press) with the L:
    variables of state, which it updates: what it sent besides them (default: as rpn.run()'s)"""
    code = entry if isinstance(entry, str) else entry.get(event)
    if code is None:
        return []
    unset = {f"L:{name}": 0 for name in re.findall(r"\(L:(AvPanelIFR1_\w+), (?:Bool|Number)\)", code)}   # 0
    unset[f"L:{parts.VNV_ACTIVE}"] = 0
    out = run(code, {**unset, **state}, default=default)
    for name, value in out:
        if name.startswith("L:"):
            state[name] = value
    return [o for o in out if not o[0].startswith("L:AvPanelIFR1_")]


DA40 = PROFILES["cows-da40"].DEVICE
FD = "AUTOPILOT FLIGHT DIRECTOR ACTIVE"
NOW = "E:SIMULATION TIME"
FLC, LVL = FAMILIES["cows-da40"].DEVICE[1]["FLC"], FAMILIES["cows-da40"].DEVICE[1]["LVL"]


def test_a_tap_of_the_modifier_sends_its_tap():
    state = {"L:AvionicsPanel_G1000_Engine": 0}
    assert press(state, DA40["Button_AP_TOG"]) == []
    assert press(state, DA40["Button_AP_TOG"], "release") == []                 # AP's ⇆ has no tap
    assert state["L:AvPanelIFR1_AP"] == 0
    assert press(state, DA40["Button_FMS1_TOG"]) == []
    assert press(state, DA40["Button_FMS1_TOG"], "release") == [                # HOME: the MFD's engine page
        ("H:AS1000_MFD_SOFTKEYS_1", None), ("L:AvionicsPanel_G1000_Engine", 1)]


@pytest.mark.parametrize("name", [m for m in ifr1.MODIFIED if m != "AP"])    # AP's ⇆ has no tap
def test_a_modifier_held_without_a_turn_sends_its_tap(name):
    # ⇆ held HOLD_MS or longer and let go without a detent: its tap all the same, as a slow HOME; but XPDR's
    # (QUICK), whose tap squawks VFR, sends nothing then, so a press of the dimmers given up leaves the code
    state = {"TRANSPONDER CODE:1": 1234, "L:AvionicsPanel_Squawk_Kept": 0, "L:AvionicsPanel_G1000_Engine": 0,
             NOW: 50, "E:ABSOLUTE TIME": 1_000_050}
    press(state, DA40[f"Button_{name}_TOG"])
    tapped = press(dict(state), DA40[f"Button_{name}_TOG"], "release")
    assert tapped and press(state, DA40[f"Button_{name}_TOG"], "long") == ([] if name in ifr1.QUICK else tapped)
    assert state[f"L:AvPanelIFR1_{name}"] == 0


def panel_sends(key, button, state):
    """What the panel's button of device 1 sends in the profile with these variables"""
    return run(ifr1.tapped(FAMILIES[key].DEVICE[1][button]), state)


def test_a_ring_turned_with_the_modifier_held_sends_its_held_code_and_the_modifier_nothing():
    # with the window closed the rings set the altitude, with ⇆ held the reference of the mode (here FLC's speed, as
    # UP and DN)
    state = {"AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1, FD: 0, NOW: 1000}
    state[f"L:{ifr1.AP_MODE}"] = 2
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_ALT_VAR_INC", 1000)]
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_SPD_VAR_INC", None)]       # clockwise speeds FLC up
    assert press(state, DA40["Button_AP_TOG"], "release") == []
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


def watch(state, key):
    """The AP Master light's watch of the AP rings' window run once, as MobiFlight runs its code over and over"""
    assert press(state, ifr1.window_watch(ifr1.part(FAMILIES[key], "autopilot"))) == []


VS_ENGAGED = {"AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT MASTER": 1, FD: 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 0,
              "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0, NOW: 1000}
IN_ALT = {"AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT ALTITUDE LOCK": 1}


def test_after_vs_or_flc_engages_the_ap_rings_set_the_reference_for_a_while():
    # VS engaged, as the AP Master light sees it: the rings set the rate at once, as the UP and DN keys do, the outer
    # ring 500 ft/min a detent, the inner 100, and ⇆ held the altitude to level off at; each detent of the rate keeps
    # the window open 5 s more, and after it the rings set the altitude again
    state = dict(VS_ENGAGED)
    watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_VS_VAR_INC", None)] * 5
    state[NOW] = 1004
    assert press(state, DA40["Button_AP_ID"]) == [("K:AP_VS_VAR_DEC", None)]          # open until 1009
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_ALT_VAR_INC", 1000)]
    for state[NOW] in (1008, 1012, 1016):                       # ⇆ held through the 5 s: on the altitude still
        assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    assert press(state, DA40["Button_AP_TOG"], "release") == []
    press(state, DA40["Button_AP_TOG"])                          # ⇆ held through the 5 s before any detent
    for state[NOW] in (1018, 1022, 1026):
        watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    press(state, DA40["Button_AP_TOG"], "release")
    state[NOW] = 1030
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_VS_VAR_INC", None)]          # open until 1035
    state[NOW] = 1035.5
    watch(state, "cows-da40")                                    # still VS: the watch opens nothing again
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_VS_VAR_INC", None)]          # ⇆ held: the rate still
    press(state, DA40["Button_AP_TOG"], "release")
    # FLC after VS opens it again, for the speed now (clockwise faster, unlike the panel's UP, nose up); the mode's
    # end closes it at once
    state.update({"AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1})
    watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_ID"]) == [("K:AP_SPD_VAR_DEC", None)]
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_SPD_VAR_INC", None)] * 5
    assert panel_sends("cows-da40", "UP", state) == [("K:AP_SPD_VAR_DEC", None)]
    state.update({"AUTOPILOT FLIGHT LEVEL CHANGE": 0, "AUTOPILOT ALTITUDE LOCK": 1})
    watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    for key in ("black-square-bonanza", "carenado-c182t"):           # the KAS 297B's rate, the KAP 140's UP
        state = dict(VS_ENGAGED)
        if key == "carenado-c182t":     # the KAP 140's VS from ALT hold, as engaging it enters VS itself
            state[f"L:{ifr1.AP_MODE}"] = -1
        watch(state, key)
        rings = PROFILES[key].DEVICE
        assert press(dict(state), rings["Button_AP_II"]) == panel_sends(key, "UP", state)
        assert press({**state, NOW: 1006}, rings["Button_AP_II"]) == panel_sends(key, "ALT_100_UP", {})


@pytest.mark.parametrize("key", ["black-square-bonanza", "carenado-c182t", "cows-da40"])
def test_a_vs_flag_with_neither_the_autopilot_nor_the_flight_director_opens_no_window(key):
    # with both off, a VS flag left on opens nothing; VS on the flight director alone (the KFC 150's VS ENG with the
    # autopilot off) opens it, so engaging the autopilot after it changes nothing. The KAP 140 has no flight
    # director: the sim's FD flag (the C182T's G1000's) opens nothing there
    off = {**VS_ENGAGED, "AUTOPILOT MASTER": 0}
    state = dict(off)
    watch(state, key)
    assert press(state, PROFILES[key].DEVICE["Button_AP_II"]) == panel_sends(key, "ALT_100_UP", {})
    state = {**off, FD: 1}
    watch(state, key)
    want = "ALT_100_UP" if key == "carenado-c182t" else "UP"
    assert press(dict(state), PROFILES[key].DEVICE["Button_AP_II"]) == panel_sends(
        key, want, state if want == "UP" else {})


@pytest.mark.parametrize("key", ["cows-da40", "g3x"])
def test_the_garmin_window_opens_on_vs_or_flc_engaged_only(key):
    # the GFC 700 and GFC 500 alike: the autopilot or the flight director engaged in ALT hold, pitch or level opens
    # nothing; VS or FLC with either engaged opens it
    level = {**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0}
    for engaged in ({"AUTOPILOT MASTER": 1, FD: 0}, {"AUTOPILOT MASTER": 0, FD: 1}):
        for lock in (0, 1):
            state = {**level, **engaged, "AUTOPILOT ALTITUDE LOCK": lock}
            watch(state, key)
            assert not state.get("L:AvPanelIFR1_APWindow"), (engaged, lock)
        for mode in ("AUTOPILOT VERTICAL HOLD", "AUTOPILOT FLIGHT LEVEL CHANGE"):
            state = {**level, **engaged, mode: 1}
            watch(state, key)
            assert state.get("L:AvPanelIFR1_APWindow"), (engaged, mode)
    state = {**level, "AUTOPILOT MASTER": 0, FD: 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1}
    watch(state, key)
    assert not state.get("L:AvPanelIFR1_APWindow")                     # FLC flag with neither engaged


def tap(state, key, button="Button_AP_CRSR"):
    """A tap of the AP knob's push before the AP Master light's next run"""
    entry = PROFILES[key].DEVICE[button]
    press(state, entry)
    return press(state, entry, "release")


@pytest.mark.parametrize("key", ["cows-da40", "carenado-c182t", "black-square-bonanza"])
def test_the_ap_knob_push_opens_and_closes_the_window_in_vs(key):
    # in VS long after it engaged (the window closed): a tap of the push opens it, another closes it, each sending
    # no events. A turn must use the same layer before and after the next AP Master poll.
    state = dict(VS_ENGAGED)
    watch(state, key)
    state[NOW] = 1010
    rings = PROFILES[key].DEVICE
    altitude, rate = panel_sends(key, "ALT_100_UP", {}), panel_sends(key, "UP", state)
    assert press(dict(state), rings["Button_AP_II"]) == altitude
    for want in (rate, altitude):
        assert tap(state, key) == []
        assert press(dict(state), rings["Button_AP_II"]) == want
        watch(state, key)
        assert press(dict(state), rings["Button_AP_II"]) == want


@FAMILY
def test_two_taps_before_a_poll_cancel_even_when_vs_has_just_engaged(key):
    state = dict(VS_ENGAGED)
    tap(state, key)
    assert state[f"L:{ifr1.AP_WINDOW}"] == state[NOW] + ifr1.WINDOW_S
    tap(state, key)
    watch(state, key)
    assert state[f"L:{ifr1.AP_WINDOW}"] == 0


def test_tapping_at_the_exact_end_of_the_window_opens_it_again():
    state = dict(VS_ENGAGED)
    watch(state, "cows-da40")
    state[NOW] = state[f"L:{ifr1.AP_WINDOW}"]
    assert tap(state, "cows-da40") == []
    assert state[f"L:{ifr1.AP_WINDOW}"] == state[NOW] + ifr1.WINDOW_S


def test_the_ap_knob_push_opens_nothing_out_of_vs_and_flc():
    # in ALT hold or with the autopilot off the rings stay on the altitude: the panel's UP and DN would step nothing
    # there on the GFC 700, and every detent would keep the window open
    for flags in ({"AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT ALTITUDE LOCK": 1}, {"AUTOPILOT MASTER": 0}):
        state = {**VS_ENGAGED, **flags}
        watch(state, "cows-da40")
        tap(state, "cows-da40")
        assert state[f"L:{ifr1.AP_WINDOW}"] == 0
        assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


def test_a_turn_with_the_ap_knobs_push_down_lets_go_of_it():
    # a detent with the push down: neither its tap nor VNV (its hold) comes with a turn; a change of mode between its
    # press and release toggles nothing either
    push = DA40["Button_AP_CRSR"]
    for between in (DA40["Button_AP_OI"], DA40["Button_UNSHIFT_SW"]):
        state = {**VS_ENGAGED, f"L:{ifr1.AP_MODE}": 1}
        press(state, push)
        press(state, between)
        assert press(state, push, "hold") == [] and press(state, push, "release") == []
        assert state.get(f"L:{ifr1.AP_WINDOW}", 0) == 0
    state = {}
    press(state, push)
    assert press(state, push, "hold") == [("H:AS1000_VNAV_TOGGLE", None)]


def test_a_window_left_from_an_earlier_flight_closes():
    # a flight reloaded starts the sim's clock again: a window that ends more than 5 s ahead is closed by the watch,
    # though the mode has not changed
    state = {**VS_ENGAGED, NOW: 3600}
    watch(state, "cows-da40")
    assert state[f"L:{ifr1.AP_WINDOW}"] == 3605
    state[f"L:{ifr1.AP_WINDOW}"] = 3605.000001                 # the sim's time + 5 − the same time, rounded up
    watch(state, "cows-da40")
    assert state[f"L:{ifr1.AP_WINDOW}"] == 3605.000001
    state[NOW] = 12
    assert press(dict(state), DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]   # before the watch's next run
    watch(state, "cows-da40")
    assert state[f"L:{ifr1.AP_WINDOW}"] == 0
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


@pytest.mark.parametrize(("ahead", "kept"), [(ifr1.WINDOW_S + 1, True), (ifr1.WINDOW_S + 1.01, False)])
def test_a_window_closes_only_past_a_second_over_its_length(ahead, kept):
    # the cutoff of window_watch(): a window that ends WINDOW_S + 1 s ahead is one the sim's rounding left so; just
    # past it, one from an earlier flight
    state = {**VS_ENGAGED, f"L:{ifr1.AP_MODE}": 1, f"L:{ifr1.AP_WINDOW}": 1000 + ahead}
    watch(state, "cows-da40")
    assert state[f"L:{ifr1.AP_WINDOW}"] == (1000 + ahead if kept else 0)


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_engaging_the_kap_140_opens_no_window_but_vs_from_alt_does(key):
    # Engaging the KAP 140 leaves the rings on altitude. A subsequent transition to VS from ALT or
    # glideslope swaps them, even if the change came from the cockpit.
    off = {**VS_ENGAGED, "AUTOPILOT MASTER": 0, "AUTOPILOT VERTICAL HOLD": 0}
    state = dict(off)
    watch(state, key)
    assert state.get(f"L:{ifr1.AP_MODE}", 0) == 0
    state.update(VS_ENGAGED)
    watch(state, key)
    assert state[f"L:{ifr1.AP_MODE}"] == 1 and state[f"L:{ifr1.AP_WINDOW}"] == 0
    for held in ({"AUTOPILOT ALTITUDE LOCK": 1}, {"AUTOPILOT GLIDESLOPE ACTIVE": 1}):
        state.update({**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0, **held})
        watch(state, key)
        assert state[f"L:{ifr1.AP_MODE}"] == -1 and state[f"L:{ifr1.AP_WINDOW}"] == 0
        state.update(VS_ENGAGED)
        watch(state, key)
        assert state[f"L:{ifr1.AP_WINDOW}"] == 1000 + ifr1.WINDOW_S
        state[f"L:{ifr1.AP_WINDOW}"] = 0
    # a frame between two modes, neither flag on, keeps the mode seen: VS after it is no change
    state.update({**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0})
    watch(state, key)
    assert state[f"L:{ifr1.AP_MODE}"] == 1
    assert "with the autopilot already on, a VS press" in ifr1.window_text(PROFILES[key].AUTOPILOT)


def test_each_autopilot_names_its_speed_mode():
    # the G3X's GFC 500 calls it IAS, the GFC 700 FLC; the KAP 140 and KFC 150 have none
    assert {name: ap.speed for name, ap in ifr1.AUTOPILOTS.items()} == {
        "gfc700": "FLC", "gfc500": "IAS", "kfc150": None, "kap140": None}
    assert "after VS or IAS engages" in ifr1.window_text("gfc500")
    assert "after VS or FLC engages" in ifr1.window_text("gfc700")
    assert "after VS engages or" in ifr1.window_text("kfc150")
    assert PROFILES["g3x"].AUTOPILOT == "gfc500" and PROFILES["cows-da40"].AUTOPILOT == "gfc700"


@FAMILY
def test_the_ap_master_lights_code_shows_its_flag_whatever_the_window_does(key):
    # the watch ahead of the read leaves only the light's value, 0 or 1, on every way: ⇆ held, a change of
    # mode, a clock gone back
    code = PROFILES[key].LEDS["AP Master"]
    for master, vs, flc, alt, held, mode, window in itertools.product(
            (0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (-1, 0, 1, 2), (0, 1003, 9000)):
        sim = {"AUTOPILOT MASTER": master, "AUTOPILOT VERTICAL HOLD": vs, "AUTOPILOT FLIGHT LEVEL CHANGE": flc, FD: 0,
               "AUTOPILOT ALTITUDE LOCK": alt, "AUTOPILOT GLIDESLOPE ACTIVE": 0, NOW: 1000,
               f"L:{ifr1._var('AP')}": held, f"L:{ifr1.AP_MODE}": mode, f"L:{ifr1.AP_WINDOW}": window}
        out = run(f"{code} (>L:Shown)", sim)
        assert [v for name, v in out if name == "L:Shown"] in ([master], [bool(master)]), sim
        assert all(name.startswith(("L:Shown", f"L:{ifr1.STATE}")) for name, _ in out), out


def test_the_ap_outer_ring_with_the_modifier_held_steps_the_reference_five_times():
    # the mode's test once, each event five times: 5 kt in FLC (counter-clockwise slows it), the C182T's KAP 140's DN
    # five times (its input event, aircraft.C182T_AUTOPILOT), the GNS's KAP 140's five times, each press of the newer
    # KAP 140 let go before the next (parts.kap140_key())
    state = {"AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1, FD: 0, NOW: 1000}
    state[f"L:{ifr1.AP_MODE}"] = 2
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_OD"]) == [("K:AP_SPD_VAR_DEC", None)] * 5
    for key, want in (("carenado-c182t", [("B:AS1000_PFD_1_VS_DN_Push", None)]),
                      ("gns", [("H:KAP140_DN_PRESS", None), ("H:KAP140_Push_DN", None),
                               ("H:KAP140_DN_RELEASE", None)])):
        device = PROFILES[key].DEVICE
        state = dict(VS_ENGAGED)
        press(state, device["Button_AP_TOG"])
        assert press(state, device["Button_AP_OD"]) == want * 5, key


def test_only_a_code_of_events_repeats():
    assert ifr1.repeated("(A:X, Bool) if{ 100 (>K:A) } els{ (>H:B) }", 2) == (
        "(A:X, Bool) if{ 100 (>K:A) 100 (>K:A) } els{ (>H:B) (>H:B) }")
    assert ifr1.repeated("(>H:A_Push) 1 (>K:B)", 2) == "(>H:A_Push) 1 (>K:B) (>H:A_Push) 1 (>K:B)"   # in order
    assert ifr1.repeated("100  (>K:A)", 2) == "100 (>K:A) 100 (>K:A)"                      # spacing kept apart
    assert ifr1.repeated("1 (>B:A_Inc) (>B:B_Toggle)", 2) == "1 (>B:A_Inc) (>B:B_Toggle) 1 (>B:A_Inc) (>B:B_Toggle)"
    for code in ("1 (>L:X)", "(A:X, Number) 1 + (>K:A)", "(L:X, Number) (>K:A)", "(A:X, Number) (>K:A)",
                 "0 1 (>K:2:A)", "(A:X, Bool) if{ 5 } els{ 6 } (>K:A)", "(A:X, Number) (A:Y, Bool) if{ (>K:A) }",
                 "(A:X, Number) 5 (>K:A) (>K:B)", "1 (>H:A)"):
        with pytest.raises(ValueError, match="cannot repeat"):
            ifr1.repeated(code, 2)


def test_a_change_of_mode_lets_go_of_every_modifier():
    for name in ifr1.MODIFIED:
        state = {}
        press(state, DA40[f"Button_{name}_TOG"])
        assert state[f"L:AvPanelIFR1_{name}"] == 1
        press(state, DA40["Button_UNSHIFT_SW"])
        assert state[f"L:AvPanelIFR1_{name}"] == 0


@pytest.mark.parametrize("pressed", ["FMS1", "FMS2", "AP", "XPDR"])
@pytest.mark.parametrize("released", ["FMS1", "FMS2", "AP", "XPDR"])
@pytest.mark.parametrize("event", ["release", "long"])
def test_a_modifier_let_go_after_a_change_of_mode_sends_nothing(pressed, released, event):
    # MobiFlight delivers the release to the mode the user changed to, after Button_UNSHIFT_SW
    state = {"TRANSPONDER CODE:1": 7000}
    press(state, DA40[f"Button_{pressed}_TOG"])
    press(state, DA40["Button_UNSHIFT_SW"])
    assert press(state, DA40[f"Button_{released}_TOG"], event) == []


@pytest.mark.parametrize("button", ["AP_APR", "AP_ALT", "AP_CRSR", "COM1_TOG", "COM2_TOG", "FMS1_CLR", "FMS2_PROC"])
def test_a_key_with_a_hold_let_go_or_held_after_a_change_of_mode_sends_nothing(button):
    entry = DA40[f"Button_{button}"]
    for event in ("release", "long", "hold"):
        if event not in entry:
            continue
        state = {**VS_ENGAGED, "COM RECEIVE EX1:1": 0, "COM RECEIVE EX1:2": 0, "COM TRANSMIT:1": 0,
                 "COM TRANSMIT:2": 0}
        push = f"L:{ifr1.AP_WINDOW}"                   # the AP knob toggles the window
        press(state, entry)
        press(state, DA40["Button_UNSHIFT_SW"])
        assert not (press(state, entry, event) or state.pop(push, 0)), event
        press(state, entry)                                              # pressed and let go in one mode: it sends
        assert press(state, entry, event) or state.pop(push, 0), event


@FAMILY
def test_a_key_held_sends_its_hold_at_once_and_nothing_when_let_go(key):
    # every key with a hold but ⇆ of COM1 and COM2: onHold, then nothing on the release that follows
    p = PROFILES[key]
    for button, entry in p.DEVICE.items():
        if not isinstance(entry, dict) or "hold" not in entry or button in p.HOLD_DELAYS:
            continue
        if button == "Button_AP_CRSR" and isinstance(p.USES[button]["hold"].entry, dict):
            continue
        state, down = {}, f"L:{ifr1._key_down(button)}"
        press(state, entry)
        press(state, entry, "hold", default=1)
        let_go = bezel_events(PROFILES[key], button)[1:]          # a GTN key held down with it: its key-up alone
        assert state[down] == 0
        for release in ("release", "long"):
            assert press(dict(state), entry, release, default=1) == let_go, button


@pytest.mark.parametrize("com", [1, 2])
def test_com_tap_and_two_holds_send_only_one_action(com):
    device = PROFILES["black-square-bonanza"].DEVICE
    entry = device[f"Button_COM{com}_TOG"]
    state = {f"COM RECEIVE EX1:{com}": 1, f"COM TRANSMIT:{com}": 0}
    assert press(state, entry) == []
    assert press(state, entry, "release") == [(f"K:COM{com}_RADIO_SWAP", None)]
    assert press(state, entry) == []
    assert press(state, entry, "long") == [(f"K:COM{com}_RECEIVE_SELECT", 0)]
    assert press(state, entry) == []
    assert press(state, entry, "hold") == [
        ("K:PILOT_TRANSMITTER_SET", com - 1),
        ("K:COPILOT_TRANSMITTER_SET", com - 1),
        (f"K:COM{com}_RECEIVE_SELECT", 1),
        ("L:var_PilotTransmitSelector", com - 1),
    ]
    assert press(state, entry, "long") == []
    press(state, entry)
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, entry, "hold") == []
    assert press(state, entry, "long") == []


@FAMILY
def test_com_release_dispatch_at_both_thresholds_with_or_without_the_timer(key):
    p = PROFILES[key]
    items = ifr1.project(p)["ConfigFiles"][0]["ConfigItems"]
    for name in ("Button_COM1_TOG", "Button_COM2_TOG"):
        bindings = [i["button"] for i in items if i["Device"]["Name"] == name]
        assert len(bindings) == 2
        for ms, want in ((699, "release"), (700, "long"), (1999, "long"), (2000, "hold"), (2001, "hold")):
            for timer in (False, True):
                state, sent = {}, []
                for phase in ("onPress", "onHold", "onRelease"):
                    for binding in bindings:
                        if phase == "onHold" and (not timer or ms < binding["HoldDelay"]):
                            continue
                        action = ("onLongRelease" if phase == "onRelease" and "onLongRelease" in binding and
                                  ms > binding["LongReleaseDelay"] else phase)
                        if action in binding:
                            sent += press(state, binding[action]["Command"], default=0)
                expected = {}
                press(expected, p.DEVICE[name])
                assert sent == press(expected, p.DEVICE[name], want, default=0), (name, ms, timer)


@pytest.mark.parametrize("com", [1, 2])
def test_the_longer_com_hold_sends_nothing_once_shifted(com):
    # the knob push into HDG or BARO with ⇆ still down: MobiFlight sends Button_SHIFT_SW, and its hold to the COM
    # button all the same; the release reaches the shifted ⇆
    device = PROFILES["cows-da40"].DEVICE
    state = {}
    press(state, device[f"Button_COM{com}_TOG"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device[f"Button_COM{com}_TOG"], "hold") == []


@FAMILY
def test_entering_shift_lets_go_of_the_toggle_of_the_modes_with_a_shift_only(key):
    p = PROFILES[key]
    shift, unshift = p.DEVICE["Button_SHIFT_SW"], p.DEVICE["Button_UNSHIFT_SW"]
    flags = re.findall(r"\(>L:(\w+)\)", shift)
    assert set(flags) < set(re.findall(r"\(>L:(\w+)\)", unshift))   # each also let go of on a change of mode
    assert "AvPanelIFR1_COM1_TOG" in flags and "AvPanelIFR1_COM2_TOG" in flags
    for flag in flags:                  # a key of a mode with a shift, not of its shifted mode (BARO's, CRS2's)
        name = flag.removeprefix("AvPanelIFR1_")
        assert "_Shifted" not in name and name.split("_")[0] in ifr1.SHIFTED, flag


def test_entering_shift_lets_go_of_xpdrs_modifier():
    # ⇆ pressed in XPDR, the knob pushed (SHIFT_SW), ⇆ let go in MODE: XPDR's rings no longer dim, and MODE's ⇆
    # sends nothing it did not go down on
    device = DA40
    state = {"TRANSPONDER CODE:1": 7000, "TRANSPONDER STATE:1": 4}
    press(state, device["Button_XPDR_TOG"])
    assert state[f"L:{ifr1._var('XPDR')}"] == 1
    press(state, device["Button_SHIFT_SW"])
    assert state[f"L:{ifr1._var('XPDR')}"] == 0
    for event in ("release", "long"):
        assert press(dict(state), device["Button_XPDR^_TOG"], event) == []
    assert press(state, device["Button_XPDR_TOG"], "release") == []


def test_bonanza_baro_steps_and_restores_both_altimeters():
    device = PROFILES["black-square-bonanza"].DEVICE
    state = {"KOHLSMAN SETTING MB:1": 1000, "L:AvionicsPanel_Baro": 0, NOW: 50, "E:ABSOLUTE TIME": 1_000_050}
    for ring, expected in (("OI", 16054), ("II", 16005), ("OD", 15946), ("ID", 15995)):     # the outer ring ×10
        assert press(state, device[f"Button_COM2^_{ring}"]) == [
            ("K:KOHLSMAN_SET", expected), ("K:KOHLSMAN_SET", (expected, 2)), ("L:AvionicsPanel_Baro", 0),
        ]
    std = device["Button_COM2^_TOG"]               # STD keeps the setting where the panel's STD does
    press(state, std)
    assert press(state, std, "release") == [
        ("L:AvionicsPanel_Baro", 1000), ("L:AvionicsPanel_Baro_KeptAt", 1_000_050), ("K:BAROMETRIC_STD_PRESSURE", 1),
        ("K:BAROMETRIC_STD_PRESSURE", 2),
    ]
    state["KOHLSMAN SETTING MB:1"] = 1013.21       # 29.92 inHg
    press(state, std)
    assert press(state, std, "release") == [
        ("K:KOHLSMAN_SET", 16000), ("K:KOHLSMAN_SET", (16000, 2)), ("L:AvionicsPanel_Baro", 0),
    ]
    press(state, std)                              # on STD with nothing kept: both to STD, as one may not be
    assert press(state, std, "release") == [("K:BAROMETRIC_STD_PRESSURE", 1), ("K:BAROMETRIC_STD_PRESSURE", 2)]


@FAMILY
def test_the_baro_outer_ring_steps_ten_times_the_inner(key):
    # ten of the inner ring's steps in one detent, wherever the inner ring steps (BARO_UP and BARO_DN): the events ten
    # times, or one code that sets ten steps on (the Bonanza's, which reads the setting), the DA40's standby aside
    p = PROFILES[key]
    sim = {"KOHLSMAN SETTING MB:1": 1013.25, "KOHLSMAN SETTING MB:2": 1013.25, "KOHLSMAN SETTING HG:1": 29.92,
           "L:KOHLSMAN SETTING HG:2": 29.92}
    for outer, inner in (("OI", "II"), ("OD", "ID")):
        coarse, fine = (press(dict(sim), p.DEVICE[f"Button_COM2^_{ring}"], default=1) for ring in (outer, inner))
        assert len(p.DEVICE[f"Button_COM2^_{outer}"].encode()) < 1000
        if key in ifr1.BARO_STEPS:
            continue                                     # below
        events_of = [e for e in coarse if not e[0].startswith("L:")]
        assert events_of == [e for e in fine if not e[0].startswith("L:")] * 10, (key, outer)
    assert ifr1.baro_coarse("g1000", {1: {}}, "UP") == ifr1.Panel(1, "BARO_UP")      # unmapped: the panel's reason


class NXi:
    """The DA40's PFD as the tests take the G1000 NXi to set its altimeter: a BARO_INC or _DEC 1 hPa or 0.01 inHg on,
    by the unit it shows, its setting KOHLSMAN_SET's sixteenths of an hPa; on STD (1013.25 hPa) the first step leaves
    it for the setting before (left)"""

    def __init__(self, hpa, setting, left=None):
        self.hpa, self.std, self.left = hpa, setting is None, left
        self.mb = 1013.25 if self.std else setting * (1 if hpa else 33.8639)

    def take(self, sent, sim):
        """the PFD's events of a code, then its setting in the sim's variables"""
        for name, _ in sent:
            if name.startswith("H:AS1000_PFD_BARO_"):
                if self.std:
                    self.mb, self.std = self.left, False
                step = 1 if name.endswith("_INC") else -1
                self.mb = self.mb + step if self.hpa else round((self.mb / 33.8639 + step / 100) * 33.8639 * 16) / 16
        sim.update({"KOHLSMAN SETTING MB:1": self.mb, "KOHLSMAN SETTING HG:1": self.mb / 33.8639})


@pytest.mark.parametrize(("hpa", "setting", "left"), [
    (True, None, 1013.0), (False, None, 1013.21), (True, 1013.7, None), (False, 29.92, None), (True, 1013.25, None),
    (True, 987.0, None), (False, 30.12, None)])
def test_the_da40s_standby_follows_the_pfd_after_the_outer_ring(hpa, setting, left):
    # ten steps of the PFD's on the outer ring, the standby set to the PFD's setting (to 0.01 inHg) for 2 s after it,
    # frame by frame, by the AP HDG light's code, in either unit, from STD too; the inner ring steps it as the panel's
    # step does, which trails the PFD in hPa by up to 0.025 inHg (aircraft.py)
    da40, light = PROFILES["cows-da40"].DEVICE, f"{PROFILES['cows-da40'].LEDS['AP HDG']} (>L:Shown)"
    nxi, now = NXi(hpa, setting, left), 1000.0
    sim = {"E:SIMULATION TIME": now, "E:ABSOLUTE TIME": 5e10, "AUTOPILOT HEADING LOCK": 0,
           "L:KOHLSMAN SETTING HG:2": 29.92 if setting is None else round(nxi.mb / 33.8639, 2)}
    nxi.take([], sim)

    def frames(seconds):
        for _ in range(round(seconds / 0.05)):
            sim["E:SIMULATION TIME"] += 0.05
            sent = press(sim, light, default=0)
            assert {n for n, _ in sent} <= {"L:KOHLSMAN SETTING HG:2", "L:Shown"} and ("L:Shown", 0) in sent
    for rings in (["OI"], ["OD", "OD"], ["OI", "II", "ID", "OI"], ["II"], ["OD", "ID"]):
        for ring in rings:
            sent = press(sim, da40[f"Button_COM2^_{ring}"], default=0)
            nxi.take(sent, sim)                       # the NXi sets its setting after the code has run
            frames(0.2)
        frames(ifr1.STANDBY_FOLLOW_S)
        standby, pfd = sim["L:KOHLSMAN SETTING HG:2"], sim["KOHLSMAN SETTING HG:1"]
        if any(r.startswith("O") for r in rings[-2:]):              # an outer detent within the 2 s
            assert standby == pytest.approx(round(pfd, 2)), rings       # the PFD's setting, to 0.01 inHg
        else:
            assert abs(standby - pfd) <= 0.026 if hpa else standby == pytest.approx(round(pfd, 2)), rings
    assert sim[f"L:{ifr1.STANDBY_FOLLOW}"] < sim["E:SIMULATION TIME"]           # no longer following
    # the inner ring's step is the panel's, and the outer ring sets the standby nothing itself
    for way in ("UP", "DN"):
        assert da40[f"Button_COM2^_{'II' if way == 'UP' else 'ID'}"] == FAMILIES["cows-da40"].DEVICE[1][f"BARO_{way}"]
    assert "KOHLSMAN SETTING HG:2" not in da40["Button_COM2^_OI"]


def test_the_standby_follows_only_while_its_time_runs():
    # before the window's end, the PFD's setting to the standby; after it, or with one more than a second longer
    # than its length ahead (a flight reloaded), nothing, the latter cleared
    code = ifr1.standby_follow()
    sim = {"E:SIMULATION TIME": 100, "KOHLSMAN SETTING HG:1": 30.123, "L:KOHLSMAN SETTING HG:2": 29.92}
    for until, sent in ((101, [("L:KOHLSMAN SETTING HG:2", pytest.approx(30.12))]), (100, []), (0, []),
                        (100 + ifr1.STANDBY_FOLLOW_S + 1, [("L:KOHLSMAN SETTING HG:2", pytest.approx(30.12))]),
                        (100 + ifr1.STANDBY_FOLLOW_S + 1.01, [(f"L:{ifr1.STANDBY_FOLLOW}", 0)])):
        assert run(code, {**sim, f"L:{ifr1.STANDBY_FOLLOW}": until}) == sent, until
    every_path(code)
    assert ifr1.light_name(PROFILES["cows-da40"], "AP HDG").endswith("; standby altimeter follows the PFD")


def test_the_c182ts_light_keeps_its_displays_full():
    # MobiFlight runs a light's code over and over: the avionics dimmer, which dims the G1000's displays, set full
    # where it is not, the light still showing NAV
    code = PROFILES["carenado-c182t"].LEDS[ifr1.DISPLAYS_FULL["carenado-c182t"]]
    for was, sent in ((0, [("B:LIGHTING_POTENTIOMETER_4_Set", 100)]), (55, [("B:LIGHTING_POTENTIOMETER_4_Set", 100)]),
                      (100, [])):
        for nav in (0, 1):
            state = {"B:LIGHTING_POTENTIOMETER_4": was, "AUTOPILOT MASTER": 1, "AUTOPILOT NAV1 LOCK": nav}
            assert run(f"{code} (>L:Out)", state) == [*sent, ("L:Out", nav)], (was, nav)
    every_path(f"{code} (>L:Out)")
    assert ifr1.light_name(PROFILES["carenado-c182t"], "AP NAV").endswith("; G1000 displays kept full")


def test_the_fms_ring_with_the_modifier_held_sets_the_units_map_range():
    state = {}
    press(state, DA40["Button_FMS1_TOG"])
    assert press(state, DA40["Button_FMS1_II"]) == [("H:AS1000_PFD_RANGE_INC", None)]
    assert press(state, DA40["Button_FMS1_TOG"], "release") == []
    assert press(state, DA40["Button_FMS1_II"]) == [("H:AS1000_PFD_FMS_Upper_INC", None)]


@pytest.mark.parametrize(("state", "alt", "standby"), [
    (0, [("A:TRANSPONDER STATE:1", 4)], []), (1, [("A:TRANSPONDER STATE:1", 4)], []),       # off, standby
    (3, [], [("A:TRANSPONDER STATE:1", 1)]), (4, [], [("A:TRANSPONDER STATE:1", 1)])])     # on, ALT
def test_the_mode_rings_switch_the_transponder_one_way_each(state, alt, standby):
    # clockwise ALT, counter-clockwise standby, either ring, however far it turns
    for up, down in (("OI", "OD"), ("II", "ID")):
        assert press({"TRANSPONDER STATE:1": state}, DA40[f"Button_XPDR^_{up}"]) == alt
        assert press({"TRANSPONDER STATE:1": state}, DA40[f"Button_XPDR^_{down}"]) == standby
    bonanza = BONANZA.DEVICE
    assert press({"TRANSPONDER STATE:1": 0}, bonanza["Button_XPDR^_OI"]) == [("A:TRANSPONDER STATE:1", 4)]
    assert press({"TRANSPONDER STATE:1": 4}, bonanza["Button_XPDR^_OD"]) == [("A:TRANSPONDER STATE:1", 1)]


def test_the_xpdr_rings_with_the_modifier_held_dim_and_a_tap_toggles_vfr():
    state = {"TRANSPONDER CODE:1": 1234, "B:LIGHTING_PANEL_1": 50, "L:AvionicsPanel_Squawk_Kept": 0, NOW: 50,
             "E:ABSOLUTE TIME": 1_000_050}
    press(state, DA40["Button_XPDR_TOG"])
    assert press(state, DA40["Button_XPDR_OI"]) == [("B:LIGHTING_PANEL_1_Set", 55)]
    assert press(state, DA40["Button_XPDR_TOG"], "release") == []           # no VFR after a detent
    press(state, DA40["Button_XPDR_TOG"])
    vfr = press(dict(state), DA40["Button_XPDR_TOG"], "release")
    assert ("K:XPNDR_SET", 0x7000) in vfr and ("A:TRANSPONDER STATE:1", 4) in vfr
    mode = dict(state)
    press(mode, DA40["Button_XPDR^_TOG"])
    assert vfr == press(mode, DA40["Button_XPDR^_TOG"], "release")          # as MODE's ⇆ tapped


@FAMILY
def test_mode_toggles_the_vfr_code_and_held_the_cabin_light(key):
    used = PROFILES[key].USES["Button_XPDR^_TOG"]
    assert used["key"].entry == FAMILIES[key].DEVICE[1]["VFR"]
    assert used["hold"].entry == FAMILIES[key].DEVICE[1]["CABIN_LT"]
    assert PROFILES[key].USES["Button_XPDR_TOG"]["tap"].entry == FAMILIES[key].DEVICE[1]["VFR"]
    assert "XPNDR_IDENT" not in str(PROFILES[key].DEVICE)                    # no IDENT on the IFR-1


def test_a_vfr_code_replaces_the_one_mode_toggles():
    p = ifr1.build("g1000", "1200")
    for code in (p.DEVICE["Button_XPDR^_TOG"]["release"], p.DEVICE["Button_XPDR_TOG"]["release"]):
        assert "if{ 1200 sp0 " in code and "7000" not in code
    assert "sp0" not in p.DEVICE["Button_XPDR_TOG"]["long"]             # once in each item (docs/setup.md)
    with pytest.raises(ValueError, match="not a squawk code"):
        ifr1.build("g1000", "1280")


@FAMILY
def test_a_held_key_sends_its_amber_function_and_ap_and_nav_send_on_press(key):
    family, p = FAMILIES[key], PROFILES[key]
    held = {"Button_AP_APR": (1, "BC"), "Button_AP_ALT": (1, "ARM"), "Button_COM1_TOG": (1, "COM1"),
            "Button_COM2_TOG": (1, "COM2")}
    for mode, unit in zip(("FMS1", "FMS2"), p.UNITS, strict=True):
        held.update({f"Button_{mode}_CLR": (unit, "MAP"), f"Button_{mode}_MENU": (unit, "NRST"),
                     f"Button_{mode}_PROC": (unit, "TERR")})
    for button, (device, amber) in held.items():
        if (button, "hold") in EXTRA[key] or (button, "bezel") in EXTRA[key]:
            continue                # a hold or a GTN key of the profile's own (test_the_bonanza_..., test_bonanza_...)
        entry, plain = p.DEVICE.get(button), p.USES[button]["key"].entry
        if amber in family.DEVICE[device] and family.DEVICE[device][amber] != plain:
            # the tap on the release only, once the key went down in this mode (a press of its own)
            down = f"AvPanelIFR1_{button.removeprefix('Button_')}"
            hold = entry["long"] if button in p.HOLD_DELAYS else entry["hold"]     # ⇆ of COM1 and COM2 when let go
            assert entry["press"] == f"1 (>L:{down}){bezel_press(p, button)}", button
            assert ifr1.tapped(family.DEVICE[device][amber]) in hold, button
            if plain is not None:
                assert ifr1.tapped(plain) in entry["release"], button
            # the hold where the key went down on this button, as keys on the right of other modes share FMS1's and
            # FMS2's variable (ifr1._key_mark()); a release wherever
            assert hold.startswith(f"{ifr1._went_down(button)} if{{"), button
            assert hold.endswith((f" }} 0 (>L:{down})", f" 0 (>L:{down}) }}")), button      # let go, if its own
            assert entry["release"].startswith(f"{ifr1._is_down(button)} if{{"), button
            bezel = p.USES[button].get("bezel")
            up = f" (L:{down}_Bezel, Bool) if{{ {bezel.entry['release']} }} 0 (>L:{down}_Bezel)" if bezel else ""
            assert entry["release"].endswith(f" }} 0 (>L:{down}){up}"), button
        elif isinstance(plain, dict):          # a GTN key held as long as the key (TDS's HOME): its own flag
            assert entry["press"].endswith(plain["press"]) and plain["release"] in entry["release"], button
        else:
            assert entry == plain, button
    for button in ("Button_AP_AP", "Button_AP_NAV", "Button_AP_HDG"):         # but where it has a hold (VS, GPSS)
        if "hold" not in p.USES[button]:
            panel = family.DEVICE[1][button.rsplit("_", 1)[1]]
            if isinstance(panel, dict):     # a KAP 140 key: let go where it went down (ifr1._plain_key())
                assert p.DEVICE[button]["press"].endswith(panel["press"]), button
                down = f"AvPanelIFR1_{button.removeprefix('Button_')}"
                assert p.DEVICE[button]["release"] == (
                    f"{ifr1._is_down(button)} if{{ {panel['release']} }} 0 (>L:{down})"), button
            else:
                assert p.DEVICE[button] == panel, button
    assert "hold" not in p.USES["Button_AP_AP"]                           # disengaging cannot wait for the release


@pytest.mark.parametrize(("key", "fms1", "fms2"), [
    ("g1000", "AS1000_PFD_", "AS1000_MFD_"), ("cows-da40", "AS1000_PFD_", "AS1000_MFD_"),
    ("carenado-c182t", "AS1000_PFD_", "AS1000_MFD_"), ("gns", "AS530_", "AS430_"),
    ("g3x", "AS3X_Touch_1_", "AS3X_Touch_2_"),
    ("black-square-bonanza", "AS530_", "AS430_")])
def test_fms1_and_fms2_are_the_units_a_display_is_numbered_by(key, fms1, fms2):
    p = PROFILES[key]
    assert fms1 in p.DEVICE["Button_FMS1_OI"] and fms2 not in p.DEVICE["Button_FMS1_OI"]
    assert fms2 in p.DEVICE["Button_FMS2_OI"] and fms1 not in p.DEVICE["Button_FMS2_OI"]


def test_the_outer_ring_with_the_modifier_held_is_the_gtns_volume():
    # the GTN's volume knob, as its inner knob, the inner ring's range, would repeat the inner ring: in the GTN
    # profile the panel's tilt up and down (TDS's volume knob), in the Bonanza each navigator's own, the KLN 90B's
    # left outer knob in FMS1
    gtn = PROFILES["gtn"].USES
    for mode, unit in (("FMS1", 1), ("FMS2", 2)):
        prefix = "" if unit == 1 else "S_"
        assert gtn[f"Button_{mode}_OI"]["held"].source == ifr1.Panel(1, f"{prefix}PAN_UP")
        assert gtn[f"Button_{mode}_OD"]["held"].source == ifr1.Panel(1, f"{prefix}PAN_DN")
        assert gtn[f"Button_{mode}_II"]["held"].source == ifr1.Panel(1, f"{prefix}RANGE_CW")
    used, device = BONANZA.USES, BONANZA.DEVICE
    source = used["Button_FMS1_OI"]["held"].source
    assert source.panel == ifr1.Panel(1, "PAN_RIGHT")
    assert source.own.code == "(>H:AS530_RNG_Dezoom) 4 (>K:GPS_BUTTON2) (>H:GTN750_VolInc)"
    state = {}
    press(state, device["Button_FMS2_TOG"])
    assert press(state, device["Button_FMS2_OD"]) == [
        ("H:AS430_RNG_Zoom", None), ("K:GPS_BUTTON2", 10), ("K:GPS_BUTTON2", 26), ("H:GTN650_2_VolDec", None),
        ("H:GTN650_VolDec", None)]
    assert used["Button_FMS1_II"]["held"].source == ifr1.Panel(1, "RANGE_CW")
    assert used["Button_FMS2_II"]["held"].source == ifr1.Panel(1, "S_RANGE_CW")


def test_the_gns_outer_ring_with_the_modifier_held_is_its_coms_volume():
    # the GNS 530's and 430's volume knob is their COM's: FMS1's outer ring with ⇆ held COM 1's, FMS2's COM 2's
    device = PROFILES["gns"].DEVICE
    for mode, com in (("FMS1", 1), ("FMS2", 2)):
        for ring, way in (("OI", "INC"), ("OD", "DEC")):
            state = {}
            press(state, device[f"Button_{mode}_TOG"])
            assert press(state, device[f"Button_{mode}_{ring}"]) == [(f"K:COM{com}_VOLUME_{way}", None)], (mode, ring)
    assert ifr1.volume_knob(FAMILIES["gns"], 1) and not ifr1.volume_knob(FAMILIES["g1000"], 1)


@FAMILY
@pytest.mark.parametrize("poll_first", [False, True])
def test_the_first_detent_tracks_vertical_mode_changes_in_either_poll_order(key, poll_first):
    device = PROFILES[key].DEVICE
    state = {**VS_ENGAGED, **IN_ALT}
    watch(state, key)
    for flags, button in ((VS_ENGAGED, "UP"), (IN_ALT, "ALT_100_UP")):
        state.update(flags)
        if poll_first:
            watch(state, key)
        expected = panel_sends(key, button, state)
        assert press(state, device["Button_AP_II"]) == expected
        watch(state, key)
        assert press(state, device["Button_AP_II"]) == expected


@pytest.mark.parametrize("key", ["cows-da40", "g1000", "g3x"])
def test_a_turn_before_the_light_poll_tracks_flc_and_capture(key):
    device = PROFILES[key].DEVICE
    state = {**VS_ENGAGED, **IN_ALT}
    watch(state, key)
    state.update({"AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1})
    assert press(state, device["Button_AP_II"]) == [("K:AP_SPD_VAR_INC", None)]
    state.update({**IN_ALT, "AUTOPILOT FLIGHT LEVEL CHANGE": 0})
    assert press(state, device["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


def test_the_kap_140s_vs_key_works_directly_after_ap_engagement_and_from_alt_hold():
    for key in ("gns", "gtn", "carenado-c182t"):
        device = PROFILES[key].DEVICE
        for changes, poll in itertools.product((IN_ALT, {"AUTOPILOT VERTICAL HOLD": 0}, {}), (True, False)):
            state = {**VS_ENGAGED, **changes}
            if poll:
                watch(state, key)
            assert press(state, device["Button_AP_VS"]) == ([("K:AP_PANEL_VS_ON", 0)] if changes else [])
            if changes:
                assert state[f"L:{ifr1.AP_WINDOW}"] == 0
            state.update(VS_ENGAGED)
            assert press(state, device["Button_AP_II"]) == panel_sends(key, "UP", state)
            watch(state, key)
            state[NOW] += 4
            assert press(state, device["Button_AP_VS"]) == []
            assert state[f"L:{ifr1.AP_WINDOW}"] == state[NOW] + 5
        for changes in ({"AUTOPILOT MASTER": 0}, {"AUTOPILOT GLIDESLOPE ACTIVE": 1}):
            state = {**VS_ENGAGED, **changes}
            assert press(state, device["Button_AP_VS"]) == []
            assert f"L:{ifr1.AP_WINDOW}" not in state
    assert ifr1.tapped(FAMILIES["cows-da40"].DEVICE[1]["VS"]) in PROFILES["cows-da40"].DEVICE["Button_AP_VS"]["release"]


# ---------------- the lights ----------------
LEDS = {name: autopilot.leds for name, autopilot in ifr1.AUTOPILOTS.items()}
FLAGS = ("AUTOPILOT MASTER", "AUTOPILOT HEADING LOCK", "AUTOPILOT NAV1 LOCK", "AUTOPILOT APPROACH HOLD",
         "AUTOPILOT ALTITUDE LOCK", "AUTOPILOT VERTICAL HOLD", "AUTOPILOT BACKCOURSE HOLD",
         "AUTOPILOT FLIGHT LEVEL CHANGE")


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_every_light_reads_0_or_1_and_sets_nothing(autopilot):
    reads = LEDS[autopilot]
    assert tuple(reads) == ifr1.LIGHTS
    for read in reads.values():
        assert not any(sets(t) for t in TOKEN.findall(read))
        for values in itertools.product((0, 1), repeat=len(FLAGS)):
            stack = run(f"{read} (>L:Out)", {**dict(zip(FLAGS, values, strict=True)), NOW: 1000.6})
            assert stack[0][1] in (0, 1, True, False)


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_each_light_shows_its_own_flag(autopilot):
    # each light alone with its flag (and with the autopilot engaged, which the KAP 140's need); BC lights APR
    # where the autopilot's APR shows BC
    own = dict(zip(ifr1.LIGHTS, FLAGS, strict=False))
    for name, flag in own.items():
        assert light(autopilot, name) == 0, name
        on = {"AUTOPILOT MASTER": 1, flag: 1}
        assert light(autopilot, name, **on) == 1, name
        for other in own:
            if other not in (name, "AP Master"):
                assert light(autopilot, other, **on) == 0, (name, other)
    assert light(autopilot, "AP APR", **{"AUTOPILOT MASTER": 1, "AUTOPILOT BACKCOURSE HOLD": 1}) == (
        autopilot in ("kap140", "kfc150"))


def light(autopilot, name, **flags):
    return int(run(f"{LEDS[autopilot][name]} (>L:Out)", dict.fromkeys(FLAGS, 0) | {NOW: 1000} | flags)[0][1])


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_garmins_ap_vs_light_blinks_in_flc(autopilot):
    # FLC has no light of its own: the AP VS light blinks, half a second on and half off, on the GFC 700 and GFC 500
    flc = {"AUTOPILOT MASTER": 1, "AUTOPILOT FLIGHT LEVEL CHANGE": 1}
    want = [0, 1, 0] if autopilot in ("gfc700", "gfc500") else [0, 0, 0]
    assert [light(autopilot, "AP VS", **flc, **{NOW: t}) for t in (1000.0, 1000.6, 1001.1)] == want


def test_the_kap_140s_mode_lights_go_with_the_autopilot_and_apr_shows_rev():
    on = {"AUTOPILOT MASTER": 1}
    assert light("kap140", "AP HDG", **{"AUTOPILOT HEADING LOCK": 1}) == 0
    assert light("kap140", "AP HDG", **on, **{"AUTOPILOT HEADING LOCK": 1}) == 1
    assert light("kap140", "AP APR", **on, **{"AUTOPILOT BACKCOURSE HOLD": 1}) == 1
    assert light("gfc700", "AP HDG", **{"AUTOPILOT HEADING LOCK": 1}) == 1        # on the flight director alone
    assert light("kfc150", "AP APR", **{"AUTOPILOT BACKCOURSE HOLD": 1}) == 1


@pytest.mark.parametrize(("key", "autopilot"), [
    ("g1000", "gfc700"), ("cows-da40", "gfc700"), ("g3x", "gfc500"), ("gns", "kap140"), ("gtn", "kap140"),
    ("carenado-c182t", "kap140"), ("black-square-bonanza", "kfc150")])
def test_each_profile_has_its_autopilots_lights(key, autopilot):
    # the autopilot's lights; where VNV is the vertical speed calculator (the KAP 140, the KFC 150), the AP VS and
    # AP ALT lights carry its recalculation ahead of their read, which still decides what the light shows (the AP VS
    # light blinking while VNV follows)
    follow = parts.follow(**FAMILIES[key].VNV_ARGS) if autopilot in ("kap140", "kfc150") else None
    for light, read in LEDS[autopilot].items():
        code = PROFILES[key].LEDS[light]
        want = read
        if follow and light in ifr1.FOLLOW:
            want = f"{follow[ifr1.FOLLOW.index(light)]} {ifr1.blink(autopilot) if light == 'AP VS' else read}"
        if follow and light == ifr1.SETTLE:                         # VNV's rate set once more as VS engages
            want = f"{parts.settle()} {read}"
        if light == "AP Master":                                     # the AP rings' window watched ahead of it
            want = f"{ifr1.window_watch(autopilot)} {want}"
        if ifr1.STANDBY_FOLLOWS.get(key) == light:                   # the DA40's standby following the PFD
            want = f"{ifr1.standby_follow()} {want}"
        if ifr1.DISPLAYS_FULL.get(key) == light:                     # the C182T's displays kept full
            want = f"{aircraft.C182T_DISPLAYS} {want}"
        assert code == want, (key, light)


def test_the_ap_vs_light_blinks_while_vnv_follows_and_every_light_code_fits():
    # half a second on, half off, by the sim's clock, while VNV recalculates; its flag again once VNV stops. Every
    # light's code, recalculation included, fits MobiFlight's message
    code = PROFILES["black-square-bonanza"].LEDS["AP VS"]
    sim = {**SPEEDS, "INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
           "L:AvPanel_VNV_Due": 0, "L:AvPanel_VNV_Target": 0, "L:AvPanel_VNV_Rate": -400, "L:AvPanel_VNV_Next": 1020,
           "AUTOPILOT VERTICAL HOLD VAR:1": -400,
           "AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 1}

    def shown(active, time):
        """the light's value, stored at the end of its code to be read back"""
        out = run(f"{code} (>L:Shown)", {**sim, "L:AvPanel_VNV": active, "E:SIMULATION TIME": time})
        return [v for name, v in out if name == "L:Shown"]
    assert [shown(1, t) for t in (1000.0, 1000.6, 1001.1, 1001.7)] == [[0], [1], [0], [1]]
    assert shown(0, 1000.6) == shown(0, 1000.0) == [True]             # VS on: steady
    # a VNV flag without VS (left from another flight, or a moment before VS engages), within the watch's 5 s grace,
    # where the watch has not stopped it yet: no blinking
    sim.update({"AUTOPILOT VERTICAL HOLD": 0, "L:AvPanel_VNV_Next": 1028})   # neither gone back nor past grace
    assert shown(1, 1000.6) == shown(1, 1000.0) == [False]
    for key, p in PROFILES.items():
        for light, read in p.LEDS.items():
            assert len(read.encode()) < 1000, (key, light)


# ---------------- the project ----------------
@FAMILY
def test_the_project_has_the_structure_mobiflight_reads(key):
    project = ifr1.project(PROFILES[key], "2026-11-17, abc1234")
    assert project["_version"] == profile.SCHEMA
    assert project["Name"] == f"Avionics Panel for the IFR-1: {FAMILIES[key].NAME} (2026-11-17, abc1234)"
    (config,) = project["ConfigFiles"]
    items = config["ConfigItems"]
    inputs = [i for i in items if i["Type"] == "InputConfigItem"]
    outputs = [i for i in items if i["Type"] == "OutputConfigItem"]
    assert len(items) == len(inputs) + len(outputs) and len({i["GUID"] for i in items}) == len(items)
    controller = {"Name": "IFR1", "Serial": "JS-096db160-8ba2-11ed-8002-444553540000"}   # Octavi's registry fix
    assert all(i["Controller"] == controller and i["Active"] is True for i in items)
    # A button's items in a row, including the two COM thresholds and any pieces of the shift codes.
    assert list(dict.fromkeys(i["Device"]["Name"] for i in inputs)) == [b for b in ifr1.BUTTONS
                                                                       if b in PROFILES[key].DEVICE]
    for name in ("Button_SHIFT_SW", "Button_UNSHIFT_SW"):
        sent = [i["button"]["onPress"]["Command"] for i in inputs if i["Device"]["Name"] == name]
        assert " ".join(sent) == PROFILES[key].DEVICE[name]
    for item in inputs:
        name, button = item["Device"]["Name"], item["button"]
        entry = PROFILES[key].DEVICE[name]
        assert item["Device"]["Type"] == "Button"
        if name in PROFILES[key].HOLD_DELAYS and "onPress" not in button:
            assert button == profile.button_config({"onLongRelease": entry["hold"]},
                                                   long_delay=ifr1.TALK_MS - 1, hold_delay=ifr1.TALK_MS)
            continue
        assert button["LongReleaseDelay"] == ifr1.HOLD_MS - int("onLongRelease" in button)
        assert ("onHold" in button) == (isinstance(entry, dict) and "hold" in entry), name
        # the longer hold of ⇆ in COM1 and COM2 after TALK_MS, every other after HOLD_MS
        assert button["HoldDelay"] == (ifr1.TALK_MS if name in ("Button_COM1_TOG", "Button_COM2_TOG") else
                                       ifr1.HOLD_MS), name
        if not name.endswith("SHIFT_SW"):
            assert profile.actions(entry) == {e: a["Command"] for e, a in button.items()
                                              if isinstance(a, dict)}, name
        named = item["Name"].split(": ", 1)[1].split(", ")
        assert not any(n.startswith(ifr1.STATE) for n in named if n not in (ifr1.SQUAWK_DIGIT, ifr1.AP_WINDOW)), name
        if name in ("Button_XPDR_OI", "Button_XPDR_OD"):                  # what it sets: the digit selected
            assert ifr1.SQUAWK_DIGIT in named, name
        if item["Device"]["Name"].rsplit("_", 1)[1] in ifr1.KNOB:     # a knob sends presses alone
            assert "onRelease" not in item["button"] and "onLongRelease" not in item["button"]
    # the labels of octavi.joystick.json's outputs, which MobiFlight finds a light by
    assert [o["Device"]["Pin"] for o in outputs] == ["AP Master", "AP HDG", "AP NAV", "AP APR", "AP ALT", "AP VS"]
    for out in outputs:
        assert out["Source"]["SimConnectValue"]["VarType"] == 2 and "DeviceType" not in out
        assert out["Device"]["Type"] == "Output" and out["Device"]["Name"] == out["Device"]["Pin"]
    assert json.loads(profile.dumps(project)) == project


def test_the_project_is_as_mobiflight_saves_it():
    # its keys in MobiFlight's order (Project.cs, PersistedProject; the items' JSON properties as Newtonsoft writes
    # them), the events that send nothing left out as MobiFlight leaves a null, and its layout: two spaces, CRLF, no
    # newline at the end, no BOM, any character as it is
    p = PROFILES["black-square-bonanza"]
    project = ifr1.project(p, "s")
    assert list(project) == ["Name", "ConfigFiles", "Sim", "Aircraft", "Features", "_version"]
    assert project["_version"] == "0.11" and project["Sim"] == "msfs"
    assert project["Features"] == {"FSUIPC": False, "ProSim": False}
    assert project["Aircraft"] == [{"Name": "Bonanza A36 Pro", "Vendor": "Black Square"}]
    assert ifr1.project(PROFILES["g1000"])["Aircraft"] == []
    (config,) = project["ConfigFiles"]
    assert config == {"Label": "Avionics Panel for the IFR-1: Black Square Bonanza", "ReferenceOnly": False,
                      "EmbedContent": True, "ConfigItems": config["ConfigItems"]}
    assert list(config) == ["Label", "ReferenceOnly", "EmbedContent", "ConfigItems"]
    controller = {"Name": "IFR1", "Serial": ifr1.SERIAL}
    (vnv,) = [i for i in config["ConfigItems"] if i["Device"]["Name"] == "Button_AP_CRSR"]
    acts = profile.actions(p.DEVICE["Button_AP_CRSR"])
    action = {"PresetId": "", "Type": "MSFS2020CustomInputAction"}
    assert vnv == {
        "button": {**{event: {"Command": code, **action} for event, code in acts.items()},
                   "LongReleaseDelay": ifr1.HOLD_MS - 1, "HoldDelay": ifr1.HOLD_MS, "RepeatDelay": 0},
        "Device": {"Type": "Button", "Name": "Button_AP_CRSR"},
        "GUID": str(uuid.uuid5(profile.ITEMS, "ifr1/Black Square Bonanza/Button_AP_CRSR")),
        "Active": True, "Name": vnv["Name"], "Type": "InputConfigItem", "Controller": controller}
    assert list(vnv) == ["button", "Device", "GUID", "Active", "Name", "Type", "Controller"]
    assert list(vnv["button"]) == ["onPress", "onRelease", "onLongRelease", "onHold",
                                    "LongReleaseDelay", "HoldDelay", "RepeatDelay"]
    assert all(list(a) == ["Command", "PresetId", "Type"] for a in vnv["button"].values() if isinstance(a, dict))
    light = config["ConfigItems"][-1]
    assert light == {
        "Source": {"SimConnectValue": {"UUID": "", "Value": p.LEDS["AP VS"], "VarType": 2}, "Type": "SimConnectSource"},
        "TestValue": {"type": 1, "Float64": 1.0},
        "Device": {"Name": "AP VS", "Pin": "AP VS", "Brightness": 255, "PwmMode": False, "Type": "Output"},
        "GUID": str(uuid.uuid5(profile.ITEMS, "ifr1/Black Square Bonanza/AP VS")),
        "Active": True, "Name": light["Name"], "Type": "OutputConfigItem", "Controller": controller}
    assert list(light) == ["Source", "TestValue", "Device", "GUID", "Active", "Name", "Type", "Controller"]
    assert list(light["Source"]) == ["SimConnectValue", "Type"]
    text = profile.dumps(project)
    assert text.startswith('{\r\n  "Name": "Avionics Panel for the IFR-1: Black Square Bonanza (s)",\r\n')
    assert text.endswith("\r\n}") and "\n" not in text.replace("\r\n", "") and "⇆" in text
    assert json.loads(text) == project
    assert "×" in profile.dumps({"x": "×"}) and "\\u" not in profile.dumps({"x": "×"})       # as it is, not \u00d7


def test_a_project_names_the_serial_it_is_given():
    project = ifr1.project(PROFILES["g1000"], serial="JS-62031ff0-e44e-11f1-8001-444553540000")
    assert {i["Controller"]["Serial"] for i in project["ConfigFiles"][0]["ConfigItems"]} == {
        "JS-62031ff0-e44e-11f1-8001-444553540000"}
    for given in ("JS-62031FF0-E44E-11F1-8001-444553540000", "js-62031ff0-e44e-11f1-8001-444553540000"):
        assert profile.serial(given) == "JS-62031ff0-e44e-11f1-8001-444553540000"
    for bad in ("62031ff0-e44e-11f1-8001-444553540000", "JS-62031ff0", "JS-62031ff0-e44e-11f1-8001-44455354000g"):
        with pytest.raises(ValueError, match="not a joystick serial"):
            profile.serial(bad)


# the keys of each object of a project by its place and type, as MobiFlight 11.3.1.4 and newer write them
SHAPES = {
    ("", None): ["Name", "ConfigFiles", "Sim", "Aircraft", "Features", "_version"],
    ("/Features", None): ["FSUIPC", "ProSim"],
    ("/Aircraft[]", None): ["Name", "Vendor"],
    ("/ConfigFiles[]", None): ["Label", "ReferenceOnly", "EmbedContent", "ConfigItems"],
    ("/ConfigFiles[]/ConfigItems[]", "InputConfigItem"): ["button", "Device", "GUID", "Active", "Name", "Type",
                                                          "Controller"],
    ("/ConfigFiles[]/ConfigItems[]", "OutputConfigItem"): ["Source", "TestValue", "Device", "GUID", "Active", "Name",
                                                           "Type", "Controller"],
    ("/ConfigFiles[]/ConfigItems[]/button", None): ["onPress", "onRelease", "onLongRelease", "onHold",
                                                    "LongReleaseDelay", "HoldDelay", "RepeatDelay"],
    ("/ConfigFiles[]/ConfigItems[]/button/*", "MSFS2020CustomInputAction"): ["Command", "PresetId", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Device", "Button"): ["Type", "Name"],
    ("/ConfigFiles[]/ConfigItems[]/Device", "Output"): ["Name", "Pin", "Brightness", "PwmMode", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Controller", None): ["Name", "Serial"],
    ("/ConfigFiles[]/ConfigItems[]/Source", "SimConnectSource"): ["SimConnectValue", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Source/SimConnectValue", None): ["UUID", "Value", "VarType"],
    ("/ConfigFiles[]/ConfigItems[]/TestValue", None): ["type", "Float64"],
}


def shapes(value, path=""):
    """(place, type, keys) of each object in a project, its lists' items at place[] and a button's events at
    button/*"""
    if isinstance(value, dict):
        yield path, value.get("Type"), list(value)
        for key, item in value.items():
            yield from shapes(item, f"{path}/{'*' if path.endswith('/button') and key.startswith('on') else key}")
    elif isinstance(value, list):
        for item in value:
            yield from shapes(item, f"{path}[]")


@FAMILY
def test_every_object_of_every_project_has_mobiflights_keys_in_its_order(key):
    # every item, not only one of a kind: its keys those of its place and type, in MobiFlight's order, a button's
    # events those that send something
    for path, kind, keys in shapes(ifr1.project(PROFILES[key], "s")):
        kind = kind if (path, kind) in SHAPES else None
        expected = SHAPES[path, kind]
        assert keys == [k for k in expected if k in keys], (path, kind, keys)
        assert set(keys) - {"onPress", "onRelease", "onLongRelease", "onHold"} == set(expected) - {
            "onPress", "onRelease", "onLongRelease", "onHold"}, (path, kind, keys)


def test_a_project_escapes_the_characters_newtonsoft_does():
    # U+0085, U+2028 and U+2029 as \u escapes, as MobiFlight writes them, any other character as it is
    text = profile.dumps({"Name": "a\u0085b\u2028c\u2029d ⇆ ×"})
    assert text == '{\r\n  "Name": "a\\u0085b\\u2028c\\u2029d ⇆ ×"\r\n}'
    assert json.loads(text) == {"Name": "a\u0085b\u2028c\u2029d ⇆ ×"}


def test_a_long_let_go_goes_out_in_items_that_each_fit_the_message():
    # clear() of more held keys than one message holds: as many items on the button as it needs, each a whole number
    # of statements, in order, and a GUID and a name of its own
    p = PROFILES["black-square-bonanza"]
    code = " ".join([p.DEVICE["Button_UNSHIFT_SW"]] * 4)
    p = p._replace(DEVICE={**p.DEVICE, "Button_UNSHIFT_SW": code})
    split = ifr1.pieces(code)
    assert len(split) > 2 and " ".join(split) == code and all(len(c.encode()) < ifr1.MESSAGE for c in split)
    items = [i for i in ifr1.project(p)["ConfigFiles"][0]["ConfigItems"]
             if i["Device"]["Name"] == "Button_UNSHIFT_SW"]
    assert [i["button"]["onPress"]["Command"] for i in items] == split
    assert len({i["GUID"] for i in items}) == len(items)
    assert items[-1]["Name"].endswith(f"({len(split)} of {len(split)})")
    with pytest.raises(ValueError, match="not statements that each end in a write"):
        ifr1.pieces("(L:x, Bool) if{ 0 (>L:x) }")                         # only L: variables let go of


def test_oversized_commands_fail_before_writing_a_project():
    p = PROFILES["g1000"]
    code = "é" * (ifr1.MESSAGE // 2)
    with pytest.raises(ValueError, match="Button_AP_AP onRelease: 1000 bytes"):
        ifr1.project(p._replace(DEVICE={**p.DEVICE, "Button_AP_AP": {"release": code}}))
    with pytest.raises(ValueError, match="AP VS: 1000 bytes"):
        ifr1.project(p._replace(LEDS={**p.LEDS, "AP VS": code}))
    with pytest.raises(ValueError, match="mode change statement"):
        ifr1.pieces(f"0 (>L:a) 0 (>L:{code})")


def test_the_command_line_works_without_docstrings():
    result = subprocess.run([sys.executable, "-B", "-OO", "-m", "mobiflight", "--list"], cwd=ROOT,
                            check=True, capture_output=True, text=True)
    assert result.stdout.strip() == cli.listing()


def test_the_command_line_writes_an_ifr1_project(tmp_path, capsys):
    out = tmp_path / "x.mfproj"
    cli.main(["--ifr1", "carenado-c182t", "--vfr", "1200", "-o", str(out), "--stamp", "s"])
    project = json.loads(out.read_text(encoding="utf-8"))
    assert project["Name"] == "Avionics Panel for the IFR-1: Carenado C182T (s)"
    assert "if{ 1200 sp0 " in out.read_text(encoding="utf-8")
    err = capsys.readouterr().err
    assert "140 buttons mapped" in err and "unmapped XPDR" not in err
    # a profile that leaves buttons unmapped lists them by reason, every one once (the G3X: its FMS keys and HOME)
    cli.main(["--ifr1", "g3x", "-o", str(out)])
    err = capsys.readouterr().err
    p = PROFILES["g3x"]
    assert f"{len(p.DEVICE)} buttons mapped" in err
    listed = re.findall(r"^  unmapped (.+?): (.+)$", err, re.M)
    assert sorted(b for names, _ in listed for b in names.split(", ")) == sorted(
        b.removeprefix("Button_") for b in p.UNMAPPED)
    assert {r for _, r in listed} == set(p.UNMAPPED.values())


def test_the_command_line_writes_the_serial_it_is_given(tmp_path, capsys):
    out = tmp_path / "x.mfproj"
    cli.main(["--ifr1", "g1000", "-o", str(out), "--serial", "JS-62031FF0-E44E-11F1-8001-444553540000"])
    raw = out.read_bytes()
    assert raw.count(b'"Serial": "JS-62031ff0-e44e-11f1-8001-444553540000"') == len(
        ifr1.project(PROFILES["g1000"])["ConfigFiles"][0]["ConfigItems"])
    assert b"\r\n" in raw and not raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf")
    assert "IFR-1 (IFR1, JS-62031ff0-e44e-11f1-8001-444553540000): " in capsys.readouterr().err


# ---------------- the card and the cheat sheet ----------------
@FAMILY
@pytest.mark.parametrize("words", [False, True])
def test_a_page_lists_every_reason_and_names_the_profile(key, words):
    page = ifr1_card.page(PROFILES[key], "v", words)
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
    words = ifr1_grid.words_of(key)
    for used in PROFILES[key].USES.values():
        for u in used.values():
            source = u.source.panel if isinstance(u.source, (ifr1.Plus, ifr1.Times)) else u.source
            if isinstance(source, ifr1.Panel) and u.entry is not None:
                assert words[source.device, source.button], source


def test_the_card_names_the_units_of_fms1_and_fms2():
    page = ifr1_card.page(PROFILES["cows-da40"])
    assert "FMS1: PFD" in page and "FMS2: MFD" in page
    assert "FMS1: GNS 530" in ifr1_card.page(PROFILES["gns"])


@FAMILY
def test_the_readme_links_every_profiles_download(key):
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        page = f.read()
    assert f"{cards.REPO}/releases/download/rolling/{ifr1.filename(key)}" in page
    assert f"{cards.REPO}/releases/download/rolling/{CARDS_ZIP}" in page
    for kind in ("card", "sheet"):                                   # on Pages (the build's pages-pack)
        assert f"{PAGES}avionics-panel-ifr1-{key}-{kind}.html" in page


def test_the_readme_links_no_profile_that_is_gone():
    # the build deletes a removed profile's project from the latest build, so its row would link nothing
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        page = f.read()
    linked = re.findall(r"avionics-panel-ifr1-([a-z0-9-]+?)(?:-card|-sheet)?\.(?:mfproj|html)", page)
    assert linked and set(linked) <= set(FAMILIES), sorted(set(linked) - set(FAMILIES))


def said(key):
    """{callout: [row]} of a profile's cheat sheet, as plain text (ifr1_sheet.plain())"""
    return ifr1_sheet.plain(PROFILES[key])


def test_the_cells_say_what_the_controls_do():
    da40 = said("cows-da40")
    assert ("⇆: tap: COM 1 flip-flop; hold: listen, on or off; kept if talked on; hold 2 s: "
            "talk on, hear COM 1") in da40["COM1"]
    assert {"push: tap: in VS or FLC: rings on the rate or speed for 5 s, or back to the altitude; hold: VNAV",
            "⇆: only held while turning a ring"} <= set(da40["AP"])
    assert "other modes: tap: VS mode; hold: FLC mode" in da40["B_VS"]
    assert ("inner: selected altitude 100 ft; ⇆ held: VS up, IAS faster or pitch up / VS down, IAS "
            "slower or pitch down") in da40["AP"]
    assert ("outer: selected altitude 1000 ft; ⇆ held: VS up, IAS faster or pitch up ×5 / VS down, "
            "IAS slower or pitch down ×5; for 5 s after VS or FLC engages or a tap of the knob push "
            "in it, each turn restarting it, the other way round: the rate or speed without ⇆") in da40["AP"]
    assert said("black-square-bonanza")["AP"][2].startswith("inner: selected altitude 100 ft; ⇆ held: rocker")
    assert {"outer: COM 2 MHz", "inner: COM 2 kHz",
            ("⇆: tap: COM 2 flip-flop; hold: listen, on or off; kept if talked on; hold 2 s: "
             "talk on, hear COM 2")} <= set(da40["COM2"])
    assert da40["NAV1"][da40["NAV1"].index("CRS1 (NAV1 shifted)") + 1] == \
        "outer: course of the CDI (PFD CRS knob) 1° ×10"
    assert "outer: NAV 2 course 1° ×10" in da40["NAV2"]
    assert "⇆: tap: NAV 2 flip-flop; hold: listen to the NAV 2 ident" in da40["NAV2"]
    assert {"outer: heading bug 1° ×10", "inner: heading bug 1°"} <= set(da40["COM1"])
    assert {"MODE (XPDR shifted)", "rings: transponder to ALT / to standby"} <= set(da40["XPDR"])
    assert ("outer: selects the squawk digit, 1 to 4 (stops at both ends); ⇆ held: panel lights, 5 % steps"
            in da40["XPDR"])
    assert "inner: steps the squawk digit selected; ⇆ held: glareshield lights, 5 % steps" in da40["XPDR"]
    assert "its hold at once when held 0.7 s" in da40["SWAP"][1]
    card = ifr1_card.page(PROFILES["cows-da40"]).replace("<wbr>", "")         # the card breaks names at _
    assert ('<td data-label="⇆"><span><i>tap:</i> COM1_RADIO_SWAP; <i>hold:</i> COM1_RECEIVE_SELECT; '
            "<i>hold 2\u00a0s:</i> PILOT_TRANSMITTER_SET, COPILOT_TRANSMITTER_SET, "
            "COM1_RECEIVE_SELECT</span></td>") in card
    assert "<span><i>tap:</i> AP_APR_HOLD; <i>hold:</i> AP_BC_HOLD</span>" in card
    assert "FMS1: PFD" in ifr1_card.page(PROFILES["g3x"]) and "FMS2: MFD" in ifr1_card.page(PROFILES["g3x"])
    bonanza = said("black-square-bonanza")
    assert "FMS2 CDI: tap: GNS 430 CDI: GPS or VLOC; hold: fuel boost pump: off → low → high → off" in bonanza["B_AP"]
    assert not any("course of the CDI" in row for rows in bonanza.values() for row in rows)
    assert "⇆: only held while turning a ring" in bonanza["AP"]
    assert bonanza["AP"][1].endswith("for 5 s after VS engages or a tap of the knob push in it, each turn restarting "
                                     "it, the other way round: the rate without ⇆")
    assert "Knob" in bonanza["KNOB"][0] and "XPDR to MODE" in bonanza["KNOB"][1] and bonanza["DCT"][0] == "D→"
    c182t = said("carenado-c182t")
    assert any("only held while turning a ring" in row for rows in c182t.values() for row in rows)


def test_the_words_are_escaped(monkeypatch):
    words = ifr1_grid.words_of("cows-da40")
    monkeypatch.setattr(ifr1_grid, "words_of", lambda key: {**words, (1, "NAV_SWAP"): "<b>a & b</b>"})
    page = ifr1_card.page(PROFILES["cows-da40"], words=True)
    assert "&lt;b&gt;a &amp; b&lt;/b&gt;" in page and "<b>a & b</b>" not in page


@pytest.mark.parametrize(("key", "name"), [("gtn", "DCT"), ("gtn", "CRSR"),
                                           ("black-square-bonanza", "DCT"), ("black-square-bonanza", "MENU"),
                                           ("black-square-bonanza", "CRSR")])
def test_a_gtn_key_sends_its_key_up_only_where_it_went_down(key, name):
    # TDS's GTN keys are held as long as the panel's key: a release in a mode of the other FMS key (that mode, or one
    # whose keys on the right are its), after a change of mode with the key down, sends the key-up to the unit the
    # key went down on, once, and the other unit's key-up nowhere; also for a key with a hold and a bezel key (the
    # Bonanza's MENU, the GTN's HOME). The knob push, which no other mode's button shares, sends it with the change
    # of mode (AP's push is its own).
    device = PROFILES[key].DEVICE

    def gtn(sent):
        return [s for s in sent if s[0].startswith("K:GPS_")]

    others = {"FMS1": ("FMS2", "COM2", "NAV2^"), "FMS2": ("FMS1", "COM1", "XPDR", "AP")}
    for first, seconds in others.items():
        for second in seconds if name != "CRSR" else (seconds[0], "AP"):
            state, alone = {}, {}
            down = press(state, device[f"Button_{first}_{name}"])
            press(alone, device[f"Button_{first}_{name}"])
            up = gtn(press(alone, device[f"Button_{first}_{name}"], "release"))   # its own key-up, as its release sends
            assert gtn(down) and [e for e, _ in up] == [e for e, _ in gtn(down)], (first, second)
            changed = press(state, device["Button_UNSHIFT_SW"])
            assert changed == ([] if name != "CRSR" else up), (first, second)
            let_go = f"Button_{second}_{name}"
            if let_go in device:
                assert gtn(press(state, device[let_go], "release")) == (up if name != "CRSR" else []), (first, second)
                assert gtn(press(state, device[let_go], "release")) == []
            assert gtn(press(state, device[f"Button_{first}_{name}"], "release")) == []


def test_a_tap_sends_a_gtn_keys_press_before_its_release():
    # ⇆ tapped in FMS1 of the GTN profile sends HOME, which TDS's GTN takes as a key down and up: down first
    home = FAMILIES["gtn"].DEVICE[1]["HOME"]
    assert isinstance(home, dict) and home["press"] and home["release"]
    state = {}
    press(state, PROFILES["gtn"].DEVICE["Button_FMS1_TOG"])
    assert press(state, PROFILES["gtn"].DEVICE["Button_FMS1_TOG"], "release") == run(home["press"]) + run(
        home["release"])


# ---------------- the Black Square Bonanza's own uses ----------------
BONANZA = PROFILES["black-square-bonanza"]


def test_the_bonanzas_fms1_and_fms2_keys_send_no_tds_volume():
    # the GTN volume keys are gone, seldom used: the volume is the outer ring's with ⇆ held
    for mode in ("FMS1", "FMS2"):
        for key in ("MENU", "CLR", "ENT", "PROC"):
            for u in BONANZA.USES[f"Button_{mode}_{key}"].values():
                assert "GPS_BUTTON" not in (u.entry or ""), (mode, key)
    assert "GPS_BUTTON2" in BONANZA.USES["Button_FMS1_OI"]["held"].entry


def test_the_bonanzas_fms1_ent_says_the_edm_800():
    sheet = said("black-square-bonanza")
    assert sheet["ENT"][1:] == ["FMS1: tap: EDM 800 LEAN FIND; hold: EDM 800 long press",
                                "FMS2: tap: ENT; hold: KFC 150 self-test, autopilot off only", OTHER_MODES]


def test_the_bonanzas_cockpit_functions_take_the_slots_that_send_nothing_in_every_selection():
    used, family = BONANZA.USES, FAMILIES["black-square-bonanza"]
    assert used["Button_AP_NAV"]["hold"].entry == family.DEVICE[1]["GPSS"]
    assert used["Button_FMS1_CDI"]["hold"].entry == family.DEVICE[1]["BC"]
    assert used["Button_COM1^_TOG"]["key"].entry == (f"{family.DEVICE[1]['HDG_SYNC']} (A:HEADING INDICATOR:1, "
                                                    "degrees) near dnor (>K:VOR1_SET)")
    assert used["Button_FMS2_VNAV"]["key"].entry == family.DEVICE[1]["LVL"]
    assert used["Button_FMS2_ENT"]["hold"].entry == ("(A:AUTOPILOT MASTER, Bool) ! if{ "
                                                     "20 (>L:var_AutopilotStartupCounter) }")
    assert used["Button_FMS2_MENU"]["hold"].entry is None  # MENU held 2 s is the GTN 650's long HOME
    for key, panel in (("CLR", "S_UP"), ("ENT", "S_DN")):             # the EDM 800's short and long presses
        assert used[f"Button_FMS1_{key}"]["key"].entry == family.DEVICE[1][panel]["release"]
        assert used[f"Button_FMS1_{key}"]["hold"].entry == family.DEVICE[1][panel]["long"]
    assert used["Button_FMS1_VNAV"]["key"].entry == family.DEVICE[1]["VNV"]
    assert used["Button_FMS2_CLR"]["key"].entry == family.DEVICE[2]["CLR"]
    assert used["Button_FMS2_ENT"]["key"].entry == family.DEVICE[2]["ENT"]
    assert used["Button_FMS2_MENU"]["key"].entry == family.DEVICE[2]["MENU"]
    assert used["Button_FMS2_PROC"]["key"].entry == family.DEVICE[2]["PROC"]
    # nothing in the panel's profile for unit 2's VNAV, NRST and TERR; and no hold of ⇆ in FMS1 or FMS2 in any
    # profile, as a detent that comes with its press would leave it to send that hold
    assert {"VNAV", "NRST", "TERR"} <= set(family.UNMAPPED[2])
    assert all(PROFILES[k].USES[f"Button_{m}_TOG"]["hold"].source is None for k in FAMILIES for m in ("FMS1", "FMS2"))
    assert not BONANZA.UNMAPPED
    assert used["Button_FMS2_MSG"]["hold"].entry == "(L:var_oxygenOn, Number) 0 > ! 100 * (>L:var_oxygenOn)"


def test_the_bonanzas_edm_800_takes_clr_and_ent_in_fms1_tapped_and_held():
    # STEP and LEAN FIND, on keys side by side as the EDM 800's buttons are: tapped, a short press as the key is let
    # go; held, a long press at once and nothing when let go. TDS's GTN 750 takes neither key; FMS2's CLR and ENT are
    # the GNS 430's (and PMS50's) again
    device, state = BONANZA.DEVICE, {}
    for key, side in (("CLR", "L"), ("ENT", "R")):
        assert press(state, device[f"Button_FMS1_{key}"]) == []
        assert press(state, device[f"Button_FMS1_{key}"], "release") == [(f"H:bksq_JpiButton_1_{side}_Short", None)]
        assert press(state, device[f"Button_FMS1_{key}"]) == []
        assert press(state, device[f"Button_FMS1_{key}"], "hold") == [(f"H:bksq_JpiButton_1_{side}_Long", None)]
        assert press(state, device[f"Button_FMS1_{key}"], "release") == []
    assert "Button_FMS1_CLR" not in BONANZA.UNMAPPED
    press(state, device["Button_FMS2_CLR"])
    assert press(state, device["Button_FMS2_CLR"], "release") == [
        ("H:AS430_CLR_Push", None), ("H:GTN650_2_BACK", None), ("H:GTN650_BACK", None)]
    press(state, device["Button_FMS2_ENT"])                         # a tap on release, as it has a hold (self-test)
    assert press(state, device["Button_FMS2_ENT"], "release") == [
        ("H:AS430_ENT_Push", None), ("H:GTN650_2_ENTER", None), ("H:GTN650_ENTER", None)]
    # FMS1's MENU keeps the KLN 90B's, GNS 530's and PMS50's MENU on a tap
    assert "KLN90B_ALT_Push" in device["Button_FMS1_MENU"]["release"]


# what VNV reads beside the altitudes, distance and ground speed: the airspeed against a stall speed of 60 kt and a
# Vne of 200 kt, and the sim's clock (parts.follow)
SPEEDS = {"AIRSPEED INDICATED": 140, "DESIGN SPEED VS1": 60, "AIRSPEED BARBER POLE": 200, "E:SIMULATION TIME": 1000}


def events(sent):
    """What a code sent, without the variables VNV keeps for its recalculation"""
    return [s for s in sent if not s[0].startswith("L:AvPanel_VNV")]


@pytest.mark.parametrize("key", ["g1000", "g3x", "gns", "gtn"])
def test_holding_swap_without_dimmers_leaves_the_squawk_and_saved_code_alone(key):
    device = PROFILES[key].DEVICE
    for ring in ifr1.KNOB:
        state = {f"L:{ifr1.SQUAWK_DIGIT}": 2, "L:AvionicsPanel_Squawk": 4512}
        assert press(state, device["Button_XPDR_TOG"]) == []
        assert press(state, device[f"Button_XPDR_{ring}"]) == []
        assert press(state, device["Button_XPDR_TOG"], "release") == []
        assert state[f"L:{ifr1.SQUAWK_DIGIT}"] == 2 and state["L:AvionicsPanel_Squawk"] == 4512


@pytest.mark.parametrize("key", ["g1000", "cows-da40", "g3x"])
def test_garmin_altitude_steps_have_explicit_sizes_in_both_directions(key):
    for ring, event, step in (("II", "INC", 100), ("ID", "DEC", 100), ("OI", "INC", 1000), ("OD", "DEC", 1000)):
        sent = press({**VS_ENGAGED, **IN_ALT}, PROFILES[key].DEVICE[f"Button_AP_{ring}"])
        assert sent == [(f"K:AP_ALT_VAR_{event}", step)]


@pytest.mark.parametrize("key", ["black-square-bonanza", "gns", "gtn", "carenado-c182t"])
def test_a_rate_detent_stops_vnv_before_settle_but_an_altitude_detent_does_not(key):
    p = PROFILES[key]
    for ring, window, swap in itertools.product(ifr1.KNOB, (False, True), (False, True)):
        state = {**VS_ENGAGED, NOW: 1000.5, f"L:{parts.VNV_ACTIVE}": 1, f"L:{parts.VNV_RATE}": -400,
                 f"L:{parts.VNV_NEXT}": 1030, f"L:{parts.VNV_SETTLED}": 0,
                 f"L:{ifr1.AP_MODE}": 1, f"L:{ifr1.AP_WINDOW}": 1005 if window else 0,
                 f"L:{ifr1._var('AP')}": int(swap)}
        sent = press(state, p.DEVICE[f"Button_AP_{ring}"])
        rate = window != swap
        assert state[f"L:{parts.VNV_ACTIVE}"] == (not rate)
        assert events(sent)
        if rate:
            state.update({NOW: 1001.1, "AUTOPILOT VERTICAL HOLD VAR:1": -300})
            assert run(parts.settle(), state) == []


def test_bonanza_altitude_and_pitch_steps_with_swap_do_not_cancel_vnv():
    ring = PROFILES["black-square-bonanza"].DEVICE["Button_AP_II"]
    for alt, vs, expected in ((1, 1, ("K:AP_ALT_VAR_INC", 100)), (0, 0, ("K:AP_PITCH_REF_INC_UP", None))):
        state = {**VS_ENGAGED, f"L:{ifr1.AP_MODE}": vs, "AUTOPILOT ALTITUDE LOCK": alt, "AUTOPILOT VERTICAL HOLD": vs,
                 "AUTOPILOT PITCH HOLD": 1, f"L:{parts.VNV_ACTIVE}": 1, f"L:{ifr1._var('AP')}": 1}
        assert press(state, ring) == [expected]
        assert state[f"L:{parts.VNV_ACTIVE}"] == 1


@pytest.mark.parametrize("key", ["black-square-bonanza", "gns", "gtn", "carenado-c182t"])
@pytest.mark.parametrize("reverse", [False, True])
def test_vnv_recalculation_respects_manual_changes_in_either_light_order(key, reverse):
    p = PROFILES[key]
    for master, actual, expected in ((0, -400, []), (1, -700, []), (1, -400, [-1200])):
        state = {**SPEEDS, **VS_ENGAGED, NOW: 1030.02, "AUTOPILOT MASTER": master,
                 "AUTOPILOT VERTICAL HOLD VAR:1": actual, f"L:{parts.VNV_ACTIVE}": 1,
                 f"L:{parts.VNV_RATE}": -400, f"L:{parts.VNV_NEXT}": 1030, f"L:{parts.VNV_DUE}": 1000,
                 "INDICATED ALTITUDE": 7000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000,
                 "GROUND VELOCITY": 120, "GPS WP DISTANCE": 5}
        written = []
        order = ifr1.FOLLOW[::-1] if reverse else ifr1.FOLLOW
        for light in order * 2:
            sent = run(f"{p.LEDS[light]} (>L:Out)", state, default=0)
            written.extend(v for n, v in sent if n == "K:AP_VS_VAR_SET_ENGLISH")
            state.update(sent)
        assert written == expected
        assert state[f"L:{parts.VNV_ACTIVE}"] == bool(expected)


def test_the_bonanzas_fms1_vnav_is_the_vertical_speed_calculator():
    # pressed, the rate and VS ENG (the KFC 150's VNV); let go, nothing: the rate set again stopped VNV working
    state = {"L:var_rnavDrivesHsi": 0, "L:var_RNAV_DME": 0, "L:TDSGTNXI_NextWaypointDistanceNM": 10,
             "AUTOPILOT ALTITUDE LOCK VAR:1": 5000, "INDICATED ALTITUDE": 8000, "GROUND VELOCITY": 120,
             "AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0, **SPEEDS}
    entry = BONANZA.DEVICE["Button_FMS1_VNAV"]
    rate = ("K:AP_VS_VAR_SET_ENGLISH", -600)                  # 3000 ft over 5 minutes
    assert isinstance(entry, str) and events(press(state, entry)) == [rate, ("H:kas297b_VsButton", None)]   # press


def test_the_bonanzas_holds_in_fms1_and_fms2_run_as_the_cockpit():
    device = BONANZA.DEVICE
    state = {"L:var_rnavDrivesHsi": 0, "L:var_oxygenOn": 0, "L:var_AirConditionerSwitch": 0}
    press(state, device["Button_AP_NAV"])
    assert press(state, device["Button_AP_NAV"], "hold") == [("L:var_rnavDrivesHsi", 1)]
    assert press(state, device["Button_AP_NAV"], "release") == []       # let go: nothing until pressed again
    press(state, device["Button_FMS2_MSG"])
    assert press(state, device["Button_FMS2_MSG"], "hold") == [("L:var_oxygenOn", 100)]    # the valve, fully open
    state["L:var_oxygenOn"] = 40                                                                # partly open: shut
    press(state, device["Button_FMS2_MSG"])
    assert press(state, device["Button_FMS2_MSG"], "hold") == [("L:var_oxygenOn", 0)]
    press(state, device["Button_FMS2_MSG"])
    assert press(state, device["Button_FMS2_MSG"], "release") == [("H:AS430_MSG_Push", None), ("H:GTN650_2_MSG", None),
                                                                  ("H:GTN650_MSG", None)]
    for on in (1, 0):                                  # the air conditioner, with its blower on high or off
        press(state, device["Button_FMS2_VNAV"])
        assert press(state, device["Button_FMS2_VNAV"], "hold") == [("L:var_AirConditionerSwitch", on),
                                                                    ("L:var_airConditioningBlowerSwitch", 2 * on)]
    state["L:var_dmeMode"] = 0
    press(state, device["Button_FMS2_VNAV"])
    assert press(state, device["Button_FMS2_VNAV"], "release") == [("L:var_dmeMode", 1)]   # a tap: the DME


def test_bonanza_menu_holds_the_gtns_home_down_as_long_as_it_is_held():
    # TDS's GTN takes no MENU key, and times its HOME itself (a tap its HOME page, 2 s the map): FMS1's MENU sends
    # the GTN 750's HOME key-down on press and its key-up on any release, beside its tap and hold for the other
    # navigators, and FMS2's the GTN 650's (TDS's unit 1 and unit 2 alike), beside its tap
    device = PROFILES["black-square-bonanza"].DEVICE
    menu = [("H:AS530_MENU_Push", None), ("H:GTN750_MENU", None), ("H:KLN90B_ALT_Push", None)]
    for button in ("Button_FMS1_MENU", "Button_COM1_MENU", "Button_AP_MENU"):     # and the keys on the right
        state, entry = {}, device[button]
        assert press(state, entry) == [("K:GPS_MENU_BUTTON", 2)], button
        assert press(state, entry, "release") == [*menu, ("K:GPS_MENU_BUTTON", 4)], button
        assert press(state, entry) == [("K:GPS_MENU_BUTTON", 2)], button
        assert press(state, entry, "hold") == [("H:KLN90B_ApprArm_Push", None)], button
        assert press(state, entry, "release") == [("K:GPS_MENU_BUTTON", 4)], button        # the GTN's long press
    # a tap leaves nothing set: FMS2's MENU, whose release also lets go of FMS1's HOME where it went down, then
    # sends the GTN 650's key-up alone
    state = {}
    press(state, device["Button_FMS1_MENU"])
    press(state, device["Button_FMS1_MENU"], "release")
    press(state, device["Button_FMS2_MENU"])
    assert ("K:GPS_MENU_BUTTON", 4) not in press(state, device["Button_FMS2_MENU"], "release")
    assert not any(value for name, value in state.items() if name.startswith("L:AvPanelIFR1_FMS"))
    # let go after a change of mode: the key-up still, from a key that shares FMS1's flag, so HOME is not left down
    state = {}
    press(state, device["Button_FMS1_MENU"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_COM1_MENU"], "release") == [("K:GPS_MENU_BUTTON", 4)]
    down = [("K:GPS_MENU_BUTTON", 10), ("K:GPS_MENU_BUTTON", 26)]
    up = [("K:GPS_MENU_BUTTON", 12), ("K:GPS_MENU_BUTTON", 28)]
    menu = [("H:AS430_MENU_Push", None), ("H:GTN650_2_MENU", None), ("H:GTN650_MENU", None)]
    for button in ("Button_FMS2_MENU", "Button_COM2_MENU", "Button_NAV2_MENU"):    # no hold: the tap on press
        state, entry = {}, device[button]
        assert press(state, entry) == [*down, *menu], button
        assert press(state, entry, "release") == up, button
        assert "hold" not in entry, button          # held 2 s, the GTN's long HOME, it runs nothing else
    state = {}
    press(state, device["Button_FMS2_MENU"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_COM2_MENU"], "release") == up
    assert press(state, device["Button_COM1_MENU"], "release") == []          # not FMS2's flag: nothing to unit 1
    # the GTN profile's MENU alike, its GTN's HOME alone
    state, entry = {}, PROFILES["gtn"].DEVICE["Button_FMS1_MENU"]
    assert press(state, entry) == [("K:GPS_MENU_BUTTON", 2)] and press(state, entry, "release") == [
        ("K:GPS_MENU_BUTTON", 4)]


def test_a_bezel_key_goes_only_with_one_hold_or_none():
    gtn_key = ifr1.Use(None, {"press": "2 (>K:GPS_MENU_BUTTON)", "release": "4 (>K:GPS_MENU_BUTTON)"}, None)
    menu = ifr1.Use(None, "(>H:GTN750_MENU)", None)
    assert ifr1.entry("Button_FMS1_MENU", {"key": menu, "bezel": gtn_key}).code == {     # no hold: the tap on press
        "press": "1 (>L:AvPanelIFR1_FMS1_MENU) 2 (>K:GPS_MENU_BUTTON) (>H:GTN750_MENU)",
        "release": "(L:AvPanelIFR1_FMS1_MENU, Number) if{ 4 (>K:GPS_MENU_BUTTON) } 0 (>L:AvPanelIFR1_FMS1_MENU)"}
    two_steps = ifr1.Use(ifr1.Panel(1, "VNV"), {"press": "(>K:AP_VS_ON)", "release": "(>K:AP_VS_VAR_SET_ENGLISH)"},
                         None)
    with pytest.raises(ValueError, match="bezel"):
        ifr1.entry("Button_FMS1_MENU", {"key": menu, "hold": two_steps, "bezel": gtn_key})   # a hold of two steps
    hold, talk = ifr1.Use(None, "(>H:KLN90B_ApprArm_Push)", None), ifr1.Use(None, "(>K:PILOT_TRANSMITTER_SET)", None)
    with pytest.raises(ValueError, match="bezel"):
        ifr1.entry("Button_FMS1_MENU", {"key": menu, "hold": hold, "long_hold": talk, "bezel": gtn_key})  # longer
    assert ifr1.entry("Button_FMS1_MENU", {"key": menu, "hold": hold, "bezel": gtn_key}).code["press"].endswith(
        "2 (>K:GPS_MENU_BUTTON)")                                                    # one hold: the key-down
    for button in ("Button_FMS1_TOG", "Button_FMS1_OI"):                            # not on ⇆ or a ring
        with pytest.raises(ValueError, match="bezel"):
            ifr1.entry(button, {"tap": menu, "turn": menu, "bezel": gtn_key})


@FAMILY
def test_only_vnv_holds_in_two_steps(key):
    # _with_hold() keeps two steps (the press at the hold, the release as the key is let go) for VNV's hold alone,
    # told by its source: every other hold of a press and a release is a KAP 140 key (parts.kap140_key()), which
    # goes out at once, as holds() taps it. A new hold of two steps fails here rather than go out at once unseen.
    p = PROFILES[key]
    for button, used in p.USES.items():
        hold = used.get("hold")
        if hold is None or not isinstance(hold.entry, dict):
            continue
        if hold.source == ifr1.Panel(1, "VNV"):
            assert "AP_VS_VAR_SET_ENGLISH" in p.DEVICE[button]["long"], button
            continue
        assert re.fullmatch(r"\(>H:KAP140_[A-Z]+_RELEASE\)", hold.entry["release"]), (button, hold.source)
        assert ifr1.tapped(hold.entry) in p.DEVICE[button]["hold"], button          # at once


def test_the_bonanzas_sheet_says_what_the_merged_keys_do():
    sheet = said("black-square-bonanza")
    assert sheet["MENU"][1:] == [("FMS1: tap: MENU (KLN 90B: ALT); hold: MD41 APR ARM; as long as held: "
                                  "GTN 750 HOME (held 2 s: the map)"),
                                 "FMS2: tap: MENU; as long as held: GTN 650 HOME (held 2 s: the map)", OTHER_MODES]
    assert sheet["CLR"][1] == "FMS1: tap: EDM 800 STEP; hold: EDM 800 long press"
    assert "FMS1 VNAV: VNV, to waypoint: sets VS, VS ENG" in sheet["B_ALT"]
    assert ("outer: navigator's outer right knob; ⇆ held: KLN 90B left outer knob; GNS 530 map range; GTN 750 volume"
            in sheet["FMS1"])
    assert "⇆: tap: GTN HOME" in sheet["FMS1"] and "⇆: tap: GTN HOME" in sheet["FMS2"]
    assert "FMS1 CDI: tap: GPS or VLOC (GNS, HSI, MD41); hold: BC mode" in sheet["B_AP"]
    assert "other modes: tap: NAV mode; hold: HSI source: NAV 1 or RNAV" in sheet["B_NAV"]
    assert "other modes: tap: KAS 297B VS ENG; hold: flight director (only with AP off)" in sheet["B_VS"]
    assert "⇆: tap: heading bug to the heading; HSI course to the heading; hold: yaw damper, if fitted" in sheet["COM1"]
    assert "other modes: tap: HDG mode; hold: heading bug to the heading; HSI course to the heading" in sheet["B_HDG"]
    assert "FMS2 VNAV: tap: KDI 572R DME selector, next; hold: air conditioner and blower on or off" in sheet["B_ALT"]
    assert "FMS2 MSG: tap: MSG; hold: oxygen on or off" in sheet["B_NAV"]
    assert "FMS2 PROC: PROC (GNS; PMS50 GTN: procedures)" in sheet["B_VS"]
    assert "FMS2 FPL: tap: FPL (GNS); hold: tip tank pumps: both off if either runs, else both on" in sheet["B_APR"]


# ---------------- the cheat sheet's drawing ----------------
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
    sheet = ifr1_sheet.Sheet(PROFILES[key])
    drawing = sheet.svg()
    height = float(re.search(r'viewBox="0 0 \d+ ([\d.]+)"', drawing)[1])
    assert set(sheet.boxes) == set(sheet.leads) == set(ifr1_sheet.ROUTES)
    device = (sheet.x0, sheet.y0, ifr1_sheet.BODY[0] * ifr1_sheet.S, ifr1_sheet.BODY[1] * ifr1_sheet.S)
    for name, box in sheet.boxes.items():
        x, y, w, h = box
        assert x >= 0 and x + w <= ifr1_sheet.W and y >= 0 and y + h <= height, name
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
    s = ifr1_sheet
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
    page = ifr1_card.page(BONANZA, words=True)
    assert page.count("<svg") == 1 and "<table>" not in page and "<footer>" not in page
    assert ">COM1</text>" in page and ">-D→</text>" in page and ">PROC</text>" in page


@FAMILY
def test_holding_nav_crs_and_baro_toggles_their_audio_and_pitot_heat_and_a_tap_does_what_it_did(key):
    # ⇆ held in NAV1, NAV2, CRS1, CRS2 and BARO, where it sent nothing before: a hold sends the simulator's event, a
    # tap what ⇆ sent before, on its release
    device, family = PROFILES[key].DEVICE, FAMILIES[key]
    holds = {"NAV1_TOG": "K:RADIO_VOR1_IDENT_TOGGLE", "NAV2_TOG": "K:RADIO_VOR2_IDENT_TOGGLE",
             "NAV1^_TOG": "K:MARKER_SOUND_TOGGLE", "NAV2^_TOG": "K:RADIO_DME1_IDENT_TOGGLE",
             "COM2^_TOG": "K:PITOT_HEAT_TOGGLE"}
    taps = {"NAV1_TOG": family.DEVICE[1]["NAV_SWAP"], "NAV2_TOG": family.DEVICE[2]["NAV_SWAP"],
            "NAV1^_TOG": family.DEVICE[1]["CRS_CTR"], "NAV2^_TOG": ifr1.NAV2_COURSE["TOG"].code,
            "COM2^_TOG": EXTRA[key]["Button_COM2^_TOG", "key"].code if ("Button_COM2^_TOG", "key") in EXTRA[key]
            else family.DEVICE[1]["BARO_STD"]}
    for button, event in holds.items():
        entry = device[f"Button_{button}"]
        down = f"L:AvPanelIFR1_{button.replace('^', '_Shifted')}"
        assert entry["press"] == f"1 (>{down})", button
        assert f"(>{event})" in entry["hold"] and ifr1.tapped(taps[button]) in entry["release"], button
        assert f"0 (>{down})" in device["Button_UNSHIFT_SW"], button   # let go on a change of mode or leaving shift


def test_the_bonanzas_fms2_holds_run_its_tip_tanks_prop_heat_and_fuel_pump():
    device = BONANZA.DEVICE

    def hold(key, state):
        press(state, device[f"Button_FMS2_{key}"])
        return press(state, device[f"Button_FMS2_{key}"], "hold")
    # the tip tank pumps: both off where either runs, so a hold after one was switched in the cockpit stops both
    for left, right, then in ((0, 0, 1), (1, 1, 0), (1, 0, 0), (0, 1, 0)):
        state = {"L:TipTankTransferSwitch_L": left, "L:TipTankTransferSwitch_R": right}
        assert hold("FPL", state) == [("L:TipTankTransferSwitch_L", then), ("L:TipTankTransferSwitch_R", then)]
    # the fuel boost pump, one position on from the cockpit's: off, low, high, off
    for now, then in ((0, 1), (1, 2), (2, 0)):
        assert hold("CDI", {"L:var_FUEL_Switch_Pump_1": now}) == [("L:var_FUEL_Switch_Pump_1", then)], now
    assert hold("OBS", {}) == [("B:DEICE_Propeller_1_Toggle", 1)]      # prop heat, by its input event
    state = {}
    press(state, device["Button_FMS2_OBS"])
    assert press(state, device["Button_FMS2_OBS"], "release") == [("H:AS430_OBS_Push", None)]   # a tap: the GNS's


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
@pytest.mark.parametrize("key", ["cows-da40", "carenado-c182t"])
def test_the_da40_and_c182t_hold_cdi_for_the_electric_fuel_pump(key, fms):
    device, family = PROFILES[key].DEVICE, FAMILIES[key]
    for now in (0, 1):
        state = {"B:FUEL_PUMP_1": now}
        press(state, device[f"Button_{fms}_CDI"])
        assert press(state, device[f"Button_{fms}_CDI"], "hold") == [("B:FUEL_PUMP_1_Set", not now)]
    # FMS1 the PFD, the panel's unit 2; FMS2 the MFD, its unit 1
    unit, down = PROFILES[key].UNITS[fms == "FMS2"], f"L:AvPanelIFR1_{fms}_CDI"
    assert device[f"Button_{fms}_CDI"]["release"] == f"({down}, Bool) if{{ {family.DEVICE[unit]['CDI']} }} 0 (>{down})"


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
def test_the_da40_holds_fpl_for_the_ngs_fuel_transfer_pump_and_obs_for_pitot_heat(fms):
    device = PROFILES["cows-da40"].DEVICE
    for now in (0, 1):
        state = {"L:XFER_SWITCH": now}
        press(state, device[f"Button_{fms}_FPL"])
        assert press(state, device[f"Button_{fms}_FPL"], "hold") == [("L:XFER_SWITCH", not now)]
    state = {}
    press(state, device[f"Button_{fms}_OBS"])
    assert press(state, device[f"Button_{fms}_OBS"], "hold") == [("K:PITOT_HEAT_TOGGLE", 1)]
    state = {}
    press(state, device[f"Button_{fms}_OBS"])
    assert press(state, device[f"Button_{fms}_OBS"], "release") == [("K:GPS_OBS", None)]    # a tap: the GPS's OBS
    state = {}
    press(state, device[f"Button_{fms}_FPL"])                      # a tap: the unit's own FPL, the PFD's in FMS1
    display = "PFD" if fms == "FMS1" else "MFD"
    assert press(state, device[f"Button_{fms}_FPL"], "release") == [(f"H:AS1000_{display}_FPL_Push", None)]
    assert f"{fms} FPL: tap: FPL; hold: NG fuel transfer pump on or off" in said("cows-da40")["B_APR"]
    assert f"{fms} OBS: tap: GPS OBS mode; hold: pitot heat on or off" in said("cows-da40")["B_HDG"]


def test_the_c182t_holds_only_cdi_and_vnav():
    assert set(EXTRA["carenado-c182t"]) == {(f"Button_{fms}_{key}", use) for fms in ("FMS1", "FMS2")
                                            for key, use in (("CDI", "hold"), ("VNAV", "hold"), ("VNAV", "key"))}


@FAMILY
def test_the_button_for_a_change_of_mode_lets_go_of_every_held_key_of_the_profile_and_fits(key):
    # Button_UNSHIFT_SW clears every modifier and the down flag of every key with a hold the profile has, and no
    # other key's, and lets go of a GTN key no other mode shares (the knob push), in items that each fit MobiFlight's
    # message whatever a profile adds
    p = PROFILES[key]
    clear = p.DEVICE["Button_UNSHIFT_SW"]
    held = {button for button, entry in p.DEVICE.items() if isinstance(entry, dict) and "hold" in entry}
    want = [*(f"0 (>L:AvPanelIFR1_{m})" for m in ifr1.MODIFIED)]
    for b in ifr1.BUTTONS:
        if b in held and not ifr1.like(b):              # a key on the right in another mode: its FMS key's flag
            down = ifr1._down(b.removeprefix("Button_"))
            want.append(f"0 (>L:{down})")
    want.append(f"0 (>L:{ifr1.SQUAWK_DIGIT})")                      # the squawk entry back at digit 1
    for b in ifr1.BUTTONS:                                          # a GTN key no other mode shares: its key-up
        entry = p.USES.get(b, {}).get("key", ifr1.Use(None, None, None)).entry
        gtn_key = isinstance(entry, dict) and "release" in entry and b not in held
        if b in p.DEVICE and gtn_key and not ifr1._shared(b):
            want.append(f"{ifr1._is_down(b)} if{{ {entry['release']} }} 0 (>L:{ifr1._key_down(b)})")
    assert clear == " ".join(want) and all(len(c.encode()) < 1000 for c in ifr1.pieces(clear))
    for button in held:
        assert p.DEVICE[button]["press"] == (f"{ifr1._key_mark(button)} (>L:{ifr1._key_down(button)})"
                                             f"{bezel_press(p, button)}"), button


@pytest.mark.parametrize(("key", "button"), [("g1000", "NAV1_TOG"), ("gns", "NAV2^_TOG"), ("cows-da40", "FMS2_CDI"),
                                             ("black-square-bonanza", "FMS2_ENT")])
def test_a_hold_key_let_go_after_a_change_of_mode_sends_nothing(key, button):
    device = PROFILES[key].DEVICE
    for event in ("release", "hold"):
        state = {}
        press(state, device[f"Button_{button}"])
        press(state, device["Button_UNSHIFT_SW"])                  # the mode changed with the key held
        assert press(state, device[f"Button_{button}"], event) == [], (button, event)
        state = {"AUTOPILOT MASTER": 0}                            # the Bonanza's self-test: the autopilot off
        press(state, device[f"Button_{button}"])                   # pressed and let go in one mode: it sends
        assert press(state, device[f"Button_{button}"], event, default=1), (button, event)


RIGHT = [b for b in ifr1.BUTTONS if ifr1.like(b)]                 # the keys on the right outside FMS1 and FMS2
OTHER_MODES = "other modes: as in FMS1, but in COM2, NAV2, BARO and CRS2 as in FMS2"


@FAMILY
def test_the_keys_on_the_right_do_in_every_other_mode_what_they_do_in_fms1_or_fms2(key):
    # MobiFlight 11.3.1.5's 44 buttons, the last ones: COM2, NAV2 and their shifted modes FMS2's, the rest FMS1's,
    # down to the entry and its reason, so the card and the cheat sheet can say it in one line
    assert len(RIGHT) == 44 and ifr1.BUTTONS[-44:] == tuple(RIGHT)
    p = PROFILES[key]
    marks = {}
    for button in RIGHT:
        name = ifr1.mode(button).rstrip("^")
        fms = ifr1.like(button)
        assert fms == f"Button_{'FMS2' if name in ('COM2', 'NAV2') else 'FMS1'}_{button.rsplit('_', 1)[1]}"
        assert p.USES[button] == p.USES[fms] and p.UNMAPPED.get(button) == p.UNMAPPED.get(fms), button
        entry, theirs = p.DEVICE.get(button), p.DEVICE.get(fms)
        if isinstance(entry, dict) and "hold" in entry:
            # the same, but the number its press sets in the variable they share, which its hold tests
            mark, down = ifr1._key_mark(button), ifr1._key_down(button)
            assert ifr1._key_mark(fms) == 1 and mark > 1 and down == ifr1._key_down(fms)
            bezel = bezel_press(p, fms)                       # a GTN key held down: the same key, the same unit
            assert entry["press"] == f"{mark} (>L:{down}){bezel}" and theirs["press"] == f"1 (>L:{down}){bezel}"
            assert entry["release"] == theirs["release"]
            test = ifr1._is_down(fms)
            assert entry["hold"] == theirs["hold"].replace(f"{test} 1 ==", f"{test} {mark} ==")
            marks.setdefault(fms, set()).add(mark)
        else:
            assert entry == theirs, button
    assert all(len(m) == len([b for b in RIGHT if ifr1.like(b) == fms]) for fms, m in marks.items())   # one each
    assert not any(ifr1.like(f"Button_{m}_{k}") for m in ("FMS1", "FMS2") for k in ifr1.FMS_KEYS)
    assert not ifr1.like("Button_COM1_OI") and not ifr1.like("Button_AP_VS") and not ifr1.like("Button_SHIFT_SW")


def test_a_key_on_the_right_held_through_a_change_of_mode_sends_nothing():
    # the Bonanza's CLR in COM1 is FMS1's, the EDM 800's STEP with a long press: let go or held on after a change of
    # mode, in the new mode or the old, it sends nothing, as clear() lets go of FMS1's CLR, whose flag it shares
    device = BONANZA.DEVICE
    tap = run(BONANZA.USES["Button_FMS1_CLR"]["key"].entry)
    for there in ("Button_NAV1_CLR", "Button_FMS1_CLR"):        # MobiFlight's release goes to the new mode's button
        state = {}
        press(state, device["Button_COM1_CLR"])
        press(state, device["Button_UNSHIFT_SW"])
        assert press(state, device[there], "release") == [], there
    state = {}                                                     # its hold goes to its own button
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_COM1_CLR"], "hold") == []
    state = {}                                                     # and without a change of mode, its tap
    press(state, device["Button_COM1_CLR"])
    assert press(state, device["Button_COM1_CLR"], "release") == tap


def test_a_key_on_the_right_held_through_entering_shift_sends_its_tap_or_hold():
    # the knob push into HDG lets go of ⇆ alone: CLR held in COM1 is FMS1's in HDG too, so its release there sends its
    # tap, and its hold, which MobiFlight sends to COM1's button, its long press
    device = BONANZA.DEVICE
    tap = run(BONANZA.USES["Button_FMS1_CLR"]["key"].entry)
    long = run(BONANZA.USES["Button_FMS1_CLR"]["hold"].entry)
    state = {}
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1^_CLR"], "release") == tap
    state = {}
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1_CLR"], "hold") == long
    assert press(state, device["Button_COM1^_CLR"], "release") == []      # nothing more after the hold
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1^_CLR"], "long") == long       # long release before the timer
    assert press(state, device["Button_COM1_CLR"], "hold") == []


def test_a_late_hold_of_a_key_let_go_in_another_mode_takes_no_new_press():
    # MobiFlight fires COM1's hold 0.7 s after the press even though the release went to NAV1's button: CLR pressed
    # again in NAV1 by then sends NAV1's tap, not COM1's long press; NAV1's own hold still sends its long press
    device = BONANZA.DEVICE
    tap = run(BONANZA.USES["Button_FMS1_CLR"]["key"].entry)
    long = run(BONANZA.USES["Button_FMS1_CLR"]["hold"].entry)
    for first, second in (("Button_COM1_CLR", "Button_NAV1_CLR"), ("Button_FMS1_CLR", "Button_COM1_CLR"),
                          ("Button_COM1_CLR", "Button_FMS1_CLR")):
        state = {}
        press(state, device[first])
        press(state, device["Button_UNSHIFT_SW"])
        assert press(state, device[second], "release") == []
        press(state, device[second])
        assert press(state, device[first], "hold") == [], (first, second)
        assert press(state, device[second], "release") == tap, (first, second)
        press(state, device[second])
        assert press(state, device[second], "hold") == long, (first, second)


def test_a_gtn_key_on_the_right_sends_its_key_up_where_its_unit_went_down():
    # TDS's GTN 750's D→ pressed in COM1 is FMS1's: its key-up comes from FMS1's D→ after a change of mode, as the
    # same unit's, and from FMS2's as unit 1's key-up, once
    p = PROFILES["gtn"]
    device = p.DEVICE
    assert ifr1._key_down("Button_COM1_DCT") == ifr1._key_down("Button_FMS1_DCT")
    assert ifr1._key_down("Button_COM2_DCT") == ifr1._key_down("Button_FMS2_DCT") != ifr1._key_down("Button_FMS1_DCT")
    state = {}
    down = press(state, device["Button_COM1_DCT"])
    press(state, device["Button_UNSHIFT_SW"])
    up = run(p.USES["Button_FMS1_DCT"]["key"].entry["release"])
    assert down and press(state, device["Button_FMS2_DCT"], "release") == up
    assert press(state, device["Button_FMS1_DCT"], "release") == []
    press(state, device["Button_COM1_DCT"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_FMS1_DCT"], "release") == up


def test_the_card_says_where_the_keys_on_the_right_do_what():
    page = ifr1_card.page(PROFILES["gns"])
    assert '<td rowspan="4" data-label="Other modes (all four keys)">' in page
    assert page.count(html.escape(ifr1_grid.like_text())) == 1 and "only in FMS1 and FMS2" not in page
    assert said("gns")["DCT"][-1] == OTHER_MODES


def test_the_course_follows_the_heading_round_north():
    code = BONANZA.USES["Button_COM1^_TOG"]["key"].source.own.code
    for heading, course in ((359.6, 0), (0.4, 0), (90.5, 91), (180.2, 180)):
        assert run(code, {"HEADING INDICATOR:1": heading}) == [("K:VOR1_SET", course)], heading


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_the_kap_140s_vnv_held_sets_its_rate_again_as_it_is_let_go(key):
    # as the panel's (tests/test_mobiflight.py): VS and the rate at once when held, the rate again a frame later,
    # as the key is let go after the hold; a tap sends nothing, and a release before the hold no second rate
    entry = PROFILES[key].DEVICE["Button_AP_CRSR"]
    sim = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
           "GPS WP DISTANCE": 20, "L:TDSGTNXI_NextWaypointDistanceNM": 20, "L:WTAP_VNAV_Required_VS": 0,
           "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1, **SPEEDS}
    state = dict(sim)
    press(state, entry)
    held = events(press(state, entry, "hold"))
    assert ("K:AP_PANEL_VS_ON", 0) in held and held[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)   # 4000 ft, 10 min
    assert events(press(state, entry, "long")) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert press(state, entry, "release") == []                          # once
    assert state.get(f"L:{ifr1.AP_WINDOW}", 0) == 0                        # and no tap after the hold
    state = {**sim, **VS_ENGAGED}
    press(state, entry)
    assert press(state, entry, "release") == [] and state[f"L:{ifr1.AP_WINDOW}"] == state[NOW] + ifr1.WINDOW_S
    assert PROFILES["cows-da40"].USES["Button_FMS1_VNAV"]["key"].source == ifr1.Panel(1, "VNV")
    assert PROFILES["carenado-c182t"].USES["Button_FMS1_VNAV"]["key"].source.code == (
        FAMILIES["carenado-c182t"].DEVICE[1]["VNV"]["press"])


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
def test_the_c182ts_vnav_tapped_is_vnv_and_held_the_mfds_detail(fms):
    # VNAV tapped: VNV's press on release, VS and the rate (settle() sets the rate once more as VS engages a moment
    # later); held, the MFD's Detail softkey alone, and nothing as it is let go
    entry = PROFILES["carenado-c182t"].DEVICE[f"Button_{fms}_VNAV"]
    sim = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
           "GPS WP DISTANCE": 20, "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1,
           **SPEEDS}
    state = {**sim, NOW: 1000}
    assert press(state, entry) == []
    tap = events(press(state, entry, "release"))
    assert ("K:AP_PANEL_VS_ON", 0) in tap and tap[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)       # 4000 ft, 10 min
    # the KAP 140 enters VS a moment later at the present rate: the AP HDG light's code sets VNV's once more
    vs = {**state, NOW: 1001.5, "AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT VERTICAL HOLD VAR:1": 0, FD: 0,
          f"L:{parts.VNV_SETTLED}": 0}                                       # a press it has not looked at
    sent = run(f"{PROFILES['carenado-c182t'].LEDS[ifr1.SETTLE]} (>L:Out)", dict.fromkeys(FLAGS, 0) | vs)
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in sent
    state = dict(sim)
    press(state, entry)
    detail = [("H:AS1000_MFD_SOFTKEYS_10", None)]
    assert press(state, entry, "hold") == detail
    assert press(state, entry, "long") == []
    press(state, entry)
    assert press(state, entry, "long") == detail      # release beat the timer
    assert press(state, entry, "hold") == []


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_a_kap_release_cannot_restart_a_refused_expired_or_cancelled_hold(key):
    p = PROFILES[key]
    push = p.DEVICE["Button_AP_CRSR"]
    sim = {**SPEEDS, **VS_ENGAGED, "INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000,
           "GROUND VELOCITY": 120, "GPS WP DISTANCE": 20, "L:TDSGTNXI_NextWaypointDistanceNM": 0,
           "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT VERTICAL HOLD VAR:1": -400}
    started = dict(sim)
    press(started, push)
    late_timer = dict(started)
    assert events(press(late_timer, push, "long", default=0)) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert press(late_timer, push, "hold") == []

    refused = {**started, "GPS WP DISTANCE": 0}
    assert press(refused, push, "hold") == []
    refused["GPS WP DISTANCE"] = 20
    assert press(refused, push, "long", default=0) == []
    press(started, push, "hold")
    deadline = f"L:{parts.VNV_NEXT}"
    for changes in ({NOW: 999}, {NOW: 1001}, {NOW: 1005}, {deadline: 1031}, {f"L:{parts.VNV_ACTIVE}": 0},
                    {"AUTOPILOT MASTER": 0}, {"AUTOPILOT ALTITUDE LOCK VAR:1": 12000},
                    {"GPS WP DISTANCE": 10}, {"AIRSPEED INDICATED": 195}):
        assert press({**started, **changes}, push, "long") == []
    settled = {**started, NOW: 1001.1, f"L:{parts.VNV_SETTLED}": 0}
    press(settled, parts.settle())
    settled.update({NOW: 1004.5, "AUTOPILOT VERTICAL HOLD VAR:1": -700})
    assert press(settled, push, "long") == []
    stopped = {**started, NOW: 1006, "AUTOPILOT VERTICAL HOLD VAR:1": -700}
    press(stopped, p.LEDS["AP VS"] + " (>L:Shown)", default=0)
    assert stopped[f"L:{parts.VNV_ACTIVE}"] == 0
    assert press(stopped, push, "long") == []
    started[NOW] += 0.5
    assert events(press(started, push, "long")) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert started[deadline] == 1030


def test_a_detent_after_the_ap_pushs_hold_lets_go_of_its_second_step():
    # the KAP 140's VNV held, then a ring turned with the push still down: the ring lets go of the push, its second
    # rate too, so its release sends nothing
    entry, ring = PROFILES["carenado-c182t"].DEVICE["Button_AP_CRSR"], PROFILES["carenado-c182t"].DEVICE["Button_AP_II"]
    state = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
             "GPS WP DISTANCE": 20, "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1,
             **SPEEDS}
    press(state, entry)
    assert events(press(state, entry, "hold"))[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)
    assert state[f"L:{ifr1._key_down('Button_AP_CRSR')}"] == state[NOW] + parts.VNV_INTERVAL
    state.update({**VS_ENGAGED, **IN_ALT})
    press(state, ring)
    assert state[f"L:{ifr1._key_down('Button_AP_CRSR')}"] == 0
    assert press(state, entry, "long") == [] and state.get(f"L:{ifr1.AP_WINDOW}", 0) == 0


def test_a_longer_hold_takes_the_place_of_a_hold_that_sends_nothing():
    # ⇆ of COM1 or COM2 in a profile that leaves the radio's audio unmapped: its talk hold at HOLD_MS, at once
    use = ifr1.Use
    used = {"key": use(None, "1 (>K:A)", None), "hold": use(None, None, "no audio panel"),
            "long_hold": use(None, "1 (>K:B)", None)}
    assert ifr1.holds(used) == ("1 (>K:A)", "1 (>K:B)", None)
    entry = ifr1.entry("Button_COM1_TOG", used).code
    assert set(entry) == {"press", "release", "long", "hold"} and "(>K:B)" in entry["hold"]
    both = {**used, "hold": use(None, "1 (>K:C)", None)}
    assert ifr1.holds(both) == ("1 (>K:A)", "1 (>K:C)", "1 (>K:B)")
    sent = ifr1.entry("Button_COM1_TOG", both)
    assert set(sent.code) == {"press", "release", "long", "hold"} and sent.hold_ms == ifr1.TALK_MS


def test_a_ring_with_only_a_held_use_sends_nothing_without_the_modifier():
    code = ifr1.knob("XPDR", None, "1 (>K:A)")
    assert press({}, code) == [] and press({f"L:{ifr1._var('XPDR')}": 1}, code) == [("K:A", 1)]
    assert ifr1.knob("XPDR", None, None) is None
    # in a mode whose layers swap, the held use goes out without ⇆ while the window is open
    code = ifr1.knob("AP", None, "1 (>K:A)", autopilot="gfc700")
    window = {**VS_ENGAGED, f"L:{ifr1.AP_WINDOW}": 1005}
    assert press(dict(window), code) == [("K:A", 1)] and press({**window, f"L:{ifr1._var('AP')}": 1}, code) == []


def test_a_modifier_with_a_hold_is_refused():
    used = {"tap": ifr1.Use(None, "1 (>K:A)", None), "hold": ifr1.Use(None, "1 (>K:B)", None)}
    with pytest.raises(ValueError, match="a modifier has no hold"):
        ifr1.entry("Button_AP_TOG", used)


def test_a_modifier_with_nothing_to_do_is_unmapped_with_a_reason(monkeypatch):
    # AP's ⇆ has no tap; were UP and DN unmapped, its rings would take nothing with it held: unmapped, with a reason
    uses = ifr1.uses

    def without_up_and_dn(key):
        out = uses(key)
        for ring in ifr1.KNOB:
            out[f"Button_AP_{ring}"].pop("held", None)
        return out
    monkeypatch.setattr(ifr1, "uses", without_up_and_dn)
    p = ifr1.build("g1000")
    assert "Button_AP_TOG" not in p.DEVICE and p.UNMAPPED["Button_AP_TOG"] == ifr1.NOTHING_TO_DO
    assert "Turned" not in p.DEVICE["Button_AP_II"]                      # its rings mark no turn for it


def test_an_entry_that_tells_a_tap_from_a_hold_cannot_go_out_at_once():
    with pytest.raises(ValueError, match="cannot go out at once"):
        ifr1.tapped({"press": "1 (>K:A)", "long": "1 (>K:B)"})


def test_an_entry_that_tells_a_tap_from_a_hold_goes_as_it_is(monkeypatch):
    # a key without a hold of the IFR-1's on a panel entry with its own (the Bonanza's SHIFT, UP: the EDM 800's short
    # press on release, its long one on a release after a hold): MobiFlight's long release keeps the two apart
    edm = FAMILIES["black-square-bonanza"].DEVICE[1]["S_UP"]
    assert set(edm) == {"release", "long"}
    extra = ifr1.EXTRA["black-square-bonanza"]
    monkeypatch.setitem(ifr1.EXTRA, "black-square-bonanza",
                        lambda: {**extra(), ("Button_FMS2_DCT", "key"): ifr1.Panel(1, "S_UP")})
    p = ifr1.build("black-square-bonanza")
    assert "hold" not in p.USES["Button_FMS2_DCT"] and p.DEVICE["Button_FMS2_DCT"] == edm
    assert profile.actions(p.DEVICE["Button_FMS2_DCT"]) == {"onRelease": edm["release"], "onLongRelease": edm["long"]}


@pytest.mark.parametrize(("first", "second", "unit"), [("gtn750-tds1", "gns430", 1), ("gtn750-tds1", "none", 1),
                                                       ("gns530", "gtn650-tds2", 2), ("none", "gtn650-tds2", 2)])
def test_a_gtn_paired_with_another_navigator_releases_keys_on_mode_change(monkeypatch, first, second, unit):
    family = compose("Mixed", parts.KAP140_AUTOPILOT, parts.BENDIX_KING, *navigators(first, second))
    monkeypatch.setitem(FAMILIES, "mixed", family)
    device = ifr1.build("mixed").DEVICE
    for key in ("DCT", "MENU"):
        state = {}
        button = device[f"Button_COM{unit}_{key}"]
        assert press(state, button)
        expected = press(dict(state), button, "release")
        assert len(expected) == 1 and press(state, device["Button_UNSHIFT_SW"]) == expected
        assert press(state, button, "release") == []
        assert press(state, device["Button_UNSHIFT_SW"]) == []


def test_the_errors_of_a_profile_the_tables_do_not_fit():
    # a part missing, an XPDR MODE of another shape, parts that make no profile
    family = FAMILIES["g1000"]
    with pytest.raises(ValueError, match="has no navigator part"):
        ifr1.part(type("F", (), {"NAME": "X", "PIECES": ()}), "navigator")
    odd = type("F", (), {"NAME": "X", "DEVICE": {1: {"XPDR_MODE": "1 (>K:XPDR_ON)"}}})
    with pytest.raises(ValueError, match="X: XPDR_MODE is not of the tables' shape"):
        ifr1.transponder_mode(odd, True)
    unmapped = type("F", (), {"NAME": "X", "DEVICE": {1: {}}})
    assert ifr1.transponder_mode(unmapped, True) == ifr1.Panel(1, "XPDR_MODE")      # its reason, as any panel key's
    with pytest.raises(ValueError, match="needs one autopilot, one cockpit"):
        compose("x", *(p for p in family.PIECES if p.KIND != "cockpit"))


def test_the_buttons_that_let_go_are_named_by_what_they_do():
    project = ifr1.project(BONANZA)
    names = {}
    for i in project["ConfigFiles"][0]["ConfigItems"]:
        if i["Type"] == "InputConfigItem":
            names.setdefault(i["Device"]["Name"], i["Name"])               # a button's first item
    assert names["Button_UNSHIFT_SW"] == (
        "UNSHIFT_SW: lets go of ⇆ and the held keys of every mode, squawk digit 1 again (1 of 2)")
    assert names["Button_SHIFT_SW"] == "SHIFT_SW: lets go of ⇆ in the modes with a shift"
    assert names["Button_AP_APR"] == "AP_APR: AP_APR_HOLD, AUTO_THROTTLE_TO_GA"      # GA held in the Bonanza


def test_tds_gtns_take_their_volume_by_their_part():
    # the GTN profile's units, TDS's GTNs; not the Bonanza's tablet selections (bonanza_extra()) or another navigator
    assert [ifr1.tds_gtn(FAMILIES["gtn"], u) for u in (1, 2)] == ["GTN 750", "GTN 650"]
    assert not any(ifr1.tds_gtn(FAMILIES[k], u) for k in FAMILIES if k != "gtn" for u in (1, 2))


def test_the_bonanzas_self_test_runs_with_the_autopilot_off_only():
    code = BONANZA.USES["Button_FMS2_ENT"]["hold"].entry
    assert run(code, {"AUTOPILOT MASTER": 0}) == [("L:var_AutopilotStartupCounter", 20)]
    assert run(code, {"AUTOPILOT MASTER": 1}) == []


def test_a_plus_that_sends_nothing_is_unmapped_with_the_panels_reason():
    family = FAMILIES["g1000"]
    table = {**family.DEVICE, 1: {k: v for k, v in family.DEVICE[1].items() if k != "MENU"}}
    unmapped = {**family.UNMAPPED, 1: {**family.UNMAPPED[1], "MENU": "a reason"}}
    used = ifr1.resolve(table, type("F", (), {"UNMAPPED": unmapped}), ifr1.Plus(ifr1.Panel(1, "MENU"),
                                                                                ifr1.Own("nothing", "")))
    assert used.entry is None and used.reason == "a reason"


def test_the_gtn_profile_puts_tds_home_on_menu_and_its_volume_push_on_ent():
    # MENU the GTN's HOME, held as long as the key (2 s: the map), as the Bonanza's; ENT the volume knob's push, a
    # tap, down and up at once, as the panel sends its RANGE push: held 2 s, it would tune 121.5; CLR nothing, as the
    # volume is the outer ring's with ⇆ held
    p = PROFILES["gtn"]
    for mode, value in (("FMS1", 0), ("FMS2", 24)):           # TDS's GTN 750Xi unit 1, GTN 650Xi unit 2
        state, menu = {}, p.DEVICE[f"Button_{mode}_MENU"]
        assert press(state, menu) == [("K:GPS_MENU_BUTTON", value + 2)] and "hold" not in menu
        assert press(state, menu, "release") == [("K:GPS_MENU_BUTTON", value + 4)]
        assert f"Button_{mode}_CLR" in p.UNMAPPED
        assert press({}, p.DEVICE[f"Button_{mode}_ENT"]) == [("K:GPS_BUTTON1", value + 2), ("K:GPS_BUTTON1", value + 4)]
        assert isinstance(p.DEVICE[f"Button_{mode}_ENT"], str)                 # nothing held, nothing on release


@FAMILY
def test_every_flag_a_hold_tests_is_let_go_on_a_change_of_mode(key):
    # independent of how build() finds the keys with a hold: each IFR-1 flag a hold, or a release after one, reads
    # goes to 0 in Button_UNSHIFT_SW
    device = PROFILES[key].DEVICE
    clear = device["Button_UNSHIFT_SW"]
    for button, entry in device.items():
        # the release too where there is a hold: the second step of a hold of two (the KAP 140's VNV)
        for event in ("long", "hold", "release"):
            if isinstance(entry, dict) and event in entry and (event != "release" or "hold" in entry):
                # a flag of its own (Bool), or one shared with the keys on the right (Number, 1 ==)
                for flag in re.findall(r"\(L:(AvPanelIFR1_\w+), (?:Bool|Number)\)(?: \d+ ==)? "
                                       r"(?:\(L:\w+, Bool\) ! and )?if\{", entry[event]):
                    # a GTN key held down: its key-up still goes out (clear()), also on the release of the other
                    # FMS key's buttons
                    twin = ifr1.other_fms(button) if event in ("release", "long") else None
                    if not flag.endswith("_Bezel") and not (twin and flag == ifr1._key_down(twin)):
                        assert f"0 (>L:{flag})" in clear, (button, flag)


def test_pms50_gtns_in_unit_1_and_unit_2_share_no_event():
    # PMS50 names its GTN on COM 1 / NAV 1 GTN750_ or GTN650_, on COM 2 / NAV 2 GTN750_2_ or GTN650_2_: two GTNs of a
    # model drive one each; only the Bonanza, whose guide names its GTN 650 GTN650_, sends that beside it
    from mobiflight.families import gtn
    def events(model, unit):
        return {e for table in gtn.pms50(model, unit).DEVICE.values() for entry in table.values()
                for code in profile.actions(entry).values() for e in re.findall(r"\(>H:([\w-]+)\)", code)}
    for first, second in itertools.product(("750", "650"), repeat=2):
        assert events(first, 1) and not events(first, 1) & events(second, 2), (first, second)


def test_the_gtn_sheet_says_which_key_is_home():
    sheet = said("gtn")
    assert sheet["MENU"][1:3] == ["FMS1: GTN 750 HOME (held 2 s: the map)", "FMS2: GTN 650 HOME (held 2 s: the map)"]
    assert sheet["FMS1"][1] == "outer: large knob; ⇆ held: GTN 750 volume"


def test_the_hold_rules_name_the_modes_in_words():
    assert ifr1_grid.listed(["XPDR"]) == "XPDR" and ifr1_grid.listed(["A", "B", "C"]) == "A, B and C"
    rules = ifr1_grid.hold_rules()
    assert f"held (in {ifr1_grid.listed(ifr1.QUICK)} only within" in rules and "( and" not in rules


@FAMILY
def test_a_cheat_sheet_says_each_rule_once_and_the_reasons_only_where_there_are(key):
    page = ifr1_card.page(PROFILES[key], words=True)
    diagram, controls = page.split("</figure>")
    for view in (diagram, controls):
        assert view.count("A ring") == 1 and view.count(f"only within {ifr1_grid.seconds(ifr1.HOLD_MS)}") == 1
    assert ("for the reason below" in page) == ('<li value="1">' in page)          # the first of the reasons


@FAMILY
def test_the_card_shows_crs2_and_crs1_ten_steps_alike_and_a_hold_without_its_panel_key(key):
    page, sheet = ifr1_card.page(PROFILES[key]).replace("<wbr>", ""), ifr1_card.page(PROFILES[key], words=True)
    assert "VOR2_OBI_INC\u00a0×10" in page and "VOR2_OBI_DEC\u00a0×10" in page  # CRS2's outer ring, as CRS1's
    assert "hold: CLR held" not in html.unescape(re.sub(r"<[^>]+>", "", sheet))  # the panel's amber legend's words
    for button, reason in PROFILES[key].UNMAPPED.items():
        assert button not in PROFILES[key].DEVICE, (button, reason)
    offered = {u.reason for b, used in PROFILES[key].USES.items() if b in PROFILES[key].DEVICE
               for u in used.values() if u.reason}
    assert not any(r.endswith("free for your own mapping") for r in offered)     # a mapped button is not free


def test_the_pages_speak_of_the_ifr1s_keys_and_both_units_alike():
    page = ifr1_card.page(PROFILES["g1000"])
    assert "<th>D→</th>" in page and "<th>DCT</th>" not in page
    gns = said("gns")
    assert "clockwise zooms out" in gns["FMS1"][2] and "clockwise zooms out" in gns["FMS2"][2]
    assert any(row.startswith("push: tap: ") and "hold: VNV, " in row for row in said("gns")["AP"])
