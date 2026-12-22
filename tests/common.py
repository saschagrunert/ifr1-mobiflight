"""What the test modules share: the repository's folder, the profiles' keys as a parametrize mark, the IFR-1's
profiles, built once, and the helpers and states that run their codes"""
import os
import re

import pytest

from mobiflight import ifr1, pages
from mobiflight.families import FAMILIES, vnv
from mobiflight.ifr1 import codegen, settings
from tests.rpn import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # the repository's folder
FAMILY = pytest.mark.parametrize("key", sorted(FAMILIES))
PROFILES = {key: ifr1.build(key) for key in FAMILIES}
BONANZA = "black-square-bonanza"
BONANZA_IFR1 = PROFILES[BONANZA]
DA40 = PROFILES["cows-da40"].DEVICE
EXTRA = {key: settings.extra(key) for key in FAMILIES}       # each profile's uses over the panel's
OTHER_MODES = "other modes: as in FMS1, but in COM2, NAV2, BARO and CRS2 as in FMS2"


def bezel_press(p, button):
    """What a key's press sends after its flag for the GTN key it holds down as long as it is held (a bezel use:
    its own flag, then the key-down), "" for a key with none"""
    bezel = p.USES[button].get("bezel")
    if bezel is None or bezel.entry is None:
        return ""
    return f" 1 (>L:{codegen.key_down(button)}_Bezel) {bezel.entry['press']}"


def press(state, entry, event="press", default=None):
    """Runs an entry's code of this event ("press", "release", "long", "hold"; a code alone is a press) with the L:
    variables of state, which it updates: what it sent besides them (default: as rpn.run()'s)"""
    code = entry if isinstance(entry, str) else entry.get(event)
    if code is None:
        return []
    unset = {f"L:{name}": 0 for name in re.findall(r"\(L:(AvPanelIFR1_\w+), (?:Bool|Number)\)", code)}   # 0
    unset[f"L:{vnv.VNV_ACTIVE}"] = 0
    out = run(code, {**unset, **state}, default=default)
    for name, value in out:
        if name.startswith("L:"):
            state[name] = value
    return [o for o in out if not o[0].startswith("L:AvPanelIFR1_")]


def bezel_events(p, button):
    """The events of a key's bezel use (its GTN key's down and up), which a press and any release send beside its
    other uses"""
    bezel = p.USES[button].get("bezel")
    return [] if bezel is None or bezel.entry is None else press({}, ifr1.tapped(bezel.entry), default=1)


def said(key):
    """{callout: [row]} of a profile's cheat sheet, as plain text (pages.drawing.plain())"""
    return pages.drawing.plain(PROFILES[key])


# the sim's state: the autopilot's flags, engaged in VS or in ALT hold, and the sim's clock
FD = "AUTOPILOT FLIGHT DIRECTOR ACTIVE"
SIM_TIME = "E:SIMULATION TIME"
VS_ENGAGED = {"AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT MASTER": 1, FD: 0, "AUTOPILOT FLIGHT LEVEL CHANGE": 0,
              "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0, SIM_TIME: 1000}
IN_ALT = {"AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT ALTITUDE LOCK": 1}
# what Working Title's Garmin autopilot keeps of its NAV and APR keys
GARMIN_NAV, GARMIN_APR = "L:WTAP_Garmin_Nav_Mode_On", "L:WTAP_Garmin_Approach_Mode_On"
FLAGS = ("AUTOPILOT MASTER", "AUTOPILOT HEADING LOCK", "AUTOPILOT NAV1 LOCK", "AUTOPILOT APPROACH HOLD",
         "AUTOPILOT ALTITUDE LOCK", "AUTOPILOT VERTICAL HOLD", "AUTOPILOT BACKCOURSE HOLD",
         "AUTOPILOT FLIGHT LEVEL CHANGE", "AUTOPILOT APPROACH ACTIVE", "AUTOPILOT GLIDESLOPE ARM",
         "AUTOPILOT GLIDESLOPE ACTIVE", GARMIN_NAV, GARMIN_APR)
# what VNV reads beside the altitudes, distance and ground speed: the airspeed against a stall speed of 60 kt and a
# Vne of 200 kt, and the sim's clock (vnv.follow)
SPEEDS = {"AIRSPEED INDICATED": 140, "DESIGN SPEED VS1": 60, "AIRSPEED BARBER POLE": 200, "E:SIMULATION TIME": 1000}


def events(sent):
    """What a code sent, without the variables VNV keeps for its recalculation"""
    return [s for s in sent if not s[0].startswith("L:AvPanel_VNV")]


# VNV's descent calculator in the autopilots without VNAV, by table: what enters VS (the KAP 140's event, before the
# rate; the KAS 297B's VS ENG key, an H: event, after it, as the sim runs H: events after the K: events)
KAP140_VS = (("K:AP_PANEL_VS_ON", 0), "before")
KFC150_VS = (("H:kas297b_VsButton", None), "after")
VNV = {"gns": KAP140_VS, "gtn": KAP140_VS, "carenado-c182t": KAP140_VS, BONANZA: KFC150_VS}
