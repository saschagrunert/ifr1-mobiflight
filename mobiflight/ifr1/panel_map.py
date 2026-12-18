"""The IFR-1's buttons over the panel's (TABLE, FMS, FMS_KNOB, MAP): which panel button each ring, push and key of a
mode sends, the holds of ⇆ (TOG_HOLDS) and of the amber legends (AMBER), the 10° rings as ten 1° steps (TENFOLD), the
squawk entered one digit at a time (squawk_select(), squawk_digit()) and the parts of a profile (part(), fms_units()).
"""
from mobiflight.families import shared
from mobiflight.families.rpn import k, radio
from mobiflight.ifr1.hardware import KNOB, SQUAWK_DIGIT
from mobiflight.ifr1.sources import Own, Panel, Times, tapped


def squawk_select(step):
    """A detent of XPDR's outer ring: the next digit (step 1) or the one before (step -1), stopping at 1 and 4"""
    limit = "3 min" if step > 0 else "0 max"
    return Own("selects the squawk digit, 1 to 4 (stops at both ends)",
               f"(L:{SQUAWK_DIGIT}, Number) 1 {'+' if step > 0 else '-'} {limit} (>L:{SQUAWK_DIGIT})")


def squawk_digit(table, way):
    """A detent of XPDR's inner ring: the panel's SQK_Dn_UP or _DN (way) of the digit selected, from its table
    (families.tables()), each at once (tapped()); a digit the profile leaves unmapped steps nothing"""
    codes = [tapped(table[1].get(f"SQK_D{d}_{way}")) or "" for d in (1, 2, 3, 4)]
    code = codes[3]
    for d in (2, 1, 0):
        code = f"l0 {d} == if{{ {codes[d]} }} els{{ {code} }}"
    return Own("steps the squawk digit selected", f"(L:{SQUAWK_DIGIT}, Number) sp0 {code}")


# the outer rings of HDG and CRS1, 10° a detent: the panel's 1° step sent TENFOLD_STEPS times at once (a Times source)
# in place of its 10° step, which reads the bug or course and sets it 10° on (shared.HEADING_FAST, course_fast()):
# MobiFlight sends each detent of a fast spin as its own command at once, and several reading the sim's value in one
# frame would step it once. Where the 1° step is no plain event (the G3X's course follows its CDI by tests of a value:
# repeatable()), the panel's 10° step stays. NAV 2's course steps the same way (NAV2_COURSE), and BARO's outer ring
# ten of the inner ring's steps (baro_coarse()).
TENFOLD_STEPS = 10
TENFOLD = {("Button_COM1^_OI", "HDG_10_UP"): "HDG_1_UP", ("Button_COM1^_OD", "HDG_10_DN"): "HDG_1_DN",
           ("Button_NAV1^_OI", "CRS_10_UP"): "CRS_1_UP", ("Button_NAV1^_OD", "CRS_10_DN"): "CRS_1_DN"}
# NAV 2's course (CRS2), from the statements the panel sets NAV 1's with (shared.NAV1_KNOBS, shared.CENTRE), NAV 2 for
# NAV 1: the sim's own events, which the G1000 NXi and the Bonanza's NAV 2 indicator are taken to follow; 10° as ten
# 1° steps (TENFOLD)
NAV2_COURSE = {
    "OI": Times(Own("NAV 2 course 1°", k("VOR2_OBI_INC")), TENFOLD_STEPS),      # ×10 on the card, as CRS1's
    "OD": Times(Own("NAV 2 course 1°", k("VOR2_OBI_DEC")), TENFOLD_STEPS),
    "II": Own("NAV 2 course 1°", k("VOR2_OBI_INC")),
    "ID": Own("NAV 2 course 1°", k("VOR2_OBI_DEC")),
    "TOG": Own("NAV 2 course to the VOR or LOC", radio(shared.CENTRE, 2)),
}


BARO_COARSE = "altimeter setting ×10"


# ⇆ held where it sends nothing else in every profile: the panel's audio of the station tuned in NAV1 and NAV2, to hear
# its ident, and of the DME in CRS2; the simulator's own events, which an aircraft may ignore, for the marker audio in
# CRS1, for an approach, and pitot heat in BARO, of the pitot-static system the altimeter reads (1, as Black Square's
# guide sends it). HDG's is the autopilot's (Autopilot.hdg_hold).
TOG_HOLDS = {
    "Button_NAV1_TOG": Panel(1, "NAV1_AUDIO"),
    "Button_NAV2_TOG": Panel(1, "NAV2_AUDIO"),
    "Button_NAV1^_TOG": Own("marker audio on or off", k("MARKER_SOUND_TOGGLE")),
    "Button_NAV2^_TOG": Panel(1, "DME_AUDIO"),
    "Button_COM2^_TOG": Own("pitot heat on or off", k("PITOT_HEAT_TOGGLE", 1)),
}

# the amber functions a held key sends (the panel's legends under the key, buttonmap.shifted): BC on APR, ARM on ALT
# and, in FMS1 and FMS2, MAP on CLR, NRST on MENU and TERR on PROC. AP keeps its press (disengaging cannot wait for the
# release) and NAV too; TEST and GPSS have no key of their own (the Bonanza's go on keys held, bonanza_extra()). The COM
# flip-flop's amber 121.5 gives way to the panel's COM 1 and COM 2 audio and, held longer, its MIC 1 and MIC 2 (TALK),
# as choosing the radios to listen to and talk on matters more in flight and the IFR-1 has no audio panel.
AMBER = ("BC", "ARM", "MAP", "NRST", "TERR")
TALK = {1: "MIC1", 2: "MIC2"}                  # ⇆ held TALK_MS in COM1 and COM2: talk on that radio


def _knob(device, *names):
    return {ring: {"turn": Panel(device, name)} for ring, name in zip(KNOB, names, strict=True)}


# the modes whose rings and ⇆ are panel buttons alone: {mode: {ring: {use: source}}}. ⇆ in COM1 and COM2 has the
# audio and MIC holds besides (TALK, _table_modes()).
TABLE = {
    "COM1": _knob(1, "COM_MHZ_UP", "COM_MHZ_DN", "COM_KHZ_UP", "COM_KHZ_DN"),
    "COM2": _knob(2, "COM_MHZ_UP", "COM_MHZ_DN", "COM_KHZ_UP", "COM_KHZ_DN"),
    "NAV1": {**_knob(1, "NAV_MHZ_UP", "NAV_MHZ_DN", "NAV_KHZ_UP", "NAV_KHZ_DN"), "TOG": {"key": Panel(1, "NAV_SWAP")}},
    "NAV2": {**_knob(2, "NAV_MHZ_UP", "NAV_MHZ_DN", "NAV_KHZ_UP", "NAV_KHZ_DN"), "TOG": {"key": Panel(2, "NAV_SWAP")}},
    # HDG: the heading bug, 10° on the outer ring (the panel's quick turn, sent as ten 1° steps: TENFOLD), 1° on the
    # inner; ⇆ syncs it
    "COM1^": {**_knob(1, "HDG_10_UP", "HDG_10_DN", "HDG_1_UP", "HDG_1_DN"), "TOG": {"key": Panel(1, "HDG_SYNC")}},
    # BARO: the altimeter setting, ten steps a detent on the outer ring (baro_coarse()) and one on the inner; ⇆ STD,
    # and pressed again the setting before where the panel does so
    "COM2^": {**_knob(1, "BARO_UP", "BARO_DN", "BARO_UP", "BARO_DN"), "TOG": {"key": Panel(1, "BARO_STD")}},
    # CRS1: the panel's course, which follows the CDI where the cockpit's does (the G1000 NXi's CRS knob); ⇆ CRS CTR
    "NAV1^": {**_knob(1, "CRS_10_UP", "CRS_10_DN", "CRS_1_UP", "CRS_1_DN"), "TOG": {"key": Panel(1, "CRS_CTR")}},
    "NAV2^": {ring: {"turn" if ring in KNOB else "key": own} for ring, own in NAV2_COURSE.items()},
    # MODE, the transponder's, as the IFR-1's legend has it: either ring clockwise ALT, counter-clockwise standby
    # (transponder_mode()); ⇆ the VFR code, held the cabin light
    "XPDR^": {"TOG": {"key": Panel(1, "VFR"), "hold": Panel(1, "CABIN_LT")}},
}
FMS = {"DCT": "DIRECT", "MENU": "MENU", "CLR": "CLR", "ENT": "ENT", "CDI": "CDI", "OBS": "OBS", "MSG": "MSG",
       "FPL": "FPL", "VNAV": "VNAV", "PROC": "PROC", "CRSR": "FMS_CRSR"}
FMS_KNOB = dict(zip(KNOB, ("FMS_OUTER_CW", "FMS_OUTER_CCW", "FMS_INNER_CW", "FMS_INNER_CCW"), strict=True))
MAP = dict(zip(KNOB, ("RANGE_CW", "RANGE_CCW", "RANGE_CW", "RANGE_CCW"), strict=True))   # clockwise zooms out


# per navigator part: the panel's units of FMS1 and FMS2 where they are not 1 and 2. The G1000 NXi's unit 1 is its MFD
# (with the panel's COM 1, the radios sharing a knob); the IFR-1 has modes for its radios, so FMS1 is the PFD, as the
# G1000 numbers its displays.
FMS_UNITS = {"navigator-g1000": (2, 1)}
# the map's tilt up and down (the panel's PAN_UP and PAN_DN, on the RANGE knob), a navigator's volume knob where it
# is one (layout.volume_knob())
VOLUME = ("PAN_UP", "PAN_DN")
# TDS's GTN in a unit of its own (a navigator part gtn750-tds1 and the like): MENU its HOME (the panel's), held down as
# long as the key, so the GTN times the press itself, held 2 s its map, as the Bonanza's MENU (bonanza_extra()); and
# ENT, which it takes only on its touchscreen, its volume knob's push (the panel's RANGE push: squelch with COM
# selected, ident with NAV), a tap, as the panel sends it: held 2 s, it would tune 121.5 (gtn._map()). CLR, on its
# touchscreen too, stays unmapped.
TDS_PUSH = "PTR"


def part(family, kind):
    """The key of the profile's part of this kind (its PARTS, as "autopilot-kap140" -> "kap140")"""
    found = next((p.KEY for p in family.PIECES if kind == p.KIND), None)
    if found is None:
        raise ValueError(f"{family.NAME} has no {kind} part")
    return found


def fms_units(family):
    """(FMS1's unit, FMS2's unit) in the profile"""
    return next((units for p, units in FMS_UNITS.items() if p in family.PARTS), (1, 2))
