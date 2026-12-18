"""The IFR-1 uses of an aircraft's own, over the panel's (settings.Aircraft.EXTRA): the Black Square Bonanza's
(bonanza_extra()), the COWS DA40's (da40_extra()) and Carenado's C182T's (c182t_extra()).
"""
from mobiflight import buttonmap
from mobiflight.families import FAMILIES, black_square_bonanza
from mobiflight.families.model import unit_map
from mobiflight.families.rpn import flip, k
from mobiflight.ifr1.hardware import AP_ROW, FMS_KEYS
from mobiflight.ifr1.panel_map import TOG_HOLDS
from mobiflight.ifr1.sources import Own, Panel, Plus, tapped


# ---------------- the Black Square Bonanza's own uses ----------------
def _codes(navigators, button, kind):
    """What the navigators of a kind (a part of their key: "gtn" TDS's and PMS50's GTN, "gns" the GNS) among a unit's
    send for a panel button of their map, joined, each at once (tapped()): "" where none takes it"""
    return " ".join(filter(None, (tapped(n.DEVICE[1][button]) for n in navigators
                                  if kind in n.KEY and button in n.DEVICE[1])))


def _tds_homes():
    """TDS's GTN 750's HOME, held as long as FMS1's MENU, and its GTN 650's, as long as FMS2's (bonanza_extra()): its
    key-down and key-up, as the panel's HOME sends them to it (gtn._bezel()); the 650's as TDS's unit 1 and unit 2
    alike, as the panel's (the Bonanza may load it as either)"""
    gtn750 = next(n for n in black_square_bonanza.UNIT1_NAVIGATORS if "-tds" in n.KEY).DEVICE[1]["HOME"]
    gtn650 = {step: " ".join(n.DEVICE[2]["HOME"][step] for n in black_square_bonanza.UNIT2_NAVIGATORS
                             if "-tds" in n.KEY) for step in ("press", "release")}
    return gtn750, gtn650


# the HSI's course (NAV 1's, the yellow arrow, as the panel's CRS sets it) to the heading, as HDG_SYNC sets the bug
_COURSE_SYNC = "(A:HEADING INDICATOR:1, degrees) near dnor (>K:VOR1_SET)"
# the oxygen flow valve (L:var_oxygenOn, 0 to 100): shut where open at all, else fully open
_OXYGEN = "(L:var_oxygenOn, Number) 0 > ! 100 * (>L:var_oxygenOn)"
# the two tip tank transfer pumps' switches, together: both off where either runs, else both on, so a hold after one
# was switched in the cockpit stops both
_TIP_TANKS = ("(L:TipTankTransferSwitch_L, Bool) (L:TipTankTransferSwitch_R, Bool) or ! sp0 "
              "l0 (>L:TipTankTransferSwitch_L) l0 (>L:TipTankTransferSwitch_R)")
# the fuel boost pump (L:var_FUEL_Switch_Pump_1: 0 off, 1 low, 2 high): one position on, from high round to off, as
# the project the Bonanza is flown with steps it
_FUEL_PUMP = "(L:var_FUEL_Switch_Pump_1, Number) 1 + 3 % (>L:var_FUEL_Switch_Pump_1)"
# prop heat, by the simulator's input event, as the project the Bonanza is flown with switches it
_PROP_HEAT = "1 (>B:DEICE_Propeller_1_Toggle)"
# the air conditioner and its blower (L:var_airConditioningBlowerSwitch 2, high, with it, else 0), together
_AIR_CONDITIONER = ("(L:var_AirConditionerSwitch, Bool) ! sp0 l0 (>L:var_AirConditionerSwitch) "
                    "l0 2 * (>L:var_airConditioningBlowerSwitch)")


# the Bonanza's holds of the bottom row (AP, HDG, NAV, APR, ALT, VS outside FMS1 and FMS2), which FMS1's keys in the
# same positions repeat (FMS1_HOLDS): the heading bug and the HSI's course to the heading, GPSS, the go-around
_AP_ROW_HOLDS = {
    "HDG": Plus(Panel(1, "HDG_SYNC"), Own("HSI course to the heading", _COURSE_SYNC)),
    "NAV": Panel(1, "GPSS"),
    "APR": Own("go-around (TOGA)", k("AUTO_THROTTLE_TO_GA")),
}
# FMS1's key in the position of each bottom-row key with a hold of _AP_ROW_HOLDS (FMS_KEYS[4:] are the blue legends over
# AP_ROW's keys: CDI over AP, OBS over HDG and so on). Not CDI (AP: its hold is BC there, AP has none), VNAV (ALT: the
# vertical speed calculator sends on press, as the panel's that worked) or PROC (VS: TERR, the MD41's OBS for the KLN
# 90B)
FMS1_HOLDS = {key: f"FMS1_{fms}" for key, fms in zip(AP_ROW, FMS_KEYS[4:], strict=True) if key in _AP_ROW_HOLDS}


def bonanza_extra():
    """{(IFR-1 button, use): source} over the panel's, for the Black Square Bonanza (EXTRA). FMS1's CLR and ENT are the
    EDM 800's STEP and LEAN FIND, its left and right buttons side by side: tapped, a short press, sent as the key is let
    go; held HOLD_MS, a long press, sent at once, as the panel's SHIFT, UP and SHIFT, DN hold them. TDS's GTN 750 takes
    neither key from outside (the GNS 530's, PMS50's and the KLN 90B's CLR and ENT give way, and MAP, CLR's amber).
    FMS1's VNAV is the vertical speed calculator (the panel's VNV, as the AP knob's push held), as the GNS 530's VNAV
    page is seldom used and TDS's GTN takes no VNAV key; it sends on press. FMS1's MENU also holds TDS's GTN 750's HOME
    down as long as it is held (a bezel use, entry()), and FMS2's its GTN 650's, as TDS's GTN takes no MENU key (its
    Menu is on the touchscreen) and names its HOME GPS_MENU_BUTTON: the GTN times the press itself, a tap its HOME page,
    2 s its long press, back to the map (its behaviour's SHORT_CLICK_CODE and LONG_CLICK_CODE, TDSGTNXI_750_HOME and
    TDSGTNXI_650_HOME); MENU's tap for the GNS, PMS50's GTN and the KLN 90B and FMS1's NRST hold (the MD41's APR ARM)
    stay as they are. The GTN volume keys are gone (seldom used): the volume is the outer ring's with ⇆ held. That ring
    is the GNS's map range, as the inner ring is, and the GTN's volume knob (TDS's and PMS50's), and in FMS1 the KLN
    90B's left outer knob: the panel's RANGE knob sends the COM volume beside each GTN's, which the GNS takes, so the
    outer ring sends each navigator's own: the Bonanza's GNS 530 and 430 keep their map range there, unlike the GNS
    profile's GNS, whose ring with ⇆ held is its COM volume (volume_knob()). ⇆ in HDG also sets the HSI's course (NAV
    1's, its yellow arrow) to the heading, as it sets the heading bug.

    APR held is the go-around (GA): the simulator's TOGA event, AUTO_THROTTLE_TO_GA, which the guide gives for the
    throttle's GA button (with TDS's GTN; Working Title's GNS has no go-around mode), in place of BC, the amber
    function of the panel's APR, as a back course is seldom flown and a missed approach often; BC goes on FMS1's CDI
    held, beside the navigation source. ⇆ held in HDG is the KFC 150's yaw damper (the panel's YD), and HDG held
    syncs the HSI's course with the heading bug, as ⇆ in HDG does. In FMS1, where the Bonanza is mostly flown, the
    keys in the positions of HDG, NAV and APR (OBS, MSG, FPL) hold the same (FMS1_HOLDS), their taps the navigators'
    keys as before.

    The cockpit's other functions go on keys of FMS2, none on a ⇆ that also modifies its ring, which has no hold
    (Autopilot.vs_hold). NAV held is the HSI's NAV 1 / RNAV switch (GPSS), as the panel's amber NAV; in FMS2, VNAV is
    the DME selector (the GNS 430 has no VNAV key), and held, ENT the KFC 150's self-test with the autopilot off (not
    MENU, whose hold of 2 s is the GTN 650's long HOME, which would run it), MSG the oxygen flow valve, FPL both tip
    tank transfer pumps, OBS prop heat, CDI the fuel boost pump and VNAV the air conditioner, from the guide's "Hardware
    Inputs & Outputs" and the project the Bonanza is flown with. Those keys then send their tap on release, their hold
    at once (HOLD_MS). The fuel selector stays the cockpit's: a tank is chosen seldom, and a held key should not choose
    one by mistake."""
    units = {1: ("GTN 750", unit_map(1), black_square_bonanza.UNIT1_NAVIGATORS),
             2: ("GTN 650", unit_map(2), black_square_bonanza.UNIT2_NAVIGATORS)}
    out = {}
    for ring, kln, way, volume in (("OI", "PAN_RIGHT", "CW", "UP"), ("OD", "PAN_LEFT", "CCW", "DN")):
        for mode, unit in (("FMS1", 1), ("FMS2", 2)):
            gtn, shift, navigators = units[unit]
            gns = f"GNS {('530', '430')[unit - 1]}"
            code = " ".join(filter(None, (_codes(navigators, f"{shift}RANGE_{way}", "gns"),
                                          _codes(navigators, f"{shift}PAN_{volume}", "gtn"))))
            if not code:
                raise ValueError(f"no navigator of unit {unit} takes {shift}RANGE_{way} or {shift}PAN_{volume}")
            own = Own(f"{gns} map range; {gtn} volume", code)
            out[f"Button_{mode}_{ring}", "held"] = Plus(Panel(1, kln), own) if unit == 1 else own
    gtn750_home, gtn650_home = _tds_homes()
    edm = {side: FAMILIES["black-square-bonanza"].DEVICE[1][buttonmap.shifted(way)]
           for side, way in (("L", "UP"), ("R", "DN"))}     # the EDM 800's buttons: a short press, a long one
    out.update({
        ("Button_COM1^_TOG", "key"): Plus(Panel(1, "HDG_SYNC"), Own("HSI course to the heading", _COURSE_SYNC)),
        ("Button_COM1^_TOG", "hold"): Panel(1, "YD"),
        ("Button_FMS1_CDI", "hold"): Panel(1, "BC"),
        # the bottom row's holds in FMS1 too, where the Bonanza is mostly flown, by position: OBS over HDG, MSG over
        # NAV, FPL over APR (FMS1_HOLDS)
        **{(f"Button_{button}", "hold"): source for key, source in _AP_ROW_HOLDS.items()
           for button in (f"AP_{key}", FMS1_HOLDS[key])},
        ("Button_FMS1_CLR", "key"): Own("EDM 800 STEP", edm["L"]["release"]),
        ("Button_FMS1_CLR", "hold"): Own("long press", edm["L"]["long"]),
        ("Button_FMS1_ENT", "key"): Own("EDM 800 LEAN FIND", edm["R"]["release"]),
        ("Button_FMS1_ENT", "hold"): Own("long press", edm["R"]["long"]),
        ("Button_FMS1_VNAV", "key"): Panel(1, "VNV"),
        ("Button_FMS1_MENU", "bezel"): Own("GTN 750 HOME (held 2 s: the map)", gtn750_home),
        ("Button_FMS2_VNAV", "key"): Panel(1, "LVL"),
        ("Button_FMS2_VNAV", "hold"): Own("air conditioner and blower on or off", _AIR_CONDITIONER),
        ("Button_FMS2_MENU", "bezel"): Own("GTN 650 HOME (held 2 s: the map)", gtn650_home),
        # the KFC 150's self-test (its TEST, the guide's counter), only with the autopilot off: a test in flight
        # would disturb the engaged autopilot
        ("Button_FMS2_ENT", "hold"): Own("KFC 150 self-test, autopilot off only", black_square_bonanza.SELF_TEST),
        ("Button_FMS2_MSG", "hold"): Own("oxygen on or off", _OXYGEN),
        ("Button_FMS2_FPL", "hold"): Own("tip tank pumps: both off if either runs, else both on", _TIP_TANKS),
        ("Button_FMS2_OBS", "hold"): Own("prop heat on or off", _PROP_HEAT),
        ("Button_FMS2_CDI", "hold"): Own("fuel boost pump: off → low → high → off", _FUEL_PUMP),
    })
    return out


# ---------------- the COWS DA40's and Carenado C182T's own uses ----------------
# the electric fuel pump, by the simulator's input event, as the projects these aircraft are flown with switch it
_ELECTRIC_PUMP = Own("electric fuel pump on or off", "(B:FUEL_PUMP_1) ! (>B:FUEL_PUMP_1_Set)")


def da40_extra():
    """{(IFR-1 button, use): source} over the panel's, for the COWS DA40 (EXTRA): keys held in FMS1 and FMS2 alike,
    which the G1000 NXi leaves free, so they work in either: CDI the electric fuel pump, as the project the DA40 is
    flown with sets it, FPL the NG's auxiliary fuel transfer pump (L:XFER_SWITCH, which the XLS ignores), as FPL held
    in FMS2 is the Bonanza's tip tank pumps, and OBS pitot heat (as ⇆ held in BARO, TOG_HOLDS), as OBS held in FMS2 is
    the Bonanza's prop heat. Those keys then send their tap on release, their hold at once (HOLD_MS). The fuel
    selector stays the cockpit's (bonanza_extra()); the DA40 has no oxygen, tip tanks or prop heat."""
    holds = {"CDI": _ELECTRIC_PUMP,
             "FPL": Own("NG fuel transfer pump on or off", flip("XFER_SWITCH")),
             "OBS": TOG_HOLDS["Button_COM2^_TOG"]}
    return {(f"Button_{fms}_{key}", "hold"): own for fms in ("FMS1", "FMS2") for key, own in holds.items()}


def c182t_extra():
    """{(IFR-1 button, use): source} over the panel's, for Carenado's C182T (EXTRA): CDI held in FMS1 and FMS2 alike,
    which the G1000 NXi leaves free, the electric fuel pump, as the project the C182T is flown with switches it and as
    in the DA40 (da40_extra()); CDI then sends its tap on release, its hold at once (HOLD_MS). VNAV, in FMS1 and FMS2
    alike, is the vertical speed calculator (the panel's VNV), as the AP knob's push held, as the KAP 140 has no
    VNAV, and held the MFD's Detail softkey (the panel's VNAV). Its tap goes on release: VNV's press alone, VS and the
    rate (both steps would not fit MobiFlight's message), as the AP HDG light's code sets the rate once more as VS
    engages a moment later (vnv.settle())."""
    vnv_key = Own("VNV, to waypoint: NXi VSR or works it out", FAMILIES["carenado-c182t"].DEVICE[1]["VNV"]["press"])
    return {**{(f"Button_{fms}_{key}", "hold"): source for fms in ("FMS1", "FMS2")
               for key, source in (("CDI", _ELECTRIC_PUMP), ("VNAV", Panel(1, "VNAV")))},
            **{(f"Button_{fms}_VNAV", "key"): vnv_key for fms in ("FMS1", "FMS2")}}
