"""The profiles, and the avionics parts every one of them is made of (part.py). A profile is a namespace with

- NAME: the profile as the project names it;
- DEVICE: {1: {button: entry}, 2: {button: entry}}, by the button names of buttonmap.py (the panel's
  firmware/buttonmap.py). An entry is MobiFlight calculator code (rpn.py), sent on press, or {"press": code,
  "release": code, "long": code} (any may be left out) for a control that needs the release too, or that sends
  "long" instead of "release" when let go after a hold (profile.LONG_MS);
- UNMAPPED: {1: {button: reason}, 2: {button: reason}}, every other button of the device, with the reason it
  sends nothing in this profile.

Every profile joins one autopilot, one cockpit and the navigators of both units (part.compose), an aircraft's own
rows over them (aircraft.py, or the aircraft's own module); Black Square's Bonanza, whose tablet selects among
several navigators at once, joins them in each unit (part.joined, black_square_bonanza.py). Each module names the
source of its events; codes beyond a plain key or H: event say theirs where they are written.

A navigator of one unit is an entry in UNIT_NAVIGATORS (a function of the unit it goes in, as gns.NAVIGATORS and
gtn.NAVIGATORS give them); a new profile one more line in FAMILIES. The panel's repository also made a project of
each part alone (its AUTOPILOTS, COCKPITS, NAVIGATORS and every_part()), which the IFR-1 has no use for.

The docs/using/ and firmware/ files these modules name are the Avionics Panel's, as of its commit 47f9158, from which
the tables were taken over (docs/development.md, The panel's tables).
"""
from mobiflight.families import aircraft, black_square_bonanza, g3x, g1000, gns, gtn, parts
from mobiflight.families.part import compose, empty

UNIT_NAVIGATORS = {**gns.NAVIGATORS, **gtn.NAVIGATORS}               # key -> function of the unit
def navigators(unit1, unit2):
    """The navigators of unit 1 and unit 2 by their keys (UNIT_NAVIGATORS); "none" for a unit without one"""
    return tuple(empty(unit) if key == "none" else UNIT_NAVIGATORS[key](unit) for unit, key in ((1, unit1), (2, unit2)))


FAMILIES = {
    "g1000": compose("G1000 NXi", g1000.AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR),
    "g3x": compose("GFC 500 and G3X Touch", g3x.AUTOPILOT, g3x.COCKPIT, g3x.NAVIGATOR, TOUCHSCREEN=g3x.TOUCHSCREEN),
    "gns": compose("GNS 530/430", parts.KAP140_AUTOPILOT, parts.BENDIX_KING, *navigators("gns530", "gns430")),
    "gtn": compose("TDS GTN 750Xi/650Xi", parts.KAP140_AUTOPILOT, parts.BENDIX_KING,
                   *navigators("gtn750-tds1", "gtn650-tds2"),
                   TOUCHSCREEN=gtn.TOUCHSCREEN),
    "black-square-bonanza": black_square_bonanza.PROFILE,
    "cows-da40": compose("COWS DA40", g1000.AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR,
                         rows={1: {**aircraft.DA40_LIGHTS, **aircraft.DA40_STANDBY}}),
    "carenado-c182t": compose("Carenado C182T", parts.KAP140_AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR,
                              rows={1: {**aircraft.C182T_LIGHTS, **aircraft.C182T_AUTOPILOT}}),
}
