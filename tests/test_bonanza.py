"""The Black Square Bonanza's own uses on the IFR-1: its cockpit functions in the slots that send nothing,
its EDM 800, its GTN keys held down, its FMS1 and FMS2 holds, its self test, BARO's steps of both altimeters and
its cheat sheet."""
import pytest

from mobiflight import ifr1
from mobiflight.families import FAMILIES
from mobiflight.families import black_square_bonanza as bksq
from mobiflight.ifr1 import extras
from tests.common import BONANZA_IFR1, OTHER_MODES, PROFILES, SIM_TIME, SPEEDS, events, press, said
from tests.rpn import run


def test_the_bonanzas_fms1_and_fms2_keys_send_no_tds_volume():
    # the GTN volume keys are gone, seldom used: the volume is the outer ring's with ⇆ held
    for mode in ("FMS1", "FMS2"):
        for key in ("MENU", "CLR", "ENT", "PROC"):
            for u in BONANZA_IFR1.USES[f"Button_{mode}_{key}"].values():
                assert "GPS_BUTTON" not in (u.entry or ""), (mode, key)
    assert "GPS_BUTTON2" in BONANZA_IFR1.USES["Button_FMS1_OI"]["held"].entry


def test_a_bonanza_unit_without_a_range_or_volume_is_refused(monkeypatch):
    # the outer ring with ⇆ held would send nothing for it, unseen
    monkeypatch.setattr(bksq, "UNIT1_NAVIGATORS", (bksq.kln90b(),))
    with pytest.raises(ValueError, match="no navigator of unit 1 takes RANGE_CW or PAN_UP"):
        extras.bonanza_extra()


def test_the_bonanzas_fms1_ent_says_the_edm_800():
    sheet = said("black-square-bonanza")
    assert sheet["ENT"][1:] == ["FMS1: tap: EDM 800 LEAN FIND; hold: EDM 800 long press",
                                "FMS2: tap: ENT; hold: KFC 150 self-test, autopilot off only", OTHER_MODES]


def test_the_bonanzas_cockpit_functions_take_the_slots_that_send_nothing_in_every_selection():
    used, family = BONANZA_IFR1.USES, FAMILIES["black-square-bonanza"]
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
    assert not BONANZA_IFR1.UNMAPPED
    assert used["Button_FMS2_MSG"]["hold"].entry == "(L:var_oxygenOn, Number) 0 > ! 100 * (>L:var_oxygenOn)"


def test_the_bonanzas_edm_800_takes_clr_and_ent_in_fms1_tapped_and_held():
    # STEP and LEAN FIND, on keys side by side as the EDM 800's buttons are: tapped, a short press as the key is let
    # go; held, a long press at once and nothing when let go. TDS's GTN 750 takes neither key; FMS2's CLR and ENT are
    # the GNS 430's (and PMS50's) again
    device, state = BONANZA_IFR1.DEVICE, {}
    for key, side in (("CLR", "L"), ("ENT", "R")):
        assert press(state, device[f"Button_FMS1_{key}"]) == []
        assert press(state, device[f"Button_FMS1_{key}"], "release") == [(f"H:bksq_JpiButton_1_{side}_Short", None)]
        assert press(state, device[f"Button_FMS1_{key}"]) == []
        assert press(state, device[f"Button_FMS1_{key}"], "hold") == [(f"H:bksq_JpiButton_1_{side}_Long", None)]
        assert press(state, device[f"Button_FMS1_{key}"], "release") == []
    assert "Button_FMS1_CLR" not in BONANZA_IFR1.UNMAPPED
    press(state, device["Button_FMS2_CLR"])
    assert press(state, device["Button_FMS2_CLR"], "release") == [
        ("H:AS430_CLR_Push", None), ("H:GTN650_2_BACK", None), ("H:GTN650_BACK", None)]
    press(state, device["Button_FMS2_ENT"])                         # a tap on release, as it has a hold (self-test)
    assert press(state, device["Button_FMS2_ENT"], "release") == [
        ("H:AS430_ENT_Push", None), ("H:GTN650_2_ENTER", None), ("H:GTN650_ENTER", None)]
    # FMS1's MENU keeps the KLN 90B's, GNS 530's and PMS50's MENU on a tap
    assert "KLN90B_ALT_Push" in device["Button_FMS1_MENU"]["release"]


def test_the_bonanzas_fms1_vnav_is_the_vertical_speed_calculator():
    # pressed, the rate and VS ENG (the KFC 150's VNV); let go, nothing: the rate set again stopped VNV working
    state = {"L:var_rnavDrivesHsi": 0, "L:var_RNAV_DME": 0, "L:TDSGTNXI_NextWaypointDistanceNM": 10,
             "AUTOPILOT ALTITUDE LOCK VAR:1": 5000, "INDICATED ALTITUDE": 8000, "GROUND VELOCITY": 120,
             "AUTOPILOT MASTER": 1, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0, **SPEEDS}
    entry = BONANZA_IFR1.DEVICE["Button_FMS1_VNAV"]
    rate = ("K:AP_VS_VAR_SET_ENGLISH", -600)                  # 3000 ft over 5 minutes
    assert isinstance(entry, str) and events(press(state, entry)) == [rate, ("H:kas297b_VsButton", None)]   # press


def test_the_bonanzas_holds_in_fms1_and_fms2_run_as_the_cockpit():
    device = BONANZA_IFR1.DEVICE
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
        assert press(state, entry, "release") == [("K:GPS_MENU_BUTTON", 4), *menu], button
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


def test_the_bonanzas_sheet_says_what_the_merged_keys_do():
    sheet = said("black-square-bonanza")
    assert [sheet[fms][0] for fms in ("FMS1", "FMS2")] == ["FMS1: primary: GNS 530, GTN 750 or KLN 90B",
                                                           "FMS2: secondary: GNS 430 or GTN 650"]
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
    assert ("FMS2 FPL: tap: FPL (GNS; PMS50 GTN: flight plan); hold: tip tank pumps: both off if either runs, else "
            "both on") in sheet["B_APR"]


def test_the_bonanzas_fms2_holds_run_its_tip_tanks_prop_heat_and_fuel_pump():
    device = BONANZA_IFR1.DEVICE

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


def test_the_bonanzas_self_test_runs_with_the_autopilot_off_only():
    code = BONANZA_IFR1.USES["Button_FMS2_ENT"]["hold"].entry
    assert run(code, {"AUTOPILOT MASTER": 0}) == [("L:var_AutopilotStartupCounter", 20)]
    assert run(code, {"AUTOPILOT MASTER": 1}) == []


def test_bonanza_baro_steps_and_restores_both_altimeters():
    device = PROFILES["black-square-bonanza"].DEVICE
    state = {"KOHLSMAN SETTING MB:1": 1000, "L:AvionicsPanel_Baro": 0, SIM_TIME: 50, "E:ABSOLUTE TIME": 1_000_050}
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


def test_the_bonanzas_yaw_damper_and_bc_holds():
    device, family = BONANZA_IFR1.DEVICE, FAMILIES["black-square-bonanza"]
    for button, want in (("Button_COM1^_TOG", "YD"), ("Button_FMS1_CDI", "BC")):
        state = {}
        press(state, device[button])
        assert press(state, device[button], "hold") == run(family.DEVICE[1][want]), button
        assert press(state, device[button], "release") == [], button             # nothing more when let go


def test_the_bonanzas_fms1_keys_hold_what_the_bottom_row_holds_in_their_position():
    # FMS1 is where the Bonanza is mostly flown: OBS, MSG and FPL, over HDG, NAV and APR, hold the same as those
    used, device = BONANZA_IFR1.USES, BONANZA_IFR1.DEVICE
    assert extras.FMS1_HOLDS == {"HDG": "FMS1_OBS", "NAV": "FMS1_MSG", "APR": "FMS1_FPL"}
    for ap, fms1 in extras.FMS1_HOLDS.items():
        assert used[f"Button_{fms1}"]["hold"].entry == used[f"Button_AP_{ap}"]["hold"].entry, fms1
        assert used[f"Button_{fms1}"]["key"].source == ifr1.Panel(1, fms1.removeprefix("FMS1_")), fms1   # taps kept
    state = {}
    press(state, device["Button_FMS1_FPL"])
    assert press(state, device["Button_FMS1_FPL"], "hold") == [("K:AUTO_THROTTLE_TO_GA", None)]
    assert press(state, device["Button_FMS1_FPL"], "release") == []
    assert "hold" not in PROFILES["gtn"].USES["Button_FMS1_FPL"] and "FMS1_VNAV" not in extras.FMS1_HOLDS.values()


def test_the_bonanzas_apr_held_is_the_go_around():
    entry = BONANZA_IFR1.DEVICE["Button_AP_APR"]
    state = {}
    press(state, entry)
    assert press(state, entry, "hold") == [("K:AUTO_THROTTLE_TO_GA", None)]
    press(state, entry)
    assert press(state, entry, "release") == [("K:AP_APR_HOLD", None)]
    assert PROFILES["gtn"].USES["Button_AP_APR"]["hold"].source == ifr1.Panel(1, "BC")     # elsewhere still BC


def test_the_course_follows_the_heading_round_north():
    code = BONANZA_IFR1.USES["Button_COM1^_TOG"]["key"].source.own.code
    for heading, course in ((359.6, 0), (0.4, 0), (90.5, 91), (180.2, 180)):
        assert run(code, {"HEADING INDICATOR:1": heading}) == [("K:VOR1_SET", course)], heading
