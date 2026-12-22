"""The Octavi IFR-1's profiles (mobiflight/ifr1/): the buttons are MobiFlight's, every one is mapped or unmapped with a
reason, every use sends its panel source's code, and the new code (squawk pairs, NAV 2's course, the ⇆ modifier, the
lights) does what it says when run as the simulator's RPN. The holds and changes of mode are in test_holds.py, the
Bonanza's own uses in test_bonanza.py, VNV in test_vnv.py, the project and the command line in test_project.py, and
the pages in test_card.py and test_sheet.py."""
import itertools
import re

import pytest

from mobiflight import buttonmap, families, ifr1, mfproj, pages
from mobiflight.families import FAMILIES, aircraft, shared, vnv
from mobiflight.families.model import compose
from mobiflight.families.rpn import KEPT_AT, forget
from mobiflight.ifr1 import autopilots, codegen, hardware, layout, lights, panel_map, settings, sources
from tests import rpn
from tests.common import (
    BONANZA_IFR1,
    DA40,
    EXTRA,
    FAMILY,
    FD,
    FLAGS,
    GARMIN_APR,
    GARMIN_NAV,
    IN_ALT,
    PROFILES,
    SIM_TIME,
    SPEEDS,
    VS_ENGAGED,
    bezel_events,
    events,
    press,
)
from tests.rpn import READ, TOKEN, every_path, run, sets, well_formed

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


def profile_codes(key):
    """(button, event, code) for every code of an IFR-1 profile, as its items send them (the let-go of the held keys
    in pieces, ifr1.pieces())"""
    return [(button, event, piece) for button, entry in PROFILES[key].DEVICE.items()
            for event, code in mfproj.actions(entry).items()
            for piece in (ifr1.pieces(code) if button.endswith("SHIFT_SW") else [code])]


def test_the_buttons_are_mobiflights():
    assert tuple(f"Button_{name}" for name in HANDLER.split()) == hardware.BUTTONS


def test_the_tables_name_what_there_is():
    # a key no profile, part or button has would be read by nothing: the tables by profile name profiles, those by
    # part the parts the profiles are made of, TABLE the IFR-1's buttons and the panel's; and a table every profile or
    # part needs has its entry, so a new one fails here rather than deep in a build (a missing Autopilot fails the
    # build itself, layout.uses()). A key is of the form whose files rolling.sh keeps and removes
    assert all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key) for key in FAMILIES)
    assert set(settings.SETTINGS) <= set(FAMILIES)
    assert set(pages.wording.WORDS) == set(FAMILIES)
    pieces = {f"{p.KIND}-{p.KEY}" for family in FAMILIES.values() for p in family.PIECES}
    assert all(p.COURSE for family in FAMILIES.values() for p in family.PIECES if p.KIND == "cockpit")
    assert {f"autopilot-{key}" for key in autopilots.AUTOPILOTS} == {p for p in pieces if p.startswith("autopilot-")}
    assert set(panel_map.FMS_UNITS) <= pieces
    buttons = set(hardware.BUTTONS)
    for name, keys in panel_map.TABLE.items():
        for key, uses in keys.items():
            assert f"Button_{name}_{key}" in buttons, (name, key)
            for use, source in uses.items():
                panel = getattr(source, "panel", source)                    # a Times or Plus source's panel button
                if isinstance(panel, ifr1.Panel):
                    assert panel.button in buttonmap.DEVICE[panel.device], (name, key, use)
    assert set(panel_map.TOG_HOLDS) <= buttons and set(hardware.SHIFT_BUTTONS) <= buttons


def test_a_profile_whose_autopilot_has_no_rules_names_it(monkeypatch):
    monkeypatch.delitem(autopilots.AUTOPILOTS, "kap140")
    with pytest.raises(ValueError, match=r"gns: no Autopilot for 'kap140' in AUTOPILOTS"):
        ifr1.build("gns")


@FAMILY
def test_the_ifr1s_own_state_is_read_where_it_is_written(key):
    # an L: variable of the IFR-1's own (hardware.STATE) read but never written is 0 for good, as a misspelt name
    # would be; one written but never read costs message bytes for nothing
    p = PROFILES[key]
    code = " ".join([*(c for e in p.DEVICE.values() for c in mfproj.actions(e).values()), *p.LEDS.values()])
    reads = set(re.findall(rf"\(L:({hardware.STATE}\w*), \w+\)", code))
    writes = set(re.findall(rf"\(>L:({hardware.STATE}\w*)\)", code))
    assert reads and reads == writes, (sorted(reads - writes), sorted(writes - reads))


@FAMILY
def test_every_button_is_mapped_or_unmapped_with_a_reason(key):
    p = PROFILES[key]
    assert not set(p.DEVICE) & set(p.UNMAPPED)
    assert set(p.DEVICE) | set(p.UNMAPPED) == set(hardware.BUTTONS)
    assert all(isinstance(r, str) and r for r in p.UNMAPPED.values())
    assert "Button_SHIFT_SW" in p.DEVICE and "Button_UNSHIFT_SW" in p.DEVICE


@FAMILY
def test_codes_are_well_formed(key):
    # as the panel's (test_mobiflight.test_codes_are_well_formed): known tokens, closed blocks, something set, no
    # "@", room in MobiFlight's 1024-byte message, and the stack as found down every way of its blocks
    for *_, code in profile_codes(key):
        well_formed(code)
        every_path(code)
    for code in PROFILES[key].LEDS.values():         # a light's code leaves its value: stored here to be checked
        well_formed(f"{code} (>L:Out)")
        every_path(f"{code} (>L:Out)")


# the L: variables a key on the right goes down on, once (codegen.shared_key() is linear in the buttons)
KEY_DOWN = frozenset(f"L:{codegen.key_down(b)}" for b in hardware.BUTTONS if codegen.shared_key(b))


def unit_of(variable):
    """The unit a variable is read in: as the tables' (rpn.unit()), the IFR-1's own state a flag, as a key that is
    down, but its squawk digit, its AP rings' window and mode and the keys on the right's shared flags, numbers"""
    if variable == f"L:{hardware.SQUAWK_DIGIT}":
        return "number"                                  # the IFR-1's squawk digit selected, 0 to 3
    if variable in (f"L:{autopilots.AP_WINDOW}", f"L:{autopilots.AP_MODE}", f"L:{lights.STANDBY_FOLLOW}",
                    f"L:{lights.FORGET_AT}"):
        return "number"                                  # the sim's time a window closes at; a mode
    if variable in KEY_DOWN or variable == "L:AvPanelIFR1_AP_CRSR":
        return "number"                                  # the button a key on the right went down on (key_mark())
    if hardware.STATE in variable:
        return "bool"
    return rpn.unit(variable)


@FAMILY
def test_reads_use_the_unit_of_their_kind(key):
    # as the tables' (tests/rpn.py's unit()): the squawk as its digits, a course in degrees, a flag as a bool
    reads = [code for *_, code in profile_codes(key)] + list(PROFILES[key].LEDS.values())
    for code in reads:
        for token in TOKEN.findall(code):
            read = READ.fullmatch(token)
            if read and not read[3]:
                variable = read[1].split(":")[0] if read[1] else read[2] or read[4]
                unit = token.rsplit(", ", 1)[1][:-1].lower()
                # VNV's flag tells 2 from 1 too, where VNV follows a required rate (vnv.VNV_ON_REQUIRED)
                assert unit == unit_of(variable) or token == f"(L:{vnv.VNV_ACTIVE}, Number)", token


def sent_by(p, button, use):
    """What an IFR-1 button sends for one of its uses, run as MobiFlight sends its events (every variable 1): a
    detent alone or with ⇆ held, a key pressed and let go, held, or held TALK_MS; None where its entry has no event
    for it"""
    entry, state = p.DEVICE[button], {}
    if hardware.is_ring(button) and ifr1.mode(button) == "AP":
        state[f"L:{autopilots.AP_MODE}"] = {"kap140": 0, "kfc150": 1}.get(p.AUTOPILOT, 3)
    if use == "held":            # ⇆ held (a window of SWAPPED reads 0 here: closed, so its rings are not swapped)
        state[f"L:{hardware.state_var(ifr1.mode(button))}"] = 1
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
                    reason = sources.own_words(rest[u.source.button])     # not free where the button sends
                    reason = sources.taken(reason) if button in p.DEVICE else reason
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
    for key, (ring, way) in itertools.product(FAMILIES, (("OI", "UP"), ("OD", "DN"))):
        used = PROFILES[key].USES
        assert used[f"Button_COM1^_{ring}"]["turn"].source == ifr1.Times(ifr1.Panel(1, f"HDG_1_{way}"), 10), key
        assert used[f"Button_NAV1^_{ring}"]["turn"].source == (
            ifr1.Panel(1, f"CRS_10_{way}") if key == "g3x" else ifr1.Times(ifr1.Panel(1, f"CRS_1_{way}"), 10)), key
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


@FAMILY
def test_each_row_takes_its_panel_button(key):
    used = PROFILES[key].USES
    for (button, use), (device, name) in ROWS.items():
        source = used[button][use].source
        if isinstance(source, ifr1.Own) and (button, use) in EXTRA[key]:     # the profile's own in place of it
            continue
        if (button, name) in ifr1.TENFOLD and isinstance(source, ifr1.Times):    # 10° as ten 1° steps
            source, name = source.panel, ifr1.TENFOLD[button, name]
        if isinstance(source, ifr1.Plus) and ((button, use) in EXTRA[key] or (     # the panel's, and the profile's own
                settings.of(key).STANDBY_FOLLOWS and name.startswith("BARO_"))):    # or the standby following
            source = source.panel
        assert source == ifr1.Panel(device, name), (button, use)
    vs = autopilots.kap140_vs() if PROFILES[key].AUTOPILOT == "kap140" else ifr1.Panel(1, "VS")
    assert used["Button_AP_VS"]["key"].source == vs
    up, down = autopilots.AUTOPILOTS[PROFILES[key].AUTOPILOT].rings or (ifr1.Panel(1, "UP"), ifr1.Panel(1, "DN"))
    assert used["Button_AP_OI"]["held"].source == ifr1.Times(up, autopilots.AP_COARSE)
    assert used["Button_AP_OD"]["held"].source == ifr1.Times(down, autopilots.AP_COARSE)
    assert (used["Button_AP_II"]["held"].source, used["Button_AP_ID"]["held"].source) == (up, down)
    for ring, own in panel_map.NAV2_COURSE.items():
        assert used[f"Button_NAV2^_{ring}"]["key" if ring == "TOG" else "turn"].source == own
    table = families.tables(FAMILIES[key])
    for ring, own in (("OI", panel_map.squawk_select(1)), ("OD", panel_map.squawk_select(-1)),
                      ("II", panel_map.squawk_digit(table, "UP")), ("ID", panel_map.squawk_digit(table, "DN"))):
        assert used[f"Button_XPDR_{ring}"]["turn"].source == own
    for button in ("Button_AP_TOG", "Button_XPDR_TOG", "Button_FMS1_TOG", "Button_FMS2_TOG"):
        assert used[button]["hold"].source is None, button               # a modifier has no hold
    assert used["Button_AP_CRSR"]["key"].source == autopilots.window_toggle(ifr1.part(FAMILIES[key], "autopilot"))


@FAMILY
def test_fms1_and_fms2_take_their_units_keys_and_knob(key):
    used, p = PROFILES[key].USES, PROFILES[key]
    keys = {"DCT": "DIRECT", "MENU": "MENU", "CLR": "CLR", "ENT": "ENT", "CDI": "CDI", "OBS": "OBS", "MSG": "MSG",
            "FPL": "FPL", "VNAV": "VNAV", "PROC": "PROC", "CRSR": "FMS_CRSR"}
    rings = {"OI": "FMS_OUTER_CW", "OD": "FMS_OUTER_CCW", "II": "FMS_INNER_CW", "ID": "FMS_INNER_CCW"}
    for mode, unit in zip(("FMS1", "FMS2"), p.UNITS, strict=True):
        tds = layout.tds_gtn(FAMILIES[key], unit)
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
            elif ifr1_key == "VNAV" and autopilots.AUTOPILOTS[p.AUTOPILOT].vnav:   # the GFC 700's and GFC 500's VNV
                assert source == ifr1.Panel(1, "VNV"), mode
                continue
            assert source == ifr1.Panel(unit, panel), (mode, ifr1_key)
        assert used[f"Button_{mode}_TOG"]["tap"].source == ifr1.Panel(unit, "HOME")
        shift = "S_" if unit == 2 else ""
        ways = {"II": "CW", "ID": "CCW"}
        if ifr1.part(FAMILIES[key], "cockpit") == "g1000":        # no volume knob: the outer ring as the inner
            ways |= {"OI": "CW", "OD": "CCW"}
        for ring, way in ways.items():
            assert used[f"Button_{mode}_{ring}"]["held"].source == ifr1.Panel(1, f"{shift}RANGE_{way}"), (mode, ring)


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
        long = f"0 (>L:{hardware.state_var(name)})" if name in ifr1.QUICK else entry and entry["release"]
        let_go = f"0 (>L:{hardware.state_var(name)})"
        assert entry is None or (entry["long"] == long and entry["long"].endswith(let_go)), name


@FAMILY
def test_the_ifr1_keeps_its_state_apart_from_the_panels(key):
    # every L: variable a code sets beyond the panel codes it sends is one of the IFR-1's own (the squawk pairs
    # forget the code VFR kept, as the panel's digits do, and VFR keeps it in L:AvionicsPanel_Squawk)
    p = PROFILES[key]
    for button, entry in p.DEVICE.items():
        code = " ".join(mfproj.actions(entry).values())
        for u in p.USES[button].values():
            if isinstance(u.source, ifr1.Panel) and u.entry is not None:
                code = code.replace(ifr1.tapped(u.entry), "")
            elif isinstance(u.source, ifr1.Own) and u.source in EXTRA[key].values():   # the aircraft's own state
                for part in (u.entry.values() if isinstance(u.entry, dict) else (u.entry,)):
                    code = code.replace(part, "")
        for name in re.findall(r"\(>L:([A-Za-z0-9_]+)\)", code):
            # and VNV's own (vnv.follow); BARO's outer ring forgets the setting STD kept, as the panel's steps do
            ok = ("AvionicsPanel_Squawk_Kept", "AvionicsPanel_Squawk", shared.KEPT_BARO, "AvionicsPanel_Standby_Baro")
            assert name.startswith(("AvPanelIFR1_", "AvPanel_VNV")) or name in ok, (button, name)


# ---------------- what the codes do ----------------
DIGIT = f"L:{hardware.SQUAWK_DIGIT}"


@pytest.mark.parametrize(("digit", "step", "want"), [(0, 1, 1), (1, 1, 2), (2, 1, 3), (3, 1, 3), (3, -1, 2),
                                                      (1, -1, 0), (0, -1, 0)])
def test_the_xpdr_outer_ring_selects_the_digit_and_stops_at_both_ends(digit, step, want):
    # as the panel's outer ring (its docs/using/controls.md): digit 1 to 4, stopping at 1 and 4, nothing sent
    assert run(panel_map.squawk_select(step).code, {DIGIT: digit}) == [(DIGIT, want)]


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
        return sources.resolve(None, None, source).entry
    assert run(code(panel_map.NAV2_COURSE["OI"])) == [("K:VOR2_OBI_INC", None)] * 10
    assert run(code(panel_map.NAV2_COURSE["OD"])) == [("K:VOR2_OBI_DEC", None)] * 10
    assert run(panel_map.NAV2_COURSE["II"].code) == [("K:VOR2_OBI_INC", None)]
    assert run(panel_map.NAV2_COURSE["ID"].code) == [("K:VOR2_OBI_DEC", None)]
    assert run(panel_map.NAV2_COURSE["TOG"].code, {"NAV HAS LOCALIZER:2": 0, "NAV HAS NAV:2": 1, "NAV RADIAL:2": 90}) \
        == [("K:VOR2_SET", 270)]


FLC, LVL = FAMILIES["cows-da40"].DEVICE[1]["FLC"], FAMILIES["cows-da40"].DEVICE[1]["LVL"]


def test_a_tap_of_the_modifier_sends_its_tap():
    state = {"L:AvionicsPanel_G1000_Engine": 0, "L:AvionicsPanel_G1000_Engine_KeptAt": 0, SIM_TIME: 50,
             "E:ABSOLUTE TIME": 1_000_050}
    assert press(state, DA40["Button_AP_TOG"]) == []
    assert press(state, DA40["Button_AP_TOG"], "release") == []                 # AP's ⇆ has no tap
    assert state["L:AvPanelIFR1_AP"] == 0
    assert press(state, DA40["Button_FMS1_TOG"]) == []
    assert press(state, DA40["Button_FMS1_TOG"], "release") == [                # HOME: the MFD's engine page
        ("L:AvionicsPanel_G1000_Engine", 1), ("L:AvionicsPanel_G1000_Engine_KeptAt", 1_000_050),
        ("H:AS1000_MFD_SOFTKEYS_1", None)]


@pytest.mark.parametrize("name", [m for m in ifr1.MODIFIED if m != "AP"])    # AP's ⇆ has no tap
def test_a_modifier_held_without_a_turn_sends_its_tap(name):
    # ⇆ held HOLD_MS or longer and let go without a detent: its tap all the same, as a slow HOME; but XPDR's
    # (QUICK), whose tap squawks VFR, sends nothing then, so a press of the dimmers given up leaves the code
    state = {"TRANSPONDER CODE:1": 1234, "L:AvionicsPanel_Squawk_Kept": 0, "L:AvionicsPanel_G1000_Engine": 0,
             "L:AvionicsPanel_G1000_Engine_KeptAt": 0, SIM_TIME: 50, "E:ABSOLUTE TIME": 1_000_050}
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
    state = {"AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1, FD: 0,
             SIM_TIME: 1000}
    state[f"L:{autopilots.AP_MODE}"] = 2
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_ALT_VAR_INC", 1000)]
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_SPD_VAR_INC", None)]       # clockwise speeds FLC up
    assert press(state, DA40["Button_AP_TOG"], "release") == []
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


def watch(state, key):
    """The AP Master light's watch of the AP rings' window run once, as MobiFlight runs its code over and over"""
    assert press(state, autopilots.window_watch(ifr1.part(FAMILIES[key], "autopilot"))) == []


def test_after_vs_or_flc_engages_the_ap_rings_set_the_reference_for_a_while():
    # VS engaged, as the AP Master light sees it: the rings set the rate at once, as the UP and DN keys do, the outer
    # ring 500 ft/min a detent, the inner 100, and ⇆ held the altitude to level off at; each detent of the rate keeps
    # the window open 5 s more, and after it the rings set the altitude again
    state = dict(VS_ENGAGED)
    watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_VS_VAR_INC", None)] * 5
    state[SIM_TIME] = 1004
    assert press(state, DA40["Button_AP_ID"]) == [("K:AP_VS_VAR_DEC", None)]          # open until 1009
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_OI"]) == [("K:AP_ALT_VAR_INC", 1000)]
    for state[SIM_TIME] in (1008, 1012, 1016):                       # ⇆ held through the 5 s: on the altitude still
        assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    assert press(state, DA40["Button_AP_TOG"], "release") == []
    press(state, DA40["Button_AP_TOG"])                          # ⇆ held through the 5 s before any detent
    for state[SIM_TIME] in (1018, 1022, 1026):
        watch(state, "cows-da40")
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]
    press(state, DA40["Button_AP_TOG"], "release")
    state[SIM_TIME] = 1030
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_VS_VAR_INC", None)]          # open until 1035
    state[SIM_TIME] = 1035.5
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
            state[f"L:{autopilots.AP_MODE}"] = -1
        watch(state, key)
        rings = PROFILES[key].DEVICE
        assert press(dict(state), rings["Button_AP_II"]) == panel_sends(key, "UP", state)
        assert press({**state, SIM_TIME: 1006}, rings["Button_AP_II"]) == panel_sends(key, "ALT_100_UP", {})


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
    state[SIM_TIME] = 1010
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
    assert state[f"L:{autopilots.AP_WINDOW}"] == state[SIM_TIME] + autopilots.WINDOW_S
    tap(state, key)
    watch(state, key)
    assert state[f"L:{autopilots.AP_WINDOW}"] == 0


def test_tapping_at_the_exact_end_of_the_window_opens_it_again():
    state = dict(VS_ENGAGED)
    watch(state, "cows-da40")
    state[SIM_TIME] = state[f"L:{autopilots.AP_WINDOW}"]
    assert tap(state, "cows-da40") == []
    assert state[f"L:{autopilots.AP_WINDOW}"] == state[SIM_TIME] + autopilots.WINDOW_S


def test_the_ap_knob_push_opens_nothing_out_of_vs_and_flc():
    # in ALT hold or with the autopilot off the rings stay on the altitude: the panel's UP and DN would step nothing
    # there on the GFC 700, and every detent would keep the window open
    for flags in ({"AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT ALTITUDE LOCK": 1}, {"AUTOPILOT MASTER": 0}):
        state = {**VS_ENGAGED, **flags}
        watch(state, "cows-da40")
        tap(state, "cows-da40")
        assert state[f"L:{autopilots.AP_WINDOW}"] == 0
        assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


def test_a_turn_with_the_ap_knobs_push_down_lets_go_of_it():
    # a detent with the push down: neither its tap nor VNV (its hold) comes with a turn; a change of mode between its
    # press and release toggles nothing either
    push = DA40["Button_AP_CRSR"]
    for between in (DA40["Button_AP_OI"], DA40["Button_UNSHIFT_SW"]):
        state = {**VS_ENGAGED, f"L:{autopilots.AP_MODE}": 1}
        press(state, push)
        press(state, between)
        assert press(state, push, "hold") == [] and press(state, push, "release") == []
        assert state.get(f"L:{autopilots.AP_WINDOW}", 0) == 0
    state = {}
    press(state, push)
    assert press(state, push, "hold") == [("H:AS1000_VNAV_TOGGLE", None)]


def test_a_window_left_from_an_earlier_flight_closes():
    # a flight reloaded starts the sim's clock again: a window that ends more than 5 s ahead is closed by the watch,
    # though the mode has not changed
    state = {**VS_ENGAGED, SIM_TIME: 3600}
    watch(state, "cows-da40")
    assert state[f"L:{autopilots.AP_WINDOW}"] == 3605
    state[f"L:{autopilots.AP_WINDOW}"] = 3605.000001                 # the sim's time + 5 − the same time, rounded up
    watch(state, "cows-da40")
    assert state[f"L:{autopilots.AP_WINDOW}"] == 3605.000001
    state[SIM_TIME] = 12
    assert press(dict(state), DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]   # before the watch's next run
    watch(state, "cows-da40")
    assert state[f"L:{autopilots.AP_WINDOW}"] == 0
    assert press(state, DA40["Button_AP_II"]) == [("K:AP_ALT_VAR_INC", 100)]


@pytest.mark.parametrize(("ahead", "kept"), [(autopilots.WINDOW_S + 1, True), (autopilots.WINDOW_S + 1.01, False)])
def test_a_window_closes_only_past_a_second_over_its_length(ahead, kept):
    # the cutoff of window_watch(): a window that ends WINDOW_S + 1 s ahead is one the sim's rounding left so; just
    # past it, one from an earlier flight
    state = {**VS_ENGAGED, f"L:{autopilots.AP_MODE}": 1, f"L:{autopilots.AP_WINDOW}": 1000 + ahead}
    watch(state, "cows-da40")
    assert state[f"L:{autopilots.AP_WINDOW}"] == (1000 + ahead if kept else 0)


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_engaging_the_kap_140_opens_no_window_but_vs_from_alt_does(key):
    # Engaging the KAP 140 leaves the rings on altitude. A subsequent transition to VS from ALT or
    # glideslope swaps them, even if the change came from the cockpit.
    off = {**VS_ENGAGED, "AUTOPILOT MASTER": 0, "AUTOPILOT VERTICAL HOLD": 0}
    state = dict(off)
    watch(state, key)
    assert state.get(f"L:{autopilots.AP_MODE}", 0) == 0
    state.update(VS_ENGAGED)
    watch(state, key)
    assert state[f"L:{autopilots.AP_MODE}"] == 1 and state[f"L:{autopilots.AP_WINDOW}"] == 0
    for held in ({"AUTOPILOT ALTITUDE LOCK": 1}, {"AUTOPILOT GLIDESLOPE ACTIVE": 1}):
        state.update({**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0, **held})
        watch(state, key)
        assert state[f"L:{autopilots.AP_MODE}"] == -1 and state[f"L:{autopilots.AP_WINDOW}"] == 0
        state.update(VS_ENGAGED)
        watch(state, key)
        assert state[f"L:{autopilots.AP_WINDOW}"] == 1000 + autopilots.WINDOW_S
        state[f"L:{autopilots.AP_WINDOW}"] = 0
        # disengaged from that mode, the mode seen is none: engaging it in VS is no change either
        for flags in ({"AUTOPILOT VERTICAL HOLD": 0, **held}, {**off, **dict.fromkeys(held, 0)}, VS_ENGAGED):
            state.update(flags)
            watch(state, key)
        assert state[f"L:{autopilots.AP_WINDOW}"] == 0
    # a frame between two modes, neither flag on, keeps the mode seen: VS after it is no change
    state.update({**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0})
    watch(state, key)
    assert state[f"L:{autopilots.AP_MODE}"] == 1
    assert "with the autopilot already on, a VS press" in ifr1.window_text(PROFILES[key].AUTOPILOT)


def test_each_autopilot_names_its_speed_mode():
    # the G3X's GFC 500 calls it IAS, the GFC 700 FLC; the KAP 140 and KFC 150 have none
    assert {name: ap.speed for name, ap in autopilots.AUTOPILOTS.items()} == {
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
               "AUTOPILOT ALTITUDE LOCK": alt, "AUTOPILOT GLIDESLOPE ACTIVE": 0, SIM_TIME: 1000,
               f"L:{hardware.state_var('AP')}": held, f"L:{autopilots.AP_MODE}": mode,
               f"L:{autopilots.AP_WINDOW}": window}
        out = run(f"{code} (>L:Shown)", sim)
        assert [v for name, v in out if name == "L:Shown"] in ([master], [bool(master)]), sim
        assert all(name.startswith(("L:Shown", f"L:{hardware.STATE}")) for name, _ in out), out


def test_the_ap_outer_ring_with_the_modifier_held_steps_the_reference_five_times():
    # the mode's test once, each event five times: 5 kt in FLC (counter-clockwise slows it), the C182T's KAP 140's DN
    # five times (its input event, aircraft.C182T_AUTOPILOT), the GNS's KAP 140's five times, each press of the newer
    # KAP 140 let go before the next (shared.kap140_key())
    state = {"AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 1, FD: 0,
             SIM_TIME: 1000}
    state[f"L:{autopilots.AP_MODE}"] = 2
    press(state, DA40["Button_AP_TOG"])
    assert press(state, DA40["Button_AP_OD"]) == [("K:AP_SPD_VAR_DEC", None)] * 5
    for key, want in (("carenado-c182t", [("B:AS1000_PFD_1_VS_DN_Push", None)]),
                      ("gns", [("H:KAP140_DN_PRESS", None), ("H:KAP140_Push_DN", None),
                               ("H:KAP140_DN_RELEASE", None)])):
        device = PROFILES[key].DEVICE
        state = dict(VS_ENGAGED)
        press(state, device["Button_AP_TOG"])
        assert press(state, device["Button_AP_OD"]) == want * 5, key


@pytest.mark.parametrize("key", ["g1000", "cows-da40", "g3x"])
@pytest.mark.parametrize(("flag", "mode", "up", "down"), [
    ("AUTOPILOT VERTICAL HOLD", 1, "K:AP_VS_VAR_INC", "K:AP_VS_VAR_DEC"),
    ("AUTOPILOT FLIGHT LEVEL CHANGE", 2, "K:AP_SPD_VAR_INC", "K:AP_SPD_VAR_DEC"),
    ("AUTOPILOT PITCH HOLD", 0, "K:AP_PITCH_REF_INC_UP", "K:AP_PITCH_REF_INC_DN")])
def test_garmins_ap_rings_with_the_modifier_held_step_the_mode_up_clockwise(key, flag, mode, up, down):
    # with one of VS, FLC and pitch hold on, once the window has closed: a step on the inner ring, five on the outer
    device = PROFILES[key].DEVICE
    state = {**VS_ENGAGED, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT PITCH HOLD": 0, flag: 1,
             f"L:{autopilots.AP_MODE}": mode}
    press(state, device["Button_AP_TOG"])
    for ring, sent in (("II", [up]), ("ID", [down]), ("OI", [up] * 5), ("OD", [down] * 5)):
        assert press(state, device[f"Button_AP_{ring}"]) == [(event, None) for event in sent], ring


def test_only_a_code_of_events_repeats():
    assert sources.repeated("(A:X, Bool) if{ 100 (>K:A) } els{ (>H:B) }", 2) == (
        "(A:X, Bool) if{ 100 (>K:A) 100 (>K:A) } els{ (>H:B) (>H:B) }")
    assert sources.repeated("(>H:A_Push) 1 (>K:B)", 2) == "(>H:A_Push) 1 (>K:B) (>H:A_Push) 1 (>K:B)"   # in order
    assert sources.repeated("100  (>K:A)", 2) == "100 (>K:A) 100 (>K:A)"                      # spacing kept apart
    assert sources.repeated("1 (>B:A_Inc) (>B:B_Toggle)", 2) == "1 (>B:A_Inc) (>B:B_Toggle) 1 (>B:A_Inc) (>B:B_Toggle)"
    for code in ("1 (>L:X)", "(A:X, Number) 1 + (>K:A)", "(L:X, Number) (>K:A)", "(A:X, Number) (>K:A)",
                 "0 1 (>K:2:A)", "(A:X, Bool) if{ 5 } els{ 6 } (>K:A)", "(A:X, Number) (A:Y, Bool) if{ (>K:A) }",
                 "(A:X, Number) 5 (>K:A) (>K:B)", "1 (>H:A)", "(>L:X) if{ (>K:A) }"):
        with pytest.raises(ValueError, match="cannot repeat"):
            sources.repeated(code, 2)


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
        if settings.of(key).BARO_STEPS:
            continue                                     # below
        events_of = [e for e in coarse if not e[0].startswith("L:")]
        assert events_of == [e for e in fine if not e[0].startswith("L:")] * 10, (key, outer)
        if key in ("g3x", "gns", "gtn"):                 # the setting STD kept forgotten once, after the steps
            assert coarse[10:] == [("L:AvionicsPanel_Baro", 0)], (key, outer)
    assert ifr1.baro_coarse("g1000", {1: {}}, "UP") == ifr1.Panel(1, "BARO_UP")      # unmapped: the panel's reason
    assert ifr1.BARO_COARSE.endswith(f"×{ifr1.TENFOLD_STEPS}")


@pytest.mark.parametrize(("key", "why"), [("black-square-bonanza", "not the profile's own step"),
                                          ("cows-da40", "not the PFD's step and the standby's"),
                                          ("g1000", "cannot step ten at once")])
def test_baro_coarse_refuses_a_step_it_does_not_know(key, why):
    # the BARO ring's coarse step is the fine one ten at once: a fine step other than the one it was made from would
    # step ten of something else
    with pytest.raises(ValueError, match=f"{key}: BARO_UP is {why}" if why.startswith("not") else why):
        ifr1.baro_coarse(key, {1: {"BARO_UP": "(L:x, Number) (>L:y)"}}, "UP")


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
def test_the_da40s_standby_follows_the_pfd_after_either_ring(hpa, setting, left):
    # ten steps of the PFD's on the outer ring, the standby set to the PFD's setting (to 0.01 inHg) for 2 s after it,
    # frame by frame, by the AP HDG light's code, in either unit, from STD too; the inner ring steps it as the panel's
    # step does, which trails the PFD in hPa by up to 0.025 inHg (aircraft.py), and then follows too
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
        frames(lights.STANDBY_FOLLOW_S)
        standby, pfd = sim["L:KOHLSMAN SETTING HG:2"], sim["KOHLSMAN SETTING HG:1"]
        assert standby == pytest.approx(round(pfd, 2)), rings           # the PFD's setting, to 0.01 inHg
    assert sim[f"L:{lights.STANDBY_FOLLOW}"] < sim["E:SIMULATION TIME"]           # no longer following
    # the inner ring's step is the panel's, then the following; the outer ring sets the standby nothing itself
    for way in ("UP", "DN"):
        assert da40[f"Button_COM2^_{'II' if way == 'UP' else 'ID'}"] == (
            f"{FAMILIES['cows-da40'].DEVICE[1][f'BARO_{way}']} {lights.FOLLOW_PFD}")
    assert "KOHLSMAN SETTING HG:2" not in da40["Button_COM2^_OI"]


def test_the_standby_follows_only_while_its_time_runs():
    # before the window's end, the PFD's setting to the standby; after it, or with one more than a second longer
    # than its 2 s ahead (a flight reloaded), nothing, the latter cleared
    code = lights.standby_follow()
    sim = {"E:SIMULATION TIME": 100, "KOHLSMAN SETTING HG:1": 30.123, "L:KOHLSMAN SETTING HG:2": 29.92}
    for until, sent in ((101, [("L:KOHLSMAN SETTING HG:2", pytest.approx(30.12))]), (100, []), (0, []),
                        (103, [("L:KOHLSMAN SETTING HG:2", pytest.approx(30.12))]),
                        (103.01, [(f"L:{lights.STANDBY_FOLLOW}", 0)])):
        assert run(code, {**sim, f"L:{lights.STANDBY_FOLLOW}": until}) == sent, until
    every_path(code)
    assert lights.light_name(PROFILES["cows-da40"], "AP HDG").endswith("; standby altimeter follows the PFD")


def test_the_c182ts_light_keeps_its_displays_full():
    # MobiFlight runs a light's code over and over: the avionics dimmer, which dims the G1000's displays, set full
    # where it is not, the light still showing NAV
    code = PROFILES["carenado-c182t"].LEDS[settings.of("carenado-c182t").DISPLAYS_FULL]
    for was, sent in ((0, [("B:LIGHTING_POTENTIOMETER_4_Set", 100)]), (55, [("B:LIGHTING_POTENTIOMETER_4_Set", 100)]),
                      (100, [])):
        for nav in (0, 1):
            state = {"B:LIGHTING_POTENTIOMETER_4": was, "AUTOPILOT MASTER": 1, "AUTOPILOT NAV1 LOCK": nav}
            assert run(f"{code} (>L:Out)", state) == [*sent, ("L:Out", nav)], (was, nav)
    every_path(f"{code} (>L:Out)")
    assert "WTAP_Garmin_Nav_Mode_On" in lights.light_name(PROFILES["g3x"], "AP NAV")         # L: variables named too
    assert lights.light_name(PROFILES["carenado-c182t"], "AP NAV").endswith("; G1000 displays kept full")
    assert lights.light_name(PROFILES["carenado-c182t"], "AP APR").endswith(
        "; VNV on the VSR; the flight before's settings forgotten")
    assert "VSR" not in lights.light_name(PROFILES["gns"], "AP APR")


# what a light's name says its code carries beside the read, in the name's order: what only that code has
CARRIED = {"VNV recalculation": vnv.VNV_PROPOSED, "VNV's rate as VS engages": f"{vnv.VNV_SETTLED}, Number",
           "VNV on the VSR": "WTAP_VNav_Constraint_Leg_Index",
           "the flight before's settings forgotten": lights.FORGET_AT, "AP rings' window": autopilots.AP_WINDOW,
           "standby altimeter follows the PFD": lights.STANDBY_FOLLOW,
           "G1000 displays kept full": "LIGHTING_POTENTIOMETER_4"}


@FAMILY
def test_a_light_is_named_by_what_its_code_carries(key):
    for light, code in PROFILES[key].LEDS.items():
        reads, *carried = lights.light_name(PROFILES[key], light).split("; ")
        assert reads.startswith(f"{light} light: AUTOPILOT "), light
        assert carried == [said for said, variable in CARRIED.items() if f":{variable}" in code], light


def test_the_fms_ring_with_the_modifier_held_sets_the_units_map_range():
    state = {}
    press(state, DA40["Button_FMS1_TOG"])
    assert press(state, DA40["Button_FMS1_II"]) == [("H:AS1000_PFD_RANGE_INC", None)]
    assert press(state, DA40["Button_FMS1_TOG"], "release") == []
    assert press(state, DA40["Button_FMS1_II"]) == [("H:AS1000_PFD_FMS_Upper_INC", None)]


@pytest.mark.parametrize(("state", "alt", "standby"), [
    (0, [("A:TRANSPONDER STATE:1", 4)], []), (1, [("A:TRANSPONDER STATE:1", 4)], []),       # off, standby
    (2, [("A:TRANSPONDER STATE:1", 4)], [("A:TRANSPONDER STATE:1", 1)]),                      # test, on
    (3, [("A:TRANSPONDER STATE:1", 4)], [("A:TRANSPONDER STATE:1", 1)]),
    (4, [], [("A:TRANSPONDER STATE:1", 1)]), (5, [], [("A:TRANSPONDER STATE:1", 1)])])     # ALT, ground
def test_the_mode_rings_switch_the_transponder_one_way_each(state, alt, standby):
    # clockwise ALT, but from ground, counter-clockwise standby, either ring, however far it turns
    for up, down in (("OI", "OD"), ("II", "ID")):
        assert press({"TRANSPONDER STATE:1": state}, DA40[f"Button_XPDR^_{up}"]) == alt
        assert press({"TRANSPONDER STATE:1": state}, DA40[f"Button_XPDR^_{down}"]) == standby
    bonanza = BONANZA_IFR1.DEVICE
    assert press({"TRANSPONDER STATE:1": 0}, bonanza["Button_XPDR^_OI"]) == [("A:TRANSPONDER STATE:1", 4)]
    assert press({"TRANSPONDER STATE:1": 4}, bonanza["Button_XPDR^_OD"]) == [("A:TRANSPONDER STATE:1", 1)]


def test_the_xpdr_rings_with_the_modifier_held_dim_and_a_tap_toggles_vfr():
    state = {"TRANSPONDER CODE:1": 1234, "B:LIGHTING_PANEL_1": 50, "L:AvionicsPanel_Squawk_Kept": 0, SIM_TIME: 50,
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
    used, device = BONANZA_IFR1.USES, BONANZA_IFR1.DEVICE
    source = used["Button_FMS1_OI"]["held"].source
    assert source.panel == ifr1.Panel(1, "PAN_RIGHT")
    assert source.own.code == "(>H:AS530_RNG_Dezoom) 4 (>K:GPS_BUTTON2) (>H:GTN750_VolInc)"
    state = {}
    press(state, device["Button_FMS2_TOG"])
    assert press(state, device["Button_FMS2_OD"]) == [
        ("K:GPS_BUTTON2", 10), ("K:GPS_BUTTON2", 26), ("H:AS430_RNG_Zoom", None), ("H:GTN650_2_VolDec", None),
        ("H:GTN650_VolDec", None)]                                       # the H: events after the K: events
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
    assert layout.volume_knob(FAMILIES["gns"], 1) and not layout.volume_knob(FAMILIES["g1000"], 1)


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
        for changes, poll in itertools.product(
                (IN_ALT, {"AUTOPILOT VERTICAL HOLD": 0}, {"AUTOPILOT ALTITUDE LOCK": 1}, {}), (True, False)):
            state = {**VS_ENGAGED, **changes}
            if poll:
                watch(state, key)
            assert press(state, device["Button_AP_VS"]) == ([("K:AP_PANEL_VS_ON", 0)] if changes else [])
            if changes:
                assert state[f"L:{autopilots.AP_WINDOW}"] == 0
            state.update(VS_ENGAGED)
            assert press(state, device["Button_AP_II"]) == panel_sends(key, "UP", state)
            watch(state, key)
            state[SIM_TIME] += 4
            assert press(state, device["Button_AP_VS"]) == []
            assert state[f"L:{autopilots.AP_WINDOW}"] == state[SIM_TIME] + 5
        for changes in ({"AUTOPILOT MASTER": 0}, {"AUTOPILOT GLIDESLOPE ACTIVE": 1}):
            state = {**VS_ENGAGED, **changes}
            assert press(state, device["Button_AP_VS"]) == []
            assert f"L:{autopilots.AP_WINDOW}" not in state
    assert ifr1.tapped(FAMILIES["cows-da40"].DEVICE[1]["VS"]) in PROFILES["cows-da40"].DEVICE["Button_AP_VS"]["release"]


# ---------------- the lights ----------------
LEDS = {name: autopilot.leds for name, autopilot in autopilots.AUTOPILOTS.items()}


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_every_light_reads_0_or_1_and_sets_nothing(autopilot):
    reads = LEDS[autopilot]
    assert tuple(reads) == hardware.LIGHTS
    for read in reads.values():
        assert not any(sets(t) for t in TOKEN.findall(read))
        flags = [flag for flag in FLAGS if flag in read]
        for values in itertools.product((0, 1), repeat=len(flags)):
            stack = run(f"{read} (>L:Out)", {**dict(zip(flags, values, strict=True)), SIM_TIME: 1000.6})
            assert stack[0][1] in (0, 1, True, False)


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_each_light_shows_its_own_flag(autopilot):
    # each light alone with its flag (and with the autopilot engaged, which the KAP 140's need); BC lights APR
    # where the autopilot's APR shows BC
    own = dict(zip(hardware.LIGHTS, FLAGS, strict=False))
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
    return int(run(f"{LEDS[autopilot][name]} (>L:Out)", dict.fromkeys(FLAGS, 0) | {SIM_TIME: 1000} | flags)[0][1])


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_garmins_ap_vs_light_blinks_in_flc(autopilot):
    # FLC has no light of its own: the AP VS light blinks, half a second on and half off, on the GFC 700 and GFC 500
    flc = {"AUTOPILOT MASTER": 1, "AUTOPILOT FLIGHT LEVEL CHANGE": 1}
    want = [0, 1, 0] if autopilot in ("gfc700", "gfc500") else [0, 0, 0]
    assert [light(autopilot, "AP VS", **flc, **{SIM_TIME: t}) for t in (1000.0, 1000.6, 1001.1)] == want


@pytest.mark.parametrize("autopilot", sorted(LEDS))
def test_nav_and_apr_light_as_working_titles_autopilot_shows_them(autopilot):
    # Working Title's autopilot sets no AUTOPILOT APPROACH HOLD: the flags its directors set in each state (APR,
    # NAV1 LOCK), and the lights on for them with the autopilot on. The back course sets APPROACH ACTIVE too, and each
    # mode clears its flags as it ends
    def lit(*on, **flags):
        flags = {"AUTOPILOT MASTER": 1, **dict.fromkeys(on, 1), **flags}
        return {name for name in ("AP NAV", "AP APR") if light(autopilot, name, **flags)}
    gfc700, gfc500, kap140 = (autopilot == name for name in ("gfc700", "gfc500", "kap140"))
    assert lit() == set()
    armed, active = "AUTOPILOT GLIDESLOPE ARM", "AUTOPILOT GLIDESLOPE ACTIVE"
    flag, nav, bc = "AUTOPILOT APPROACH ACTIVE", "AUTOPILOT NAV1 LOCK", "AUTOPILOT BACKCOURSE HOLD"
    for glideslope in (armed, active):
        assert lit(flag, glideslope, nav, GARMIN_APR) == {"AP NAV", "AP APR"}
        assert lit(flag, glideslope, GARMIN_APR) == {"AP APR"}       # the localizer captured from GPS: NAV1 LOCK off
    assert lit(flag, bc, nav) == {"AP NAV"} | (set() if gfc700 or gfc500 else {"AP APR"})
    # APR pressed on the back course: the localizer and glideslope armed for later
    assert lit(flag, bc, nav, armed, GARMIN_APR) == {"AP NAV", "AP APR"}
    # the G1000 NXi leaves its state of the APR key on after the mode ends, and sets none of the NAV key
    assert lit(GARMIN_APR) == ({"AP APR"} if gfc500 else set())
    assert lit(GARMIN_NAV) == ({"AP NAV"} if gfc500 else set())
    # on the flight director alone, but for the KAP 140, which has none
    assert lit(flag, armed, GARMIN_APR, **{"AUTOPILOT MASTER": 0}) == (set() if kap140 else {"AP APR"})


def test_the_kap_140s_mode_lights_go_with_the_autopilot_and_apr_shows_rev():
    on = {"AUTOPILOT MASTER": 1}
    assert light("kap140", "AP HDG", **{"AUTOPILOT HEADING LOCK": 1}) == 0
    assert light("kap140", "AP HDG", **on, **{"AUTOPILOT HEADING LOCK": 1}) == 1
    assert light("kap140", "AP APR", **on, **{"AUTOPILOT BACKCOURSE HOLD": 1}) == 1
    assert light("gfc700", "AP HDG", **{"AUTOPILOT HEADING LOCK": 1}) == 1        # on the flight director alone
    assert light("kfc150", "AP APR", **{"AUTOPILOT BACKCOURSE HOLD": 1}) == 1
    # the profiles' own codes, with what they carry beside the light's read (lights.leds()): every flag left on
    for key in ("gns", "gtn", "carenado-c182t"):
        flags = {**dict.fromkeys(FLAGS, 1), SIM_TIME: 1000}
        for name, code in PROFILES[key].LEDS.items():
            assert run(f"{code} (>L:Out)", {**flags, "AUTOPILOT MASTER": 0}, default=0)[-1] == ("L:Out", 0), (key, name)
        assert run(f"{PROFILES[key].LEDS['AP VS']} (>L:Out)", flags, default=0)[-1] == ("L:Out", 1), key
    # the KFC 150 flies VS on its flight director alone too, which its AP VS light shows
    alone = {**dict.fromkeys(FLAGS, 0), SIM_TIME: 1000, FD: 1, "AUTOPILOT VERTICAL HOLD": 1}
    assert run(f"{BONANZA_IFR1.LEDS['AP VS']} (>L:Out)", alone, default=0)[-1] == ("L:Out", 1)
    # VNV's blinking takes the place of the light's own read: not where that is more than VS, as Garmin's
    with pytest.raises(ValueError, match="gfc700: VNV's blink would replace its own AP VS read"):
        lights.blink("gfc700")


@pytest.mark.parametrize(("key", "autopilot"), [
    ("g1000", "gfc700"), ("cows-da40", "gfc700"), ("g3x", "gfc500"), ("gns", "kap140"), ("gtn", "kap140"),
    ("carenado-c182t", "kap140"), ("black-square-bonanza", "kfc150")])
def test_each_profile_has_its_autopilots_lights(key, autopilot):
    # the autopilot's lights; where VNV is the vertical speed calculator (the KAP 140, the KFC 150), the AP VS and
    # AP ALT lights carry its recalculation ahead of their read, which still decides what the light shows (the AP VS
    # light blinking while VNV follows)
    follow = vnv.follow(**FAMILIES[key].VNV_ARGS) if autopilot in ("kap140", "kfc150") else None
    for light, read in LEDS[autopilot].items():
        code = PROFILES[key].LEDS[light]
        want = read
        if follow and light in lights.FOLLOW:
            want = f"{follow[lights.FOLLOW.index(light)]} {lights.blink(autopilot) if light == 'AP VS' else read}"
        if follow and light == lights.SETTLE:                         # VNV's rate set once more as VS engages
            want = f"{vnv.settle()} {read}"
        if light == lights.FORGET:                       # VNV on the required rate, the flight before's settings
            if follow and (required := FAMILIES[key].VNV_ARGS["required"]):
                want = f"{vnv.on_required(required)} {want}"
            table = " ".join(code for buttons in FAMILIES[key].DEVICE.values() for entry in buttons.values()
                             for code in mfproj.actions(entry).values())
            want = f"{forget(table, lights.FORGET_AT)} {want}"
        if light == "AP Master":                                     # the AP rings' window watched ahead of it
            want = f"{autopilots.window_watch(autopilot)} {want}"
        if light == settings.of(key).STANDBY_FOLLOWS:                   # the DA40's standby following the PFD
            want = f"{lights.standby_follow()} {want}"
        if light == settings.of(key).DISPLAYS_FULL:                     # the C182T's displays kept full
            want = f"{aircraft.C182T_DISPLAYS} {want}"
        assert code == want, (key, light)


@FAMILY
def test_a_light_forgets_what_the_flight_before_kept(key):
    # the sim's clock gone back since the light last ran: every setting the profile keeps is forgotten (rpn.keep());
    # nothing on the first run, in a pause, as time runs or as the sim's time of day is set
    code, clock = f"{PROFILES[key].LEDS[lights.FORGET]} (>L:Out)", f"L:{lights.FORGET_AT}"
    stamps = {name for *_, c in profile_codes(key) for name in re.findall(rf"\(>(L:\w+{KEPT_AT})\)", c)}
    assert stamps

    def forgotten(before, now, when=1_000_000):
        sent = dict(run(code, {clock: before, SIM_TIME: now, "E:ABSOLUTE TIME": when}, default=0))
        assert sent.pop(clock) == now and sent.pop("L:Out") == 0
        return sent
    assert forgotten(300, 0.5) == forgotten(300, 299.9) == dict.fromkeys(stamps, 0)
    assert forgotten(0, 300) == forgotten(300, 300) == forgotten(300, 300.02) == {}
    assert forgotten(300, 300.02, when=900_000) == {}
    # so VFR on 7000 leaves the code alone in a flight started again at the same time, also once it has run as long as
    # the one before had when the code was kept
    vfr, state = PROFILES[key].DEVICE["Button_XPDR_TOG"], {"TRANSPONDER CODE:1": 4521}
    for time, squawk in ((300, 0x7000), (1, None), (400, None)):
        state.update({SIM_TIME: time, "E:ABSOLUTE TIME": 1_000_000 + time})
        state.update((n, v) for n, v in run(code, state, default=0) if n.startswith("L:"))
        if time == 1:
            continue
        sent = [*press(state, vfr, default=0), *press(state, vfr, "release", default=0)]
        assert dict(sent).get("K:XPNDR_SET") == squawk, time
        state["TRANSPONDER CODE:1"] = 7000


def test_the_ap_vs_light_blinks_while_vnv_follows():
    # half a second on, half off, by the sim's clock, while VNV recalculates; its flag again once VNV stops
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


@pytest.mark.parametrize("key", ["g1000", "cows-da40", "g3x"])
def test_garmin_altitude_steps_have_explicit_sizes_in_both_directions(key):
    for ring, event, step in (("II", "INC", 100), ("ID", "DEC", 100), ("OI", "INC", 1000), ("OD", "DEC", 1000)):
        sent = press({**VS_ENGAGED, **IN_ALT}, PROFILES[key].DEVICE[f"Button_AP_{ring}"])
        assert sent == [(f"K:AP_ALT_VAR_{event}", step)]


def test_tds_gtns_take_their_volume_by_their_part():
    # the GTN profile's units, TDS's GTNs, the second of either model; not the Bonanza's tablet selections
    # (bonanza_extra()) or another navigator
    assert [layout.tds_gtn(FAMILIES["gtn"], u) for u in (1, 2)] == ["GTN 750", "GTN"]
    assert not any(layout.tds_gtn(FAMILIES[k], u) for k in FAMILIES if k != "gtn" for u in (1, 2))


@pytest.mark.parametrize("name", sorted(families.UNIT_NAVIGATORS))
def test_a_navigators_volume_and_home_go_with_its_own_unit(name):
    # any navigator beside a unit without one: the GNS's and both makes' GTNs turn their volume on the outer ring with
    # ⇆ held, in their unit alone, and only TDS's takes MENU and ENT as its HOME and volume push
    for unit, pair in ((1, (name, "none")), (2, ("none", name))):
        family = compose("x", shared.KAP140_AUTOPILOT, shared.BENDIX_KING, *families.navigators(*pair))
        assert [layout.volume_knob(family, u) for u in (1, 2)] == [unit == 1, unit == 2]
        assert [bool(layout.tds_gtn(family, u)) for u in (1, 2)] == ["-tds" in name and u == unit for u in (1, 2)]


def test_the_gtn_profile_puts_tds_home_on_menu_and_its_volume_push_on_ent():
    # MENU the GTN's HOME, held as long as the key (2 s: the map), as the Bonanza's; ENT the volume knob's push, a
    # tap, down and up at once, as the panel sends its RANGE push: held 2 s, it would tune 121.5; CLR nothing, as the
    # volume is the outer ring's with ⇆ held
    p = PROFILES["gtn"]
    # TDS's GTN 750Xi unit 1; and the second GTN: the GTN 650Xi unit 2 or 1, or the GTN 750Xi unit 2
    for mode, values in (("FMS1", (0,)), ("FMS2", (24, 8, 16))):
        state, menu = {}, p.DEVICE[f"Button_{mode}_MENU"]
        down, up = ([value + step for value in values] for step in (2, 4))
        assert press(state, menu) == [("K:GPS_MENU_BUTTON", value) for value in down] and "hold" not in menu
        assert press(state, menu, "release") == [("K:GPS_MENU_BUTTON", value) for value in up]
        assert f"Button_{mode}_CLR" in p.UNMAPPED
        assert press({}, p.DEVICE[f"Button_{mode}_ENT"]) == [("K:GPS_BUTTON1", value) for value in (*down, *up)]
        assert isinstance(p.DEVICE[f"Button_{mode}_ENT"], str)                 # nothing held, nothing on release


def test_pms50_gtns_in_unit_1_and_unit_2_share_no_event():
    # PMS50 names its GTN on COM 1 / NAV 1 GTN750_ or GTN650_, on COM 2 / NAV 2 GTN750_2_ or GTN650_2_: two GTNs of a
    # model drive one each; only the Bonanza, whose guide names its GTN 650 GTN650_, sends that beside it
    from mobiflight.families import gtn
    def events(model, unit):
        return {e for table in gtn.pms50(model, unit).DEVICE.values() for entry in table.values()
                for code in mfproj.actions(entry).values() for e in re.findall(r"\(>H:([\w-]+)\)", code)}
    for first, second in itertools.product(("750", "650"), repeat=2):
        assert events(first, 1) and not events(first, 1) & events(second, 2), (first, second)
