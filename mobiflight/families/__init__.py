"""The profiles, and the avionics parts every one of them is made of (model.py). A profile is a Family with

- NAME: the profile as the project names it; PARTS and PIECES: the parts it is made of, by kind and key and as
  themselves; VNV_ARGS: the distances and required rate its VNV reads (model.compose);
- DEVICE: {1: {button: entry}, 2: {button: entry}}, by the button names of buttonmap.py (the panel's
  firmware/buttonmap.py). An entry is MobiFlight calculator code (rpn.py), sent on press, or {"press": code,
  "release": code, "long": code} (any may be left out) for a control that needs the release too, or that sends
  "long" instead of "release" when let go after a hold (mfproj.LONG_MS);
- UNMAPPED: {1: {button: reason}, 2: {button: reason}}, every other button of the device, with the reason it
  sends nothing in this profile.

Every profile joins one autopilot, one cockpit and the navigators of both units (model.compose), an aircraft's own
rows over them (aircraft.py, or the aircraft's own module); Black Square's Bonanza, whose tablet selects among
several navigators at once, joins them in each unit (model.joined, black_square_bonanza.py), as the GTN profile does
the GTNs its second may be (gtn.tds_second()). Each module names the source of its events; codes beyond a plain key
or H: event say theirs where they are written.

A navigator of one unit is an entry in UNIT_NAVIGATORS (a function of the unit it goes in, as gns.NAVIGATORS and
gtn.NAVIGATORS give them). A new profile is a line in FAMILIES, its words on the pages (pages.wording.WORDS) and
the IFR-1's own settings for it where it needs them (docs/development.md, Code layout).

The docs/using/ and firmware/ files these modules name are the Avionics Panel's, as of its commit 47f9158, from which
the tables were taken over (docs/development.md, The panel's tables).
"""
from mobiflight import mfproj
from mobiflight.families import aircraft, black_square_bonanza, g3x, g1000, gns, gtn, rpn, shared, vnv
from mobiflight.families.model import compose, empty

UNIT_NAVIGATORS = {**gns.NAVIGATORS, **gtn.NAVIGATORS}               # key -> function of the unit
def navigators(unit1, unit2):
    """The navigators of unit 1 and unit 2 by their keys (UNIT_NAVIGATORS); "none" for a unit without one"""
    return tuple(empty(unit) if key == "none" else UNIT_NAVIGATORS[key](unit) for unit, key in ((1, unit1), (2, unit2)))


FAMILIES = {
    "g1000": compose("G1000 NXi", g1000.AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR),
    "g3x": compose("GFC 500 and G3X Touch", g3x.AUTOPILOT, g3x.COCKPIT, g3x.NAVIGATOR),
    "gns": compose("GNS 530/430", shared.KAP140_AUTOPILOT, shared.BENDIX_KING, *navigators("gns530", "gns430")),
    "gtn": compose("TDS GTN 750Xi/650Xi", shared.KAP140_AUTOPILOT, shared.BENDIX_KING,
                   gtn.tds("750", 1, 1), gtn.tds_second()),
    "black-square-bonanza": black_square_bonanza.PROFILE,
    "cows-da40": compose("COWS DA40", g1000.AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR,
                         rows={1: {**aircraft.DA40_LIGHTS, **aircraft.DA40_STANDBY}}),
    "carenado-c182t": compose("Carenado C182T", shared.KAP140_AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR,
                              rows={1: {**aircraft.C182T_LIGHTS, **aircraft.C182T_AUTOPILOT}}),
}


# what VNV keeps for its recalculation (vnv.follow()): bookkeeping no pilot reads, left out of a code's name, as
# is when a setting was kept (rpn.keep())
UNNAMED = (vnv.VNV_ACTIVE, vnv.VNV_RATE, vnv.VNV_NEXT, vnv.VNV_SETTLED, vnv.VNV_DUE,
           vnv.VNV_PROPOSED, vnv.VNV_END, vnv.VNV_TARGET)


def label(code):
    """What a code is named by in MobiFlight's list and on the cards: the events and variables it sets, each once
    (an item's codes joined: its press, release and long release), without the bookkeeping (UNNAMED, and when a
    setting was kept, rpn.keep())"""
    return ", ".join(name for name in mfproj.written(code) if name not in UNNAMED and not name.endswith(rpn.KEPT_AT))


class VfrError(ValueError):
    """A VFR code that is none, or one for a family whose VFR key has no VFR toggle (tables()): the user's mistake,
    which the command line reports as such"""


def vfr_code(table):
    """The squawk the VFR key of a profile's DEVICE tables (tables()) toggles, as four digits; None for a VFR key
    without a VFR toggle"""
    toggle = shared.vfr_toggle(table[1].get("VFR"))
    return toggle and f"{int(toggle['code']):04d}"


def tables(family, vfr=None):
    """A profile's or a part's DEVICE tables, {1: {button: entry}, 2: {button: entry}}, with the VFR key's squawk
    vfr in place of the one in the family's table (None: that one); VfrError for a code that is none, or for a
    family whose VFR key has no VFR toggle. The IFR-1's profiles take theirs from here (ifr1/)."""
    out = {1: dict(family.DEVICE[1]), 2: family.DEVICE[2]}
    if vfr is not None:
        try:
            shared.vfr(vfr)                                    # a wrong code fails first
        except ValueError as e:
            raise VfrError(str(e)) from None
        toggle = shared.vfr_toggle(out[1].get("VFR"))
        if not toggle:
            raise VfrError(f"the VFR key of {family.NAME} has no VFR toggle")
        out[1]["VFR"] = shared.vfr(vfr, toggle["alt"])        # with the family's way to select ALT
    return out
