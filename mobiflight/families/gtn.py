"""TDS's GTN 750Xi and 650Xi as navigator parts (model.py), in MSFS 2024: what each button does with them
(docs/using/controls.md, docs/using/compatibility.md), each as TDS's unit 1 or unit 2 in the panel's unit 1 or 2, and
PMS50's GTN 750 and 650. The GTN profile (families/__init__.py) joins the KAP 140 autopilot and the Bendix/King cockpit,
as in the Cessna 172 Skyhawk Classic with TDS's GTNs, with the GTN 750Xi unit 1 in unit 1 (COM 1, NAV 1) and whichever
second GTN the aircraft has in unit 2 (COM 2, NAV 2, tds_second()). TDS numbers the units per model (TDS GTNXi manual,
"Interfacing with Hardware"): the bezel names of the C172's (marcfsx-tdssim-gtnxi750u1 and marcfsx-tdssim-gtnxi650u2)
make its 650Xi unit 2, HubHop's presets for the GTNxi 650 are unit 1's, and an aircraft may have two 750Xi. What the
profile does differently from the real units is in docs/using/mapping.md#tds-gtn-750xi-and-650xi. PMS50's GTN takes H:
events of its own, its touchscreen's contextual keys, pages and CDI among them, the keys and pages in PMS50's Premium
version only (pms50()).

TDS takes only the GTNs' bezel from outside, as the simulator's GPS key events with a value that names the unit (the
manual's "Interfacing with Hardware"): a knob detent sends the unit's value, a key that value plus 2 when it goes down
and plus 4 when it comes up, and the volume knob ("Top Left Knob") the same to turn it down and up. The radios are tuned
with the simulator's own key events in the cockpit part: the manual says the GTNs "are able to control the Flight
Simulator COM and NAV radio frequencies", and that they show frequencies set from outside is assumed
(docs/using/mapping.md). The RANGE knob of the unit works the GTN's inner knob, its volume knob and its push (_map).
"""
from functools import partial

from mobiflight.families import model
from mobiflight.families.rpn import h, k

# TDS's value of each unit in its key events (the manual's "Interfacing with Hardware": the GTN 750Xi and the GTN
# 650Xi, each as unit 1 and unit 2), and what a key adds to it: down, up; the volume knob adds the same to turn down
# and up
TDS = {("750", 1): 0, ("650", 1): 8, ("750", 2): 16, ("650", 2): 24}
# the GTNXi's distance to the next waypoint (TDS's manual, "Reading specific TDS GTNXi Data"), for VNV (vnv.descent)
TDS_DISTANCE = "(L:TDSGTNXI_NextWaypointDistanceNM, Number)"
KEY_DOWN, KEY_UP = 2, 4


def _held(event, value):
    """A bezel key, held as long as the panel's key or push"""
    return {"press": k(event, value + KEY_DOWN), "release": k(event, value + KEY_UP)}


def _bezel(value):
    """The bezel of the TDS GTNXi of this value: HOME, D→, the dual knob (outer GROUP, inner PAGE) and its push,
    held as long as the panel's key or push, so a held push flips the frequencies"""
    return {
        "HOME": _held("GPS_MENU_BUTTON", value),
        "DIRECT": _held("GPS_DIRECTTO_BUTTON", value),
        "FMS_OUTER_CW": k("GPS_GROUP_KNOB_INC", value),
        "FMS_OUTER_CCW": k("GPS_GROUP_KNOB_DEC", value),
        "FMS_INNER_CW": k("GPS_PAGE_KNOB_INC", value),
        "FMS_INNER_CCW": k("GPS_PAGE_KNOB_DEC", value),
        "FMS_CRSR": _held("GPS_CURSOR_BUTTON", value),
    }


def _map(value):
    """The RANGE knob: turned, the inner knob (GPS_PAGE_KNOB), which zooms the map on the map page. Clockwise zooms
    out, as the GNS's and the G1000's RANGE do, so it turns the inner knob the other way: on Garmin's touchscreen units
    the inner knob zooms in clockwise (the AXIS pilot's guide, "Adjusting the MFW Map Range"), assumed for the GTN too.
    Tilted up and down, the volume knob (GPS_BUTTON2, the manual's "Top Left Knob"); pushed, its push (GPS_BUTTON1),
    which toggles squelch (ident with NAV selected): the panel sends the RANGE push as a tap when it is let go
    (firmware/panel.py), so a held push, 121.5 on the GTN, does not reach it, and the tap still goes down and up."""
    return {
        "RANGE_CW": k("GPS_PAGE_KNOB_DEC", value),
        "RANGE_CCW": k("GPS_PAGE_KNOB_INC", value),
        "PAN_UP": k("GPS_BUTTON2", value + KEY_UP),
        "PAN_DN": k("GPS_BUTTON2", value + KEY_DOWN),
        "PTR": _held("GPS_BUTTON1", value),
    }


_TOUCH = "a touchscreen function of the GTN: it takes only its bezel (HOME, D→, the knobs) from outside"
_TOUCH_KEYS = ("CDI", "OBS", "FPL", "MENU", "PROC", "CLR", "ENT", "S_ENT", "VNAV", "MSG", "NRST", "TERR", "MAP")
_PAN = ("PAN_LEFT", "PAN_RIGHT")
# what the GTN has on its touchscreen only (docs/using/compatibility.md), for unit 1 (unit 2's map with SHIFT)
_UNMAPPED = {**dict.fromkeys(_TOUCH_KEYS, _TOUCH), **dict.fromkeys(_PAN, "the GTN pans its map on the touchscreen")}


def tds(number, tds_unit, unit):
    """TDS's GTN 750Xi or 650Xi ("750", "650") as TDS's unit 1 or 2 (tds_unit: how the aircraft loads it), in the
    panel's unit 1 or 2"""
    value = TDS[number, tds_unit]
    return model.navigator(f"gtn{number}-tds{tds_unit}", f"TDS GTN {number}Xi (TDS unit {tds_unit})",
                          {**_bezel(value), **_map(value)}, _UNMAPPED, unit, (TDS_DISTANCE,), VOLUME_ON_TILT=True)


def tds_second(unit=2):
    """The aircraft's second TDS GTN in the panel's unit, whichever it is and however the aircraft loads it: a GTN
    650Xi as TDS's unit 2 or 1, or a GTN 750Xi as unit 2. A control sends all three values, as each GTN takes only its
    own; none is the 750Xi unit 1's. In an aircraft with two of them, as two 650Xi, it works both (not supported)."""
    return model.joined("gtn-tds-second", "TDS GTN 650Xi or second GTN 750Xi", tds("650", 2, unit), tds("650", 1, unit),
                        tds("750", 2, unit), volume_on_tilt=True)


# PMS50's GTN: its bezel (PMS50's "GTN750 events", which Black Square's guide follows), its contextual keys, which it
# takes while its screen shows them (MENU, BACK, ENTER, MSG), its Procedures page and its volume knob and push. The
# contextual keys and the page are PMS50's Premium version only (PMS50's GTN750 documentation, changelog: Premium only
# since v2.2.51 for the GoToPage events, since v2.2.52 for the contextual button events). Its CDI key and its Flight
# Plan page (spelled PageFlighPlan) are named by HubHop's presets for the GTN 750 on either COM (Flysimware's Cessna
# 414A), which list none for the GTN 650: its names go by the GTN 750's, to check in the sim, as whether CDI is Premium
# only (docs/checks.md)
_PMS50 = {
    "CDI": "CDI",
    "FPL": "GoToPage-HOME-PageFlighPlan",
    "HOME": "HomePush",
    "DIRECT": "DirectToPush",
    "FMS_OUTER_CW": "KnobLargeInc",
    "FMS_OUTER_CCW": "KnobLargeDec",
    "FMS_INNER_CW": "KnobSmallInc",
    "FMS_INNER_CCW": "KnobSmallDec",
    "FMS_CRSR": "KnobPush",
    "MENU": "MENU",
    "CLR": "BACK",
    "ENT": "ENTER",
    "S_ENT": "ENTER",
    "MSG": "MSG",
    "PROC": "GoToPage-HOME-PageProcs",
    "RANGE_CW": "KnobSmallDec",
    "RANGE_CCW": "KnobSmallInc",
    "PAN_UP": "VolInc",
    "PAN_DN": "VolDec",
    "PTR": "VolPush",
}
_PMS50_TOUCH = "on the PMS50 GTN's touchscreen: the profile sends none of its page or contextual events for it"


def pms50(number, unit, also=()):
    """PMS50's GTN 750 or 650 by its H: events (_PMS50). PMS50 names the instrument on COM 1 / NAV 1 GTN750_ or
    GTN650_ and the one on COM 2 / NAV 2 GTN750_2_ or GTN650_2_, by the panel's unit; also: more prefixes it sends
    beside that one, for an aircraft whose own documentation names the instrument otherwise (the Bonanza's)."""
    prefixes = (f"GTN{number}_" if unit == 1 else f"GTN{number}_2_", *also)
    rows = {button: " ".join(h(prefix + name) for prefix in prefixes) for button, name in _PMS50.items()}
    unmapped = {button: _PMS50_TOUCH if reason == _TOUCH else reason
                for button, reason in _UNMAPPED.items() if button not in _PMS50}
    return model.navigator(f"gtn{number}-pms50", f"PMS50 GTN {number}", rows, unmapped, unit, VOLUME_ON_TILT=True)


NAVIGATORS = {
    **{f"gtn{number}-tds{t}": partial(tds, number, t) for number in ("750", "650") for t in (1, 2)},
    **{f"gtn{number}-pms50": partial(pms50, number) for number in ("750", "650")},
}
