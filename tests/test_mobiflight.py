"""The profiles' tables (mobiflight/families/), taken over from the panel's repository: the tables against the
panel's button map, their codes run (tests/rpn.py), the parts they are joined from, and the command line's own parts."""
import errno
import importlib
import json
import os
import re
import subprocess
import sys
import zipfile
from types import SimpleNamespace

import pytest

from mobiflight import __main__ as cli
from mobiflight import ifr1, profile
from mobiflight.families import FAMILIES, UNIT_NAVIGATORS, g1000, gtn, navigators, part, parts
from mobiflight.families import black_square_bonanza as bksq
from mobiflight.families.rpn import h, k
from tests import rpn
from tests.rpn import NUMBER, READ, REGISTER, TOKEN, every_path, run, sets, well_formed
from tests.rpn import unit as unit_of

BM = profile.BM
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILY = pytest.mark.parametrize("key", sorted(FAMILIES))
TABLES = FAMILIES                                     # the panel's repository added every part alone
TABLE = pytest.mark.parametrize("key", sorted(TABLES))
BONANZA = "black-square-bonanza"


def joined_from(*keys):
    """The profiles joined from a part of one of these kinds and keys, as "cockpit-g1000" (part.compose keeps them
    in PARTS), sorted"""
    return tuple(sorted(k for k, f in FAMILIES.items() if set(keys) & set(getattr(f, "PARTS", ()))))


G1000 = tuple(sorted(set(joined_from("cockpit-g1000")) & set(joined_from("navigator-g1000"))))   # the G1000 NXi's
GARMIN = joined_from("autopilot-gfc700", "autopilot-gfc500")   # with Garmin's autopilot, the GFC 700 or GFC 500
BENDIX = joined_from("cockpit-bendix-king")                    # with the instruments round a Bendix/King autopilot
assert G1000 and GARMIN and BONANZA in BENDIX and len(BENDIX) > 1, "no profile joined from these parts: a key changed?"


@pytest.fixture(autouse=True)
def unstamped(monkeypatch):
    # the command line's default stamp is the commit of mobiflight/version.py, which git archive fills in: none, as
    # in a git checkout, so the tests compare the same projects in an archive too
    monkeypatch.setattr(profile, "VERSION", None)


def items(project):
    return [item for config_file in project["ConfigFiles"] for item in config_file["ConfigItems"]]


def codes(key):
    """(device, button, event, code) for every code of a profile's table"""
    return [(device, button, event, code) for device, buttons in TABLES[key].DEVICE.items()
            for button, entry in buttons.items() for event, code in profile.actions(entry).items()]


# ---------------- the tables ----------------
@FAMILY
def test_every_button_is_mapped_or_listed_as_unmapped(key):
    family = FAMILIES[key]
    for device in (1, 2):
        mapped, unmapped = set(family.DEVICE[device]), set(family.UNMAPPED[device])
        assert mapped <= set(BM.DEVICE[device]) and unmapped <= set(BM.DEVICE[device]), device
        assert not mapped & unmapped, device
        assert mapped | unmapped == set(BM.DEVICE[device]), device
        assert all(reason for reason in family.UNMAPPED[device].values())


def test_every_profile_is_joined_from_parts():
    # one shape: compose()'s, with the parts it is made of
    for key, family in FAMILIES.items():
        kinds = [p.split("-")[0] for p in family.PARTS]
        assert sorted(set(kinds)) == ["autopilot", "cockpit", "navigator"] and len(kinds) >= 3, key
    assert FAMILIES[BONANZA].PARTS == ("autopilot-kfc150", "cockpit-bendix-king",
                                       "navigator-black-square-bonanza-unit1", "navigator-black-square-bonanza-unit2")


def test_one_navigator_named_by_unit_goes_in_both_units():
    # PMS50 names its GTN by the COM it is on (GTN750_, GTN750_2_): a GTN 750 in each unit works one each, where two
    # of any other navigator would share every code
    def every_code(one):
        return {code for table in one.DEVICE.values() for entry in table.values()
                for code in profile.actions(entry).values()}
    for unit in sorted(UNIT_NAVIGATORS):
        assert bool(every_code(UNIT_NAVIGATORS[unit](1)) & every_code(UNIT_NAVIGATORS[unit](2))) == \
            ("pms50" not in unit), unit


def uses(code):
    """The numbers and signs a code holds and what it sets, in the code's order: 10,+,K:HEADING_BUG_SET (a space
    in a variable's name as _). What a code reads and decides by is for the tests that run it."""
    out = []
    for token in TOKEN.findall(code):
        if sets(token):
            out.append(sets(token).replace(" ", "_"))
        elif NUMBER.fullmatch(token) or token in ("+", "-"):
            out.append(token)
    return ",".join(out)


@TABLE
def test_codes_are_well_formed(key):
    # every code is one MobiFlight takes (rpn.well_formed()), and down each way its blocks can go it leaves the stack
    # as it found it (rpn.every_path())
    for *_, code in codes(key):
        well_formed(code)
        every_path(code)


def test_every_path_finds_a_branch_that_leaves_the_stack_unbalanced():
    # a value left behind on a way no other test takes fails, as does one taken off an empty stack
    every_path("(A:AUTOPILOT MASTER, Bool) if{ 1 } els{ 0 } (>L:x)")
    for code in ("(A:AUTOPILOT MASTER, Bool) if{ 1 2 } els{ 0 } (>L:x)", "(A:AUTOPILOT MASTER, Bool) if{ + } 1 (>L:x)",
                 "(A:AUTOPILOT MASTER, Bool) if{ 4 } (>A:TRANSPONDER STATE:1, Enum)",      # a variable set from nothing
                 "(A:AUTOPILOT MASTER, Bool) if{ 1 sp0 } l0 (>L:x)"):                      # a register never stored
        with pytest.raises((AssertionError, IndexError, KeyError)):
            every_path(code)


def test_every_path_refuses_a_code_of_too_many_branches():
    # 2 ** its if{ blocks runs: one past the cap fails at once, before the tests grow slow; the cap is the limit
    branch = "(A:AUTOPILOT MASTER, Bool) if{ 1 (>L:x) }"
    every_path(" ".join([branch] * rpn.MAX_IFS))
    with pytest.raises(AssertionError, match=f"{rpn.MAX_IFS + 1} if{{ blocks take"):
        every_path(" ".join([branch] * (rpn.MAX_IFS + 1)))


@TABLE
def test_reads_use_the_unit_of_their_kind(key):
    for _, button, _, code in codes(key):
        for token in TOKEN.findall(code):
            if READ.fullmatch(token):
                read = READ.fullmatch(token)
                if read[3]:                              # a B: input event's value, read without a unit
                    continue
                variable = read[1].split(":")[0] if read[1] else read[2] or read[4]
                assert token.rsplit(", ", 1)[1][:-1].lower() == unit_of(variable), (button, token)


# the H: events of each device by their prefixes, in their exact case (and no TDS GTN by Black Square's L: variables,
# which TDS's own key events replace): unit 1 works the MFD of the G1000 (unit 2 the PFD; on device 1 the PFD's CRS
# and BARO knobs, softkeys and, with SHIFT, RANGE, its inset map), the G3X Touch of index 1, the GNS 530 (SHIFT, RANGE
# the GNS 430's RNG), the GTN 750 and the KLN 90B, unit 2 the second; in the Bonanza, SHIFT with the RANGE knob works
# the second navigator, and the KR 87 and the EDM 800 are on device 1 (the KR 87's FRQ key on both)
_BONANZA = ("kas297b_", "bksq_JpiButton_1_", "bksq_wradar1_", "adf_")
PREFIXES = {
    "g1000": {1: ("AS1000_MFD_", *(f"AS1000_PFD_{p}_" for p in ("CRS", "BARO", "SOFTKEYS", "RANGE", "JOYSTICK")),
                  "AS1000_VNAV_TOGGLE"),
              2: ("AS1000_MFD_SOFTKEYS_", "AS1000_PFD_")},
    "g3x": {1: ("AS3X_Touch_1_", "AS1000_VNAV_TOGGLE"), 2: ("AS3X_Touch_2_",)},
    "gns": {1: ("AS530_", "AS430_RNG_", "KAP140_"), 2: ("AS430_",)},
    "gtn": {1: ("KAP140_",), 2: ()},
    BONANZA: {1: ("AS530_", "GTN750_", "KLN90B_", "AS430_RNG_", "GTN650_Knob", "GTN650_Vol", "GTN650_2_Knob",
                  "GTN650_2_Vol", *_BONANZA),
               2: ("AS430_", "GTN650_", "adf_frqTransfert")},
}
PREFIXES["cows-da40"] = PREFIXES["g1000"]
PREFIXES["carenado-c182t"] = {1: (*PREFIXES["g1000"][1], "KAP140_"), 2: PREFIXES["g1000"][2]}


@TABLE
def test_h_events_go_to_their_unit(key):
    for device, button, _, code in codes(key):
        for name in re.findall(r"\(>H:([\w-]+)\)", code):
            assert name.startswith(PREFIXES[key][device]), (device, button, name)
        assert "(>L:TDSGTNXI" not in code, (device, button)     # TDS's GTN by its key events (VNV reads one)


def writes(code):
    """[(name, sign)]: the events and variables a code sets, each with the + or - of the step it computes for the
    value, if it does"""
    out, sign, kept, last = [], None, None, None
    for token in TOKEN.findall(code):
        name = sets(token)
        if name:                                     # a value loaded from a register has the sign it was kept with
            out.append((name.split(":", 1)[1], kept if last and REGISTER.fullmatch(last) else sign))
        elif REGISTER.fullmatch(token) and not token.startswith("l"):
            kept = sign
        if name or token in ("if{", "els{", "}", "+", "-"):
            sign = token if token in ("+", "-") else None
        last = token
    return out


def words(name):
    """The words of an event's or variable's name, in lower case: RightLargeKnob_Left -> right, large, knob, left"""
    return re.split(r"[^a-z0-9]+", re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower())


# the words of an event that increases or goes up (a GNS knob turned right, its map zoomed out, a step added), and
# of one that decreases or goes down; of several, as in AS1000_MFD_RANGE_INC, the last one counts. A GTN's inner
# knob zooms in clockwise: RANGE turns it the other way (GTN_ZOOM), so clockwise zooms out on every map.
UP, DOWN = {"inc", "up", "right", "dezoom", "+"}, {"dec", "down", "dn", "left", "zoom", "-"}
GTN_ZOOM = re.compile(r"GPS_PAGE_KNOB_|RKnobInner|GTN[67]50_(?:2_)?KnobSmall")


@TABLE
def test_turns_and_tilts_use_codes_of_their_direction(key):
    # every event a clockwise or UP button sends increases or goes up, by its name or the sign of the step it sets,
    # and the other way round; a tilt left or right sends events that go left or right
    for _, button, _, code in codes(key):
        last = button.rsplit("_", 1)[-1]
        if key == BONANZA and button in ("S_UP", "S_DN"):   # the EDM 800's buttons in the Bonanza: no direction
            continue
        for name, sign in writes(code):
            if re.search(r"Master\w*Lights|LightButton", name):   # a lights switch, on with its dimmer above 0
                continue
            if name.startswith("AvionicsPanel_"):        # the profile's own: a value kept for STD or VFR, forgotten
                continue
            if f"B:{name}" == f"{C182T_DISPLAYS}_Set":   # the C182T's displays, kept full either way
                continue
            way = [w for w in [*words(name), sign] if w in UP | DOWN]
            if name in TDS_VALUE_WAY:                # TDS's volume knob: its value says the way
                way = [TDS_VALUE_WAY[name][dict(run(code))["K:" + name] % 8]]
            zoom = button.removeprefix("S_") in ("RANGE_CW", "RANGE_CCW") and GTN_ZOOM.search(name)
            reverse = re.search(r"_(SPD|MACH)_VAR_", name) or zoom
            up, down = (DOWN, UP) if reverse else (UP, DOWN)          # nose up slows it; a GTN zooms in clockwise
            if last in ("CCW", "DN"):
                assert way and way[-1] in down, (button, name)
            elif last in ("CW", "UP"):
                assert way and way[-1] in up, (button, name)
            elif last in ("LEFT", "RIGHT") and not (key == BONANZA and "radarRange" in name):  # radar range: down, up
                assert last.lower() in words(name), (button, name)


# the words that name a ring of a dual knob in a code: the G1000 calls its FMS rings lower and upper, and the
# simulator's GPS key events, which TDS's GTN takes, turn the page group with the outer ring and the page with the
# inner one
OUTER, INNER = ("outer", "large", "lower", "group"), ("inner", "small", "upper", "page")
RINGS = {"ALT_1000": OUTER, "ALT_100": INNER, "FMS_OUTER": OUTER, "FMS_INNER": INNER}


@TABLE
def test_rings_use_codes_of_their_ring(key):
    # ALT's outer ring (1000 ft) and inner knob (100 ft), and FMS's, each turn the ring of their name; a code that
    # names no ring is for one knob, as the selected altitude of Garmin's autopilot (GFC 500 and GFC 700), whose
    # selector takes a value above 999 as the 1000 ft step (AltitudeSelectManager.ts), or names its step, as the
    # KAS 297B's events (kas297b_1000_INC)
    for _, button, _, code in codes(key):
        ring = RINGS.get(button.rsplit("_", 1)[0])
        if ring is not None:
            other, said = INNER if ring is OUTER else OUTER, [w for name, _ in writes(code) for w in words(name)]
            if any(w in said for w in OUTER + INNER):
                assert any(w in said for w in ring) and not any(w in said for w in other), (button, code)
            else:
                large = any(t.isdigit() and int(t) > 999 for t in [*TOKEN.findall(code), *said])
                assert large == (ring is OUTER), (button, code)


def radios(code):
    """The numbers of the radios a code acts on: in the names it sets (COM1_RECEIVE_SELECT,
    RADIO_VOR2_IDENT_TOGGLE), the index of a COM or NAV variable it reads, and the COM a transmitter is set to (the
    SDK's PILOT_TRANSMITTER_SET and COPILOT_TRANSMITTER_SET take 0 for COM 1)"""
    tokens = TOKEN.findall(code)
    out = set()
    for i, token in enumerate(tokens):
        out |= set(re.findall(r"(?:COM|NAV|VOR)([1-9])_", token))
        out |= set(re.findall(r"\(A:(?:COM|NAV) [A-Z0-9 ]+:([1-9]),", token))
        if re.fullmatch(r"\(>K:(CO)?PILOT_TRANSMITTER_SET\)", token):
            out.add(str(int(tokens[i - 1]) + 1))
    return out


def ifr1_codes():
    for key in FAMILIES:
        built = ifr1.build(key)
        for entry in built.DEVICE.values():
            yield from profile.actions(entry).values()
        yield from built.LEDS.values()


def test_every_key_event_is_one_the_sdk_lists():
    # tests/key_events.txt holds the key events checked against the SDK's lists; the tables and the IFR-1's profiles
    # send those and only those, so a misspelt event, which the simulator would drop without a word, fails here
    with open(os.path.join(ROOT, "tests", "key_events.txt"), encoding="utf-8") as f:
        checked = {line.strip() for line in f if line.strip() and not line.startswith("#")}
    sent = {name for key in TABLES for *_, code in codes(key) for name in re.findall(r"\(>K:(?:2:)?([^)]*)\)", code)}
    sent |= {name for code in ifr1_codes() for name in re.findall(r"\(>K:(?:2:)?([^)]*)\)", code)}
    assert sent - checked == set(), "not checked against the SDK: add them to tests/key_events.txt once found there"
    assert checked - sent == set(), "sent no more: take them out of tests/key_events.txt"


# where every H: event, L: variable and B: input event comes from, by its prefix: the avionics' and aircraft's own
# documentation or sources, as each table's docstring cites them; a name of no such prefix is a typo or an
# unsourced input
_WT_G1000 = "Working Title's G1000 NXi (msfs-avionics-mirror)"
_WT_GNS = "Working Title's GNS (InteractionEvent.ts)"
_PMS50 = "PMS50's GTN (PMS50's GTN750 events, which Black Square's guide follows)"
_BLACK_SQUARE = "Black Square's Bonanza guide, or a project the Bonanza is flown with"
SOURCES = {
    "A:": "the simulator's simulation variables (the SDK's lists)",
    "E:": "the simulator's environment variables (the SDK's list)",
    **dict.fromkeys(("B:LIGHTING_", "B:FUEL_PUMP_", "B:DEICE_"),
                    "the simulator's input events, as projects the aircraft are flown with use them"),
    "H:AS1000_": _WT_G1000,
    "L:PFD_CDI_Source": _WT_G1000,
    "H:AS3X_Touch_": "Working Title's G3X Touch (its H Event List)",
    "H:AS530_": _WT_GNS,
    "H:AS430_": _WT_GNS,
    "H:KAP140_": "the sim's KAP140.js and the newer KAP 140 (HubHop's presets)",
    "H:GTN750_": _PMS50,
    "H:GTN650_": _PMS50,
    **dict.fromkeys(("L:AvionicsPanel_", "L:AvPanel_VNV"), "the profiles' own"),
    "L:TDSGTNXI_": "TDS's GTNXi manual (Reading specific TDS GTNXi Data)",
    "L:WTAP_": "Working Title's VNAV (sdk/autopilot/vnav/VNavEvents.ts)",
    **dict.fromkeys(("H:KLN90B_", "H:kas297b_", "H:bksq_", "H:adf_", "L:var_", "L:bksq_",
                     "L:OatMapCompassLightButton_", "L:TipTankTransferSwitch_"), _BLACK_SQUARE),
    "L:XFER_SWITCH": "the project the COWS DA40 is flown with",
    "L:KOHLSMAN SETTING HG:2": "the COWS DA40's standby altimeter (its knob's code in the aircraft)",
    **dict.fromkeys(("B:AS1000_PFD_1_", "B:AS1000_ControlPad_1_", "B:INSTRUMENT_INNER_Knob_", "L:KASVsAltWheel"),
                    "Carenado's C182T (its KAP 140's mouse code in the sim's Behaviors window)"),
}


@TABLE
def test_every_other_input_has_a_source(key):
    # every set or read names an A:, B:, H:, K: or L: input, in that case; an H:, L: or B: name has the prefix of a
    # cited source
    for device, button, _, code in codes(key):
        assert set(re.findall(r"\(>?([A-Za-z]+):", code)) <= set("ABEHKL"), (key, device, button, code)
        for name in re.findall(r"\(>?([HLB]:[^),]+)", code):
            assert name.startswith(tuple(SOURCES)), (f"{name} ({key}, device {device}, {button}): no cited source for "
                                                     "its prefix; add the source to SOURCES and a heading to "
                                                     "tests/inputs.txt")


def test_every_other_input_is_one_its_source_names():
    # tests/inputs.txt holds every H:, L:, B: and A: name, each found in its source once and listed under it; the
    # tables use those and only those, so a misspelt name of a known prefix, or a misspelt simulation variable,
    # which reads 0 or sets nothing without a word, fails here
    checked, heading = {}, None                          # name -> the heading it is listed under
    with open(os.path.join(ROOT, "tests", "inputs.txt"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("# ") and line[2:].strip() in SOURCES.values():
                heading = line[2:].strip()
            elif line.strip() and not line.startswith("#"):
                assert line.strip() not in checked, f"{line.strip()} listed twice"
                checked[line.strip()] = heading
    for name, under in checked.items():                 # each under its source, as SOURCES names it
        assert under == next((v for p, v in SOURCES.items() if name.startswith(p)), None), (name, under)
    checked = set(checked)
    used = {name for key in TABLES for *_, code in codes(key) for name in re.findall(r"\(>?([AEHLB]:[^),]+)", code)}
    # and the IFR-1's (ifr1.py), but for its own state (ifr1.STATE, named by its buttons)
    used |= {name for code in ifr1_codes() for name in re.findall(r"\(>?([AEHLB]:[^),]+)", code)
             if not name.startswith(f"L:{ifr1.STATE}")}
    assert used - checked == set(), "not checked against its source: add them to tests/inputs.txt once found there"
    assert checked - used == set(), "used no more: take them out of tests/inputs.txt"


@TABLE
def test_numbered_buttons_use_codes_of_their_number(key):
    # MIC 1, COM 1 and NAV 1 audio work radio 1, the ones with 2 radio 2
    for _, button, _, code in codes(key):
        number = re.fullmatch(r"(?:MIC|COM|NAV)([12])(?:_AUDIO)?", button)
        if number is not None:
            assert radios(code) == {number[1]}, (button, code)


# TDS's GTNXi, by its manual ("Interfacing with Hardware"): the value of the GTN 750Xi unit 1 (device 1) and the
# GTN 650Xi unit 2 (device 2) in the key events of the bottom right knob (outer GROUP, inner PAGE), and the events of
# the keys, which take that value + 2 when the key goes down and + 4 when it comes up
TDS_UNIT = {1: 0, 2: 24}
TDS_KNOB = {"FMS_OUTER_CW": "GPS_GROUP_KNOB_INC", "FMS_OUTER_CCW": "GPS_GROUP_KNOB_DEC",
            "FMS_INNER_CW": "GPS_PAGE_KNOB_INC", "FMS_INNER_CCW": "GPS_PAGE_KNOB_DEC"}
TDS_KEY = {"HOME": "GPS_MENU_BUTTON", "DIRECT": "GPS_DIRECTTO_BUTTON", "FMS_CRSR": "GPS_CURSOR_BUTTON"}
# the volume knob (the manual's "Top Left Knob") on the RANGE tilt up and down (unit 2's with SHIFT, also on device
# 1), whose value is the unit's + 2 for down and + 4 for up, and its push on the RANGE push, a key
TDS_VALUE_WAY = {"GPS_BUTTON2": {2: "dec", 4: "inc"}}


def test_the_gtn_bezel_is_the_key_events_tds_documents():
    for device, value in TDS_UNIT.items():
        table = FAMILIES["gtn"].DEVICE[device]
        for button, event in TDS_KNOB.items():
            assert table[button] == k(event, value), (device, button)
        for button, event in TDS_KEY.items():
            assert table[button] == {"press": k(event, value + 2), "release": k(event, value + 4)}, (device, button)
    table = FAMILIES["gtn"].DEVICE[1]
    for shift, value in (("", TDS_UNIT[1]), ("S_", TDS_UNIT[2])):
        assert table[f"{shift}PAN_UP"] == k("GPS_BUTTON2", value + 4)
        assert table[f"{shift}PAN_DN"] == k("GPS_BUTTON2", value + 2)
        assert table[f"{shift}PTR"] == {"press": k("GPS_BUTTON1", value + 2), "release": k("GPS_BUTTON1", value + 4)}


@FAMILY
def test_a_held_key_is_let_go(key):
    # a button that sends on release is a key or push (no knob detent, repeat, tilt or RANGE push, which are short
    # presses) of TDS's GTN, and lets go of what its press holds down: each event of its press again with the value
    # of the key coming up (TDS's own key events: + 2 down, + 4 up), or the MD41's test L: variable set back to 0 on
    # TEST in the Bonanza. The short presses among them are the GTN's volume push on a RANGE push: a tap, whose
    # down and up still reach TDS. A key that tells a tap from a hold (the Bonanza's EDM 800 on SHIFT, UP and
    # SHIFT, DN) sends on its release only. A KAP 140 key lets go of the newer KAP 140's key it pressed
    # (parts.kap140_key()).
    for buttons in FAMILIES[key].DEVICE.values():
        for button, entry in buttons.items():
            acts = profile.actions(entry)
            if "onLongRelease" in acts:
                assert key == BONANZA and button in ("S_UP", "S_DN") and "onPress" not in acts, button
            elif button in ("VNV", "S_VNV") and VNV.get(key) == KAP140_VS:
                continue                                   # the KAP 140's VNV sets its rate again let go (below)
            elif re.fullmatch(r"\(>H:KAP140_[A-Z]+_RELEASE\)", acts.get("onRelease", "")):
                assert acts["onRelease"].replace("_RELEASE", "_PRESS") in acts["onPress"], button
            elif "onRelease" in acts:
                short = re.search(r"(?:^|_)(?:CW|CCW|UP|DN|LEFT|RIGHT)$|PTR$", button)
                ptr = button.endswith("PTR")                       # the GTNs' volume push
                assert key in ("gtn", BONANZA) and (not short or ptr), button
                pressed, released = run(acts["onPress"], default=0), run(acts["onRelease"], default=0)
                for name, value in released:
                    if name == "L:var_md41Test":
                        assert (name, 1) in pressed and value == 0, button
                    else:
                        assert name.startswith("K:GPS_") and (name, value - 2) in pressed, (button, name, value)


@FAMILY
def test_units_share_only_the_adf_and_one_cdi(key):
    # unit 2 is the second radio and, beside the G1000, whose units share the MFD, the second navigator: only the
    # one ADF, a CDI and OBS the aircraft has once (the panel's docs/using/mapping.md#per-avionics) and the G1000's
    # MFD get the same code from both devices
    device = FAMILIES[key].DEVICE
    for button in set(device[1]) & set(device[2]):
        if device[1][button] == device[2][button]:
            assert button.startswith("ADF_") or button in ("CDI", "OBS") \
                or (key in G1000 and not button.startswith(("COM_", "NAV_"))), button


@FAMILY
def test_no_two_functions_send_the_same_code(key):
    # a button's codes are its own: only a function's copy with SHIFT (S_ENT and ENT, S_RANGE_CW and RANGE_CW) and
    # its copy in unit 2 (the test above) send what it sends. So no button sends another one's valid event.
    # The GTN profile's RANGE turns the GTN 750Xi's inner knob, which zooms its map on the map page: there it sends
    # what the FMS knob's inner ring sends the other way in unit 1 (it zooms in clockwise).
    functions = {}
    for buttons in FAMILIES[key].DEVICE.values():
        for button, entry in buttons.items():
            functions.setdefault(tuple(sorted(profile.actions(entry).items())), set()).add(button.removeprefix("S_"))
    shared = [{"RANGE_CW", "FMS_INNER_CCW"}, {"RANGE_CCW", "FMS_INNER_CW"}] * 2 if key == "gtn" else []   # both units
    assert sorted(map(sorted, (n for n in functions.values() if len(n) > 1))) == sorted(map(sorted, shared))


# What every function sets, as uses() gives it (a release after a /; @2 marks the function in unit 2, on device 2):
# the functions every family maps alike, then each family's others. A new, dropped, swapped or misspelt event and
# a changed value show here. The K: events are the MSFS 2024 SDK's key events; the H: events of the G1000 NXi,
# the G3X Touch and the GNS are Working Title's, the KAP 140's those of the sim's KAP140.js and of the newer KAP
# 140, and the KFC 150 profile's H: events and L: variables those Black Square's guide lists, but for the GNS's D→
# and RNG (Working Title's), TDS's GTN (TDS's own key events) and the lighting (as a project the Bonanza is flown
# with sets it); the DA40's and C182T's lighting the simulator's B: input events, as projects these aircraft are
# flown with set them; L:AvionicsPanel_G1000_Engine is the G1000 profile's own.
EVERY = """
    ADF_100_DN=K:ADF_100_DEC ADF_100_DN@2=K:ADF_100_DEC ADF_100_UP=K:ADF_100_INC ADF_100_UP@2=K:ADF_100_INC
    ADF_10_DN=K:ADF_10_DEC ADF_10_DN@2=K:ADF_10_DEC ADF_10_UP=K:ADF_10_INC ADF_10_UP@2=K:ADF_10_INC ADF_1_DN=K:ADF_1_DEC
    ADF_1_DN@2=K:ADF_1_DEC ADF_1_UP=K:ADF_1_INC ADF_1_UP@2=K:ADF_1_INC ADF_AUDIO=K:RADIO_ADF_IDENT_TOGGLE
    COM1=K:COM1_RECEIVE_SELECT COM2=K:COM2_RECEIVE_SELECT COM_121_5=121500000,K:COM_RADIO_SET_HZ
    COM_121_5@2=121500000,K:COM2_RADIO_SET_HZ COM_KHZ_DN=K:COM_RADIO_FRACT_DEC COM_KHZ_DN@2=K:COM2_RADIO_FRACT_DEC
    COM_KHZ_UP=K:COM_RADIO_FRACT_INC COM_KHZ_UP@2=K:COM2_RADIO_FRACT_INC COM_MHZ_DN=K:COM_RADIO_WHOLE_DEC
    COM_MHZ_DN@2=K:COM2_RADIO_WHOLE_DEC COM_MHZ_UP=K:COM_RADIO_WHOLE_INC COM_MHZ_UP@2=K:COM2_RADIO_WHOLE_INC
    COM_SWAP=K:COM1_RADIO_SWAP COM_SWAP@2=K:COM2_RADIO_SWAP DME_AUDIO=K:RADIO_DME1_IDENT_TOGGLE
    HDG_10_DN=10,-,K:HEADING_BUG_SET HDG_10_UP=10,+,K:HEADING_BUG_SET HDG_1_DN=K:HEADING_BUG_DEC
    HDG_1_UP=K:HEADING_BUG_INC HDG_SYNC=K:HEADING_BUG_SET IDENT=K:XPNDR_IDENT_ON NAV1_AUDIO=K:RADIO_VOR1_IDENT_TOGGLE
    NAV2_AUDIO=K:RADIO_VOR2_IDENT_TOGGLE NAV_KHZ_DN=K:NAV1_RADIO_FRACT_DEC NAV_KHZ_DN@2=K:NAV2_RADIO_FRACT_DEC
    NAV_KHZ_UP=K:NAV1_RADIO_FRACT_INC NAV_KHZ_UP@2=K:NAV2_RADIO_FRACT_INC NAV_MHZ_DN=K:NAV1_RADIO_WHOLE_DEC
    NAV_MHZ_DN@2=K:NAV2_RADIO_WHOLE_DEC NAV_MHZ_UP=K:NAV1_RADIO_WHOLE_INC NAV_MHZ_UP@2=K:NAV2_RADIO_WHOLE_INC
    NAV_SWAP=K:NAV1_RADIO_SWAP NAV_SWAP@2=K:NAV2_RADIO_SWAP SQK_D1_DN=K:XPNDR_1000_DEC,0,L:AvionicsPanel_Squawk_Kept
    SQK_D1_UP=K:XPNDR_1000_INC,0,L:AvionicsPanel_Squawk_Kept
    SQK_D2_DN=K:XPNDR_100_DEC,0,L:AvionicsPanel_Squawk_Kept SQK_D2_UP=K:XPNDR_100_INC,0,L:AvionicsPanel_Squawk_Kept
    SQK_D3_DN=K:XPNDR_10_DEC,0,L:AvionicsPanel_Squawk_Kept SQK_D3_UP=K:XPNDR_10_INC,0,L:AvionicsPanel_Squawk_Kept
    SQK_D4_DN=K:XPNDR_1_DEC,0,L:AvionicsPanel_Squawk_Kept SQK_D4_UP=K:XPNDR_1_INC,0,L:AvionicsPanel_Squawk_Kept
    VFR=7000,-,2,-,2,30,+,1000,4096,100,10,256,+,10,10,16,+,10,+,K:XPNDR_SET,0,L:AvionicsPanel_Squawk_Kept,4,A:TRANSPONDER_STATE:1,L:AvionicsPanel_Squawk,L:AvionicsPanel_Squawk_KeptAt,1,L:AvionicsPanel_Squawk_Kept,1000,4096,100,10,256,+,10,10,16,+,10,+,K:XPNDR_SET,4,A:TRANSPONDER_STATE:1
"""
SETS = {
    "g1000": """
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP ALT=K:AP_ALT_HOLD ALT_1000_DN=1000,K:AP_ALT_VAR_DEC
        ALT_1000_UP=1000,K:AP_ALT_VAR_INC ALT_100_DN=100,K:AP_ALT_VAR_DEC ALT_100_UP=100,K:AP_ALT_VAR_INC AP=K:AP_MASTER
        APR=K:AP_APR_HOLD ARM=H:AS1000_PFD_SOFTKEYS_10 BARO_DN=H:AS1000_PFD_BARO_DEC
        BARO_STD=H:AS1000_PFD_SOFTKEYS_4,H:AS1000_PFD_SOFTKEYS_10
        BARO_UP=H:AS1000_PFD_BARO_INC BC=K:AP_BC_HOLD CABIN_LT=K:TOGGLE_CABIN_LIGHTS
        CDI=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1
        CDI@2=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1 CLR=H:AS1000_MFD_CLR
        CLR@2=H:AS1000_PFD_CLR CRS_10_DN=3,10,-,K:GPS_OBS_SET,2,10,-,K:VOR2_SET,10,-,K:VOR1_SET
        CRS_10_UP=3,10,+,K:GPS_OBS_SET,2,10,+,K:VOR2_SET,10,+,K:VOR1_SET CRS_1_DN=H:AS1000_PFD_CRS_DEC
        CRS_1_UP=H:AS1000_PFD_CRS_INC CRS_CTR=H:AS1000_PFD_CRS_PUSH DIRECT=H:AS1000_MFD_DIRECTTO
        DIRECT@2=H:AS1000_PFD_DIRECTTO DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN
        ENT=H:AS1000_MFD_ENT_Push ENT@2=H:AS1000_PFD_ENT_Push FD=K:TOGGLE_FLIGHT_DIRECTOR FLC=K:FLIGHT_LEVEL_CHANGE
        FMS_CRSR=H:AS1000_MFD_FMS_Upper_PUSH FMS_CRSR@2=H:AS1000_PFD_FMS_Upper_PUSH
        FMS_INNER_CCW=H:AS1000_MFD_FMS_Upper_DEC FMS_INNER_CCW@2=H:AS1000_PFD_FMS_Upper_DEC
        FMS_INNER_CW=H:AS1000_MFD_FMS_Upper_INC FMS_INNER_CW@2=H:AS1000_PFD_FMS_Upper_INC
        FMS_OUTER_CCW=H:AS1000_MFD_FMS_Lower_DEC FMS_OUTER_CCW@2=H:AS1000_PFD_FMS_Lower_DEC
        FMS_OUTER_CW=H:AS1000_MFD_FMS_Lower_INC FMS_OUTER_CW@2=H:AS1000_PFD_FMS_Lower_INC FPL=H:AS1000_MFD_FPL_Push
        FPL@2=H:AS1000_PFD_FPL_Push HDG=K:AP_HDG_HOLD
        HOME=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        HOME@2=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        LVL=K:AP_WING_LEVELER_ON,K:AP_PITCH_LEVELER_ON,K:AUTOPILOT_ON MAP=H:AS1000_MFD_SOFTKEYS_11
        MAP@2=H:AS1000_MFD_SOFTKEYS_11 MENU=H:AS1000_MFD_MENU_Push MENU@2=H:AS1000_PFD_MENU_Push
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT MSG=H:AS1000_PFD_SOFTKEYS_12
        MSG@2=H:AS1000_PFD_SOFTKEYS_12 NAV=K:AP_NAV1_HOLD NRST=H:AS1000_PFD_SOFTKEYS_11 NRST@2=H:AS1000_PFD_SOFTKEYS_11
        OBS=K:GPS_OBS OBS@2=K:GPS_OBS PAN_DN=H:AS1000_MFD_JOYSTICK_DOWN PAN_LEFT=H:AS1000_MFD_JOYSTICK_LEFT
        PAN_RIGHT=H:AS1000_MFD_JOYSTICK_RIGHT PAN_UP=H:AS1000_MFD_JOYSTICK_UP PROC=H:AS1000_MFD_PROC_Push
        PROC@2=H:AS1000_PFD_PROC_Push PTR=H:AS1000_MFD_JOYSTICK_PUSH RANGE_CCW=H:AS1000_MFD_RANGE_DEC
        RANGE_CW=H:AS1000_MFD_RANGE_INC S_DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN
        S_ENT=H:AS1000_MFD_ENT_Push S_ENT@2=H:AS1000_PFD_ENT_Push S_FLC=K:FLIGHT_LEVEL_CHANGE
        S_PAN_DN=H:AS1000_PFD_JOYSTICK_DOWN S_PAN_LEFT=H:AS1000_PFD_JOYSTICK_LEFT
        S_PAN_RIGHT=H:AS1000_PFD_JOYSTICK_RIGHT S_PAN_UP=H:AS1000_PFD_JOYSTICK_UP S_PTR=H:AS1000_PFD_JOYSTICK_PUSH
        S_RANGE_CCW=H:AS1000_PFD_RANGE_DEC S_RANGE_CW=H:AS1000_PFD_RANGE_INC
        S_UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP S_VNV=H:AS1000_VNAV_TOGGLE S_VS=K:AP_VS_HOLD
        TERR=H:AS1000_MFD_SOFTKEYS_12 TERR@2=H:AS1000_MFD_SOFTKEYS_12
        UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP VNAV=H:AS1000_MFD_SOFTKEYS_10
        VNAV@2=H:AS1000_MFD_SOFTKEYS_10 VNV=H:AS1000_VNAV_TOGGLE VS=K:AP_VS_HOLD XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1
        YD=K:YAW_DAMPER_TOGGLE
    """,
    "g3x": """
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP ALT=K:AP_ALT_HOLD ALT_1000_DN=1000,K:AP_ALT_VAR_DEC
        ALT_1000_UP=1000,K:AP_ALT_VAR_INC ALT_100_DN=100,K:AP_ALT_VAR_DEC ALT_100_UP=100,K:AP_ALT_VAR_INC AP=K:AP_MASTER
        APR=K:AP_APR_HOLD BARO_DN=1,K:KOHLSMAN_DEC
        BARO_STD=1,K:BAROMETRIC_STD_PRESSURE
        BARO_UP=1,K:KOHLSMAN_INC
        CABIN_LT=K:TOGGLE_CABIN_LIGHTS CDI=K:TOGGLE_GPS_DRIVES_NAV1 CDI@2=K:TOGGLE_GPS_DRIVES_NAV1
        CLR=H:AS3X_Touch_1_Back_Push CLR@2=H:AS3X_Touch_2_Back_Push
        CRS_10_DN=10,-,K:GPS_OBS_SET,2,10,-,K:VOR2_SET,10,-,K:VOR1_SET
        CRS_10_UP=10,+,K:GPS_OBS_SET,2,10,+,K:VOR2_SET,10,+,K:VOR1_SET
        CRS_1_DN=K:GPS_OBS_DEC,2,K:VOR2_OBI_DEC,K:VOR1_OBI_DEC CRS_1_UP=K:GPS_OBS_INC,2,K:VOR2_OBI_INC,K:VOR1_OBI_INC
        CRS_CTR=2,K:VOR2_SET,180,+,K:VOR2_SET,K:VOR1_SET,180,+,K:VOR1_SET DIRECT=H:AS3X_Touch_1_DirectTo_Push
        DIRECT@2=H:AS3X_Touch_2_DirectTo_Push DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN
        FD=K:TOGGLE_FLIGHT_DIRECTOR FLC=K:FLIGHT_LEVEL_CHANGE FMS_CRSR=H:AS3X_Touch_1_Knob_Inner_R_PUSH
        FMS_CRSR@2=H:AS3X_Touch_2_Knob_Inner_R_PUSH FMS_INNER_CCW=H:AS3X_Touch_1_Knob_Inner_R_DEC
        FMS_INNER_CCW@2=H:AS3X_Touch_2_Knob_Inner_R_DEC FMS_INNER_CW=H:AS3X_Touch_1_Knob_Inner_R_INC
        FMS_INNER_CW@2=H:AS3X_Touch_2_Knob_Inner_R_INC FMS_OUTER_CCW=H:AS3X_Touch_1_Knob_Outer_R_DEC
        FMS_OUTER_CCW@2=H:AS3X_Touch_2_Knob_Outer_R_DEC FMS_OUTER_CW=H:AS3X_Touch_1_Knob_Outer_R_INC
        FMS_OUTER_CW@2=H:AS3X_Touch_2_Knob_Outer_R_INC HDG=K:AP_HDG_HOLD
        LVL=K:AP_WING_LEVELER_ON,K:AP_PITCH_LEVELER_ON,K:AUTOPILOT_ON MENU=H:AS3X_Touch_1_Menu_Push
        MENU@2=H:AS3X_Touch_2_Menu_Push
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT NAV=K:AP_NAV1_HOLD
        NRST=H:AS3X_Touch_1_NRST_Push
        NRST@2=H:AS3X_Touch_2_NRST_Push OBS=K:GPS_OBS OBS@2=K:GPS_OBS
        S_DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN S_FLC=K:FLIGHT_LEVEL_CHANGE
        S_UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP S_VNV=H:AS1000_VNAV_TOGGLE S_VS=K:AP_VS_HOLD
        UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP VNV=H:AS1000_VNAV_TOGGLE VS=K:AP_VS_HOLD
        XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1 YD=K:YAW_DAMPER_TOGGLE
    """,
    "gns": """
        S_VS=0,K:AP_PANEL_VS_ON VS=0,K:AP_PANEL_VS_ON
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP
        ALT=H:KAP140_ALT_PRESS,H:KAP140_Push_ALT/H:KAP140_ALT_RELEASE
        ALT_1000_DN=H:KAP140_KNOB_OUTER_DEC,H:KAP140_Knob_Outer_DEC
        ALT_1000_UP=H:KAP140_KNOB_OUTER_INC,H:KAP140_Knob_Outer_INC
        ALT_100_DN=H:KAP140_KNOB_INNER_DEC,H:KAP140_Knob_Inner_DEC
        ALT_100_UP=H:KAP140_KNOB_INNER_INC,H:KAP140_Knob_Inner_INC
        AP=H:KAP140_AP_PRESS,H:KAP140_Push_AP/H:KAP140_AP_RELEASE
        APR=H:KAP140_APR_PRESS,H:KAP140_Push_APR/H:KAP140_APR_RELEASE
        BARO_DN=K:KOHLSMAN_DEC,0,L:AvionicsPanel_Baro
        BARO_STD=1013.23,-,0.1,0,-,2,-,2,30,+,16,K:KOHLSMAN_SET,0,L:AvionicsPanel_Baro,L:AvionicsPanel_Baro,L:AvionicsPanel_Baro_KeptAt,1,K:BAROMETRIC_STD_PRESSURE
        BARO_UP=K:KOHLSMAN_INC,0,L:AvionicsPanel_Baro BC=H:KAP140_REV_PRESS,H:KAP140_Push_REV/H:KAP140_REV_RELEASE
        CABIN_LT=K:TOGGLE_CABIN_LIGHTS
        CDI=H:AS530_CDI_Push CDI@2=H:AS430_CDI_Push CLR=H:AS530_CLR_Push CLR@2=H:AS430_CLR_Push
        CRS_10_DN=10,-,K:VOR1_SET CRS_10_UP=10,+,K:VOR1_SET CRS_1_DN=K:VOR1_OBI_DEC CRS_1_UP=K:VOR1_OBI_INC
        CRS_CTR=K:VOR1_SET,180,+,K:VOR1_SET DIRECT=H:AS530_DirectTo_Push DIRECT@2=H:AS430_DirectTo_Push
        DN=H:KAP140_DN_PRESS,H:KAP140_Push_DN/H:KAP140_DN_RELEASE ENT=H:AS530_ENT_Push ENT@2=H:AS430_ENT_Push
        FMS_CRSR=H:AS530_RightSmallKnob_Push
        FMS_CRSR@2=H:AS430_RightSmallKnob_Push FMS_INNER_CCW=H:AS530_RightSmallKnob_Left
        FMS_INNER_CCW@2=H:AS430_RightSmallKnob_Left FMS_INNER_CW=H:AS530_RightSmallKnob_Right
        FMS_INNER_CW@2=H:AS430_RightSmallKnob_Right FMS_OUTER_CCW=H:AS530_RightLargeKnob_Left
        FMS_OUTER_CCW@2=H:AS430_RightLargeKnob_Left FMS_OUTER_CW=H:AS530_RightLargeKnob_Right
        FMS_OUTER_CW@2=H:AS430_RightLargeKnob_Right FPL=H:AS530_FPL_Push FPL@2=H:AS430_FPL_Push
        HDG=H:KAP140_HDG_PRESS,H:KAP140_Push_HDG/H:KAP140_HDG_RELEASE
        MAP=H:AS530_CLR_Push_Long MAP@2=H:AS430_CLR_Push_Long MENU=H:AS530_MENU_Push MENU@2=H:AS430_MENU_Push
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT MSG=H:AS530_MSG_Push
        MSG@2=H:AS430_MSG_Push
        NAV=H:KAP140_NAV_PRESS,H:KAP140_Push_NAV/H:KAP140_NAV_RELEASE OBS=H:AS530_OBS_Push OBS@2=H:AS430_OBS_Push
        PAN_DN=K:COM1_VOLUME_DEC
        PAN_UP=K:COM1_VOLUME_INC PROC=H:AS530_PROC_Push PROC@2=H:AS430_PROC_Push RANGE_CCW=H:AS530_RNG_Zoom
        RANGE_CW=H:AS530_RNG_Dezoom S_DN=H:KAP140_DN_PRESS,H:KAP140_Push_DN/H:KAP140_DN_RELEASE S_ENT=H:AS530_ENT_Push
        S_ENT@2=H:AS430_ENT_Push
        S_PAN_DN=K:COM2_VOLUME_DEC S_PAN_UP=K:COM2_VOLUME_INC S_RANGE_CCW=H:AS430_RNG_Zoom S_RANGE_CW=H:AS430_RNG_Dezoom
        S_UP=H:KAP140_UP_PRESS,H:KAP140_Push_UP/H:KAP140_UP_RELEASE
        S_VNV=-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        UP=H:KAP140_UP_PRESS,H:KAP140_Push_UP/H:KAP140_UP_RELEASE VNAV=H:AS530_VNAV_Push
        VNV=-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1
    """,
    "gtn": """
        S_VS=0,K:AP_PANEL_VS_ON VS=0,K:AP_PANEL_VS_ON
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP
        ALT=H:KAP140_ALT_PRESS,H:KAP140_Push_ALT/H:KAP140_ALT_RELEASE
        ALT_1000_DN=H:KAP140_KNOB_OUTER_DEC,H:KAP140_Knob_Outer_DEC
        ALT_1000_UP=H:KAP140_KNOB_OUTER_INC,H:KAP140_Knob_Outer_INC
        ALT_100_DN=H:KAP140_KNOB_INNER_DEC,H:KAP140_Knob_Inner_DEC
        ALT_100_UP=H:KAP140_KNOB_INNER_INC,H:KAP140_Knob_Inner_INC
        AP=H:KAP140_AP_PRESS,H:KAP140_Push_AP/H:KAP140_AP_RELEASE
        APR=H:KAP140_APR_PRESS,H:KAP140_Push_APR/H:KAP140_APR_RELEASE
        BARO_DN=K:KOHLSMAN_DEC,0,L:AvionicsPanel_Baro
        BARO_STD=1013.23,-,0.1,0,-,2,-,2,30,+,16,K:KOHLSMAN_SET,0,L:AvionicsPanel_Baro,L:AvionicsPanel_Baro,L:AvionicsPanel_Baro_KeptAt,1,K:BAROMETRIC_STD_PRESSURE
        BARO_UP=K:KOHLSMAN_INC,0,L:AvionicsPanel_Baro BC=H:KAP140_REV_PRESS,H:KAP140_Push_REV/H:KAP140_REV_RELEASE
        CABIN_LT=K:TOGGLE_CABIN_LIGHTS
        CRS_10_DN=10,-,K:VOR1_SET CRS_10_UP=10,+,K:VOR1_SET CRS_1_DN=K:VOR1_OBI_DEC CRS_1_UP=K:VOR1_OBI_INC
        CRS_CTR=K:VOR1_SET,180,+,K:VOR1_SET DIRECT=2,K:GPS_DIRECTTO_BUTTON/4,K:GPS_DIRECTTO_BUTTON
        DIRECT@2=26,K:GPS_DIRECTTO_BUTTON/28,K:GPS_DIRECTTO_BUTTON
        DN=H:KAP140_DN_PRESS,H:KAP140_Push_DN/H:KAP140_DN_RELEASE
        FMS_CRSR=2,K:GPS_CURSOR_BUTTON/4,K:GPS_CURSOR_BUTTON FMS_CRSR@2=26,K:GPS_CURSOR_BUTTON/28,K:GPS_CURSOR_BUTTON
        FMS_INNER_CCW=0,K:GPS_PAGE_KNOB_DEC FMS_INNER_CCW@2=24,K:GPS_PAGE_KNOB_DEC FMS_INNER_CW=0,K:GPS_PAGE_KNOB_INC
        FMS_INNER_CW@2=24,K:GPS_PAGE_KNOB_INC FMS_OUTER_CCW=0,K:GPS_GROUP_KNOB_DEC
        FMS_OUTER_CCW@2=24,K:GPS_GROUP_KNOB_DEC FMS_OUTER_CW=0,K:GPS_GROUP_KNOB_INC
        FMS_OUTER_CW@2=24,K:GPS_GROUP_KNOB_INC HDG=H:KAP140_HDG_PRESS,H:KAP140_Push_HDG/H:KAP140_HDG_RELEASE
        HOME=2,K:GPS_MENU_BUTTON/4,K:GPS_MENU_BUTTON
        HOME@2=26,K:GPS_MENU_BUTTON/28,K:GPS_MENU_BUTTON
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT
        NAV=H:KAP140_NAV_PRESS,H:KAP140_Push_NAV/H:KAP140_NAV_RELEASE
        PAN_DN=2,K:GPS_BUTTON2
        PAN_UP=4,K:GPS_BUTTON2 PTR=2,K:GPS_BUTTON1/4,K:GPS_BUTTON1 RANGE_CCW=0,K:GPS_PAGE_KNOB_INC
        RANGE_CW=0,K:GPS_PAGE_KNOB_DEC S_DN=H:KAP140_DN_PRESS,H:KAP140_Push_DN/H:KAP140_DN_RELEASE
        S_PAN_DN=26,K:GPS_BUTTON2 S_PAN_UP=28,K:GPS_BUTTON2
        S_PTR=26,K:GPS_BUTTON1/28,K:GPS_BUTTON1 S_RANGE_CCW=24,K:GPS_PAGE_KNOB_INC S_RANGE_CW=24,K:GPS_PAGE_KNOB_DEC
        S_UP=H:KAP140_UP_PRESS,H:KAP140_Push_UP/H:KAP140_UP_RELEASE
        S_VNV=0,-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/0,-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        UP=H:KAP140_UP_PRESS,H:KAP140_Push_UP/H:KAP140_UP_RELEASE
        VNV=0,-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/0,-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1
    """,
    BONANZA: """
        ADF_SWAP=H:adf_frqTransfert ADF_SWAP@2=H:adf_frqTransfert ALT=K:AP_ALT_HOLD ALT_1000_DN=H:kas297b_1000_DEC
        ALT_1000_UP=H:kas297b_1000_INC ALT_100_DN=H:kas297b_100_DEC ALT_100_UP=H:kas297b_100_INC AP=K:AP_MASTER
        APR=K:AP_APR_HOLD ARM=H:kas297b_ArmButton
        BARO_DN=0.3386389,1,-,0.3386389,16,K:KOHLSMAN_SET,2,K:2:KOHLSMAN_SET,0,L:AvionicsPanel_Baro
        BARO_STD=1013.23,-,0.1,0,-,2,-,2,30,+,16,K:KOHLSMAN_SET,2,K:2:KOHLSMAN_SET,0,L:AvionicsPanel_Baro,1,K:BAROMETRIC_STD_PRESSURE,2,K:BAROMETRIC_STD_PRESSURE,L:AvionicsPanel_Baro,L:AvionicsPanel_Baro_KeptAt,1,K:BAROMETRIC_STD_PRESSURE,2,K:BAROMETRIC_STD_PRESSURE
        BARO_UP=0.3386389,1,+,0.3386389,16,K:KOHLSMAN_SET,2,K:2:KOHLSMAN_SET,0,L:AvionicsPanel_Baro BC=K:AP_BC_HOLD
        CABIN_LT=0,1,L:var_LIGHTING_Push_Cockpit_1,L:var_LIGHTING_Push_Cockpit_2,L:var_LIGHTING_Push_Cockpit_3,L:var_LIGHTING_Push_Cockpit_4,L:var_LIGHTING_Push_Cockpit_5,L:var_LIGHTING_Push_Cockpit_6,L:OatMapCompassLightButton_2,L:var_OatMapCompassLightButton_2
        CDI=K:TOGGLE_GPS_DRIVES_NAV1 CDI@2=H:AS430_CDI_Push CLR=H:AS530_CLR_Push,H:GTN750_BACK,H:KLN90B_CLR_Push
        CLR@2=H:AS430_CLR_Push,H:GTN650_2_BACK,H:GTN650_BACK CRS_10_DN=10,-,K:VOR1_SET CRS_10_UP=10,+,K:VOR1_SET
        CRS_1_DN=K:VOR1_OBI_DEC CRS_1_UP=K:VOR1_OBI_INC CRS_CTR=K:VOR1_SET,180,+,K:VOR1_SET
        DIRECT=H:AS530_DirectTo_Push,2,K:GPS_DIRECTTO_BUTTON,H:GTN750_DirectToPush,H:KLN90B_DCT_Push/4,K:GPS_DIRECTTO_BUTTON
        DIRECT@2=H:AS430_DirectTo_Push,10,K:GPS_DIRECTTO_BUTTON,26,K:GPS_DIRECTTO_BUTTON,H:GTN650_2_DirectToPush,H:GTN650_DirectToPush/12,K:GPS_DIRECTTO_BUTTON,28,K:GPS_DIRECTTO_BUTTON
        DN=100,K:AP_ALT_VAR_DEC,K:AP_VS_VAR_DEC,K:AP_PITCH_REF_INC_DN
        ENT=H:AS530_ENT_Push,H:GTN750_ENTER,H:KLN90B_ENT_Push ENT@2=H:AS430_ENT_Push,H:GTN650_2_ENTER,H:GTN650_ENTER
        FD=K:TOGGLE_FLIGHT_DIRECTOR FLC=5,-,0,L:var_RadarTilt
        FLOOD_LT_DN=5,-,0,L:var_GlareshieldLightingKnob,0,L:bksq_MasterGlareshieldLights,0,L:OatMapCompassLightButton_1,0,L:var_OatMapCompassLightButton_1
        FLOOD_LT_UP=5,+,100,L:var_GlareshieldLightingKnob,0,L:bksq_MasterGlareshieldLights,0,L:OatMapCompassLightButton_1,0,L:var_OatMapCompassLightButton_1
        FMS_CRSR=H:AS530_RightSmallKnob_Push,2,K:GPS_CURSOR_BUTTON,H:GTN750_KnobPush,H:KLN90B_RightCursor_Toggle/4,K:GPS_CURSOR_BUTTON
        FMS_CRSR@2=H:AS430_RightSmallKnob_Push,10,K:GPS_CURSOR_BUTTON,26,K:GPS_CURSOR_BUTTON,H:GTN650_2_KnobPush,H:GTN650_KnobPush/12,K:GPS_CURSOR_BUTTON,28,K:GPS_CURSOR_BUTTON
        FMS_INNER_CCW=H:AS530_RightSmallKnob_Left,0,K:GPS_PAGE_KNOB_DEC,H:GTN750_KnobSmallDec,H:KLN90B_RightSmallKnob_Left
        FMS_INNER_CCW@2=H:AS430_RightSmallKnob_Left,8,K:GPS_PAGE_KNOB_DEC,24,K:GPS_PAGE_KNOB_DEC,H:GTN650_2_KnobSmallDec,H:GTN650_KnobSmallDec
        FMS_INNER_CW=H:AS530_RightSmallKnob_Right,0,K:GPS_PAGE_KNOB_INC,H:GTN750_KnobSmallInc,H:KLN90B_RightSmallKnob_Right
        FMS_INNER_CW@2=H:AS430_RightSmallKnob_Right,8,K:GPS_PAGE_KNOB_INC,24,K:GPS_PAGE_KNOB_INC,H:GTN650_2_KnobSmallInc,H:GTN650_KnobSmallInc
        FMS_OUTER_CCW=H:AS530_RightLargeKnob_Left,0,K:GPS_GROUP_KNOB_DEC,H:GTN750_KnobLargeDec,H:KLN90B_RightLargeKnob_Left
        FMS_OUTER_CCW@2=H:AS430_RightLargeKnob_Left,8,K:GPS_GROUP_KNOB_DEC,24,K:GPS_GROUP_KNOB_DEC,H:GTN650_2_KnobLargeDec,H:GTN650_KnobLargeDec
        FMS_OUTER_CW=H:AS530_RightLargeKnob_Right,0,K:GPS_GROUP_KNOB_INC,H:GTN750_KnobLargeInc,H:KLN90B_RightLargeKnob_Right
        FMS_OUTER_CW@2=H:AS430_RightLargeKnob_Right,8,K:GPS_GROUP_KNOB_INC,24,K:GPS_GROUP_KNOB_INC,H:GTN650_2_KnobLargeInc,H:GTN650_KnobLargeInc
        FPL=H:AS530_FPL_Push FPL@2=H:AS430_FPL_Push GPSS=L:var_rnavDrivesHsi HALF_BANK=5,+,100,L:var_RadarTilt
        HDG=K:AP_PANEL_HEADING_HOLD HOME=2,K:GPS_MENU_BUTTON,H:GTN750_HomePush/4,K:GPS_MENU_BUTTON
        HOME@2=10,K:GPS_MENU_BUTTON,26,K:GPS_MENU_BUTTON,H:GTN650_2_HomePush,H:GTN650_HomePush/12,K:GPS_MENU_BUTTON,28,K:GPS_MENU_BUTTON
        LVL=1,+,5,L:var_dmeMode MAP=H:AS530_CLR_Push_Long MAP@2=H:AS430_CLR_Push_Long
        MENU=H:AS530_MENU_Push,H:GTN750_MENU,H:KLN90B_ALT_Push MENU@2=H:AS430_MENU_Push,H:GTN650_2_MENU,H:GTN650_MENU
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT,0,L:var_PilotTransmitSelector
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT,1,L:var_PilotTransmitSelector
        MSG=H:AS530_MSG_Push,H:GTN750_MSG,H:KLN90B_MSG_Push MSG@2=H:AS430_MSG_Push,H:GTN650_2_MSG,H:GTN650_MSG
        NAV=K:AP_NAV1_HOLD NRST=H:KLN90B_ApprArm_Push OBS=H:AS530_OBS_Push OBS@2=H:AS430_OBS_Push
        PANEL_LT_DN=5,-,0,L:var_FlightInstrumentsLightingKnob,L:var_EngineInstrumentsLightingKnob,L:var_SubpanelLightingKnob,0,L:bksq_MasterPanelLights
        PANEL_LT_UP=5,+,100,L:var_FlightInstrumentsLightingKnob,L:var_EngineInstrumentsLightingKnob,L:var_SubpanelLightingKnob,0,L:bksq_MasterPanelLights
        PAN_DN=K:COM1_VOLUME_DEC,2,K:GPS_BUTTON2,H:GTN750_VolDec PAN_LEFT=H:KLN90B_LeftLargeKnob_Left
        PAN_RIGHT=H:KLN90B_LeftLargeKnob_Right PAN_UP=K:COM1_VOLUME_INC,4,K:GPS_BUTTON2,H:GTN750_VolInc
        PROC=H:AS530_PROC_Push,H:GTN750_GoToPage-HOME-PageProcs
        PROC@2=H:AS430_PROC_Push,H:GTN650_2_GoToPage-HOME-PageProcs,H:GTN650_GoToPage-HOME-PageProcs
        PTR=2,K:GPS_BUTTON1,H:GTN750_VolPush,H:KLN90B_LeftCursor_Toggle/4,K:GPS_BUTTON1
        RANGE_CCW=H:AS530_RNG_Zoom,0,K:GPS_PAGE_KNOB_INC,H:GTN750_KnobSmallInc,H:KLN90B_LeftSmallKnob_Left
        RANGE_CW=H:AS530_RNG_Dezoom,0,K:GPS_PAGE_KNOB_DEC,H:GTN750_KnobSmallDec,H:KLN90B_LeftSmallKnob_Right
        S_DN=H:bksq_JpiButton_1_R_Short/H:bksq_JpiButton_1_R_Long
        S_ENT=H:AS530_ENT_Push,H:GTN750_ENTER,H:KLN90B_ENT_Push S_ENT@2=H:AS430_ENT_Push,H:GTN650_2_ENTER,H:GTN650_ENTER
        S_FLC=H:adf_AntAdf
        S_PAN_DN=K:COM2_VOLUME_DEC,10,K:GPS_BUTTON2,26,K:GPS_BUTTON2,H:GTN650_2_VolDec,H:GTN650_VolDec
        S_PAN_LEFT=H:bksq_wradar1_radarRangeDec S_PAN_RIGHT=H:bksq_wradar1_radarRangeInc
        S_PAN_UP=K:COM2_VOLUME_INC,12,K:GPS_BUTTON2,28,K:GPS_BUTTON2,H:GTN650_2_VolInc,H:GTN650_VolInc
        S_PTR=10,K:GPS_BUTTON1,26,K:GPS_BUTTON1,H:GTN650_2_VolPush,H:GTN650_VolPush/12,K:GPS_BUTTON1,28,K:GPS_BUTTON1
        S_RANGE_CCW=H:AS430_RNG_Zoom,8,K:GPS_PAGE_KNOB_INC,24,K:GPS_PAGE_KNOB_INC,H:GTN650_2_KnobSmallInc,H:GTN650_KnobSmallInc
        S_RANGE_CW=H:AS430_RNG_Dezoom,8,K:GPS_PAGE_KNOB_DEC,24,K:GPS_PAGE_KNOB_DEC,H:GTN650_2_KnobSmallDec,H:GTN650_KnobSmallDec
        S_UP=H:bksq_JpiButton_1_L_Short/H:bksq_JpiButton_1_L_Long S_VNV=H:adf_bfo S_VS=H:kas297b_VsButton TERR=K:GPS_OBS
        TEST=20,L:var_AutopilotStartupCounter,1,L:var_md41Test/0,L:var_md41Test
        UP=100,K:AP_ALT_VAR_INC,K:AP_VS_VAR_INC,K:AP_PITCH_REF_INC_UP
        VNAV=H:AS530_VNAV_Push
        VNV=0,0,-,30,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,H:kas297b_VsButton,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        VS=H:kas297b_VsButton XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1 YD=K:YAW_DAMPER_TOGGLE
    """,
    "cows-da40": """
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP ALT=K:AP_ALT_HOLD ALT_1000_DN=1000,K:AP_ALT_VAR_DEC
        ALT_1000_UP=1000,K:AP_ALT_VAR_INC ALT_100_DN=100,K:AP_ALT_VAR_DEC ALT_100_UP=100,K:AP_ALT_VAR_INC AP=K:AP_MASTER
        APR=K:AP_APR_HOLD ARM=H:AS1000_PFD_SOFTKEYS_10
        BARO_DN=H:AS1000_PFD_BARO_DEC,1013.23,-,0.1,100,2992,0,-,2,-,2,30,+,100,100,100,-,1,4,1,+,1,-,3150,2800,100,L:KOHLSMAN_SETTING_HG:2,0,L:AvionicsPanel_Standby_Baro
        BARO_STD=H:AS1000_PFD_SOFTKEYS_4,H:AS1000_PFD_SOFTKEYS_10,1013.23,-,0.1,0,-,2,-,2,30,+,100,3150,2800,100,L:KOHLSMAN_SETTING_HG:2,0,L:AvionicsPanel_Standby_Baro,100,100,L:AvionicsPanel_Standby_Baro,L:AvionicsPanel_Standby_Baro_KeptAt,2992,3150,2800,100,L:KOHLSMAN_SETTING_HG:2
        BARO_UP=H:AS1000_PFD_BARO_INC,1013.23,-,0.1,100,2992,0,-,2,-,2,30,+,100,100,100,-,1,4,1,-,1,+,3150,2800,100,L:KOHLSMAN_SETTING_HG:2,0,L:AvionicsPanel_Standby_Baro
        BC=K:AP_BC_HOLD CABIN_LT=0,1,B:LIGHTING_CABIN_1_Set,B:LIGHTING_CABIN_2_Set,B:LIGHTING_CABIN_3_Set
        CDI=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1
        CDI@2=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1 CLR=H:AS1000_MFD_CLR
        CLR@2=H:AS1000_PFD_CLR CRS_10_DN=3,10,-,K:GPS_OBS_SET,2,10,-,K:VOR2_SET,10,-,K:VOR1_SET
        CRS_10_UP=3,10,+,K:GPS_OBS_SET,2,10,+,K:VOR2_SET,10,+,K:VOR1_SET CRS_1_DN=H:AS1000_PFD_CRS_DEC
        CRS_1_UP=H:AS1000_PFD_CRS_INC CRS_CTR=H:AS1000_PFD_CRS_PUSH DIRECT=H:AS1000_MFD_DIRECTTO
        DIRECT@2=H:AS1000_PFD_DIRECTTO DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN
        ENT=H:AS1000_MFD_ENT_Push ENT@2=H:AS1000_PFD_ENT_Push FD=K:TOGGLE_FLIGHT_DIRECTOR FLC=K:FLIGHT_LEVEL_CHANGE
        FLOOD_LT_DN=5,-,0,B:LIGHTING_GLARESHIELD_1_Set FLOOD_LT_UP=5,+,100,B:LIGHTING_GLARESHIELD_1_Set
        FMS_CRSR=H:AS1000_MFD_FMS_Upper_PUSH FMS_CRSR@2=H:AS1000_PFD_FMS_Upper_PUSH
        FMS_INNER_CCW=H:AS1000_MFD_FMS_Upper_DEC FMS_INNER_CCW@2=H:AS1000_PFD_FMS_Upper_DEC
        FMS_INNER_CW=H:AS1000_MFD_FMS_Upper_INC FMS_INNER_CW@2=H:AS1000_PFD_FMS_Upper_INC
        FMS_OUTER_CCW=H:AS1000_MFD_FMS_Lower_DEC FMS_OUTER_CCW@2=H:AS1000_PFD_FMS_Lower_DEC
        FMS_OUTER_CW=H:AS1000_MFD_FMS_Lower_INC FMS_OUTER_CW@2=H:AS1000_PFD_FMS_Lower_INC FPL=H:AS1000_MFD_FPL_Push
        FPL@2=H:AS1000_PFD_FPL_Push HDG=K:AP_HDG_HOLD
        HOME=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        HOME@2=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        LVL=K:AP_WING_LEVELER_ON,K:AP_PITCH_LEVELER_ON,K:AUTOPILOT_ON MAP=H:AS1000_MFD_SOFTKEYS_11
        MAP@2=H:AS1000_MFD_SOFTKEYS_11 MENU=H:AS1000_MFD_MENU_Push MENU@2=H:AS1000_PFD_MENU_Push
        MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT MSG=H:AS1000_PFD_SOFTKEYS_12
        MSG@2=H:AS1000_PFD_SOFTKEYS_12 NAV=K:AP_NAV1_HOLD NRST=H:AS1000_PFD_SOFTKEYS_11 NRST@2=H:AS1000_PFD_SOFTKEYS_11
        OBS=K:GPS_OBS OBS@2=K:GPS_OBS PANEL_LT_DN=5,-,0,B:LIGHTING_PANEL_1_Set
        PANEL_LT_UP=5,+,100,B:LIGHTING_PANEL_1_Set PAN_DN=H:AS1000_MFD_JOYSTICK_DOWN PAN_LEFT=H:AS1000_MFD_JOYSTICK_LEFT
        PAN_RIGHT=H:AS1000_MFD_JOYSTICK_RIGHT PAN_UP=H:AS1000_MFD_JOYSTICK_UP PROC=H:AS1000_MFD_PROC_Push
        PROC@2=H:AS1000_PFD_PROC_Push PTR=H:AS1000_MFD_JOYSTICK_PUSH RANGE_CCW=H:AS1000_MFD_RANGE_DEC
        RANGE_CW=H:AS1000_MFD_RANGE_INC S_DN=K:AP_VS_VAR_DEC,K:AP_SPD_VAR_INC,K:AP_PITCH_REF_INC_DN
        S_ENT=H:AS1000_MFD_ENT_Push S_ENT@2=H:AS1000_PFD_ENT_Push S_FLC=K:FLIGHT_LEVEL_CHANGE
        S_PAN_DN=H:AS1000_PFD_JOYSTICK_DOWN S_PAN_LEFT=H:AS1000_PFD_JOYSTICK_LEFT
        S_PAN_RIGHT=H:AS1000_PFD_JOYSTICK_RIGHT S_PAN_UP=H:AS1000_PFD_JOYSTICK_UP S_PTR=H:AS1000_PFD_JOYSTICK_PUSH
        S_RANGE_CCW=H:AS1000_PFD_RANGE_DEC S_RANGE_CW=H:AS1000_PFD_RANGE_INC
        S_UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP S_VNV=H:AS1000_VNAV_TOGGLE S_VS=K:AP_VS_HOLD
        TERR=H:AS1000_MFD_SOFTKEYS_12 TERR@2=H:AS1000_MFD_SOFTKEYS_12
        UP=K:AP_VS_VAR_INC,K:AP_SPD_VAR_DEC,K:AP_PITCH_REF_INC_UP VNAV=H:AS1000_MFD_SOFTKEYS_10
        VNAV@2=H:AS1000_MFD_SOFTKEYS_10 VNV=H:AS1000_VNAV_TOGGLE VS=K:AP_VS_HOLD XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1
        YD=K:YAW_DAMPER_TOGGLE
    """,
    "carenado-c182t": """
        S_VS=0,K:AP_PANEL_VS_ON VS=0,K:AP_PANEL_VS_ON
        ADF_SWAP=K:ADF1_RADIO_SWAP ADF_SWAP@2=K:ADF1_RADIO_SWAP
        ALT=B:AS1000_PFD_1_ALTITUDE_BUTTON_Toggle
        ALT_1000_DN=1,B:AS1000_ControlPad_1_Altitude_1000_Dec
        ALT_1000_UP=1,B:AS1000_ControlPad_1_Altitude_1000_Inc
        ALT_100_DN=1,L:KASVsAltWheelDN,1,B:INSTRUMENT_INNER_Knob_Dec
        ALT_100_UP=1,L:KASVsAltWheelUP,1,B:INSTRUMENT_INNER_Knob_Inc
        AP=B:AS1000_PFD_1_AP_1_Toggle
        APR=B:AS1000_PFD_1_APPROACH_BUTTON_Toggle BARO_DN=H:AS1000_PFD_BARO_DEC
        BARO_STD=H:AS1000_PFD_SOFTKEYS_4,H:AS1000_PFD_SOFTKEYS_10
        BARO_UP=H:AS1000_PFD_BARO_INC BC=B:AS1000_PFD_1_BACKCOURSE_BUTTON_Toggle
        CABIN_LT=0,100,B:LIGHTING_CABIN_1_Set,B:LIGHTING_CABIN_2_Set
        CDI=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1
        CDI@2=3,1,K:AP_NAV_SELECT_SET,1,2,K:AP_NAV_SELECT_SET,K:TOGGLE_GPS_DRIVES_NAV1 CLR=H:AS1000_MFD_CLR
        CLR@2=H:AS1000_PFD_CLR CRS_10_DN=3,10,-,K:GPS_OBS_SET,2,10,-,K:VOR2_SET,10,-,K:VOR1_SET
        CRS_10_UP=3,10,+,K:GPS_OBS_SET,2,10,+,K:VOR2_SET,10,+,K:VOR1_SET CRS_1_DN=H:AS1000_PFD_CRS_DEC
        CRS_1_UP=H:AS1000_PFD_CRS_INC CRS_CTR=H:AS1000_PFD_CRS_PUSH DIRECT=H:AS1000_MFD_DIRECTTO
        DIRECT@2=H:AS1000_PFD_DIRECTTO DN=B:AS1000_PFD_1_VS_DN_Push
        ENT=H:AS1000_MFD_ENT_Push ENT@2=H:AS1000_PFD_ENT_Push
        FLOOD_LT_DN=5,-,0,B:LIGHTING_CABIN_1_Set,B:LIGHTING_CABIN_2_Set
        FLOOD_LT_UP=5,+,100,B:LIGHTING_CABIN_1_Set,B:LIGHTING_CABIN_2_Set
        FMS_CRSR=H:AS1000_MFD_FMS_Upper_PUSH FMS_CRSR@2=H:AS1000_PFD_FMS_Upper_PUSH
        FMS_INNER_CCW=H:AS1000_MFD_FMS_Upper_DEC FMS_INNER_CCW@2=H:AS1000_PFD_FMS_Upper_DEC
        FMS_INNER_CW=H:AS1000_MFD_FMS_Upper_INC FMS_INNER_CW@2=H:AS1000_PFD_FMS_Upper_INC
        FMS_OUTER_CCW=H:AS1000_MFD_FMS_Lower_DEC FMS_OUTER_CCW@2=H:AS1000_PFD_FMS_Lower_DEC
        FMS_OUTER_CW=H:AS1000_MFD_FMS_Lower_INC FMS_OUTER_CW@2=H:AS1000_PFD_FMS_Lower_INC FPL=H:AS1000_MFD_FPL_Push
        FPL@2=H:AS1000_PFD_FPL_Push HDG=B:AS1000_PFD_1_HEADING_MODE_Toggle
        HOME=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        HOME@2=H:AS1000_MFD_SOFTKEYS_11,0,L:AvionicsPanel_G1000_Engine,H:AS1000_MFD_SOFTKEYS_1,1,L:AvionicsPanel_G1000_Engine
        MAP=H:AS1000_MFD_SOFTKEYS_11 MAP@2=H:AS1000_MFD_SOFTKEYS_11 MENU=H:AS1000_MFD_MENU_Push
        MENU@2=H:AS1000_PFD_MENU_Push MIC1=0,K:PILOT_TRANSMITTER_SET,0,K:COPILOT_TRANSMITTER_SET,1,K:COM1_RECEIVE_SELECT
        MIC2=1,K:PILOT_TRANSMITTER_SET,1,K:COPILOT_TRANSMITTER_SET,1,K:COM2_RECEIVE_SELECT MSG=H:AS1000_PFD_SOFTKEYS_12
        MSG@2=H:AS1000_PFD_SOFTKEYS_12 NAV=B:AS1000_PFD_1_NAV_MODE_Toggle
        NRST=H:AS1000_PFD_SOFTKEYS_11
        NRST@2=H:AS1000_PFD_SOFTKEYS_11 OBS=K:GPS_OBS OBS@2=K:GPS_OBS
        PANEL_LT_DN=5,-,0,B:LIGHTING_POTENTIOMETER_3_Set,B:LIGHTING_PANEL_1_Set,B:LIGHTING_PEDESTRAL_1_Set,100,100,B:LIGHTING_POTENTIOMETER_4_Set
        PANEL_LT_UP=5,+,100,B:LIGHTING_POTENTIOMETER_3_Set,B:LIGHTING_PANEL_1_Set,B:LIGHTING_PEDESTRAL_1_Set,100,100,B:LIGHTING_POTENTIOMETER_4_Set
        PAN_DN=H:AS1000_MFD_JOYSTICK_DOWN PAN_LEFT=H:AS1000_MFD_JOYSTICK_LEFT PAN_RIGHT=H:AS1000_MFD_JOYSTICK_RIGHT
        PAN_UP=H:AS1000_MFD_JOYSTICK_UP PROC=H:AS1000_MFD_PROC_Push PROC@2=H:AS1000_PFD_PROC_Push
        PTR=H:AS1000_MFD_JOYSTICK_PUSH RANGE_CCW=H:AS1000_MFD_RANGE_DEC RANGE_CW=H:AS1000_MFD_RANGE_INC
        S_DN=B:AS1000_PFD_1_VS_DN_Push S_ENT=H:AS1000_MFD_ENT_Push
        S_ENT@2=H:AS1000_PFD_ENT_Push
        S_PAN_DN=H:AS1000_PFD_JOYSTICK_DOWN S_PAN_LEFT=H:AS1000_PFD_JOYSTICK_LEFT
        S_PAN_RIGHT=H:AS1000_PFD_JOYSTICK_RIGHT S_PAN_UP=H:AS1000_PFD_JOYSTICK_UP S_PTR=H:AS1000_PFD_JOYSTICK_PUSH
        S_RANGE_CCW=H:AS1000_PFD_RANGE_DEC S_RANGE_CW=H:AS1000_PFD_RANGE_INC
        S_UP=B:AS1000_PFD_1_VS_UP_Push
        S_VNV=-,30,0,300,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/-,30,0,300,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        TERR=H:AS1000_MFD_SOFTKEYS_12 TERR@2=H:AS1000_MFD_SOFTKEYS_12
        UP=B:AS1000_PFD_1_VS_UP_Push VNAV=H:AS1000_MFD_SOFTKEYS_10
        VNAV@2=H:AS1000_MFD_SOFTKEYS_10
        VNV=-,30,0,300,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,0,K:AP_PANEL_VS_ON,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next/-,30,0,300,0,60,0,100,100,300,0,1500,2000,1.3,0.95,0,100,0,K:AP_VS_VAR_SET_ENGLISH,L:AvPanel_VNV_Rate,1,L:AvPanel_VNV,30,+,L:AvPanel_VNV_Next
        XPDR_MODE=1,1,4,A:TRANSPONDER_STATE:1
    """,
}


@FAMILY
def test_what_every_function_sets(key):
    # a family's own row replaces EVERY's
    found = {f"{button}{'@2' * (device == 2)}={'/'.join(uses(code) for code in profile.actions(entry).values())}"
             for device, buttons in FAMILIES[key].DEVICE.items() for button, entry in buttons.items()}
    rows = dict(row.split("=", 1) for row in EVERY.split())
    rows.update(row.split("=", 1) for row in SETS[key].split())
    assert found == {f"{button}={uses_}" for button, uses_ in rows.items()}


# the sim's clocks 50 s into a flight that started at 1000000 s of its date and time, and when a setting was kept
# (parts.kept()): 10 s into it; EARLIER, in a flight before, of another time or of the same start but later in it
FLIGHT = 1_000_000
CLOCK = {"E:SIMULATION TIME": 50, "E:ABSOLUTE TIME": FLIGHT + 50,
         **{f"L:AvionicsPanel_{name}{parts.KEPT_AT}": FLIGHT + 10 for name in ("Squawk", "Baro", "Standby_Baro")}}
EARLIER = (900_000, FLIGHT + 120, FLIGHT - 100)


def test_the_vfr_key_sets_the_squawk_asked_for():
    # XPNDR_SET takes the code in Bco16, a digit to a hex digit, which the code packs itself: the tables' 7000
    # (0x7000) unless another is asked for, and nothing else changes with it
    for key in FAMILIES:
        usual, other = profile.tables(FAMILIES[key]), profile.tables(FAMILIES[key], "1200")
        assert [b for d in (1, 2) for b in usual[d] if usual[d][b] != other[d][b]] == ["VFR"], key
        for table, code in ((usual, 7000), (other, 1200)):
            [value] = [v for e, v in run(profile.actions(table[1]["VFR"])["onPress"], {
                "TRANSPONDER CODE:1": 4521, "L:AvionicsPanel_Squawk_Kept": 0, **CLOCK}) if e == "K:XPNDR_SET"]
            assert value == int(str(code), 16), (key, value)
        assert profile.tables(FAMILIES[key], 1200) == other
        assert profile.tables(FAMILIES[key], "7000") == usual
    for bad in ("7800", "120", "12000", "VFR", "", 120):
        with pytest.raises(ValueError, match="not a squawk code"):
            profile.tables(FAMILIES["g1000"], bad)


def test_squawk_packs_the_digits_a_digit_to_a_hex_digit_for_every_code():
    # XPNDR_SET takes 0x1200 for 1200: the simulator does not convert an L: variable read as Bco16 (in flight 7000
    # went out as 0x1B58, which the transponder showed as 1350), so the code packs the digits itself
    for n in range(4096):
        digits = int(f"{n:04o}")                                     # every code of four digits 0 to 7, as a number
        assert run(parts.squawk(str(digits))) == [("K:XPNDR_SET", int(str(digits), 16))], digits
    assert "Bco16" not in parts.vfr()


@FAMILY
def test_vfr_toggles_the_vfr_code(key):
    # from another code VFR keeps it, squawks 7000 and selects ALT; on 7000 it squawks the code kept, once, and
    # leaves the mode; with none kept it only selects ALT, as with one kept in the flight before (the sim's clock
    # gone back since). 0000 is a code too.
    code = FAMILIES[key].DEVICE[1]["VFR"]
    alt = ("A:TRANSPONDER STATE:1", 4)
    kept, keeps, at = "L:AvionicsPanel_Squawk", "L:AvionicsPanel_Squawk_Kept", "L:AvionicsPanel_Squawk_KeptAt"
    for other in (4521, 0):
        out = run(code, {"TRANSPONDER CODE:1": other, keeps: 0, **CLOCK})
        assert out == [(kept, other), (at, FLIGHT + 50), (keeps, 1), ("K:XPNDR_SET", 0x7000), alt]
        out = run(code, {"TRANSPONDER CODE:1": 7000, keeps: 1, kept: other, **CLOCK})
        assert out == [("K:XPNDR_SET", int(f"{other:04d}", 16)), (keeps, 0)]      # 4521 back as 0x4521
        for before in EARLIER:
            assert run(code, {"TRANSPONDER CODE:1": 7000, keeps: 1, kept: other, **CLOCK, at: before}) == [alt]
    assert run(code, {"TRANSPONDER CODE:1": 7000, keeps: 0, **CLOCK}) == [alt]
    assert parts.KEPT_AT not in profile.label(code)                    # when it was kept: no name of its own
    # a code entered with the squawk digits forgets the code kept
    for d, step in ((1, 1000), (2, 100), (3, 10), (4, 1)):
        for way, event in (("UP", "INC"), ("DN", "DEC")):
            assert run(FAMILIES[key].DEVICE[1][f"SQK_D{d}_{way}"]) == [(f"K:XPNDR_{step}_{event}", None), (keeps, 0)]


def test_a_vfr_code_replaces_the_squawk_of_the_table():
    # a table's VFR toggle keeps its code unless one is asked for, 1200 included, and its way to select ALT; a VFR
    # key that sets no squawk, or a squawk without the toggle, takes no code
    def command(entry, vfr):
        return profile.tables(SimpleNamespace(NAME="test", DEVICE={1: {"VFR": entry}, 2: {}}), vfr)[1]["VFR"]

    ident, alt = k("XPNDR_IDENT_ON"), h("TransponderALT")
    assert command(parts.vfr(), None) == parts.vfr()
    assert command(parts.vfr(), "1200") == parts.vfr("1200")
    assert command(parts.vfr("1200", alt), "7000") == parts.vfr("7000", alt)
    assert command(ident, None) == ident
    for entry in (ident, k("XPNDR_SET", "7000"), parts.vfr() + " " + ident):
        with pytest.raises(ValueError, match="the VFR key of test has no VFR toggle"):
            command(entry, "1200")
    with pytest.raises(ValueError, match="not a squawk code"):
        command(ident, "7800")


def cdi_shows(key, source):
    """The variables by which a Garmin family's CDI shows source ("GPS", 1 or 2): the G3X Touch keeps GPS DRIVES
    NAV1 and AUTOPILOT NAV SELECTED on it, the G1000 NXi L:PFD_CDI_Source (3 for GPS), which it also writes when it
    starts, where AUTOPILOT NAV SELECTED may be stale"""
    if key in G1000:
        return {"L:PFD_CDI_Source": 3 if source == "GPS" else source, "GPS DRIVES NAV1": source == "GPS",
                "AUTOPILOT NAV SELECTED": 2}
    return {"GPS DRIVES NAV1": source == "GPS", "AUTOPILOT NAV SELECTED": 1 if source == "GPS" else source}


@pytest.mark.parametrize("key", [*G1000, "g3x"])
def test_the_fast_crs_step_sets_the_course_the_cdi_shows(key):
    # 10° on the GPS's OBS course, or on the course of the NAV radio the CDI shows, in whole degrees from 0 to 360
    table = FAMILIES[key].DEVICE[1]
    courses = {"GPS OBS VALUE": 355.4, "NAV OBS:1": 5, "NAV OBS:2": 180}
    for radio, up, down in ((1, 15, 355), (2, 190, 170)):
        variables = {**cdi_shows(key, radio), **courses}
        assert run(table["CRS_10_UP"], variables) == [(f"K:VOR{radio}_SET", up)]
        assert run(table["CRS_10_DN"], variables) == [(f"K:VOR{radio}_SET", down)]
    variables = {**cdi_shows(key, "GPS"), **courses}
    assert run(table["CRS_10_UP"], variables) == [("K:GPS_OBS_SET", 5)]
    assert run(table["CRS_10_DN"], variables) == [("K:GPS_OBS_SET", 345)]
    assert table["CRS_1_UP"] != table["CRS_10_UP"] and table["CRS_1_DN"] != table["CRS_10_DN"]


@FAMILY
def test_xpdr_mode_switches_between_standby_and_alt(key):
    # Working Title's G1000 NXi and G3X Touch and the KT 76 of the KAP 140 cockpit keep the transponder's mode in
    # TRANSPONDER STATE:1 (the SDK: 0 off, 1 standby, 2 test, 3 on, 4 ALT, 5 ground): standby or off goes to ALT,
    # any other mode to standby, also the ground mode a G3X Touch may turn ALT into on the ground
    # (TransponderAutoGroundAltManager.ts), and so does the simulator's GTX 327 in Black Square's Bonanza (Asobo's
    # AS330.js), whose ALT and STBY keys it drops while the transponder is off
    code = FAMILIES[key].DEVICE[1]["XPDR_MODE"]
    alt, standby = ("A:TRANSPONDER STATE:1", 4), ("A:TRANSPONDER STATE:1", 1)
    for mode, then in ((0, alt), (1, alt), (2, standby), (3, standby), (4, standby), (5, standby)):
        assert run(code, {"TRANSPONDER STATE:1": mode}) == [then]


@FAMILY
def test_com_1_and_com_2_switch_their_receiver_on_and_off(key):
    # each sets its own receiver to the opposite of what it is, but keeps the one transmitted on (an audio panel
    # always plays it); MIC 1 and MIC 2 transmit on their radio and listen to it
    table = FAMILIES[key].DEVICE[1]
    for radio, other in ((1, 2), (2, 1)):
        for listening in (0, 1):
            for talking in (0, 1):
                variables = {f"COM RECEIVE EX1:{radio}": listening, f"COM RECEIVE EX1:{other}": 1 - listening,
                             f"COM TRANSMIT:{radio}": talking, f"COM TRANSMIT:{other}": 1 - talking}
                assert run(table[f"COM{radio}"], variables) == [
                    (f"K:COM{radio}_RECEIVE_SELECT", bool(not listening or talking))], (radio, listening, talking)
        mic = run(table[f"MIC{radio}"])
        assert (f"K:COM{radio}_RECEIVE_SELECT", 1) in mic and ("K:PILOT_TRANSMITTER_SET", radio - 1) in mic


@FAMILY
def test_the_fast_hdg_step_moves_the_heading_bug(key):
    # 10° from where the bug is, not from the heading flown, in whole degrees from 0 to 360
    table = FAMILIES[key].DEVICE[1]
    variables = {"AUTOPILOT HEADING LOCK DIR:1": 355.4, "HEADING INDICATOR:1": 90}
    assert run(table["HDG_10_UP"], variables) == [("K:HEADING_BUG_SET", 5)]
    assert run(table["HDG_10_DN"], variables) == [("K:HEADING_BUG_SET", 345)]


@FAMILY
def test_the_hdg_push_sets_the_bug_to_the_heading(key):
    # the heading flown, in whole degrees from 0 to 359, half a degree rounded up
    code = FAMILIES[key].DEVICE[1]["HDG_SYNC"]
    for heading, bug in ((359.6, 0), (90.4, 90), (90.5, 91), (0.4, 0)):
        variables = {"HEADING INDICATOR:1": heading, "AUTOPILOT HEADING LOCK DIR:1": 200}
        assert run(code, variables) == [("K:HEADING_BUG_SET", bug)]


@pytest.mark.parametrize("key", BENDIX)
def test_the_fast_crs_step_of_a_bendix_king_cockpit_is_nav_1s(key):
    table = FAMILIES[key].DEVICE[1]
    variables = {"NAV OBS:1": 355, "NAV OBS:2": 90}
    assert run(table["CRS_10_UP"], variables) == [("K:VOR1_SET", 5)]
    assert run(table["CRS_10_DN"], variables) == [("K:VOR1_SET", 345)]


def test_the_g3x_slow_crs_step_is_on_what_the_cdi_shows():
    table = FAMILIES["g3x"].DEVICE[1]
    gps_obs, nav1, nav2 = (("K:GPS_OBS_INC", "K:GPS_OBS_DEC"), ("K:VOR1_OBI_INC", "K:VOR1_OBI_DEC"),
                           ("K:VOR2_OBI_INC", "K:VOR2_OBI_DEC"))
    for gps, radio, (up, down) in ((1, 1, gps_obs), (1, 2, gps_obs), (0, 1, nav1), (0, 2, nav2)):
        variables = {"GPS DRIVES NAV1": gps, "AUTOPILOT NAV SELECTED": radio}
        assert run(table["CRS_1_UP"], variables) == [(up, None)]
        assert run(table["CRS_1_DN"], variables) == [(down, None)]


def test_the_g3x_centres_the_course_of_the_nav_radio_the_cdi_shows():
    # CRS CTR: the localizer's course, or the course to the VOR (its radial + 180°), in whole degrees; nothing on
    # GPS or without a signal (the G1000 NXi takes its CRS push as an H: event)
    code = FAMILIES["g3x"].DEVICE[1]["CRS_CTR"]
    signals = {"NAV HAS LOCALIZER:1": 1, "NAV LOCALIZER:1": 94.6, "NAV HAS NAV:1": 1, "NAV RADIAL:1": 10,
               "NAV HAS LOCALIZER:2": 0, "NAV LOCALIZER:2": 0, "NAV HAS NAV:2": 1, "NAV RADIAL:2": 200.4}

    def centred(gps, radio, **changed):
        return run(code, {"GPS DRIVES NAV1": gps, "AUTOPILOT NAV SELECTED": radio, **signals, **changed})

    assert centred(0, 1) == [("K:VOR1_SET", 95)]
    assert centred(0, 2) == [("K:VOR2_SET", 20)]
    assert centred(0, 2, **{"NAV HAS NAV:2": 0}) == []
    assert centred(1, 1) == centred(1, 2) == []


@pytest.mark.parametrize("key", BENDIX)
def test_crs_ctr_of_a_bendix_king_cockpit_centres_nav_1(key):
    # the course of NAV 1, whose course the knob sets, whatever the CDI shows: the localizer's, or the course to
    # the VOR, in whole degrees; nothing without a signal
    code = FAMILIES[key].DEVICE[1]["CRS_CTR"]
    signals = {"NAV HAS LOCALIZER:1": 0, "NAV LOCALIZER:1": 0, "NAV HAS NAV:1": 1, "NAV RADIAL:1": 200.5}
    assert run(code, signals) == [("K:VOR1_SET", 21)]
    assert run(code, {**signals, "NAV HAS LOCALIZER:1": 1, "NAV LOCALIZER:1": 94.4}) == [("K:VOR1_SET", 94)]
    assert run(code, {**signals, "NAV HAS NAV:1": 0}) == []


def test_the_g1000_cdi_key_cycles_gps_nav_1_and_nav_2():
    # as the NXi's CDI softkey: GPS, NAV 1, NAV 2, GPS, in both units, also with a stale AUTOPILOT NAV SELECTED
    for device in (1, 2):
        code = FAMILIES["g1000"].DEVICE[device]["CDI"]
        for source, then in (("GPS", ("K:AP_NAV_SELECT_SET", 1)), (1, ("K:AP_NAV_SELECT_SET", 2)),
                             (2, ("K:TOGGLE_GPS_DRIVES_NAV1", None))):
            assert run(code, cdi_shows("g1000", source)) == [then]


@pytest.mark.parametrize("key", GARMIN)
def test_the_garmin_fd_key_does_nothing_with_the_autopilot_engaged(key):
    code = FAMILIES[key].DEVICE[1]["FD"]
    assert run(code, {"AUTOPILOT MASTER": 0}) == [("K:TOGGLE_FLIGHT_DIRECTOR", None)]
    assert run(code, {"AUTOPILOT MASTER": 1}) == []


@pytest.mark.parametrize("key", GARMIN)
def test_the_garmin_up_and_dn_step_the_reference_of_the_vertical_mode(key):
    # VS first, then IAS (nose up slows it), then pitch, and nothing in another mode
    table = FAMILIES[key].DEVICE[1]
    modes = ("AUTOPILOT VERTICAL HOLD", "AUTOPILOT FLIGHT LEVEL CHANGE", "AUTOPILOT PITCH HOLD")
    for on, up, down in (((1, 1, 1), "AP_VS_VAR_INC", "AP_VS_VAR_DEC"), ((0, 1, 1), "AP_SPD_VAR_DEC", "AP_SPD_VAR_INC"),
                         ((0, 0, 1), "AP_PITCH_REF_INC_UP", "AP_PITCH_REF_INC_DN"), ((0, 0, 0), None, None)):
        variables = dict(zip(modes, on, strict=True))
        for button, event in (("UP", up), ("S_UP", up), ("DN", down), ("S_DN", down)):
            assert run(table[button], variables) == ([(f"K:{event}", None)] if event else [])


TOGGLED_STD = sorted(key for key in FAMILIES if FAMILIES[key].DEVICE[1]["BARO_STD"] == parts.STD_TOGGLE["BARO_STD"])


def test_std_names_the_altimeter():
    # BAROMETRIC_STD_PRESSURE takes the index of the altimeter (the SDK): the first one; the G3X Touch sends it
    # alone, the Bendix/King cockpits as STD_TOGGLE does (below), the Bonanza to both its altimeters
    # (tests/test_ifr1.py, test_bonanza_baro_steps_and_restores_both_altimeters)
    assert TOGGLED_STD == ["gns", "gtn"]
    assert run(FAMILIES["g3x"].DEVICE[1]["BARO_STD"]) == [("K:BAROMETRIC_STD_PRESSURE", 1)]


@pytest.mark.parametrize("key", TOGGLED_STD)
def test_std_pressed_again_returns_to_the_setting_before(key):
    # from another setting STD keeps it and sets STD; within half a hPa of 1013.2 it sets the setting kept
    # (KOHLSMAN_SET: millibars * 16), once; with none kept, or one kept in the flight before, it does nothing there
    code = FAMILIES[key].DEVICE[1]["BARO_STD"]
    at = "L:AvionicsPanel_Baro_KeptAt"
    assert run(code, {"KOHLSMAN SETTING MB:1": 1003.0, "L:AvionicsPanel_Baro": 0, **CLOCK}) == [
        ("L:AvionicsPanel_Baro", 1003.0), (at, FLIGHT + 50), ("K:BAROMETRIC_STD_PRESSURE", 1)]
    assert run(code, {"KOHLSMAN SETTING MB:1": 1013.25, "L:AvionicsPanel_Baro": 1003.0, **CLOCK}) == [
        ("K:KOHLSMAN_SET", 16048), ("L:AvionicsPanel_Baro", 0)]
    assert run(code, {"KOHLSMAN SETTING MB:1": 1013.25, "L:AvionicsPanel_Baro": 0, **CLOCK}) == []
    for before in EARLIER:
        assert run(code, {"KOHLSMAN SETTING MB:1": 1013.25, "L:AvionicsPanel_Baro": 1003.0, **CLOCK, at: before}) == []
    # 29.92 inHg is STD too; a QNH of 1013 hPa, 29.91 or 29.93 inHg is not, so a press there sets STD
    assert run(code, {"KOHLSMAN SETTING MB:1": 1013.21, "L:AvionicsPanel_Baro": 1003.0,
                      **CLOCK})[0][0] == "K:KOHLSMAN_SET"
    for qnh in (1013.0, 1012.87, 1013.55, 1020.0):
        assert run(code, {"KOHLSMAN SETTING MB:1": qnh, "L:AvionicsPanel_Baro": 1003.0, **CLOCK}) == [
            ("L:AvionicsPanel_Baro", qnh), (at, FLIGHT + 50), ("K:BAROMETRIC_STD_PRESSURE", 1)]
    # a turn of the BARO ring forgets the setting kept
    for button, event in (("BARO_UP", "K:KOHLSMAN_INC"), ("BARO_DN", "K:KOHLSMAN_DEC")):
        assert run(FAMILIES[key].DEVICE[1][button]) == [(event, None), ("L:AvionicsPanel_Baro", 0)]


def test_the_da40s_standby_altimeter_follows_the_pfd():
    # the NXi's knob and STD Baro as on the G1000 NXi, then the standby (aircraft.DA40_STANDBY): a detent sets it a
    # step of 0.01 inHg from the PFD's setting, to 0.01 inHg, within the standby's 28 to 31.5, and forgets the setting
    # STD kept; STD keeps the PFD's setting and sets 29.92, on STD sets the setting kept, once
    table, standby, kept = FAMILIES["cows-da40"].DEVICE[1], "L:KOHLSMAN SETTING HG:2", "L:AvionicsPanel_Standby_Baro"
    up, down = ("BARO_UP", "H:AS1000_PFD_BARO_INC"), ("BARO_DN", "H:AS1000_PFD_BARO_DEC")

    def detent(turn, pfd, standby_before, kept_before):
        """The standby a detent sets, with the PFD at pfd inHg (29.92 on STD)"""
        state = {"KOHLSMAN SETTING MB:1": pfd * 33.8639, "KOHLSMAN SETTING HG:1": pfd, standby: standby_before,
                 kept: kept_before, **CLOCK}
        sent = run(table[turn[0]], state)
        assert sent[0] == (turn[1], None) and sent[2] == (kept, 0) and len(sent) == 3, sent
        return sent[1][1] if sent[1][0] == standby else sent

    for turn, pfd, want in ((up, 29.951, 29.96), (down, 29.951, 29.94), (up, 30.1249, 30.13), (up, 31.5, 31.5),
                            (down, 28.0, 28.0), (down, 27.5, 28.0)):
        assert detent(turn, pfd, 29.5, 29.5) == want, (turn, pfd)
    # turned back and forth with the NXi stepping 1 hPa, from whole hPa and from other settings, or 0.01 inHg: the
    # standby never moves against the turn and ends within 0.025 inHg of the PFD's setting, the same with the PFD in
    # inHg
    for nxi_step, starts in ((1 / 33.8639, [hpa / 33.8639 for hpa in range(1005, 1013)] + [29.8, 29.805]),
                             (0.01, (29.8, 30.12))):
        for start in starts:
            pfd, settled = start, round(start, 2)
            for sign in (1, 1, -1, 1, -1, -1, -1, 1, 1, 1, -1, 1, -1, -1):
                now = detent(up if sign > 0 else down, pfd, settled, 0)
                pfd += sign * nxi_step
                assert (now - settled) * sign >= 0 and abs(now - pfd) < 0.025, (nxi_step, start, now, pfd)
                assert nxi_step > 0.01 or abs(now - pfd) < 1e-6
                settled = now
    # a standby 0.01 to 0.03 inHg ahead of the PFD's setting in the turn's direction stays (0.01: the step's own),
    # one further off or behind takes the step from the PFD's
    for turn, standby_before, want in ((up, 29.91, 29.91), (up, 29.92, 29.92), (up, 29.93, 29.93),
                                       (up, 29.94, 29.91), (up, 29.88, 29.91), (down, 29.89, 29.89),
                                       (down, 29.88, 29.88), (down, 29.87, 29.87), (down, 29.86, 29.89),
                                       (down, 29.92, 29.89)):
        assert detent(turn, 29.90, standby_before, 0) == want, (turn, standby_before)
    # with the PFD in inHg, a standby off by up to 0.03 inHg (a STD push that missed STD Baro, its own knob) meets the
    # PFD within three detents either way without moving against the turn, and stays on it
    for turn, sign in ((up, 1), (down, -1)):
        for gap in (-3, -2, -1, 1, 2, 3, 5):
            pfd, settled = 29.90, round(29.90 + gap / 100, 2)
            for n in range(6):
                now = detent(turn, pfd, settled, 0)
                pfd = round(pfd + sign / 100, 2)
                assert (now - settled) * sign >= 0 or abs(gap) > 3, (turn, gap, n, now)
                assert n < 3 or abs(now - pfd) < 1e-6, (turn, gap, n, now, pfd)
                settled = now
    # on STD, from the setting the NXi leaves STD for: the one kept while the standby reads the panel's 29.92, else
    # the standby's own (STD from the cockpit; a QNH of 29.92)
    assert detent(up, 29.92, 29.92, 29.62) == 29.63
    assert detent(down, 29.92, 29.92, 29.62) == 29.61
    assert detent(up, 29.92, 30.12, 0) == 30.13
    assert detent(up, 29.92, 30.12, 29.62) == 30.13
    assert detent(down, 29.92, 29.92, 0) == 29.91
    softkeys = [("H:AS1000_PFD_SOFTKEYS_4", None), ("H:AS1000_PFD_SOFTKEYS_10", None)]
    at = f"{kept}_KeptAt"
    assert run(table["BARO_STD"], {"KOHLSMAN SETTING MB:1": 1003.0, "KOHLSMAN SETTING HG:1": 29.6189, kept: 0,
                                   **CLOCK}) == [*softkeys, (kept, 29.62), (at, FLIGHT + 50), (standby, 29.92)]
    assert run(table["BARO_STD"], {"KOHLSMAN SETTING MB:1": 1013.21, kept: 29.62, **CLOCK}) == [
        *softkeys, (standby, 29.62), (kept, 0)]
    assert run(table["BARO_STD"], {"KOHLSMAN SETTING MB:1": 1013.21, kept: 31.75, **CLOCK}) == [
        *softkeys, (standby, 31.5), (kept, 0)]
    assert run(table["BARO_STD"], {"KOHLSMAN SETTING MB:1": 1013.25, kept: 0, **CLOCK}) == softkeys
    # a setting kept in the flight before: none to return to, nor to step from on STD
    for before in EARLIER:
        assert run(table["BARO_STD"], {"KOHLSMAN SETTING MB:1": 1013.21, kept: 29.62, **CLOCK, at: before}) == softkeys
    assert detent(up, 29.92, 29.92, 29.62) == 29.63
    assert run(table[up[0]], {"KOHLSMAN SETTING MB:1": 1013.21, "KOHLSMAN SETTING HG:1": 29.92, standby: 29.92,
                              kept: 29.62, **CLOCK, at: EARLIER[0]})[1] == (standby, 29.93)


def test_the_kfc_150_rocker_steps_the_reference_of_the_mode():
    # the altitude held in ALT, else the rate in VS, else the pitch, and nothing in another mode
    table = FAMILIES[BONANZA].DEVICE[1]
    modes = ("AUTOPILOT ALTITUDE LOCK", "AUTOPILOT VERTICAL HOLD", "AUTOPILOT PITCH HOLD")
    for on, up, down in (((1, 1, 1), ("AP_ALT_VAR_INC", 100), ("AP_ALT_VAR_DEC", 100)),
                         ((0, 1, 1), ("AP_VS_VAR_INC", None), ("AP_VS_VAR_DEC", None)),
                         ((0, 0, 1), ("AP_PITCH_REF_INC_UP", None), ("AP_PITCH_REF_INC_DN", None)),
                         ((0, 0, 0), None, None)):
        variables = dict(zip(modes, on, strict=True))
        for button, sent in (("UP", up), ("DN", down)):
            assert run(table[button], variables) == ([(f"K:{sent[0]}", sent[1])] if sent else [])


# VNV's descent calculator in the autopilots without VNAV: by table, what enters VS (the KAP 140's event, before the
# rate; the KAS 297B's VS ENG key, after it) and the flags of the autopilot engaged in ALT hold, where it enters VS,
# in VS, where it does not, and off, where the KFC 150's VS ENG would set the flight director's mode and the KAP 140
# is in no ALT hold to leave
_AP = {"AUTOPILOT MASTER": 1, "AUTOPILOT PITCH HOLD": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0}
_OFF = {"AUTOPILOT MASTER": 0, "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT PITCH HOLD": 0,
        "AUTOPILOT GLIDESLOPE ACTIVE": 0}
_IN_ALT = {**_AP, "AUTOPILOT ALTITUDE LOCK": 1, "AUTOPILOT VERTICAL HOLD": 0}
_IN_VS = {**_AP, "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT VERTICAL HOLD": 1}
KAP140_VS = (("K:AP_PANEL_VS_ON", 0), "before")
KFC150_VS = (("H:kas297b_VsButton", None), "after")
VNV = {"gns": KAP140_VS, "gtn": KAP140_VS, "carenado-c182t": KAP140_VS, BONANZA: KFC150_VS}


NOW = 1000                     # the sim's clock in flight() (E:SIMULATION TIME, seconds)


def followed(rate):
    """What VNV keeps after setting a rate, for its recalculation (parts.follow): the rate, that it follows, and
    when it next works the rate out"""
    return [(f"L:{parts.VNV_RATE}", rate), (f"L:{parts.VNV_ACTIVE}", 1),
            (f"L:{parts.VNV_NEXT}", NOW + parts.VNV_INTERVAL)]


def vnv_sends(key, rate, engages=True):
    """What VNV or SHIFT, VNV sends in this table for a rate (None: nothing), entering VS or not"""
    if rate is None:
        return []
    (engage, where), set_vs = VNV[key], ("K:AP_VS_VAR_SET_ENGLISH", rate)
    if not engages:
        return [set_vs, *followed(rate)]
    return [*([engage, set_vs] if where == "before" else [set_vs, engage]), *followed(rate)]


def flight(altitude=8000, selected=4000, speed=120, tds=0, gps=0, ias=140, **more):
    """The variables VNV and SHIFT, VNV read: the altimeter's and the selected altitude (ft), the ground speed (kt),
    TDS's GTNXi's and the GPS's distance to the active waypoint (nm), the indicated airspeed (kt) against a stall
    speed of 60 kt and a Vne of 200 kt, the sim's clock, and more of them by name"""
    return {"INDICATED ALTITUDE": altitude, "AUTOPILOT ALTITUDE LOCK VAR:1": selected, "GROUND VELOCITY": speed,
            "L:TDSGTNXI_NextWaypointDistanceNM": tds, "GPS WP DISTANCE": gps, "L:var_rnavDrivesHsi": 0,
            "L:var_RNAV_DME": 0, "L:WTAP_VNAV_Required_VS": 0, "AIRSPEED INDICATED": ias, "DESIGN SPEED VS1": 60,
            "AIRSPEED BARBER POLE": 200, "E:SIMULATION TIME": NOW, **more}


def vnv(entry):
    """VNV's code as pressed (it sets the rate again as it is let go: test_vnv_sets_its_rate_again_...)"""
    return entry["press"] if isinstance(entry, dict) else entry


def text(entry):
    """an entry's codes, every event's, as one text"""
    return " ".join(profile.actions(entry).values())


@pytest.mark.parametrize("key", sorted(VNV))
def test_vnv_sets_the_rate_to_the_selected_altitude_at_the_waypoint(key):
    # (selected - altitude) / (distance / ground speed in minutes), rounded to 100 ft/min and kept between 300 and
    # 1500 ft/min down or 2000 ft/min up; VS entered unless it is on; nothing without a distance, at 30 knots or less,
    # within 100 ft of the selected altitude, in a climb below 1.3 times the stall speed (78 kt here) or in a
    # descent at 95 % of Vne (190 kt here) or faster
    code = vnv(TABLES[key].DEVICE[1]["VNV"])
    for case, rate in ((flight(gps=20), -400),                                    # 4000 ft in 10 min
                       (flight(9000, 4000, 140, gps=20), -600),                    # 583 ft/min, rounded
                       (flight(gps=5), -1500),                                     # 3000 ft/min, clamped
                       (flight(5000, 4000, 100, gps=20), -300),                    # 83 ft/min, clamped
                       (flight(3000, 7500, gps=10), 900),                          # a climb: 4500 ft in 5 min
                       (flight(3000, 9000, gps=5), 2000),                          # 2400 ft/min up, clamped
                       (flight(3000, 7500, gps=10, ias=77), None),                 # too slow to climb
                       (flight(3000, 7500, gps=10, ias=79), 900),
                       (flight(gps=20, ias=191), None),                            # too fast to descend
                       (flight(gps=20, ias=189), -400),
                       (flight(gps=20, ias=191, **{"AIRSPEED BARBER POLE": 0}), -400),   # no Vne given: no guard
                       (flight(3000, 3500, 100, gps=20), 300),                     # 42 ft/min up, clamped
                       (flight(), None),                                           # no distance
                       (flight(gps=-1), None),
                       (flight(speed=30, gps=20), None),                           # too slow
                       (flight(speed=0, gps=20), None),
                       (flight(4080, 4000, gps=20), None),                         # at the selected altitude
                       (flight(3920, 4000, gps=20), None),
                       (flight(4000, 4000, gps=20), None)):
        assert run(code, {**case, **_IN_ALT}) == vnv_sends(key, rate), (case, rate)
        assert run(code, {**case, **_IN_VS}) == vnv_sends(key, rate, False), (case, rate)   # VS is on: the rate
        assert run(code, {**case, **_OFF}) == vnv_sends(key, rate, False), (case, rate)     # off: the rate alone
        if VNV[key] == KFC150_VS:                                             # in pitch mode: VS ENG
            pitch = {**_AP, "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT PITCH HOLD": 1}
            assert run(code, {**case, **pitch}) == vnv_sends(key, rate), (case, rate)
            glideslope = {**pitch, "AUTOPILOT GLIDESLOPE ACTIVE": 1}               # on a glideslope: not
            assert run(code, {**case, **glideslope}) == vnv_sends(key, rate, False), (case, rate)


@pytest.mark.parametrize("key", sorted(VNV))
def test_vnv_takes_the_first_distance_above_0(key):
    # TDS's GTNXi's where a TDS GTN is fitted (or the autopilot part alone does not know), then the GPS's (Working
    # Title's GNS and G1000 NXi write it); in the Bonanza first the KNS 81's RNAV distance, while the HSI shows RNAV
    code = vnv(TABLES[key].DEVICE[1]["VNV"])

    def rate(**case):
        return [v for name, v in run(code, flight(**case, **_IN_VS)) if name == "K:AP_VS_VAR_SET_ENGLISH"]
    if key in ("gns", "carenado-c182t"):                    # the GPS alone: a TDS variable there is left over
        assert rate(tds=20, gps=40) == [-300] and rate(tds=20) == []
        return
    assert rate(tds=20, gps=40) == [-400]
    assert rate(tds=0, gps=40) == [-300]                    # 4000 ft in 20 min, clamped to 300
    assert rate(tds=-1, gps=10) == [-800]
    rnav = {"L:var_rnavDrivesHsi": 1, "L:var_RNAV_DME": 10}
    assert rate(tds=20, **rnav) == ([-800] if key == BONANZA else [-400])   # the Bonanza's own KNS 81
    assert rate(tds=20, **{**rnav, "L:var_rnavDrivesHsi": 0}) == [-400]


@pytest.mark.parametrize("key", sorted(k for k, v in VNV.items() if v == KAP140_VS))
def test_vnv_sets_its_rate_again_as_it_is_let_go(key):
    # behind WT's G1000 NXi or GNS VS comes a frame after AP_PANEL_VS_ON and takes the present vertical speed: the
    # KAP 140's release sets the rate again, without entering VS a second time
    entry = TABLES[key].DEVICE[1]["VNV"]
    assert set(entry) == {"press", "release"}
    assert entry == TABLES[key].DEVICE[1]["S_VNV"]
    released = run(entry["release"], {**flight(gps=20, tds=20), **_IN_VS})
    assert released == [("K:AP_VS_VAR_SET_ENGLISH", -400), *followed(-400)]
    assert VNV[key][0][0][2:] not in entry["release"]
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in run(entry["press"], {**flight(gps=20, tds=20), **_IN_ALT})


@pytest.mark.parametrize("key", [BONANZA])
def test_the_kfc150s_vnv_sends_on_press_alone(key):
    # the rate, then VS ENG, once: the rate set again on release, while VS ENG takes it, stopped VNV working
    entry = TABLES[key].DEVICE[1]["VNV"]
    assert isinstance(entry, str) and "if{ (>H:kas297b_VsButton) }" in entry


def test_vnv_reads_the_distances_of_the_navigators_it_is_composed_with():
    # unit 1's first (a GNS's, PMS50's GTN's and the NXi's: the GPS's; a TDS GTN's: TDS's), then unit 2's, then the
    # GPS's if neither gave it; none adds nothing
    def reads(unit1, unit2):
        family = part.compose("x", parts.KAP140_AUTOPILOT, parts.BENDIX_KING, *navigators(unit1, unit2))
        code = vnv(family.DEVICE[1]["VNV"])
        return sorted((d for d in ("TDSGTNXI", "GPS WP DISTANCE") if d in code), key=code.index)
    assert reads("gns530", "gtn650-tds2") == ["GPS WP DISTANCE", "TDSGTNXI"]
    assert reads("gtn750-tds1", "gns430") == reads("gtn750-tds1", "none") == ["TDSGTNXI", "GPS WP DISTANCE"]
    assert reads("gtn750-pms50", "none") == reads("gns530", "gns430") == reads("none", "none") == ["GPS WP DISTANCE"]
    # the NXi's required vertical speed, with its navigator whatever the profile; the KFC 150 without the KNS 81
    nxi = part.compose("x", parts.KAP140_AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR).DEVICE[1]["VNV"]
    assert nxi == FAMILIES["carenado-c182t"].DEVICE[1]["VNV"] and "WTAP_VNAV_Required_VS" in text(nxi)
    assert not any("WTAP" in text(p.DEVICE[1].get("VNV", "")) for p in (parts.KAP140_AUTOPILOT, bksq.AUTOPILOT))
    assert "RNAV" not in text(bksq.AUTOPILOT.DEVICE[1]["VNV"])
    assert "RNAV" in text(FAMILIES[BONANZA].DEVICE[1]["VNV"])


def test_gps_last_keeps_each_read_once_and_the_gps_distance_last():
    # as joined() and the parts alone order theirs; one without the GPS's gets none
    gps, tds = part.GPS_DISTANCE, gtn.TDS_DISTANCE
    assert part.gps_last([gps, tds, gps, "x", tds]) == (tds, "x", gps)
    assert part.gps_last([tds, "x"]) == (tds, "x") and part.gps_last([]) == ()


FOLLOWING = {f"L:{parts.VNV_ACTIVE}": 1, f"L:{parts.VNV_RATE}": -400,
             f"L:{parts.VNV_NEXT}": NOW + 30, f"L:{parts.VNV_DUE}": 0, f"L:{parts.VNV_TARGET}": 0,
             "AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT VERTICAL HOLD VAR:1": -400, "AUTOPILOT MASTER": 1}


def test_a_codes_name_leaves_out_vnvs_bookkeeping():
    # the card's VNV line, and MobiFlight's item name, list what a pilot recognises: VNV's own variables made the
    # Bonanza's card spill onto a second page
    assert profile.label(FAMILIES[BONANZA].DEVICE[1]["VNV"]) == "AP_VS_VAR_SET_ENGLISH, kas297b_VsButton"
    assert not any(name in profile.label(parts.follow()[1]) for name in profile.UNNAMED)


def test_vnv_sets_its_rate_once_more_where_vs_engaged_with_another():
    # from ALT hold, the KAS 297B's VS ENG takes the rate it showed, not VNV's set in the same code: a second after
    # the press, within its 5 s, with VS engaged at another rate, VNV's is set again, once, as a second press would;
    # where VS holds VNV's rate, nothing, and done, so a turn of yours after it stays
    settle = parts.settle()
    well_formed(settle)
    every_path(settle)
    fresh = {**flight(gps=20), **FOLLOWING, f"L:{parts.VNV_SETTLED}": 0}           # a rate set it has not looked at
    fresh["E:SIMULATION TIME"] = NOW + 1.5                                         # the KAS 297B had its frames
    other = {**fresh, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    assert run(settle, {**other, "E:SIMULATION TIME": NOW + 0.5}) == []            # not in the first second
    for back in (NOW - 500, NOW - 1):                                              # the clock gone back: nothing
        assert run(settle, {**other, "E:SIMULATION TIME": back}) == []
    state = dict(other)
    assert run(settle, state) == [("K:AP_VS_VAR_SET_ENGLISH", -400), (f"L:{parts.VNV_SETTLED}", NOW + 30)]
    assert run(settle, {**state, f"L:{parts.VNV_SETTLED}": NOW + 30}) == []        # once: a turn of yours stays
    assert run(settle, {**other, "AUTOPILOT VERTICAL HOLD": 0}) == []               # not in VS yet: later
    assert run(settle, {**other, "AUTOPILOT MASTER": 0}) == []                      # stale VS flag
    assert run(settle, fresh) == [(f"L:{parts.VNV_SETTLED}", NOW + 30)]            # VS holds VNV's rate: done
    late = {**other, "E:SIMULATION TIME": NOW + 6}                                 # the 5 s passed: done
    assert run(settle, late) == [(f"L:{parts.VNV_SETTLED}", NOW + 30)]
    assert run(settle, {**other, f"L:{parts.VNV_ACTIVE}": 0}) == []               # not following
    off = {**other, f"L:{parts.VNV_ACTIVE}": 0, f"L:{parts.VNV_SETTLED}": NOW - 20}
    assert run(settle, off) == [(f"L:{parts.VNV_SETTLED}", 0)]                     # stopped: the next press is one
    early = {**other, f"L:{parts.VNV_NEXT}": 33, "E:SIMULATION TIME": 4.5}         # pressed in the flight's first 5 s
    assert run(settle, early) == [(f"L:{parts.VNV_SETTLED}", 33)]                  # (another flight's, just loaded):
    assert profile.label(settle) == "AP_VS_VAR_SET_ENGLISH"


def test_settle_looks_after_a_press_not_after_a_recalculation():
    # a recalculation moves VNV_NEXT on by more than its 30 s, as it runs only once VNV_NEXT passed: settle() takes its
    # rate as settled, so a turn of yours in the second after it stays (follow() then stops VNV); a press while VNV
    # follows, of either device's (the panel's code is the same), moves it by less, and settle() looks
    settle, (watch, update) = parts.settle(), parts.follow()
    state = {**flight(gps=20), **FOLLOWING, f"L:{parts.VNV_SETTLED}": NOW + 30, "E:SIMULATION TIME": NOW + 30.02}
    state.update(run(update, state))
    sent = run(watch, state)
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in sent                               # it did recalculate
    state.update(sent)
    assert run(settle, state) == [(f"L:{parts.VNV_SETTLED}", NOW + 60.02)]         # settled at once, no look
    state.update({f"L:{parts.VNV_SETTLED}": NOW + 60.02, "AUTOPILOT VERTICAL HOLD VAR:1": -500,
                  "E:SIMULATION TIME": NOW + 31.5})                                # your turn, a second later
    assert run(settle, state) == []
    # VNV pressed again 10 s later, VS at another rate: VNV_NEXT moves on by 10 s only, and settle() looks
    state.update({f"L:{parts.VNV_NEXT}": NOW + 71.5, "E:SIMULATION TIME": NOW + 43})
    assert run(settle, state) == [("K:AP_VS_VAR_SET_ENGLISH", -400), (f"L:{parts.VNV_SETTLED}", NOW + 71.5)]
    assert "1 (>L:AvPanel_VNV)" in parts.descent()                               # the panel's press code, unchanged


def test_settle_leaves_a_recalculation_alone_after_a_press_in_a_flights_first_seconds():
    # a press in a flight's first 5 s is settled without a look, so the recalculation after it is taken as one and a
    # turn of yours in the second after it stays
    settle, (watch, update) = parts.settle(), parts.follow()
    state = {**flight(gps=20), **FOLLOWING, f"L:{parts.VNV_NEXT}": 33, f"L:{parts.VNV_SETTLED}": 0,
             "E:SIMULATION TIME": 3.5}                                             # VNV pressed at 3 s
    state.update(run(settle, state))
    state["E:SIMULATION TIME"] = 33.1
    state.update(run(update, state))
    sent = run(watch, state)
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in sent                               # it did recalculate
    state.update(sent)
    state.update(run(settle, state))
    state.update({"AUTOPILOT VERTICAL HOLD VAR:1": -700, "E:SIMULATION TIME": 34.5})   # your turn
    assert run(settle, state) == []


def test_vnvs_recalculation_codes_are_well_formed_and_fit():
    # each of the two codes alone in MobiFlight's message, leaving the stack empty down every path (the light's read
    # comes after it)
    for args in ({"distances": (part.GPS_DISTANCE,), "required": None}, FAMILIES[BONANZA].VNV_ARGS,
                 FAMILIES["carenado-c182t"].VNV_ARGS):
        for code in parts.follow(**args):
            well_formed(code)
            every_path(code)


def test_vnvs_recalculation_watches_the_rate_and_the_speed_guards():
    watch, _ = parts.follow()
    stop = (f"L:{parts.VNV_ACTIVE}", 0)

    def watched(**changes):
        return run(watch, {**flight(gps=20), **FOLLOWING, **changes})
    assert watched() == []                                              # within 5 s of setting the rate: not yet
    late = {"E:SIMULATION TIME": NOW + 6}
    assert watched(**late) == []                                        # VS holds the rate set
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD": 0}) == [stop]   # VS ended (captured, another mode)
    assert watched(**late, **{"AUTOPILOT MASTER": 0}) == [stop]          # the autopilot off, its VS flag left on
    assert watched(**{"E:SIMULATION TIME": NOW - 3600}) == [stop]           # the sim's clock gone back: no stale VNV
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD VAR:1": -700}) == [stop]      # the rate changed by hand
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD VAR:1": -430}) == []          # within 50 ft/min: the same
    descent_fast = {**late, "AIRSPEED INDICATED": 195}
    assert watched(**descent_fast) == [("K:AP_VS_VAR_SET_ENGLISH", -300), stop]      # at 95 % of Vne: ease, stop
    climb = {**late, f"L:{parts.VNV_RATE}": 900, "AUTOPILOT VERTICAL HOLD VAR:1": 900}
    assert watched(**climb) == []
    assert watched(**climb, **{"AIRSPEED INDICATED": 75}) == [("K:AP_VS_VAR_SET_ENGLISH", 0), stop]   # level off
    assert watched(**climb, **{"AIRSPEED INDICATED": 195}) == []        # fast in a climb: fine
    assert watched(**late, **{f"L:{parts.VNV_ACTIVE}": 0, "AUTOPILOT VERTICAL HOLD": 0}) == []   # not following


def recalculate(sim, **args):
    """Run the proposal and its consumer, preserving the simulator's state between polls."""
    watch, update = parts.follow(**args)
    proposal = run(update, sim)
    assert all(name.startswith("L:AvPanel_VNV_") for name, _ in proposal)
    return run(watch, {**sim, **dict(proposal)})


@pytest.mark.parametrize(("selected", "held", "blocked"), [(12000, -400, 75), (4000, 400, 195)])
def test_vnv_rechecks_speed_between_proposing_a_reversal_and_flying_it(selected, held, blocked):
    watch, update = parts.follow()
    state = {**flight(gps=10, selected=selected), **FOLLOWING, "E:SIMULATION TIME": NOW + 31,
             f"L:{parts.VNV_RATE}": held, "AUTOPILOT VERTICAL HOLD VAR:1": held}
    state.update(run(update, state))
    assert state[f"L:{parts.VNV_PROPOSED}"] == -2 * held
    state["AIRSPEED INDICATED"] = blocked
    assert run(watch, state) == [(f"L:{parts.VNV_ACTIVE}", 0)]


@pytest.mark.parametrize(("rate", "blocked", "safe"), [(800, 75, 0), (-800, 195, -300)])
def test_vnv_speed_guards_apply_during_engagement_too(rate, blocked, safe):
    state = {**flight(gps=10, ias=blocked), **FOLLOWING, "E:SIMULATION TIME": NOW + 1.5,
             f"L:{parts.VNV_SETTLED}": 0, f"L:{parts.VNV_RATE}": rate, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    stop = (f"L:{parts.VNV_ACTIVE}", 0)
    assert run(parts.settle(), state) == [stop, (f"L:{parts.VNV_SETTLED}", NOW + 30)]
    watch, _ = parts.follow()
    assert run(watch, state) == []          # still engaging, do not overwrite another rate
    state["AUTOPILOT VERTICAL HOLD VAR:1"] = rate
    assert run(watch, state) == [("K:AP_VS_VAR_SET_ENGLISH", safe), stop]


@pytest.mark.parametrize("source", ["press", "recalculation"])
def test_vnv_keeps_following_when_the_clock_has_not_advanced(source):
    # At this time (now + 30) - now rounds to slightly more than 30 seconds.
    now = 4085.4704403813953
    state = {**flight(gps=20), **_IN_VS, "AUTOPILOT VERTICAL HOLD VAR:1": -400,
             f"L:{parts.VNV_DUE}": 0, f"L:{parts.VNV_TARGET}": 0, "E:SIMULATION TIME": now}
    if source == "press":
        state.update(run(parts.descent(), state))
    else:
        state.update(FOLLOWING)
        state.update(recalculate(state))
    assert state[f"L:{parts.VNV_ACTIVE}"] == 1
    assert state[f"L:{parts.VNV_NEXT}"] == now + parts.VNV_INTERVAL
    watch, _ = parts.follow()
    assert run(watch, state) == []
    assert run(watch, {**state, "E:SIMULATION TIME": now - 0.5}) == [(f"L:{parts.VNV_ACTIVE}", 0)]


def test_a_recalculation_checks_the_rate_again_when_sending_and_expires_on_a_new_press():
    watch, update = parts.follow()
    state = {**flight(gps=5), **FOLLOWING, "E:SIMULATION TIME": NOW + 31}
    state.update(run(update, state))
    assert state[f"L:{parts.VNV_DUE}"] == NOW + 30
    changed = {**state, "AUTOPILOT VERTICAL HOLD VAR:1": -700}
    assert run(watch, changed) == [(f"L:{parts.VNV_ACTIVE}", 0)]
    # Another press moves the deadline. The old proposal is invalid even after the new deadline passes.
    state.update({f"L:{parts.VNV_NEXT}": NOW + 61, "E:SIMULATION TIME": NOW + 62})
    assert run(watch, state) == []


@pytest.mark.parametrize("selected", [12000, 6000])
def test_a_changed_target_requires_a_fresh_proposal_without_waiting_another_interval(selected):
    watch, update = parts.follow()
    state = {**flight(gps=10), **FOLLOWING, "E:SIMULATION TIME": NOW + 30.2}
    state.update(run(update, state))
    assert state[f"L:{parts.VNV_PROPOSED}"] == -800
    state.update({"AUTOPILOT ALTITUDE LOCK VAR:1": selected, "E:SIMULATION TIME": NOW + 30.3})
    assert run(watch, state) == []
    state.update(run(update, state))
    assert run(watch, state)[0] == ("K:AP_VS_VAR_SET_ENGLISH", 800 if selected == 12000 else -400)


@pytest.mark.parametrize("selected", [12000, 8000, 7900])
def test_settle_does_not_restore_a_descent_after_the_target_moves(selected):
    state = {**flight(gps=20, selected=selected), **FOLLOWING, "E:SIMULATION TIME": NOW + 1.1,
             f"L:{parts.VNV_SETTLED}": 0, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    assert run(parts.settle(), state) == [(f"L:{parts.VNV_ACTIVE}", 0), (f"L:{parts.VNV_SETTLED}", NOW + 30)]


@pytest.mark.parametrize("difference", [-51, -50, -49, 49, 50, 51])
def test_settle_and_follow_agree_on_the_rate_tolerance(difference):
    state = {**flight(gps=20), **FOLLOWING, "E:SIMULATION TIME": NOW + 1.1,
             f"L:{parts.VNV_SETTLED}": 0, "AUTOPILOT VERTICAL HOLD VAR:1": -400 + difference}
    changed = abs(difference) > 50
    assert (("K:AP_VS_VAR_SET_ENGLISH", -400) in run(parts.settle(), state)) == changed
    watch, _ = parts.follow()
    state["E:SIMULATION TIME"] = NOW + 5.1
    assert run(watch, state) == ([(f"L:{parts.VNV_ACTIVE}", 0)] if changed else [])


def test_vnvs_recalculation_works_the_rate_out_every_30_seconds():
    def updated(**changes):
        return recalculate({**flight(gps=20), **FOLLOWING, **changes})
    assert updated(**{"E:SIMULATION TIME": NOW + 29}) == []                 # not due yet
    due = NOW + 31
    later = flight(7000, 4000, 120, gps=5)                              # 3000 ft in 2.5 min: 1200 ft/min
    assert recalculate({**later, **FOLLOWING, "E:SIMULATION TIME": due}) == [
        ("K:AP_VS_VAR_SET_ENGLISH", -1200), (f"L:{parts.VNV_RATE}", -1200),
        (f"L:{parts.VNV_NEXT}", due + parts.VNV_INTERVAL)]
    # where the new rate may not be flown: 300 ft/min toward the selected altitude, then stop
    stop = (f"L:{parts.VNV_ACTIVE}", 0)
    assert updated(**{"E:SIMULATION TIME": due, "AIRSPEED INDICATED": 195}) == [("K:AP_VS_VAR_SET_ENGLISH", -300), stop]
    for case, eased in ((flight(4050, 4000, gps=5), -300),             # 100 ft or less to go
                        (flight(gps=0), -300),                          # no distance any more (waypoint passed)
                        (flight(3000, 7500, gps=10, ias=70), 0)):       # a climb too slow: level off
        assert recalculate({**case, **FOLLOWING, "E:SIMULATION TIME": due}) == [
            stop, ("K:AP_VS_VAR_SET_ENGLISH", eased), (f"L:{parts.VNV_RATE}", eased),
            (f"L:{parts.VNV_NEXT}", due + parts.VNV_INTERVAL)], case
    assert updated(**{"E:SIMULATION TIME": due, f"L:{parts.VNV_ACTIVE}": 0}) == []
    # a stale VNV (another flight, or the panel's project alone) sends nothing with VS not flown; watch stops it
    assert updated(**{"E:SIMULATION TIME": due, "AUTOPILOT MASTER": 0, "AUTOPILOT VERTICAL HOLD": 0}) == [stop]
    assert updated(**{"E:SIMULATION TIME": due, "AUTOPILOT VERTICAL HOLD": 0}) == [stop]


def test_vnvs_recalculation_eases_toward_the_selected_altitude_either_way():
    # within 100 ft of it: 300 ft/min up to one above, down to one below, but level (0) in a climb too slow (below 1.3
    # times the stall speed, 78 kt here), then stop
    due, stop = NOW + 31, (f"L:{parts.VNV_ACTIVE}", 0)
    for case, eased in ((flight(4920, 5000, gps=10, ias=120), 300), (flight(4920, 5000, gps=10, ias=70), 0),
                        (flight(5080, 5000, gps=10, ias=120), -300), (flight(5080, 5000, gps=10, ias=70), -300),
                        (flight(8000, 4000, 30, gps=20), -300),           # 30 kt or less over the ground
                        (flight(3000, 7500, 25, gps=20), 300)):
        assert recalculate({**case, **FOLLOWING, "E:SIMULATION TIME": due}) == [
            stop, ("K:AP_VS_VAR_SET_ENGLISH", eased), (f"L:{parts.VNV_RATE}", eased),
            (f"L:{parts.VNV_NEXT}", due + parts.VNV_INTERVAL)], case


@pytest.mark.parametrize(("speed", "distance"), [(0, 0), (0, 20), (30, 20), (31, 0), (31, -1), (31, 20)])
def test_c182t_vsr_needs_ground_speed_and_waypoint_distance(speed, distance):
    family = FAMILIES["carenado-c182t"]
    sim = {**flight(speed=speed, gps=distance), "L:WTAP_VNAV_Required_VS": -650,
           "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1}
    valid = speed > 30 and distance > 0
    for event, code in family.DEVICE[1]["VNV"].items():
        expected = vnv_sends("carenado-c182t", -700, engages=event == "press") if valid else []
        assert run(code, sim) == expected
    sent = dict(recalculate({**sim, **FOLLOWING, "E:SIMULATION TIME": NOW + 31}, **family.VNV_ARGS))
    assert sent["K:AP_VS_VAR_SET_ENGLISH"] == (-700 if valid else -300)
    assert sent.get(f"L:{parts.VNV_ACTIVE}", 1) == valid


def test_the_c182t_vnv_takes_the_g1000_nxis_required_rate_first():
    # the NXi's VSR, rounded and clamped, when it descends at 300 ft/min or more; else the calculation, also for a
    # climb, where a VSR (a descent) does not apply
    code = vnv(FAMILIES["carenado-c182t"].DEVICE[1]["VNV"])
    for vsr, case, rate in ((-650, flight(gps=20), -700), (-650, flight(), None), (-2000, flight(gps=20), -1500),
                            (-300, flight(gps=20), -300), (-300, flight(), None),
                            (-20, flight(gps=20), -400), (-250, flight(gps=20), -400),   # a constraint far ahead
                            (-20, flight(), None),
                            (650, flight(gps=20), -400),             # a climb: the calculation
                            (650, flight(), None), (0, flight(gps=20), -400), (900, flight(3000, 7500), None),
                            (-650, flight(3950, 4000, gps=20), None), (-650, flight(3000, 4000, gps=20), 300)):
        sent = [("K:AP_VS_VAR_SET_ENGLISH", rate), *followed(rate)] if rate else []
        assert run(code, {**case, **_IN_VS, "L:WTAP_VNAV_Required_VS": vsr}) == sent, (vsr, case)
    # the KAP 140 part, as in the GNS and GTN profiles, has no VSR
    assert "WTAP" not in text(FAMILIES["gns"].DEVICE[1]["VNV"]) + text(parts.KAP140_AUTOPILOT.DEVICE[1]["VNV"])


@pytest.mark.parametrize("key", sorted(set(VNV) - {BONANZA}))
def test_shift_vnv_is_vnv(key):
    # VNV has no amber legend: a stray SHIFT changes nothing (controls.md), also in a profile joined from the parts
    assert TABLES[key].DEVICE[1]["S_VNV"] == TABLES[key].DEVICE[1]["VNV"]
    joined = part.compose("x", parts.KAP140_AUTOPILOT, parts.BENDIX_KING, *navigators("gtn750-tds1", "gns430"))
    assert joined.DEVICE[1]["S_VNV"] == joined.DEVICE[1]["VNV"]


def test_the_bonanza_keeps_shift_vnv_for_the_kr_87s_bfo():
    assert FAMILIES[BONANZA].DEVICE[1]["S_VNV"] == h("adf_bfo")


# the dimmers of the aircraft that know theirs: each ring's first variable (as read), what it sets alike and the
# switches on above 0; the cabin light push's first light (as read), what it sets and the value of "on"
DIMMERS = {
    BONANZA: {"PANEL_LT": ("L:var_FlightInstrumentsLightingKnob", ("L:var_FlightInstrumentsLightingKnob",
                           "L:var_EngineInstrumentsLightingKnob", "L:var_SubpanelLightingKnob"),
                           ("L:bksq_MasterPanelLights",)),
              "FLOOD_LT": ("L:var_GlareshieldLightingKnob", ("L:var_GlareshieldLightingKnob",),
                           ("L:bksq_MasterGlareshieldLights", "L:OatMapCompassLightButton_1",
                            "L:var_OatMapCompassLightButton_1"))},
    "cows-da40": {"PANEL_LT": ("B:LIGHTING_PANEL_1", ("B:LIGHTING_PANEL_1_Set",), ()),
                  "FLOOD_LT": ("B:LIGHTING_GLARESHIELD_1", ("B:LIGHTING_GLARESHIELD_1_Set",), ())},
    "carenado-c182t": {"PANEL_LT": ("B:LIGHTING_POTENTIOMETER_3", ("B:LIGHTING_POTENTIOMETER_3_Set",
                                    "B:LIGHTING_PANEL_1_Set", "B:LIGHTING_PEDESTRAL_1_Set"), ()),
                       "FLOOD_LT": ("B:LIGHTING_CABIN_1", ("B:LIGHTING_CABIN_1_Set", "B:LIGHTING_CABIN_2_Set"), ())},
}
CABIN = {
    BONANZA: ("L:var_LIGHTING_Push_Cockpit_1", (*(f"L:var_LIGHTING_Push_Cockpit_{n}" for n in range(1, 7)),
                                                 "L:OatMapCompassLightButton_2",
                                                 "L:var_OatMapCompassLightButton_2"), 1),
    "cows-da40": ("B:LIGHTING_CABIN_1", tuple(f"B:LIGHTING_CABIN_{n}_Set" for n in (1, 2, 3)), 1),
    "carenado-c182t": ("B:LIGHTING_CABIN_1", ("B:LIGHTING_CABIN_1_Set", "B:LIGHTING_CABIN_2_Set"), 100),
}


@pytest.mark.parametrize("key", sorted(DIMMERS))
def test_the_dimmers_step_5_from_0_to_100_and_switch_their_lights(key):
    table = FAMILIES[key].DEVICE[1]
    for button, (read, writes, switches) in DIMMERS[key].items():
        for value, up, down in ((50, 55, 45), (98, 100, 93), (3, 8, 0), (100, 100, 95), (0, 5, 0)):
            for way, then in (("UP", up), ("DN", down)):
                assert run(table[f"{button}_{way}"], {read: value, C182T_DISPLAYS: 100}) == [
                    *((w, then) for w in writes), *((s, then > 0) for s in switches)], (button, way, value)


C182T_DISPLAYS = "B:LIGHTING_POTENTIOMETER_4"    # the C182T's avionics dimmer, which dims its G1000's displays


def test_the_c182t_keeps_its_displays_full():
    # its panel lights' steps leave the avionics dimmer out, and set it full where it is not
    table = FAMILIES["carenado-c182t"].DEVICE[1]
    for way in ("UP", "DN"):
        for was in (0, 40, 99):
            assert run(table[f"PANEL_LT_{way}"], {"B:LIGHTING_POTENTIOMETER_3": 50, C182T_DISPLAYS: was})[-1] == (
                f"{C182T_DISPLAYS}_Set", 100)


@pytest.mark.parametrize("key", sorted(CABIN))
def test_the_cabin_light_push_turns_the_cabin_lights_on_or_off(key):
    read, writes, on = CABIN[key]
    for was, then in ((0, on), (on, 0), (30, 0)):
        assert run(FAMILIES[key].DEVICE[1]["CABIN_LT"], {read: was}) == [(w, then) for w in writes], was


def test_the_bonanza_switches_step_and_toggle():
    # the DME's selector one position on and round, the HSI's source toggled, the EDM 800's
    # buttons by tap and hold, and TEST with the MD41's test held
    table = FAMILIES[BONANZA].DEVICE[1]
    assert [run(table["LVL"], {"L:var_dmeMode": n}) for n in (0, 3, 4)] == [[("L:var_dmeMode", n)] for n in (1, 4, 0)]
    for on in (0, 1):
        assert run(table["GPSS"], {"L:var_rnavDrivesHsi": on}) == [("L:var_rnavDrivesHsi", not on)]
    assert table["S_UP"] == {"release": "(>H:bksq_JpiButton_1_L_Short)", "long": "(>H:bksq_JpiButton_1_L_Long)"}
    assert table["S_DN"] == {"release": "(>H:bksq_JpiButton_1_R_Short)", "long": "(>H:bksq_JpiButton_1_R_Long)"}
    assert run(table["TEST"]["press"], {"AUTOPILOT MASTER": 0}) == [("L:var_AutopilotStartupCounter", 20),
                                                                    ("L:var_md41Test", 1)]
    # engaged: the lamp test alone, and FD nothing (the KFC 150 keeps its flight director)
    assert run(table["TEST"]["press"], {"AUTOPILOT MASTER": 1}) == [("L:var_md41Test", 1)]
    assert run(table["FD"], {"AUTOPILOT MASTER": 1}) == []
    assert run(table["FD"], {"AUTOPILOT MASTER": 0}) == [("K:TOGGLE_FLIGHT_DIRECTOR", None)]


def test_the_g1000_std_push_toggles_std():
    # the PFD's PFD Opt and STD Baro softkeys, whatever the setting, which toggle STD and restore the setting before
    # it; never BAROMETRIC_STD_PRESSURE, which the NXi passes on to the sim, which sets 29.92 before the NXi keeps it
    code = FAMILIES["g1000"].DEVICE[1]["BARO_STD"]
    assert run(code) == [("H:AS1000_PFD_SOFTKEYS_4", None), ("H:AS1000_PFD_SOFTKEYS_10", None)]
    assert "BAROMETRIC_STD_PRESSURE" not in code


def test_the_g1000_home_key_toggles_the_engine_menu():
    # ENGINE (the MFD's first softkey), then BACK (its 11th), in both units, by the profile's own L: variable
    for device in (1, 2):
        code = FAMILIES["g1000"].DEVICE[device]["HOME"]
        assert run(code, {"L:AvionicsPanel_G1000_Engine": 0}) == [("H:AS1000_MFD_SOFTKEYS_1", None),
                                                                 ("L:AvionicsPanel_G1000_Engine", 1)]
        assert run(code, {"L:AvionicsPanel_G1000_Engine": 1}) == [("H:AS1000_MFD_SOFTKEYS_11", None),
                                                                 ("L:AvionicsPanel_G1000_Engine", 0)]


def test_actions_take_a_press_a_release_or_both():
    assert profile.actions("a") == {"onPress": "a"}
    assert profile.actions({"press": "a", "release": "b"}) == {"onPress": "a", "onRelease": "b"}
    assert profile.actions({"release": "b"}) == {"onRelease": "b"}
    assert profile.actions({"release": "b", "long": "c"}) == {"onRelease": "b", "onLongRelease": "c"}
    assert profile.actions({"hold": "a"}) == {"onHold": "a"}
    for bad in ({}, {"repeat": "a"}):
        with pytest.raises(ValueError, match="not a table entry"):
            profile.actions(bad)


# ---------------- the command line ----------------
def test_the_command_line_stamps_with_the_commit_of_version_py(tmp_path, monkeypatch):
    # a release's files (git archive) name their commit in mobiflight/version.py; a git checkout keeps the
    # placeholder, and a project made there has no stamp unless --stamp gives one
    path = tmp_path / "version.py"
    path.write_text('VERSION = "$Format:%cs, %h$"\n', encoding="utf-8")
    assert profile.version(path) is None and profile.version(tmp_path / "missing.py") is None
    path.write_text('VERSION = "2026-11-14, 5d1c305"\n', encoding="utf-8")
    assert profile.version(path) == "2026-11-14, 5d1c305"
    monkeypatch.setattr(profile, "VERSION", profile.version(path))
    out = tmp_path / "out.mfproj"
    cli.main(["--ifr1", "g1000", "-o", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["Name"].endswith(" (2026-11-14, 5d1c305)")
    cli.main(["--ifr1", "g1000", "--stamp", "test", "-o", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["Name"] == "Avionics Panel for the IFR-1: G1000 NXi (test)"
    assert profile.version() is None or re.fullmatch(r"\d{4}-\d\d-\d\d, [0-9a-f]{7,40}", profile.version())


def test_a_project_is_named_as_its_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli.main(["--ifr1", "g1000"])
    assert os.listdir(tmp_path) == [ifr1.filename("g1000")] == ["avionics-panel-ifr1-g1000.mfproj"]


def test_the_command_line_lists_the_profiles(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["--list"])
    assert capsys.readouterr().out.splitlines() == [f"--ifr1: {' '.join(sorted(FAMILIES))}"]
    assert not os.listdir(tmp_path)
    for other, error in ((["--ifr1", "g1000"], "argument --ifr1: not allowed with argument --list"),
                         (["-o", "x.mfproj"], "--list lists the profiles: it takes no other option"),
                         (["--stamp", "x"], "--list lists the profiles: it takes no other option"),
                         (["--vfr", "1200"], "--list lists the profiles: it takes no other option"),
                         (["--serial", "JS-62031ff0-e44e-11f1-8001-444553540000"], "it takes no other option")):
        with pytest.raises(SystemExit):
            cli.main(["--list", *other])
        assert error in capsys.readouterr().err, other


def test_python_runs_the_command_line():
    # python -m mobiflight, as the README has it, from the repository's folder
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    done = subprocess.run([sys.executable, "-m", "mobiflight", "--list"], cwd=root, capture_output=True,
                          encoding="utf-8", check=True)
    assert done.stdout == f"--ifr1: {' '.join(sorted(FAMILIES))}\n" and done.stderr == ""


def test_an_older_python_is_told_what_it_needs(monkeypatch):
    # before any module whose syntax it cannot read
    import mobiflight
    monkeypatch.setattr(sys, "version_info", (3, 9, 18))
    with pytest.raises(SystemExit, match=r"mobiflight needs Python 3\.10 or newer"):
        importlib.reload(mobiflight)
    monkeypatch.undo()
    importlib.reload(mobiflight)


@pytest.mark.parametrize(("args", "error"), [
    (["--ifr1", "g3000"], "argument --ifr1: invalid choice: 'g3000'"),
    (["--ifr1", "g1000", "-o", os.path.join("missing-folder", "out.mfproj")],   # as asked, not the temporary file
     f"No such file or directory: {os.path.join('missing-folder', 'out.mfproj')}"),
    (["--ifr1", "g1000", "-o", ""], "--output names no file"),
    (["--cards", ""], "--cards names no file"),
    (["--ifr1", "g1000", "--tag", ""], "--tag is for --cards alone"),
    (["--ifr1", "g1000", "--vfr", "7008"], "not a squawk code"),
    (["--ifr1", "g1000", "--vfr"], "argument --vfr: expected one argument"),
    (["--ifr1", "g1000", "--tag", "v1"], "--tag is for --cards alone"),
    (["--cards", "x.zip", "--vfr", "7008"], "not a squawk code"),
    (["--cards", "x.zip", "-o", "y.mfproj"], "--cards takes no other option"),
    (["--ifr1", "g1000", "--cards", "x.zip"], "argument --cards: not allowed with argument --ifr1"),
    (["--cards", "x.zip", "--list"], "argument --list: not allowed with argument --cards"),
    (["--cards", os.path.join("missing", "x.zip")], f"No such file or directory: {os.path.join('missing', 'x.zip')}"),
    ([], "one of the arguments --ifr1 --cards --list is required"),
    (["--ifr1", "g1000", "-o", "-"], "--output writes a file, not to standard output: name one"),
    (["--cards", "-"], "--cards writes a file, not to standard output: name one"),
    (["--cards", "x.zip", "--tag", ""], "--tag names no release"),
    (["--ifr1", "g1000", "-o", "x.json"], "--output names a .mfproj file: x.json"),
    (["--ifr1", "g1000", "-o", "x"], "--output names a .mfproj file: x"),
    (["--cards", "x.html"], "--cards names a .zip file: x.html"),
    (["--ifr1", "g1000", "--stamp", "a\nb"], "--stamp has a character that does not print, as a newline"),
    (["--ifr1", "g1000", "--stamp", "a\udcff"], "--stamp is no text"),           # a byte no encoding reads
    (["--ifr1", "g1000", "--serial", "62031ff0"],
     "--serial: not a joystick serial (JS- and the DirectInput instance GUID)"),
    (["--cards", "x.zip", "--serial", "JS-62031ff0-e44e-11f1-8001-444553540000"], "--cards takes no other option"),
    (["--list", "--ifr", "g1000"], "unrecognized arguments: --ifr g1000"),        # no abbreviation
    (["--ifr1", "g1000", "-o", ".mfproj"], "--output names no file, only its extension: .mfproj"),
    (["--ifr1", "g1000", "-o", os.path.join("x", ".MFPROJ")], "--output names no file, only its extension"),
    (["--cards", ".zip"], "--cards names no file, only its extension: .zip"),
    (["--cards", "x.zip", "--tag", "v\udcff"], "--tag is no text"),
    (["--cards", "x.zip", "--tag", "a\nb"], "--tag has a character that does not print, as a newline"),
    (["--cards", "x.zip", "--tag", "v 1"], "--tag names a git tag, which has no space: 'v 1'"),
])
def test_command_line_errors(tmp_path, monkeypatch, capsys, args, error):
    # each for its own reason, as "mobiflight: error: ...", and no file written; the usage only where an option was
    # wrong, not a file that could not be written (exit status 1, not 2)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exit_:
        cli.main(args)
    err = capsys.readouterr().err
    assert f"mobiflight: error: {error}" in err
    written = "No such file or directory" in error
    assert ("usage:" in err) != written and exit_.value.code == (1 if written else 2), err
    assert not os.listdir(tmp_path)


# ---------------- the avionics parts ----------------
def test_the_kinds_of_parts_cover_every_button_once():
    # an autopilot, a cockpit and a navigator in each unit: together every button of both devices, none twice
    for device in (1, 2):
        scopes = [part.scope("autopilot"), part.scope("cockpit"), part.scope("navigator", (1,)),
                  part.scope("navigator", (2,))]
        every = [button for scope in scopes for button in scope[device]]
        assert sorted(every) == sorted(BM.DEVICE[device]), device


def test_compose_refuses_a_keyword_it_does_not_know():
    # unmapped= is gone (an aircraft's reasons are its parts'): a lower-case keyword fails rather than being kept
    with pytest.raises(TypeError, match="unmapped"):
        part.compose("x", parts.KAP140_AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR, unmapped={1: {"FD": "x"}})


def test_part_refuses_a_part_that_misses_or_doubles_a_button_of_its_kind():
    every = {1: dict.fromkeys(part.scope("autopilot")[1], "x")}
    part.part("x", "X", "autopilot", {}, every)                          # all unmapped: covered
    missing = {1: {b: r for b, r in every[1].items() if b != "AP"}}
    with pytest.raises(ValueError, match="covers"):
        part.part("x", "X", "autopilot", {}, missing)
    with pytest.raises(ValueError, match="twice"):
        part.part("x", "X", "autopilot", {1: {"AP": "1 (>K:AP_MASTER)"}}, every)
    with pytest.raises(ValueError, match="no such kind"):
        part.scope("panel")


def test_joined_navigators_send_every_ones_codes():
    # each button every navigator's codes that map it, in their order, a key's press and release apart; one that
    # none maps the first one's reason; rows (as unit 1 has them) replace buttons, reasons the reasons of buttons none
    # maps; distances each once
    gns430, tds650, pms650 = (UNIT_NAVIGATORS[key](2) for key in ("gns430", "gtn650-tds1", "gtn650-pms50"))
    both = part.joined("x", "X", gns430, tds650, pms650, rows={"CDI": "1 (>K:A)", "PTR": "2 (>K:A)"},
                       reasons={"NRST": "none here"})
    assert both.KEY == "x-unit2" and both.UNITS == (2,) and both.DISTANCES == (gtn.TDS_DISTANCE, part.GPS_DISTANCE)
    assert both.DEVICE[2]["FMS_OUTER_CW"] == " ".join(n.DEVICE[2]["FMS_OUTER_CW"] for n in (gns430, tds650, pms650))
    assert both.DEVICE[2]["DIRECT"] == {
        "press": f"{gns430.DEVICE[2]['DIRECT']} {tds650.DEVICE[2]['DIRECT']['press']} {pms650.DEVICE[2]['DIRECT']}",
        "release": tds650.DEVICE[2]["DIRECT"]["release"]}
    assert both.DEVICE[1]["S_RANGE_CW"].startswith(gns430.DEVICE[1]["S_RANGE_CW"])      # unit 2's map, with SHIFT
    assert both.UNMAPPED[2]["TERR"] == gns430.UNMAPPED[2]["TERR"]
    assert both.DEVICE[2]["CDI"] == "1 (>K:A)" and both.UNMAPPED[2]["NRST"] == "none here"
    assert both.DEVICE[1]["S_PTR"] == "2 (>K:A)" and "PTR" not in both.DEVICE[1]   # unit 2's map: with SHIFT
    with pytest.raises(ValueError, match="joins navigators of one unit"):
        part.joined("x", "X", gns430, UNIT_NAVIGATORS["gns530"](1))
    with pytest.raises(ValueError, match="joins navigators of one unit"):
        part.joined("x", "X", gns430, parts.KAP140_AUTOPILOT)
    with pytest.raises(ValueError, match=r"\['CDI'\] both mapped and unmapped"):
        part.joined("x", "X", gns430, tds650, rows={"CDI": "1 (>K:A)"}, reasons={"CDI": "none here"})
    with pytest.raises(ValueError, match=r"\['S_PAN_UP'\] are no buttons of a unit as unit 1 has them"):
        part.joined("x", "X", gns430, tds650, rows={"S_PAN_UP": "1 (>K:A)"})              # unit 2's name for it
    with pytest.raises(ValueError, match=r"\['AP'\] are no buttons of a unit"):
        part.joined("x", "X", gns430, tds650, reasons={"AP": "an autopilot's"})
    with pytest.raises(ValueError, match="MSG is a navigator's, not for a reason"):        # it would hide its code
        part.joined("x", "X", gns430, tds650, reasons={"MSG": "none here"})
    with pytest.raises(ValueError, match="REQUIRED_VS would go unread"):
        part.joined("x", "X", gns430, SimpleNamespace(**{**vars(tds650), "REQUIRED_VS": "(L:X, number)"}))


def test_joined_navigators_send_a_key_up_after_a_hold_too():
    # one navigator tells a tap from a hold, another sends its key-up on release: after a hold the other's key-up
    # goes out with the hold's code, so its key is never left down
    tds = UNIT_NAVIGATORS["gtn650-tds1"](2)
    held = part.navigator("held", "Held", {"DIRECT": {"release": "1 (>K:A)", "long": "2 (>K:A)"}},
                          {b: "x" for b in part.UNIT if b != "DIRECT"} | dict.fromkeys(part.MAP, "x"), 2)
    key = part.joined("x", "X", tds, held).DEVICE[2]["DIRECT"]
    down, up = tds.DEVICE[2]["DIRECT"]["press"], tds.DEVICE[2]["DIRECT"]["release"]
    assert key == {"press": down, "release": f"{up} 1 (>K:A)", "long": f"{up} 2 (>K:A)"}
    acts = profile.actions(key)
    assert up in acts["onRelease"] and up in acts["onLongRelease"]
    # a plain code beside a tap and a hold goes out on the press
    plain = part.navigator("plain", "Plain", {"DIRECT": "3 (>K:A)"},
                           {b: "x" for b in part.UNIT if b != "DIRECT"} | dict.fromkeys(part.MAP, "x"), 2)
    assert part.joined("x", "X", plain, held).DEVICE[2]["DIRECT"] == {
        "press": "3 (>K:A)", "release": "1 (>K:A)", "long": "2 (>K:A)"}


def test_the_bonanzas_units_are_their_navigators():
    # every button of a unit is its navigators' plain join (from the module's tuples, as joined() takes them), but
    # its own rows: a row of the unit's own over another of a navigator's buttons fails here
    for unit, joined, navs, own in ((1, bksq.UNIT1, bksq.UNIT1_NAVIGATORS, {"CDI", "NRST", "TERR"}),
                                    (2, bksq.UNIT2, bksq.UNIT2_NAVIGATORS, set())):
        plain = part.joined("x", "X", *navs)
        for d in (1, 2):
            for button, entry in plain.DEVICE[d].items():
                if not (d == unit and button in own):
                    assert joined.DEVICE[d][button] == entry, (unit, d, button)


# TDS's values of its units in its key events, as its manual lists them ("Interfacing with Hardware")
TDS_MANUAL = {("750", 1): 0, ("650", 1): 8, ("750", 2): 16, ("650", 2): 24}


@pytest.mark.parametrize("key", sorted(k for k in UNIT_NAVIGATORS if "-tds" in k))
@pytest.mark.parametrize("panel_unit", [1, 2])
def test_a_tds_navigator_part_sends_its_tds_units_value(key, panel_unit):
    p = UNIT_NAVIGATORS[key](panel_unit)
    model, tds_unit = re.search(r"gtn(750|650)-tds([12])", key).groups()
    value, unit = TDS_MANUAL[model, int(tds_unit)], p.UNITS[0]
    table, s = p.DEVICE[unit], "S_" if unit == 2 else ""
    assert table["HOME"] == {"press": k("GPS_MENU_BUTTON", value + 2), "release": k("GPS_MENU_BUTTON", value + 4)}
    assert table["FMS_INNER_CW"] == k("GPS_PAGE_KNOB_INC", value)
    assert p.DEVICE[1][f"{s}RANGE_CW"] == k("GPS_PAGE_KNOB_DEC", value)
    assert p.DEVICE[1][f"{s}PAN_UP"] == k("GPS_BUTTON2", value + 4)


def test_an_output_takes_its_place_only_once_written(tmp_path):
    # through a new file in the same folder: the old one stays until the new one is whole, and the new one has the
    # mode open() would give it, or the old one's
    out = tmp_path / "x.mfproj"
    out.write_text("old", encoding="utf-8")
    def half_written():
        with cli.replacing(str(out)) as f:
            f.write("half")
            raise RuntimeError
    with pytest.raises(RuntimeError):
        half_written()
    assert os.listdir(tmp_path) == ["x.mfproj"] and out.read_text(encoding="utf-8") == "old"
    with cli.replacing(str(out)) as f:
        f.write("new")
    mask = os.umask(0)
    os.umask(mask)
    assert os.listdir(tmp_path) == ["x.mfproj"] and out.read_text(encoding="utf-8") == "new"
    if os.name != "nt":
        assert out.stat().st_mode & 0o777 == 0o666 & ~mask
        out.chmod(0o640)
        with cli.replacing(str(out)) as f:
            f.write("kept")
        assert out.stat().st_mode & 0o777 == 0o640


@pytest.mark.skipif(os.name == "nt", reason="no umask on Windows")
def test_a_new_output_takes_the_mode_of_the_umask(tmp_path):
    # as open() would make it, whatever the umask: not mkstemp()'s rw-------; the new file in the folder until then
    # is a hidden .mobiflight-*.tmp
    mask = os.umask(0o027)
    try:
        with cli.replacing(str(tmp_path / "x.mfproj")) as f:
            (new,) = os.listdir(tmp_path)
            assert new.startswith(".mobiflight-") and new.endswith(".tmp")
            f.write("x\r\n")
    finally:
        os.umask(mask)
    assert (tmp_path / "x.mfproj").stat().st_mode & 0o777 == 0o640
    assert (tmp_path / "x.mfproj").read_bytes() == b"x\r\n"                 # its newlines as written


def test_the_zips_entries_are_made_on_unix_with_one_mode_and_time():
    # so unzip reads their mode (rw-r--r--) on any system, and their names, times and modes are the same anywhere
    info = cli.entry("x.html")
    assert (info.create_system, info.external_attr >> 16, info.date_time, info.compress_type) == (
        3, 0o644, cli.STAMP, zipfile.ZIP_DEFLATED)


def test_a_file_open_elsewhere_on_windows_is_replaced_once_let_go(monkeypatch):
    # Windows refuses to replace a file another program has open; replacing() tries again RETRIES times, elsewhere not
    tried, refusals = [], [2]

    def replace(new, path):
        tried.append((new, path))
        if len(tried) <= refusals[0]:
            raise PermissionError(13, "in use", path)
    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(profile.time, "sleep", lambda seconds: None)
    for name, refused, raised, tries in (("nt", 2, False, 3), ("nt", 99, True, profile.RETRIES),
                                         ("posix", 2, True, 1)):
        tried.clear()
        refusals[0] = refused
        monkeypatch.setattr(os, "name", name)
        if raised:
            with pytest.raises(PermissionError, match="in use"):
                profile._replace("new", "x.mfproj")
        else:
            profile._replace("new", "x.mfproj")
        assert tried == [("new", "x.mfproj")] * tries, (name, refused)


def test_a_missing_output_folder_keeps_the_errno_message_on_windows(monkeypatch, tmp_path):
    # Windows stat() reports WinError 3 where creating the temporary file used to report ENOENT.
    def missing(path):
        raise FileNotFoundError(errno.ENOENT, "The system cannot find the path specified", path)

    monkeypatch.setattr(profile, "_destination", missing)
    path = str(tmp_path / "missing" / "out.mfproj")
    with pytest.raises(FileNotFoundError) as error, cli.replacing(path):
        pytest.fail("opened a file in a missing directory")
    assert error.value.strerror == os.strerror(errno.ENOENT)
    assert error.value.filename == path


def test_a_write_error_names_the_file_asked_for(tmp_path, monkeypatch):
    # not the new file replacing() writes first, which the user never named: in a folder that is not there, or
    # where a folder of that name takes the new file's place
    monkeypatch.chdir(tmp_path)
    (tmp_path / "out.mfproj").mkdir()
    for path in (os.path.join("missing", "x.mfproj"), "out.mfproj"):
        with pytest.raises(OSError, match=r"x\.mfproj|out\.mfproj") as error, cli.replacing(path) as f:
            f.write("x")
        assert error.value.filename == path and error.value.filename2 is None, path
    assert os.listdir(tmp_path) == ["out.mfproj"]


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need rights on Windows")
def test_an_output_through_a_link_replaces_the_file_it_points_to(tmp_path):
    # as a project linked into MobiFlight's folder: the link stays and MobiFlight reads the new project
    (tmp_path / "mobiflight").mkdir()
    real, link = tmp_path / "mobiflight" / "g1000.mfproj", tmp_path / "g1000.mfproj"
    real.write_text("old", encoding="utf-8")
    link.symlink_to(real)
    with cli.replacing(str(link)) as f:
        f.write("new")
    assert link.is_symlink() and real.read_text(encoding="utf-8") == "new"
    assert sorted(os.listdir(tmp_path / "mobiflight")) == ["g1000.mfproj"]


def test_an_invalid_output_path_cannot_replace_a_different_file(tmp_path):
    out = tmp_path / "out.mfproj"
    out.write_bytes(b"old")
    for path in (tmp_path / "missing" / ".." / out.name, out / ".." / out.name):
        with pytest.raises(OSError, match=r"out\.mfproj"), cli.replacing(str(path)) as f:
            f.write("new")
        assert out.read_bytes() == b"old"


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need rights on Windows")
def test_output_links_may_target_a_new_file_but_not_a_loop(tmp_path):
    link = tmp_path / "link"
    link.symlink_to("new")
    with cli.replacing(str(link)) as f:
        f.write("new")
    assert link.is_symlink() and (tmp_path / "new").read_bytes() == b"new"
    loop = tmp_path / "loop"
    loop.symlink_to(loop)
    with pytest.raises(OSError, match="loop"), cli.replacing(str(loop)) as f:
        f.write("oops")
    assert loop.is_symlink()


@pytest.mark.skipif(os.name == "nt", reason="no FIFO on Windows")
def test_an_output_cannot_replace_a_fifo(tmp_path):
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    with pytest.raises(OSError, match="pipe"), cli.replacing(str(pipe)) as f:
        f.write("oops")
    assert pipe.is_fifo()
