"""The IFR-1's held keys and changes of mode: a key's tap and hold, the holds of the modifier and of the
keys on the right in every mode, what a change of mode lets go of, and the errors of a profile the tables
do not fit."""
import dataclasses
import re

import pytest

from mobiflight import ifr1, mfproj
from mobiflight.families import FAMILIES, navigators, shared, vnv
from mobiflight.families.model import compose
from mobiflight.ifr1 import autopilots, codegen, export, hardware, layout, lights, panel_map, profile, settings, sources
from tests.common import (
    BONANZA_IFR1,
    DA40,
    EXTRA,
    FAMILY,
    FD,
    FLAGS,
    IN_ALT,
    PROFILES,
    SIM_TIME,
    SPEEDS,
    VS_ENGAGED,
    bezel_events,
    bezel_press,
    events,
    press,
    said,
)
from tests.rpn import run


@pytest.mark.parametrize("key", ["g1000", "g3x", "gns", "gtn"])
def test_holding_swap_without_dimmers_leaves_the_squawk_and_saved_code_alone(key):
    device = PROFILES[key].DEVICE
    for ring in hardware.KNOB:
        state = {f"L:{hardware.SQUAWK_DIGIT}": 2, "L:AvionicsPanel_Squawk": 4512}
        assert press(state, device["Button_XPDR_TOG"]) == []
        assert press(state, device[f"Button_XPDR_{ring}"]) == []
        assert press(state, device["Button_XPDR_TOG"], "release") == []
        assert state[f"L:{hardware.SQUAWK_DIGIT}"] == 2 and state["L:AvionicsPanel_Squawk"] == 4512


def test_a_bezel_key_goes_only_with_one_hold_or_none():
    gtn_key = sources.Use(None, {"press": "2 (>K:GPS_MENU_BUTTON)", "release": "4 (>K:GPS_MENU_BUTTON)"}, None)
    menu = sources.Use(None, "(>H:GTN750_MENU)", None)
    assert codegen.entry("Button_FMS1_MENU", {"key": menu, "bezel": gtn_key}).code == {     # no hold: the tap on press
        "press": "1 (>L:AvPanelIFR1_FMS1_MENU) 2 (>K:GPS_MENU_BUTTON) (>H:GTN750_MENU)",
        "release": "(L:AvPanelIFR1_FMS1_MENU, Number) if{ 4 (>K:GPS_MENU_BUTTON) } 0 (>L:AvPanelIFR1_FMS1_MENU)"}
    two_steps = sources.Use(ifr1.Panel(1, "VNV"), {"press": "(>K:AP_VS_ON)", "release": "(>K:AP_VS_VAR_SET_ENGLISH)"},
                         None)
    with pytest.raises(ValueError, match="bezel"):
        codegen.entry("Button_FMS1_MENU", {"key": menu, "hold": two_steps, "bezel": gtn_key})   # a hold of two steps
    hold = sources.Use(None, "(>H:KLN90B_ApprArm_Push)", None)
    talk = sources.Use(None, "(>K:PILOT_TRANSMITTER_SET)", None)
    with pytest.raises(ValueError, match="bezel"):
        codegen.entry("Button_FMS1_MENU", {"key": menu, "hold": hold, "long_hold": talk, "bezel": gtn_key})  # longer
    assert codegen.entry("Button_FMS1_MENU", {"key": menu, "hold": hold, "bezel": gtn_key}).code["press"].endswith(
        "2 (>K:GPS_MENU_BUTTON)")                                                    # one hold: the key-down
    for button in ("Button_FMS1_TOG", "Button_FMS1_OI"):                            # not on ⇆ or a ring
        with pytest.raises(ValueError, match="bezel"):
            codegen.entry(button, {"tap": menu, "turn": menu, "bezel": gtn_key})


@FAMILY
def test_only_vnv_holds_in_two_steps(key):
    # _with_hold() keeps two steps (the press at the hold, the release as the key is let go) for VNV's hold alone,
    # told by its source: every other hold of a press and a release is a KAP 140 key (shared.kap140_key()), which
    # goes out at once, as hold_codes() taps it. A new hold of two steps fails here rather than go out at once unseen.
    p = PROFILES[key]
    for button, used in p.USES.items():
        hold = used.get("hold")
        if hold is None or not isinstance(hold.entry, dict):
            continue
        if hold.source == ifr1.Panel(1, "VNV"):
            assert "AP_VS_VAR_SET_ENGLISH" in p.DEVICE[button]["long"], button
            continue
        assert re.fullmatch(r"\(>H:KAP140_[A-Z]+_RELEASE\)", hold.entry["release"]), (button, hold.source)
        assert ifr1.tapped(hold.entry) in p.DEVICE[button]["hold"], button          # at once


@FAMILY
def test_holding_nav_crs_and_baro_toggles_their_audio_and_pitot_heat_and_a_tap_does_what_it_did(key):
    # ⇆ held in NAV1, NAV2, CRS1, CRS2 and BARO, where it sent nothing before: a hold sends the simulator's event, a
    # tap what ⇆ sent before, on its release
    device, family = PROFILES[key].DEVICE, FAMILIES[key]
    holds = {"NAV1_TOG": "K:RADIO_VOR1_IDENT_TOGGLE", "NAV2_TOG": "K:RADIO_VOR2_IDENT_TOGGLE",
             "NAV1^_TOG": "K:MARKER_SOUND_TOGGLE", "NAV2^_TOG": "K:RADIO_DME1_IDENT_TOGGLE",
             "COM2^_TOG": "K:PITOT_HEAT_TOGGLE"}
    taps = {"NAV1_TOG": family.DEVICE[1]["NAV_SWAP"], "NAV2_TOG": family.DEVICE[2]["NAV_SWAP"],
            "NAV1^_TOG": family.DEVICE[1]["CRS_CTR"], "NAV2^_TOG": panel_map.NAV2_COURSE["TOG"].code,
            "COM2^_TOG": EXTRA[key]["Button_COM2^_TOG", "key"].code if ("Button_COM2^_TOG", "key") in EXTRA[key]
            else family.DEVICE[1]["BARO_STD"]}
    for button, event in holds.items():
        entry = device[f"Button_{button}"]
        down = f"L:AvPanelIFR1_{button.replace('^', '_Shifted')}"
        assert entry["press"] == f"1 (>{down})", button
        assert f"(>{event})" in entry["hold"] and ifr1.tapped(taps[button]) in entry["release"], button
        assert f"0 (>{down})" in device["Button_UNSHIFT_SW"], button   # let go on a change of mode or leaving shift


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
@pytest.mark.parametrize("key", ["cows-da40", "carenado-c182t"])
def test_the_da40_and_c182t_hold_cdi_for_the_electric_fuel_pump(key, fms):
    device, family = PROFILES[key].DEVICE, FAMILIES[key]
    for now in (0, 1):
        state = {"B:FUEL_PUMP_1": now}
        press(state, device[f"Button_{fms}_CDI"])
        assert press(state, device[f"Button_{fms}_CDI"], "hold") == [("B:FUEL_PUMP_1_Set", not now)]
    # FMS1 the PFD, the panel's unit 2; FMS2 the MFD, its unit 1
    unit, down = PROFILES[key].UNITS[fms == "FMS2"], f"L:AvPanelIFR1_{fms}_CDI"
    assert device[f"Button_{fms}_CDI"]["release"] == f"({down}, Bool) if{{ {family.DEVICE[unit]['CDI']} }} 0 (>{down})"


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
def test_the_da40_holds_fpl_for_the_ngs_fuel_transfer_pump_and_obs_for_pitot_heat(fms):
    device = PROFILES["cows-da40"].DEVICE
    for now in (0, 1):
        state = {"L:XFER_SWITCH": now}
        press(state, device[f"Button_{fms}_FPL"])
        assert press(state, device[f"Button_{fms}_FPL"], "hold") == [("L:XFER_SWITCH", not now)]
    state = {}
    press(state, device[f"Button_{fms}_OBS"])
    assert press(state, device[f"Button_{fms}_OBS"], "hold") == [("K:PITOT_HEAT_TOGGLE", 1)]
    state = {}
    press(state, device[f"Button_{fms}_OBS"])
    assert press(state, device[f"Button_{fms}_OBS"], "release") == [("K:GPS_OBS", None)]    # a tap: the GPS's OBS
    state = {}
    press(state, device[f"Button_{fms}_FPL"])                      # a tap: the unit's own FPL, the PFD's in FMS1
    display = "PFD" if fms == "FMS1" else "MFD"
    assert press(state, device[f"Button_{fms}_FPL"], "release") == [(f"H:AS1000_{display}_FPL_Push", None)]
    assert f"{fms} FPL: tap: FPL; hold: NG fuel transfer pump on or off" in said("cows-da40")["B_APR"]
    assert (f"{fms} OBS: tap: GPS OBS mode (in SUSP use the PFD's SUSP softkey instead); hold: pitot heat on or off"
            in said("cows-da40")["B_HDG"])


def test_the_c182ts_own_uses_are_cdi_held_and_vnav():
    assert set(EXTRA["carenado-c182t"]) == {(f"Button_{fms}_{key}", use) for fms in ("FMS1", "FMS2")
                                            for key, use in (("CDI", "hold"), ("VNAV", "hold"), ("VNAV", "key"))}


@FAMILY
def test_the_button_for_a_change_of_mode_lets_go_of_every_held_key_of_the_profile_and_fits(key):
    # Button_UNSHIFT_SW clears every modifier and the flag of every key with a hold the profile has, whatever set it,
    # puts the squawk entry back at digit 1, and lets go of a GTN key no other mode shares (the knob push): it sends
    # its key-up; it writes no other variable, and goes out in items that each fit MobiFlight's message. A GTN key a
    # key with a hold holds down (its _Bezel flag) stays down until the key is let go, in whatever mode
    p = PROFILES[key]
    device, clear = p.DEVICE, p.DEVICE["Button_UNSHIFT_SW"]
    assert all(len(c.encode()) < export.MESSAGE for c in ifr1.pieces(clear))
    held = {button for button, entry in device.items() if isinstance(entry, dict) and "hold" in entry}
    modifiers = {f"Button_{m}_TOG" for m in ifr1.MODIFIED if f"Button_{m}_TOG" in device}
    let_go = {f"L:{hardware.SQUAWK_DIGIT}"}
    for button in sorted(held | modifiers):
        state = {}
        press(state, device[button])
        down = {name for name, value in state.items() if name.startswith("L:AvPanelIFR1_") and value}
        assert down, button                                             # its press marks it down
        press(state, clear)
        assert not any(state[name] for name in down if not name.endswith("_Bezel")), button
        if bezel := p.USES[button].get("bezel"):
            assert press(state, device[button], "release") == run(bezel.entry["release"]), button
        let_go |= down
    state = {f"L:{hardware.SQUAWK_DIGIT}": 2}
    press(state, clear)
    assert state[f"L:{hardware.SQUAWK_DIGIT}"] == 0
    for button in sorted(set(device) - held):                         # a GTN key held down as long as the key
        entry = p.USES.get(button, {}).get("key", sources.Use(None, None, None)).entry
        if not (isinstance(entry, dict) and "release" in entry):
            continue
        if codegen.shared_key(button):                        # let go of where the other unit has no such key
            let_go.add(f"L:{codegen.key_down(button)}")
            continue
        state = {}
        press(state, device[button])
        let_go |= {name for name, value in state.items() if value}
        assert press(state, clear) == run(entry["release"]), button   # its key-up, once
        assert press(state, clear) == [], button
    written = {f"L:{name}" for name in re.findall(r"\(>L:(\w+)\)", clear)}
    assert written <= let_go, sorted(written - let_go)


def test_a_change_of_mode_lets_go_of_every_modifier():
    for name in ifr1.MODIFIED:
        state = {}
        press(state, DA40[f"Button_{name}_TOG"])
        assert state[f"L:AvPanelIFR1_{name}"] == 1
        press(state, DA40["Button_UNSHIFT_SW"])
        assert state[f"L:AvPanelIFR1_{name}"] == 0


@pytest.mark.parametrize("pressed", ["FMS1", "FMS2", "AP", "XPDR"])
@pytest.mark.parametrize("released", ["FMS1", "FMS2", "AP", "XPDR"])
@pytest.mark.parametrize("event", ["release", "long"])
def test_a_modifier_let_go_after_a_change_of_mode_sends_nothing(pressed, released, event):
    # MobiFlight delivers the release to the mode the user changed to, after Button_UNSHIFT_SW
    state = {"TRANSPONDER CODE:1": 7000}
    press(state, DA40[f"Button_{pressed}_TOG"])
    press(state, DA40["Button_UNSHIFT_SW"])
    assert press(state, DA40[f"Button_{released}_TOG"], event) == []


@pytest.mark.parametrize("button", ["AP_APR", "AP_ALT", "AP_CRSR", "COM1_TOG", "COM2_TOG", "FMS1_CLR", "FMS2_PROC"])
def test_a_key_with_a_hold_let_go_or_held_after_a_change_of_mode_sends_nothing(button):
    entry = DA40[f"Button_{button}"]
    for event in ("release", "long", "hold"):
        if event not in entry:
            continue
        state = {**VS_ENGAGED, "COM RECEIVE EX1:1": 0, "COM RECEIVE EX1:2": 0, "COM TRANSMIT:1": 0,
                 "COM TRANSMIT:2": 0}
        push = f"L:{autopilots.AP_WINDOW}"                   # the AP knob toggles the window
        press(state, entry)
        press(state, DA40["Button_UNSHIFT_SW"])
        assert not (press(state, entry, event) or state.pop(push, 0)), event
        press(state, entry)                                              # pressed and let go in one mode: it sends
        assert press(state, entry, event) or state.pop(push, 0), event


@FAMILY
def test_a_key_held_sends_its_hold_at_once_and_nothing_when_let_go(key):
    # every key with a hold but ⇆ of COM1 and COM2: onHold, then nothing on the release that follows
    p = PROFILES[key]
    for button, entry in p.DEVICE.items():
        if not isinstance(entry, dict) or "hold" not in entry or button in p.HOLD_DELAYS:
            continue
        if button == "Button_AP_CRSR" and isinstance(p.USES[button]["hold"].entry, dict):
            continue
        state, down = {}, f"L:{codegen.key_down(button)}"
        press(state, entry)
        press(state, entry, "hold", default=1)
        let_go = bezel_events(PROFILES[key], button)[1:]          # a GTN key held down with it: its key-up alone
        assert state[down] == 0
        for release in ("release", "long"):
            assert press(dict(state), entry, release, default=1) == let_go, button


@pytest.mark.parametrize("com", [1, 2])
def test_com_tap_and_two_holds_send_only_one_action(com):
    device = PROFILES["black-square-bonanza"].DEVICE
    entry = device[f"Button_COM{com}_TOG"]
    state = {f"COM RECEIVE EX1:{com}": 1, f"COM TRANSMIT:{com}": 0}
    assert press(state, entry) == []
    assert press(state, entry, "release") == [(f"K:COM{com}_RADIO_SWAP", None)]
    assert press(state, entry) == []
    assert press(state, entry, "long") == [(f"K:COM{com}_RECEIVE_SELECT", 0)]
    assert press(state, entry) == []
    assert press(state, entry, "hold") == [
        ("K:PILOT_TRANSMITTER_SET", com - 1),
        ("K:COPILOT_TRANSMITTER_SET", com - 1),
        (f"K:COM{com}_RECEIVE_SELECT", 1),
        ("L:var_PilotTransmitSelector", com - 1),
    ]
    assert press(state, entry, "long") == []
    press(state, entry)
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, entry, "hold") == []
    assert press(state, entry, "long") == []


@FAMILY
def test_com_release_dispatch_at_both_thresholds_with_or_without_the_timer(key):
    p = PROFILES[key]
    items = ifr1.project(p)["ConfigFiles"][0]["ConfigItems"]
    for name in ("Button_COM1_TOG", "Button_COM2_TOG"):
        bindings = [i["button"] for i in items if i["Device"]["Name"] == name]
        assert len(bindings) == 2
        for ms, want in ((699, "release"), (700, "long"), (1999, "long"), (2000, "hold"), (2001, "hold")):
            for timer in (False, True):
                state, sent = {}, []
                for phase in ("onPress", "onHold", "onRelease"):
                    for binding in bindings:
                        if phase == "onHold" and (not timer or ms < binding["HoldDelay"]):
                            continue
                        action = ("onLongRelease" if phase == "onRelease" and "onLongRelease" in binding and
                                  ms > binding["LongReleaseDelay"] else phase)
                        if action in binding:
                            sent += press(state, binding[action]["Command"], default=0)
                expected = {}
                press(expected, p.DEVICE[name])
                assert sent == press(expected, p.DEVICE[name], want, default=0), (name, ms, timer)


@pytest.mark.parametrize("com", [1, 2])
def test_the_longer_com_hold_sends_nothing_once_shifted(com):
    # the knob push into HDG or BARO with ⇆ still down: MobiFlight sends Button_SHIFT_SW, and its hold to the COM
    # button all the same; the release reaches the shifted ⇆
    device = PROFILES["cows-da40"].DEVICE
    state = {}
    press(state, device[f"Button_COM{com}_TOG"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device[f"Button_COM{com}_TOG"], "hold") == []


@FAMILY
def test_entering_shift_lets_go_of_the_toggle_of_the_modes_with_a_shift_only(key):
    p = PROFILES[key]
    shift, unshift = p.DEVICE["Button_SHIFT_SW"], p.DEVICE["Button_UNSHIFT_SW"]
    flags = re.findall(r"\(>L:(\w+)\)", shift)
    assert set(flags) < set(re.findall(r"\(>L:(\w+)\)", unshift))   # each also let go of on a change of mode
    assert "AvPanelIFR1_COM1_TOG" in flags and "AvPanelIFR1_COM2_TOG" in flags
    for flag in flags:                  # a key of a mode with a shift, not of its shifted mode (BARO's, CRS2's)
        name = flag.removeprefix("AvPanelIFR1_")
        assert "_Shifted" not in name and name.split("_")[0] in ifr1.SHIFTED, flag


def test_entering_shift_lets_go_of_xpdrs_modifier():
    # ⇆ pressed in XPDR, the knob pushed (SHIFT_SW), ⇆ let go in MODE: XPDR's rings no longer dim, and MODE's ⇆
    # sends nothing it did not go down on
    device = DA40
    state = {"TRANSPONDER CODE:1": 7000, "TRANSPONDER STATE:1": 4}
    press(state, device["Button_XPDR_TOG"])
    assert state[f"L:{hardware.state_var('XPDR')}"] == 1
    press(state, device["Button_SHIFT_SW"])
    assert state[f"L:{hardware.state_var('XPDR')}"] == 0
    for event in ("release", "long"):
        assert press(dict(state), device["Button_XPDR^_TOG"], event) == []
    assert press(state, device["Button_XPDR_TOG"], "release") == []


@FAMILY
def test_a_held_key_sends_its_amber_function_and_ap_and_nav_send_on_press(key):
    family, p = FAMILIES[key], PROFILES[key]
    held = {"Button_AP_APR": (1, "BC"), "Button_AP_ALT": (1, "ARM"), "Button_COM1_TOG": (1, "COM1"),
            "Button_COM2_TOG": (1, "COM2")}
    for mode, unit in zip(("FMS1", "FMS2"), p.UNITS, strict=True):
        held.update({f"Button_{mode}_CLR": (unit, "MAP"), f"Button_{mode}_MENU": (unit, "NRST"),
                     f"Button_{mode}_PROC": (unit, "TERR")})
    for button, (device, amber) in held.items():
        if (button, "hold") in EXTRA[key] or (button, "bezel") in EXTRA[key]:
            continue                # a hold or a GTN key of the profile's own (test_the_bonanza_..., test_bonanza_...)
        entry, plain = p.DEVICE.get(button), p.USES[button]["key"].entry
        if amber in family.DEVICE[device] and family.DEVICE[device][amber] != plain:
            # the tap on the release only, once the key went down in this mode (a press of its own)
            down = f"AvPanelIFR1_{button.removeprefix('Button_')}"
            hold = entry["long"] if button in p.HOLD_DELAYS else entry["hold"]     # ⇆ of COM1 and COM2 when let go
            assert entry["press"] == f"1 (>L:{down}){bezel_press(p, button)}", button
            assert ifr1.tapped(family.DEVICE[device][amber]) in hold, button
            if plain is not None:
                assert ifr1.tapped(plain) in entry["release"], button
            # the hold where the key went down on this button, as keys on the right of other modes share FMS1's and
            # FMS2's variable (codegen.key_mark()); a release wherever
            assert hold.startswith(f"{codegen.went_down(button)} if{{"), button
            assert hold.endswith((f" }} 0 (>L:{down})", f" 0 (>L:{down}) }}")), button      # let go, if its own
            assert entry["release"].startswith(f"{codegen.is_down(button)} if{{"), button
            bezel = p.USES[button].get("bezel")
            up = f" (L:{down}_Bezel, Bool) if{{ {bezel.entry['release']} }} 0 (>L:{down}_Bezel)" if bezel else ""
            assert entry["release"].endswith(f" }} 0 (>L:{down}){up}"), button
        elif isinstance(plain, dict):          # a GTN key held as long as the key (TDS's HOME): its own flag
            assert entry["press"].endswith(plain["press"]) and plain["release"] in entry["release"], button
        else:
            assert entry == plain, button
    for button in ("Button_AP_AP", "Button_AP_NAV", "Button_AP_HDG"):         # but where it has a hold (VS, GPSS)
        if "hold" not in p.USES[button]:
            panel = family.DEVICE[1][button.rsplit("_", 1)[1]]
            if isinstance(panel, dict):     # a KAP 140 key: let go where it went down (codegen._plain_key())
                assert p.DEVICE[button]["press"].endswith(panel["press"]), button
                down = f"AvPanelIFR1_{button.removeprefix('Button_')}"
                assert p.DEVICE[button]["release"] == (
                    f"{codegen.is_down(button)} if{{ {panel['release']} }} 0 (>L:{down})"), button
            else:
                assert p.DEVICE[button] == panel, button
    assert "hold" not in p.USES["Button_AP_AP"]                           # disengaging cannot wait for the release


@pytest.mark.parametrize(("key", "button"), [("g1000", "NAV1_TOG"), ("gns", "NAV2^_TOG"), ("cows-da40", "FMS2_CDI"),
                                             ("black-square-bonanza", "FMS2_ENT")])
def test_a_hold_key_let_go_after_a_change_of_mode_sends_nothing(key, button):
    device = PROFILES[key].DEVICE
    for event in ("release", "hold"):
        state = {}
        press(state, device[f"Button_{button}"])
        press(state, device["Button_UNSHIFT_SW"])                  # the mode changed with the key held
        assert press(state, device[f"Button_{button}"], event) == [], (button, event)
        state = {"AUTOPILOT MASTER": 0}                            # the Bonanza's self-test: the autopilot off
        press(state, device[f"Button_{button}"])                   # pressed and let go in one mode: it sends
        assert press(state, device[f"Button_{button}"], event, default=1), (button, event)


RIGHT = [b for b in hardware.BUTTONS if ifr1.like(b)]                 # the keys on the right outside FMS1 and FMS2


@FAMILY
def test_the_keys_on_the_right_do_in_every_other_mode_what_they_do_in_fms1_or_fms2(key):
    # MobiFlight 11.3.1.5's 44 buttons, the last ones: COM2, NAV2 and their shifted modes FMS2's, the rest FMS1's,
    # down to the entry and its reason, so the card and the cheat sheet can say it in one line
    assert len(RIGHT) == 44 and hardware.BUTTONS[-44:] == tuple(RIGHT)
    p = PROFILES[key]
    marks = {}
    for button in RIGHT:
        name = ifr1.mode(button).rstrip("^")
        fms = ifr1.like(button)
        assert fms == f"Button_{'FMS2' if name in ('COM2', 'NAV2') else 'FMS1'}_{button.rsplit('_', 1)[1]}"
        assert p.USES[button] == p.USES[fms] and p.UNMAPPED.get(button) == p.UNMAPPED.get(fms), button
        entry, theirs = p.DEVICE.get(button), p.DEVICE.get(fms)
        if isinstance(entry, dict) and "hold" in entry:
            # the same, but the number its press sets in the variable they share, which its hold tests
            mark, down = codegen.key_mark(button), codegen.key_down(button)
            assert codegen.key_mark(fms) == 1 and mark > 1 and down == codegen.key_down(fms)
            bezel = bezel_press(p, fms)                       # a GTN key held down: the same key, the same unit
            assert entry["press"] == f"{mark} (>L:{down}){bezel}" and theirs["press"] == f"1 (>L:{down}){bezel}"
            assert entry["release"] == theirs["release"]
            test = codegen.is_down(fms)
            assert entry["hold"] == theirs["hold"].replace(f"{test} 1 ==", f"{test} {mark} ==")
            marks.setdefault(fms, set()).add(mark)
        else:
            assert entry == theirs, button
    assert all(len(m) == len([b for b in RIGHT if ifr1.like(b) == fms]) for fms, m in marks.items())   # one each
    assert not any(ifr1.like(f"Button_{m}_{k}") for m in ("FMS1", "FMS2") for k in ifr1.FMS_KEYS)
    assert not ifr1.like("Button_COM1_OI") and not ifr1.like("Button_AP_VS") and not ifr1.like("Button_SHIFT_SW")


def test_a_key_on_the_right_held_through_a_change_of_mode_sends_nothing():
    # the Bonanza's CLR in COM1 is FMS1's, the EDM 800's STEP with a long press: let go or held on after a change of
    # mode, in the new mode or the old, it sends nothing, as clear() lets go of FMS1's CLR, whose flag it shares
    device = BONANZA_IFR1.DEVICE
    tap = run(BONANZA_IFR1.USES["Button_FMS1_CLR"]["key"].entry)
    for there in ("Button_NAV1_CLR", "Button_FMS1_CLR"):        # MobiFlight's release goes to the new mode's button
        state = {}
        press(state, device["Button_COM1_CLR"])
        press(state, device["Button_UNSHIFT_SW"])
        assert press(state, device[there], "release") == [], there
    state = {}                                                     # its hold goes to its own button
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_COM1_CLR"], "hold") == []
    state = {}                                                     # and without a change of mode, its tap
    press(state, device["Button_COM1_CLR"])
    assert press(state, device["Button_COM1_CLR"], "release") == tap


def test_a_key_on_the_right_held_through_entering_shift_sends_its_tap_or_hold():
    # the knob push into HDG lets go of ⇆ alone: CLR held in COM1 is FMS1's in HDG too, so its release there sends its
    # tap, and its hold, which MobiFlight sends to COM1's button, its long press
    device = BONANZA_IFR1.DEVICE
    tap = run(BONANZA_IFR1.USES["Button_FMS1_CLR"]["key"].entry)
    long = run(BONANZA_IFR1.USES["Button_FMS1_CLR"]["hold"].entry)
    state = {}
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1^_CLR"], "release") == tap
    state = {}
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1_CLR"], "hold") == long
    assert press(state, device["Button_COM1^_CLR"], "release") == []      # nothing more after the hold
    press(state, device["Button_COM1_CLR"])
    press(state, device["Button_SHIFT_SW"])
    assert press(state, device["Button_COM1^_CLR"], "long") == long       # long release before the timer
    assert press(state, device["Button_COM1_CLR"], "hold") == []


def test_a_late_hold_of_a_key_let_go_in_another_mode_takes_no_new_press():
    # MobiFlight fires COM1's hold 0.7 s after the press even though the release went to NAV1's button: CLR pressed
    # again in NAV1 by then sends NAV1's tap, not COM1's long press; NAV1's own hold still sends its long press
    device = BONANZA_IFR1.DEVICE
    tap = run(BONANZA_IFR1.USES["Button_FMS1_CLR"]["key"].entry)
    long = run(BONANZA_IFR1.USES["Button_FMS1_CLR"]["hold"].entry)
    for first, second in (("Button_COM1_CLR", "Button_NAV1_CLR"), ("Button_FMS1_CLR", "Button_COM1_CLR"),
                          ("Button_COM1_CLR", "Button_FMS1_CLR")):
        state = {}
        press(state, device[first])
        press(state, device["Button_UNSHIFT_SW"])
        assert press(state, device[second], "release") == []
        press(state, device[second])
        assert press(state, device[first], "hold") == [], (first, second)
        assert press(state, device[second], "release") == tap, (first, second)
        press(state, device[second])
        assert press(state, device[second], "hold") == long, (first, second)


def test_a_gtn_key_on_the_right_sends_its_key_up_where_its_unit_went_down():
    # TDS's GTN 750's D→ pressed in COM1 is FMS1's: its key-up comes from FMS1's D→ after a change of mode, as the
    # same unit's, and from FMS2's as unit 1's key-up, once
    p = PROFILES["gtn"]
    device = p.DEVICE
    assert codegen.key_down("Button_COM1_DCT") == codegen.key_down("Button_FMS1_DCT")
    assert codegen.key_down("Button_COM2_DCT") == codegen.key_down("Button_FMS2_DCT") != \
        codegen.key_down("Button_FMS1_DCT")
    state = {}
    down = press(state, device["Button_COM1_DCT"])
    press(state, device["Button_UNSHIFT_SW"])
    up = run(p.USES["Button_FMS1_DCT"]["key"].entry["release"])
    assert down and press(state, device["Button_FMS2_DCT"], "release") == up
    assert press(state, device["Button_FMS1_DCT"], "release") == []
    press(state, device["Button_COM1_DCT"])
    press(state, device["Button_UNSHIFT_SW"])
    assert press(state, device["Button_FMS1_DCT"], "release") == up


@pytest.mark.parametrize("fms", ["FMS1", "FMS2"])
def test_the_c182ts_vnav_tapped_is_vnv_and_held_the_mfds_detail(fms):
    # VNAV tapped: VNV's press on release, VS and the rate (settle() sets the rate once more as VS engages a moment
    # later); held, the MFD's Detail softkey alone, and nothing as it is let go
    entry = PROFILES["carenado-c182t"].DEVICE[f"Button_{fms}_VNAV"]
    sim = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
           "GPS WP DISTANCE": 20, "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1,
           **SPEEDS}
    state = {**sim, SIM_TIME: 1000}
    assert press(state, entry) == []
    tap = events(press(state, entry, "release"))
    assert ("K:AP_PANEL_VS_ON", 0) in tap and tap[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)       # 4000 ft, 10 min
    # the KAP 140 enters VS a moment later at the present rate: the AP HDG light's code sets VNV's once more
    vs = {**state, SIM_TIME: 1001.5, "AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT VERTICAL HOLD VAR:1": 0, FD: 0,
          f"L:{vnv.VNV_SETTLED}": 0}                                       # a press it has not looked at
    sent = run(f"{PROFILES['carenado-c182t'].LEDS[lights.SETTLE]} (>L:Out)", dict.fromkeys(FLAGS, 0) | vs)
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in sent
    state = dict(sim)
    press(state, entry)
    detail = [("H:AS1000_MFD_SOFTKEYS_10", None)]
    assert press(state, entry, "hold") == detail
    assert press(state, entry, "long") == []
    press(state, entry)
    assert press(state, entry, "long") == detail      # release beat the timer
    assert press(state, entry, "hold") == []


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_a_kap_release_cannot_restart_a_refused_expired_or_cancelled_hold(key):
    p = PROFILES[key]
    push = p.DEVICE["Button_AP_CRSR"]
    sim = {**SPEEDS, **VS_ENGAGED, "INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000,
           "GROUND VELOCITY": 120, "GPS WP DISTANCE": 20, "L:TDSGTNXI_NextWaypointDistanceNM": 0,
           "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT VERTICAL HOLD VAR:1": -400}
    started = dict(sim)
    press(started, push)
    late_timer = dict(started)
    assert events(press(late_timer, push, "long", default=0)) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert press(late_timer, push, "hold") == []

    refused = {**started, "GPS WP DISTANCE": 0}
    assert press(refused, push, "hold") == []
    refused["GPS WP DISTANCE"] = 20
    assert press(refused, push, "long", default=0) == []
    press(started, push, "hold")
    deadline = f"L:{vnv.VNV_NEXT}"
    for changes in ({SIM_TIME: 999}, {SIM_TIME: 1001}, {SIM_TIME: 1005}, {deadline: 1031}, {f"L:{vnv.VNV_ACTIVE}": 0},
                    {"AUTOPILOT MASTER": 0}, {"AUTOPILOT ALTITUDE LOCK VAR:1": 12000},
                    {"GPS WP DISTANCE": 10}, {"AIRSPEED INDICATED": 195}):
        assert press({**started, **changes}, push, "long") == []
    settled = {**started, SIM_TIME: 1001.1, f"L:{vnv.VNV_SETTLED}": 0}
    press(settled, vnv.settle())
    settled.update({SIM_TIME: 1004.5, "AUTOPILOT VERTICAL HOLD VAR:1": -700})
    assert press(settled, push, "long") == []
    stopped = {**started, SIM_TIME: 1006, "AUTOPILOT VERTICAL HOLD VAR:1": -700}
    press(stopped, p.LEDS["AP VS"] + " (>L:Shown)", default=0)
    assert stopped[f"L:{vnv.VNV_ACTIVE}"] == 0
    assert press(stopped, push, "long") == []
    started[SIM_TIME] += 0.5
    assert events(press(started, push, "long")) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert started[deadline] == 1030


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_a_kap_release_that_beats_the_timer_starts_vnv_from_alt_hold_as_the_hold_does(key):
    # let go after HOLD_MS but before MobiFlight's next look at its holds: VS entered ahead of the rate, and all VNV
    # keeps to follow it, as the hold leaves them
    push = PROFILES[key].DEVICE["Button_AP_CRSR"]
    state = {**SPEEDS, **VS_ENGAGED, **IN_ALT, "INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000,
             "GROUND VELOCITY": 120, "GPS WP DISTANCE": 20, "L:TDSGTNXI_NextWaypointDistanceNM": 0,
             "L:WTAP_VNAV_Required_VS": 0}
    press(state, push)
    held, let_go = (press(dict(state), push, event, default=0) for event in ("hold", "long"))
    assert let_go[0] == held[0] == ("K:AP_PANEL_VS_ON", 0)
    assert dict(let_go) == dict(held) and dict(held)["K:AP_VS_VAR_SET_ENGLISH"] == -400


def test_a_detent_after_the_ap_pushs_hold_lets_go_of_its_second_step():
    # the KAP 140's VNV held, then a ring turned with the push still down: the ring lets go of the push, its second
    # rate too, so its release sends nothing
    entry, ring = PROFILES["carenado-c182t"].DEVICE["Button_AP_CRSR"], PROFILES["carenado-c182t"].DEVICE["Button_AP_II"]
    state = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
             "GPS WP DISTANCE": 20, "L:WTAP_VNAV_Required_VS": 0, "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1,
             **SPEEDS}
    press(state, entry)
    assert events(press(state, entry, "hold"))[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)
    assert state[f"L:{codegen.key_down('Button_AP_CRSR')}"] == state[SIM_TIME] + vnv.VNV_INTERVAL
    state.update({**VS_ENGAGED, **IN_ALT})
    press(state, ring)
    assert state[f"L:{codegen.key_down('Button_AP_CRSR')}"] == 0
    assert press(state, entry, "long") == [] and state.get(f"L:{autopilots.AP_WINDOW}", 0) == 0


def test_a_longer_hold_takes_the_place_of_a_hold_that_sends_nothing():
    # ⇆ of COM1 or COM2 in a profile that leaves the radio's audio unmapped: its talk hold at HOLD_MS, at once
    use = sources.Use
    used = {"key": use(None, "1 (>K:A)", None), "hold": use(None, None, "no audio panel"),
            "long_hold": use(None, "1 (>K:B)", None)}
    assert ifr1.hold_codes(used) == ("1 (>K:A)", "1 (>K:B)", None)
    entry = codegen.entry("Button_COM1_TOG", used).code
    assert set(entry) == {"press", "release", "long", "hold"} and "(>K:B)" in entry["hold"]
    both = {**used, "hold": use(None, "1 (>K:C)", None)}
    assert ifr1.hold_codes(both) == ("1 (>K:A)", "1 (>K:C)", "1 (>K:B)")
    sent = codegen.entry("Button_COM1_TOG", both)
    assert set(sent.code) == {"press", "release", "long", "hold"} and sent.hold_ms == ifr1.TALK_MS


def test_a_ring_with_only_a_held_use_sends_nothing_without_the_modifier():
    code = codegen.knob("XPDR", None, "1 (>K:A)")
    assert press({}, code) == [] and press({f"L:{hardware.state_var('XPDR')}": 1}, code) == [("K:A", 1)]
    assert codegen.knob("XPDR", None, None) is None
    # in a mode whose layers swap, the held use goes out without ⇆ while the window is open
    code = codegen.knob("AP", None, "1 (>K:A)", autopilot="gfc700")
    window = {**VS_ENGAGED, f"L:{autopilots.AP_WINDOW}": 1005}
    assert press(dict(window), code) == [("K:A", 1)]
    assert press({**window, f"L:{hardware.state_var('AP')}": 1}, code) == []


def test_a_modifier_with_a_hold_is_refused():
    used = {"tap": sources.Use(None, "1 (>K:A)", None), "hold": sources.Use(None, "1 (>K:B)", None)}
    with pytest.raises(ValueError, match="a modifier has no hold"):
        codegen.entry("Button_AP_TOG", used)


def test_a_modifier_with_nothing_to_do_is_unmapped_with_a_reason(monkeypatch):
    # AP's ⇆ has no tap; were UP and DN unmapped, its rings would take nothing with it held: unmapped, with a reason
    uses = layout.uses

    def without_up_and_dn(key, table):
        out = uses(key, table)
        for ring in hardware.KNOB:
            out[f"Button_AP_{ring}"].pop("held", None)
        return out
    monkeypatch.setattr(profile, "uses", without_up_and_dn)
    p = ifr1.build("g1000")
    assert "Button_AP_TOG" not in p.DEVICE and p.UNMAPPED["Button_AP_TOG"] == sources.NOTHING_TO_DO
    assert "Turned" not in p.DEVICE["Button_AP_II"]                      # its rings mark no turn for it


def test_an_entry_that_tells_a_tap_from_a_hold_cannot_go_out_at_once():
    with pytest.raises(ValueError, match="cannot go out at once"):
        ifr1.tapped({"press": "1 (>K:A)", "long": "1 (>K:B)"})


def test_an_entry_that_tells_a_tap_from_a_hold_goes_as_it_is(monkeypatch):
    # a key without a hold of the IFR-1's on a panel entry with its own (the Bonanza's SHIFT, UP: the EDM 800's short
    # press on release, its long one on a release after a hold): MobiFlight's long release keeps the two apart
    edm = FAMILIES["black-square-bonanza"].DEVICE[1]["S_UP"]
    assert set(edm) == {"release", "long"}
    own = settings.SETTINGS["black-square-bonanza"]
    monkeypatch.setitem(settings.SETTINGS, "black-square-bonanza", dataclasses.replace(
        own, EXTRA=lambda: {**own.EXTRA(), ("Button_FMS2_DCT", "key"): ifr1.Panel(1, "S_UP")}))
    p = ifr1.build("black-square-bonanza")
    assert "hold" not in p.USES["Button_FMS2_DCT"] and p.DEVICE["Button_FMS2_DCT"] == edm
    assert mfproj.actions(p.DEVICE["Button_FMS2_DCT"]) == {"onRelease": edm["release"], "onLongRelease": edm["long"]}


@pytest.mark.parametrize(("first", "second", "unit"), [("gtn750-tds1", "gns430", 1), ("gtn750-tds1", "none", 1),
                                                       ("gns530", "gtn650-tds2", 2), ("none", "gtn650-tds2", 2)])
def test_a_gtn_paired_with_another_navigator_releases_keys_on_mode_change(monkeypatch, first, second, unit):
    family = compose("Mixed", shared.KAP140_AUTOPILOT, shared.BENDIX_KING, *navigators(first, second))
    monkeypatch.setitem(FAMILIES, "mixed", family)
    device = ifr1.build("mixed").DEVICE
    for key in ("DCT", "MENU"):
        state = {}
        button = device[f"Button_COM{unit}_{key}"]
        assert press(state, button)
        expected = press(dict(state), button, "release")
        assert len(expected) == 1 and press(state, device["Button_UNSHIFT_SW"]) == expected
        assert press(state, button, "release") == []
        assert press(state, device["Button_UNSHIFT_SW"]) == []


def test_the_errors_of_a_profile_the_tables_do_not_fit():
    # a part missing, an XPDR MODE of another shape, parts that make no profile
    family = FAMILIES["g1000"]
    with pytest.raises(ValueError, match="has no navigator part"):
        ifr1.part(type("F", (), {"NAME": "X", "PIECES": family.PIECES[:2]}), "navigator")
    odd = type("F", (), {"NAME": "X", "DEVICE": {1: {"XPDR_MODE": "1 (>K:XPDR_ON)"}}})
    with pytest.raises(ValueError, match="X: XPDR_MODE is not the tables' standby and ALT"):
        layout.transponder_mode(odd, True)
    unmapped = type("F", (), {"NAME": "X", "DEVICE": {1: {}}})
    assert layout.transponder_mode(unmapped, True) == ifr1.Panel(1, "XPDR_MODE")      # its reason, as any panel key's
    with pytest.raises(ValueError, match="needs one autopilot, one cockpit"):
        compose("x", *(p for p in family.PIECES if p.KIND != "cockpit"))


@pytest.mark.parametrize(("button", "use", "why"), [
    ("COM1_OI", "held", "takes no held: only turn"),                       # a ring whose ⇆ is no modifier
    ("FMS1_OI", "key", "takes no key: only held, turn"), ("AP_TOG", "key", "takes no key: only hold, tap"),
    ("AP_TOG", "hold", "a modifier has no hold"), ("SHIFT_SW", "hold", "takes no hold: only key"),
    ("FMS1_ENT", "turn", "takes no turn"), ("AP_AP", "hodl", "takes no hodl")])
def test_a_use_a_button_cannot_send_is_refused(monkeypatch, button, use, why):
    # an aircraft's own use on the wrong kind of button, or misspelt, would be dropped without a word
    monkeypatch.setattr(settings, "extra", lambda key: {(f"Button_{button}", use): ifr1.Own("x", "1 (>K:A)")})
    with pytest.raises(ValueError, match=f"Button_{button}:? {why}"):
        ifr1.build("g1000")


def test_a_layout_that_leaves_a_button_out_or_steps_another_ring_is_refused(monkeypatch):
    with monkeypatch.context() as patch:                    # a button a new MobiFlight adds
        patch.setattr(layout, "BUTTONS", (*hardware.BUTTONS, "Button_NAV3_OI"))
        with pytest.raises(ValueError, match=r"none for one: \['Button_NAV3_OI'\]"):
            ifr1.build("g1000")
    monkeypatch.setitem(layout.TENFOLD, ("Button_NAV1^_OI", "HDG_10_UP"), "HDG_1_UP")   # HDG's step on CRS1's ring
    with pytest.raises(ValueError, match=r"Button_NAV1\^_OI turns .*, not the panel's HDG_10_UP"):
        ifr1.build("g1000")


def test_the_buttons_that_let_go_are_named_by_what_they_do():
    project = ifr1.project(BONANZA_IFR1)
    names = {}
    for i in project["ConfigFiles"][0]["ConfigItems"]:
        if i["Type"] == "InputConfigItem":
            names.setdefault(i["Device"]["Name"], i["Name"])               # a button's first item
    assert names["Button_UNSHIFT_SW"] == (
        "UNSHIFT_SW: lets go of ⇆ and the held keys of every mode, squawk digit 1 again (1 of 2)")
    assert names["Button_SHIFT_SW"] == "SHIFT_SW: lets go of ⇆ in the modes with a shift"
    assert names["Button_AP_APR"] == "AP_APR: AP_APR_HOLD, AUTO_THROTTLE_TO_GA"      # GA held in the Bonanza


def test_a_plus_that_sends_nothing_is_unmapped_with_the_panels_reason():
    family = FAMILIES["g1000"]
    table = {**family.DEVICE, 1: {k: v for k, v in family.DEVICE[1].items() if k != "MENU"}}
    unmapped = {**family.UNMAPPED, 1: {**family.UNMAPPED[1], "MENU": "a reason"}}
    used = sources.resolve(table, type("F", (), {"UNMAPPED": unmapped}), ifr1.Plus(ifr1.Panel(1, "MENU"),
                                                                                ifr1.Own("nothing", "")))
    assert used.entry is None and used.reason == "a reason"


@FAMILY
def test_every_flag_a_hold_tests_is_let_go_on_a_change_of_mode(key):
    # independent of how build() finds the keys with a hold: each IFR-1 flag a hold, or a release after one, reads
    # goes to 0 in Button_UNSHIFT_SW
    device = PROFILES[key].DEVICE
    clear = device["Button_UNSHIFT_SW"]
    for button, entry in device.items():
        # the release too where there is a hold: the second step of a hold of two (the KAP 140's VNV)
        for event in ("long", "hold", "release"):
            if isinstance(entry, dict) and event in entry and (event != "release" or "hold" in entry):
                # a flag of its own (Bool), or one shared with the keys on the right (Number, 1 ==)
                for flag in re.findall(r"\(L:(AvPanelIFR1_\w+), (?:Bool|Number)\)(?: \d+ ==)? "
                                       r"(?:\(L:\w+, Bool\) ! and )?if\{", entry[event]):
                    # a GTN key held down: its key-up still goes out (clear()), also on the release of the other
                    # FMS key's buttons
                    twin = hardware.other_fms(button) if event in ("release", "long") else None
                    if not flag.endswith("_Bezel") and not (twin and flag == codegen.key_down(twin)):
                        assert f"0 (>L:{flag})" in clear, (button, flag)


@pytest.mark.parametrize(("key", "name"), [("gtn", "DCT"), ("gtn", "CRSR"),
                                           ("black-square-bonanza", "DCT"), ("black-square-bonanza", "MENU"),
                                           ("black-square-bonanza", "CRSR")])
def test_a_gtn_key_sends_its_key_up_only_where_it_went_down(key, name):
    # TDS's GTN keys are held as long as the panel's key: a release in a mode of the other FMS key (that mode, or one
    # whose keys on the right are its), after a change of mode with the key down, sends the key-up to the unit the
    # key went down on, once, and the other unit's key-up nowhere; also for a key with a hold and a bezel key (the
    # Bonanza's MENU, the GTN's HOME). The knob push, which no other mode's button shares, sends it with the change
    # of mode (AP's push is its own). MobiFlight can send the later release as a long one: it times it from an earlier
    # press of the same button whose release went to another mode.
    device = PROFILES[key].DEVICE

    def gtn(sent):
        return [s for s in sent if s[0].startswith("K:GPS_")]

    others = {"FMS1": ("FMS2", "COM2", "NAV2^"), "FMS2": ("FMS1", "COM1", "XPDR", "AP")}
    for first, seconds in others.items():
        for second in seconds if name != "CRSR" else (seconds[0], "AP"):
            state, alone = {}, {}
            down = press(state, device[f"Button_{first}_{name}"])
            press(alone, device[f"Button_{first}_{name}"])
            up = gtn(press(alone, device[f"Button_{first}_{name}"], "release"))   # its own key-up, as its release sends
            assert gtn(down) and [e for e, _ in up] == [e for e, _ in gtn(down)], (first, second)
            changed = press(state, device["Button_UNSHIFT_SW"])
            assert changed == ([] if name != "CRSR" else up), (first, second)
            let_go = f"Button_{second}_{name}"
            if let_go in device:
                late = device[let_go]
                if name != "CRSR" and isinstance(late, dict) and "long" in late:
                    assert gtn(press(dict(state), late, "long")) == up, (first, second)
                assert gtn(press(state, device[let_go], "release")) == (up if name != "CRSR" else []), (first, second)
                assert gtn(press(state, device[let_go], "release")) == []
            assert gtn(press(state, device[f"Button_{first}_{name}"], "release")) == []


def test_a_tap_sends_a_gtn_keys_press_before_its_release():
    # ⇆ tapped in FMS1 of the GTN profile sends HOME, which TDS's GTN takes as a key down and up: down first
    home = FAMILIES["gtn"].DEVICE[1]["HOME"]
    assert isinstance(home, dict) and home["press"] and home["release"]
    state = {}
    press(state, PROFILES["gtn"].DEVICE["Button_FMS1_TOG"])
    assert press(state, PROFILES["gtn"].DEVICE["Button_FMS1_TOG"], "release") == run(home["press"]) + run(
        home["release"])
