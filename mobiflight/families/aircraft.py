"""The rows of single aircraft that their profiles lay over their parts' (families/__init__.py): the lighting of the
COWS DA40 and of Carenado's C182T, as the projects these aircraft are flown with set it, by the simulator's input
events (B:, MSFS 2024), whose value runs from 0 to 100 for a dimmer, or is 0 or 1 for a switch as the DA40's cabin
lights, and which a _Set event sets; the C182T's KAP 140; and the DA40's standby altimeter, set with the PFD's."""
from mobiflight.families import g1000, rpn, shared
from mobiflight.families.rpn import lset

# COWS DA40: the outer ring the panel lights, the inner ring the glareshield lights, the cabin light push the three
# cabin lights, on (1) or off as the first goes
DA40_LIGHTS = {
    "PANEL_LT_UP": shared.dimmer("(B:LIGHTING_PANEL_1)", ("B:LIGHTING_PANEL_1_Set",), 5),
    "PANEL_LT_DN": shared.dimmer("(B:LIGHTING_PANEL_1)", ("B:LIGHTING_PANEL_1_Set",), -5),
    "FLOOD_LT_UP": shared.dimmer("(B:LIGHTING_GLARESHIELD_1)", ("B:LIGHTING_GLARESHIELD_1_Set",), 5),
    "FLOOD_LT_DN": shared.dimmer("(B:LIGHTING_GLARESHIELD_1)", ("B:LIGHTING_GLARESHIELD_1_Set",), -5),
    "CABIN_LT": shared.toggle("(B:LIGHTING_CABIN_1)", tuple(f"B:LIGHTING_CABIN_{n}_Set" for n in (1, 2, 3))),
}

# Carenado C182T: one dimmer for its panel lights on the outer ring (its first potentiometer, the panel and the
# pedestal, all alike), its two cabin lights dimmed together on the inner ring, and the cabin light push those full on
# or off, as the project the C182T is flown with sets them. Its avionics dimmer, LIGHTING_POTENTIOMETER_4 (its knob's
# code in the sim's Behaviors window), dims the G1000's displays: kept full (C182T_DISPLAYS), each step sets it so
_C182T_PANEL = ("B:LIGHTING_POTENTIOMETER_3_Set", "B:LIGHTING_PANEL_1_Set", "B:LIGHTING_PEDESTRAL_1_Set")
_C182T_CABIN = ("B:LIGHTING_CABIN_1_Set", "B:LIGHTING_CABIN_2_Set")
C182T_DISPLAYS = "(B:LIGHTING_POTENTIOMETER_4) 100 < if{ 100 (>B:LIGHTING_POTENTIOMETER_4_Set) }"
C182T_LIGHTS = {
    "PANEL_LT_UP": f"{shared.dimmer('(B:LIGHTING_POTENTIOMETER_3)', _C182T_PANEL, 5)} {C182T_DISPLAYS}",
    "PANEL_LT_DN": f"{shared.dimmer('(B:LIGHTING_POTENTIOMETER_3)', _C182T_PANEL, -5)} {C182T_DISPLAYS}",
    "FLOOD_LT_UP": shared.dimmer("(B:LIGHTING_CABIN_1)", _C182T_CABIN, 5),
    "FLOOD_LT_DN": shared.dimmer("(B:LIGHTING_CABIN_1)", _C182T_CABIN, -5),
    "CABIN_LT": shared.toggle("(B:LIGHTING_CABIN_1)", _C182T_CABIN, 100),
}

# Carenado C182T: its KAP 140 takes none of the sim's KAP 140 events (shared.KAP140), but its own, as its mouse code
# sends them (the sim's Behaviors window): a key toggles its input event, but UP and DN push theirs, the inner ring
# pulses the KAP 140's altitude wheel and turns the knob, and the outer ring steps the G1000's control pad's selected
# altitude 1000 ft
def _c182t_key(name, binding="Toggle"):
    return f"(>B:AS1000_PFD_1_{name}_{binding})"


def _c182t_inner(way, wheel):
    return f"1 (>L:KASVsAltWheel{wheel}) 1 (>B:INSTRUMENT_INNER_Knob_{way})"


C182T_AUTOPILOT = {
    "AP": _c182t_key("AP_1"),
    "ALT": _c182t_key("ALTITUDE_BUTTON"),
    "HDG": _c182t_key("HEADING_MODE"),
    "NAV": _c182t_key("NAV_MODE"),
    "UP": _c182t_key("VS_UP", "Push"),
    "APR": _c182t_key("APPROACH_BUTTON"),
    "DN": _c182t_key("VS_DN", "Push"),
    "S_UP": _c182t_key("VS_UP", "Push"),
    "BC": _c182t_key("BACKCOURSE_BUTTON"),
    "S_DN": _c182t_key("VS_DN", "Push"),
    "ALT_100_UP": _c182t_inner("Inc", "UP"),
    "ALT_100_DN": _c182t_inner("Dec", "DN"),
    "ALT_1000_UP": "1 (>B:AS1000_ControlPad_1_Altitude_1000_Inc)",
    "ALT_1000_DN": "1 (>B:AS1000_ControlPad_1_Altitude_1000_Dec)",
}

# COWS DA40: the standby altimeter, set with the PFD's BARO knob and STD as the NXi sets its own (g1000.COCKPIT). It
# reads L:KOHLSMAN SETTING HG:2 (inHg), which only its own knob sets, 0.01 inHg a detent from 28 to 31.5 (the knob's
# behaviour code in the aircraft), not the sim's altimeter 2. The NXi sets its setting only with KOHLSMAN_SET from
# its JS (Altimeter.tsx), which the sim applies after the panel's code has run, so the code reads the PFD's setting
# before the H: event: the sim's altimeter 1, to 0.01 inHg as the NXi reads it. A detent steps the standby 0.01 inHg
# from there, the NXi's step with the PFD in inHg. In hPa it steps 1 hPa (0.0295 inHg), a unit only its own settings
# know (baroHpa), so the standby trails the PFD by up to 0.025 inHg (0.005 of it the rounding), less than one hPa,
# and a step from the PFD's setting after a turn the other way could move it against the turn. So a detent never
# moves the standby against the turn by less than one hPa: it leaves it as it is when it is 0.02 or 0.03 inHg ahead
# of the PFD's setting in the turn's direction (0.02 is what a turn the other way leaves, 0.03 what a quick turn
# can), and the PFD catches up with it in up to three detents (0.01 ahead steps it to where it is). That holds in
# inHg too, for a standby off by as much from another cause (its own knob, a missed STD); one further off a detent
# sets from the PFD's setting. The NXi steps its own copy of the setting, which follows the sim's a frame or so
# later, so in a fast spin the two may step from different values; a later detent sets the standby again.
#
# On STD a turn leaves STD for the setting before it and steps from that (onbaroKnobTurn, updateBaroStd), so on STD
# a detent steps the standby from that setting: the one kept while the standby still reads the 29.92 the panel's
# STD gave it, else the standby's own, which STD Baro in the cockpit leaves as it was. STD toggles the standby with
# the PFD: from another setting it keeps the PFD's setting, which the NXi returns to, in
# L:AvionicsPanel_Standby_Baro and sets 29.92; on STD it sets the setting kept, once (shared.STD_TOGGLE's test), and
# with none kept (STD from the cockpit, or a QNH of 29.92, which the push takes for STD) leaves the standby as it
# is. A push that misses STD Baro, from another menu of the PFD's softkeys, sets the standby all the same; the
# next detents set it again, as above. A detent forgets the setting kept, as the NXi leaves STD with it.
_STANDBY, _STANDBY_KEPT = "KOHLSMAN SETTING HG:2", "AvionicsPanel_Standby_Baro"
_PFD_HUNDREDTHS = "(A:KOHLSMAN SETTING HG:1, inHg) 100 * near"
_KEPT = f"(L:{_STANDBY_KEPT}, Number)"
FORGET_STANDBY = lset(_STANDBY_KEPT, 0)          # the setting STD kept forgotten, as a detent forgets it
_ON_STD_FROM = (f"(L:{_STANDBY}, Number) 100 * near sp0 l0 2992 == {_KEPT} 0 > and {rpn.kept(_STANDBY_KEPT)} and "
                f"if{{ {_KEPT} 100 * near }} els{{ l0 }}")


def _standby(hundredths):
    """Sets the standby to a setting in hundredths of an inHg, within its knob's 28 to 31.5"""
    return f"{hundredths} 3150 min 2800 max 100 / (>L:{_STANDBY})"


def _standby_step(button, step, back, ahead):
    """A detent: the step from the setting the NXi leaves STD for, on STD, else from the PFD's setting (l1), or from
    one hundredth back (the step undone) from the standby's (l2) when that is 2 or 3 hundredths ahead of the PFD's
    in the turn's direction (ahead, of l1 and l2)"""
    off_std = (f"{_PFD_HUNDREDTHS} sp1 (L:{_STANDBY}, Number) 100 * near sp2 {ahead} sp3 l3 1 > l3 4 < and "
               f"if{{ l2 {back} }} els{{ l1 }}")
    base = f"{shared.BARO} {shared.AT_STD} if{{ {_ON_STD_FROM} }} els{{ {off_std} }}"
    return f"{g1000.COCKPIT.DEVICE[1][button]} {_standby(f'{base} {step}')} {FORGET_STANDBY}"


# the standby set to the PFD's setting, to 0.01 inHg (the IFR-1's BARO outer ring has it follow the PFD a while)
STANDBY_TO_PFD = _standby(_PFD_HUNDREDTHS)
DA40_STANDBY = {
    "BARO_UP": _standby_step("BARO_UP", "1 +", "1 -", "l2 l1 -"),
    "BARO_DN": _standby_step("BARO_DN", "1 -", "1 +", "l1 l2 -"),
    "BARO_STD": f"{g1000.COCKPIT.DEVICE[1]['BARO_STD']} " + shared.std_toggle(
        _STANDBY_KEPT, f"{_PFD_HUNDREDTHS} 100 /", _standby(2992), _standby("100 * near")),
}
