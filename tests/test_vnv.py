"""VNV, the vertical speed to the selected altitude at the waypoint (mobiflight/families/vnv.py): the rate it
sets, its recalculation and its guards, run as the simulator's RPN (tests/rpn.py), and how the IFR-1's detents
and holds leave it."""
import itertools

import pytest

from mobiflight import families, ifr1, mfproj
from mobiflight.families import FAMILIES, g1000, gtn, model, navigators, shared, vnv
from mobiflight.families import black_square_bonanza as bksq
from mobiflight.ifr1 import autopilots, hardware, lights
from tests.common import (
    BONANZA,
    KAP140_VS,
    KFC150_VS,
    PROFILES,
    SIM_TIME,
    SPEEDS,
    VNV,
    VS_ENGAGED,
    events,
    press,
)
from tests.rpn import every_path, run, well_formed

# the flags of the autopilot engaged in ALT hold, where VNV enters VS, in VS, where it does not, and off, where the
# KFC 150's VS ENG would set the flight director's mode and the KAP 140 is in no ALT hold to leave
_AP = {"AUTOPILOT MASTER": 1, "AUTOPILOT PITCH HOLD": 0, "AUTOPILOT GLIDESLOPE ACTIVE": 0}
_OFF = {"AUTOPILOT MASTER": 0, "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT VERTICAL HOLD": 0, "AUTOPILOT PITCH HOLD": 0,
        "AUTOPILOT GLIDESLOPE ACTIVE": 0}
_IN_ALT = {**_AP, "AUTOPILOT ALTITUDE LOCK": 1, "AUTOPILOT VERTICAL HOLD": 0}
_IN_VS = {**_AP, "AUTOPILOT ALTITUDE LOCK": 0, "AUTOPILOT VERTICAL HOLD": 1}
AT = 1000                      # the sim's clock in flight() (E:SIMULATION TIME, seconds)


def followed(rate):
    """What VNV keeps after setting a rate, for its recalculation (vnv.follow): the rate, that it follows, and
    when it next works the rate out"""
    return [(f"L:{vnv.VNV_RATE}", rate), (f"L:{vnv.VNV_ACTIVE}", 1),
            (f"L:{vnv.VNV_NEXT}", AT + vnv.VNV_INTERVAL)]


def vnv_sends(key, rate, engages=True):
    """What VNV or SHIFT, VNV sends in this table for a rate (None: nothing), entering VS or not"""
    if rate is None:
        return []
    (engage, where), set_vs = VNV[key], ("K:AP_VS_VAR_SET_ENGLISH", rate)
    if not engages:
        return [set_vs, *followed(rate)]
    sent = [*([engage, set_vs] if where == "before" else [set_vs, engage]), *followed(rate)]
    return [*(s for s in sent if not s[0].startswith("H:")), *(s for s in sent if s[0].startswith("H:"))]


def flight(altitude=8000, selected=4000, speed=120, tds=0, gps=0, ias=140, **more):
    """The variables VNV and SHIFT, VNV read: the altimeter's and the selected altitude (ft), the ground speed (kt),
    TDS's GTNXi's and the GPS's distance to the active waypoint (nm), the indicated airspeed (kt) against a stall
    speed of 60 kt and a Vne of 200 kt, the sim's clock, and more of them by name"""
    return {"INDICATED ALTITUDE": altitude, "AUTOPILOT ALTITUDE LOCK VAR:1": selected, "GROUND VELOCITY": speed,
            "L:TDSGTNXI_NextWaypointDistanceNM": tds, "GPS WP DISTANCE": gps, "L:var_rnavDrivesHsi": 0,
            "L:var_RNAV_DME": 0, "L:WTAP_VNAV_Required_VS": 0, "AIRSPEED INDICATED": ias, "DESIGN SPEED VS1": 60,
            "AIRSPEED BARBER POLE": 200, "E:SIMULATION TIME": AT, **more}


def vnv_code(entry):
    """VNV's code as pressed (it sets the rate again as it is let go: test_vnv_sets_its_rate_again_...)"""
    return entry["press"] if isinstance(entry, dict) else entry


def text(entry):
    """an entry's codes, every event's, as one text"""
    return " ".join(mfproj.actions(entry).values())


@pytest.mark.parametrize("key", sorted(VNV))
def test_vnv_sets_the_rate_to_the_selected_altitude_at_the_waypoint(key):
    # (selected - altitude) / (distance / ground speed in minutes), rounded to 100 ft/min and kept between 300 and
    # 1500 ft/min down or 2000 ft/min up; VS entered unless it is on; nothing without a distance, at 30 knots or less,
    # within 100 ft of the selected altitude, in a climb below 1.3 times the stall speed (78 kt here) or in a
    # descent at 95 % of Vne (190 kt here) or faster
    code = vnv_code(FAMILIES[key].DEVICE[1]["VNV"])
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
    code = vnv_code(FAMILIES[key].DEVICE[1]["VNV"])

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


@pytest.mark.parametrize(("key", "rates"), [("gns", [-400, -400, -400]), ("gtn", [-800, -400, -800]),
                                            ("carenado-c182t", [-400, -700, -400]), (BONANZA, [-800, -400, -1500])])
def test_the_ap_knob_held_takes_the_distance_and_required_rate_of_its_profile(key, rates):
    # TDS's GTNXi's distance and the GPS's, the NXi's required rate, the KNS 81's distance: each only where the profile
    # has it, as the panel's VNV, at once or as the key is let go before MobiFlight's timer
    push = PROFILES[key].DEVICE["Button_AP_CRSR"]
    for event in ("hold", "long"):
        sent = []
        for case in (flight(tds=10, gps=20), flight(gps=20, **{"L:WTAP_VNAV_Required_VS": -650}),
                     flight(tds=10, gps=20, **{"L:var_rnavDrivesHsi": 1, "L:var_RNAV_DME": 5})):
            state = {**case, **_IN_VS}
            press(state, push)
            sent.append(dict(press(state, push, event, default=0))["K:AP_VS_VAR_SET_ENGLISH"])
        assert sent == rates, event


@pytest.mark.parametrize("key", sorted(k for k, v in VNV.items() if v == KAP140_VS))
def test_vnv_sets_its_rate_again_as_it_is_let_go(key):
    # behind WT's G1000 NXi or GNS VS comes a frame after AP_PANEL_VS_ON and takes the present vertical speed: the
    # KAP 140's release sets the rate again, without entering VS a second time
    entry = FAMILIES[key].DEVICE[1]["VNV"]
    assert set(entry) == {"press", "release"}
    assert entry == FAMILIES[key].DEVICE[1]["S_VNV"]
    released = run(entry["release"], {**flight(gps=20, tds=20), **_IN_VS})
    assert released == [("K:AP_VS_VAR_SET_ENGLISH", -400), *followed(-400)]
    assert VNV[key][0][0][2:] not in entry["release"]
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in run(entry["press"], {**flight(gps=20, tds=20), **_IN_ALT})


@pytest.mark.parametrize("key", [BONANZA])
def test_the_kfc150s_vnv_sends_on_press_alone(key):
    # the rate, then VS ENG, once: the rate set again on release, while VS ENG takes it, stopped VNV working
    entry = FAMILIES[key].DEVICE[1]["VNV"]
    assert isinstance(entry, str) and "if{ (>H:kas297b_VsButton) }" in entry


def test_vnv_reads_the_distances_of_the_navigators_it_is_composed_with():
    # unit 1's first (a GNS's, PMS50's GTN's and the NXi's: the GPS's; a TDS GTN's: TDS's), then unit 2's, then the
    # GPS's if neither gave it; none adds nothing
    def reads(unit1, unit2):
        family = model.compose("x", shared.KAP140_AUTOPILOT, shared.BENDIX_KING, *navigators(unit1, unit2))
        code = vnv_code(family.DEVICE[1]["VNV"])
        return sorted((d for d in ("TDSGTNXI", "GPS WP DISTANCE") if d in code), key=code.index)
    assert reads("gns530", "gtn650-tds2") == ["GPS WP DISTANCE", "TDSGTNXI"]
    assert reads("gtn750-tds1", "gns430") == reads("gtn750-tds1", "none") == ["TDSGTNXI", "GPS WP DISTANCE"]
    assert reads("gtn750-pms50", "none") == reads("gns530", "gns430") == reads("none", "none") == ["GPS WP DISTANCE"]
    # the NXi's required vertical speed, with its navigator whatever the profile; the KFC 150 without the KNS 81
    nxi = model.compose("x", shared.KAP140_AUTOPILOT, g1000.COCKPIT, g1000.NAVIGATOR).DEVICE[1]["VNV"]
    assert nxi == FAMILIES["carenado-c182t"].DEVICE[1]["VNV"] and "WTAP_VNAV_Required_VS" in text(nxi)
    assert not any("WTAP" in text(p.DEVICE[1].get("VNV", "")) for p in (shared.KAP140_AUTOPILOT, bksq.AUTOPILOT))
    assert "RNAV" not in text(bksq.AUTOPILOT.DEVICE[1]["VNV"])
    assert "RNAV" in text(FAMILIES[BONANZA].DEVICE[1]["VNV"])


def test_gps_last_keeps_each_read_once_and_the_gps_distance_last():
    # as joined() and the parts alone order theirs; one without the GPS's gets none
    gps, tds = model.GPS_DISTANCE, gtn.TDS_DISTANCE
    assert model.gps_last([gps, tds, gps, "x", tds]) == (tds, "x", gps)
    assert model.gps_last([tds, "x"]) == (tds, "x") and model.gps_last([]) == ()


FOLLOWING = {f"L:{vnv.VNV_ACTIVE}": 1, f"L:{vnv.VNV_RATE}": -400,
             f"L:{vnv.VNV_NEXT}": AT + 30, f"L:{vnv.VNV_DUE}": 0, f"L:{vnv.VNV_TARGET}": 0,
             "AUTOPILOT VERTICAL HOLD": 1, "AUTOPILOT VERTICAL HOLD VAR:1": -400, "AUTOPILOT MASTER": 1}


def test_a_codes_name_leaves_out_vnvs_bookkeeping():
    # the card's VNV line, and MobiFlight's item name, list what a pilot recognises: VNV's own variables made the
    # Bonanza's card spill onto a second page
    assert families.label(FAMILIES[BONANZA].DEVICE[1]["VNV"]) == "AP_VS_VAR_SET_ENGLISH, kas297b_VsButton"
    assert not any(name in families.label(vnv.follow()[1]) for name in families.UNNAMED)


def test_vnv_sets_its_rate_once_more_where_vs_engaged_with_another():
    # from ALT hold, the KAS 297B's VS ENG takes the rate it showed, not VNV's set in the same code: a second after
    # the press, within its 5 s, with VS engaged at another rate, VNV's is set again, once, as a second press would;
    # where VS holds VNV's rate, nothing, and done, so a turn of yours after it stays
    settle = vnv.settle()
    well_formed(settle)
    every_path(settle)
    fresh = {**flight(gps=20), **FOLLOWING, f"L:{vnv.VNV_SETTLED}": 0}           # a rate set it has not looked at
    fresh["E:SIMULATION TIME"] = AT + 1.5                                         # the KAS 297B had its frames
    other = {**fresh, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    assert run(settle, {**other, "E:SIMULATION TIME": AT + 0.5}) == []            # not in the first second
    for back in (AT - 500, AT - 1):                                              # the clock gone back: nothing
        assert run(settle, {**other, "E:SIMULATION TIME": back}) == []
    state = dict(other)
    assert run(settle, state) == [("K:AP_VS_VAR_SET_ENGLISH", -400), (f"L:{vnv.VNV_SETTLED}", AT + 30)]
    assert run(settle, {**state, f"L:{vnv.VNV_SETTLED}": AT + 30}) == []        # once: a turn of yours stays
    assert run(settle, {**other, "AUTOPILOT VERTICAL HOLD": 0}) == []               # not in VS yet: later
    assert run(settle, {**other, "AUTOPILOT MASTER": 0}) == []                      # stale VS flag
    assert run(settle, fresh) == [(f"L:{vnv.VNV_SETTLED}", AT + 30)]            # VS holds VNV's rate: done
    late = {**other, "E:SIMULATION TIME": AT + 6}                                 # the 5 s passed: done
    assert run(settle, late) == [(f"L:{vnv.VNV_SETTLED}", AT + 30)]
    assert run(settle, {**other, f"L:{vnv.VNV_ACTIVE}": 0}) == []               # not following
    off = {**other, f"L:{vnv.VNV_ACTIVE}": 0, f"L:{vnv.VNV_SETTLED}": AT - 20}
    assert run(settle, off) == [(f"L:{vnv.VNV_SETTLED}", 0)]                     # stopped: the next press is one
    early = {**other, f"L:{vnv.VNV_NEXT}": 33, "E:SIMULATION TIME": 4.5}         # pressed in the flight's first 5 s
    assert run(settle, early) == [(f"L:{vnv.VNV_SETTLED}", 33)]                  # (another flight's, just loaded):
    assert families.label(settle) == "AP_VS_VAR_SET_ENGLISH"


def test_settle_looks_after_a_press_not_after_a_recalculation():
    # a recalculation moves VNV_NEXT on by more than its 30 s, as it runs only once VNV_NEXT passed: settle() takes its
    # rate as settled, so a turn of yours in the second after it stays (follow() then stops VNV); a press while VNV
    # follows, of either device's (the panel's code is the same), moves it by less, and settle() looks
    settle, (watch, update) = vnv.settle(), vnv.follow()
    state = {**flight(gps=20), **FOLLOWING, f"L:{vnv.VNV_SETTLED}": AT + 30, "E:SIMULATION TIME": AT + 30.02}
    state.update(run(update, state))
    sent = run(watch, state)
    assert ("K:AP_VS_VAR_SET_ENGLISH", -400) in sent                               # it did recalculate
    state.update(sent)
    assert run(settle, state) == [(f"L:{vnv.VNV_SETTLED}", AT + 60.02)]         # settled at once, no look
    state.update({f"L:{vnv.VNV_SETTLED}": AT + 60.02, "AUTOPILOT VERTICAL HOLD VAR:1": -500,
                  "E:SIMULATION TIME": AT + 31.5})                                # your turn, a second later
    assert run(settle, state) == []
    # VNV pressed again 10 s later, VS at another rate: VNV_NEXT moves on by 10 s only, and settle() looks
    state.update({f"L:{vnv.VNV_NEXT}": AT + 71.5, "E:SIMULATION TIME": AT + 43})
    assert run(settle, state) == [("K:AP_VS_VAR_SET_ENGLISH", -400), (f"L:{vnv.VNV_SETTLED}", AT + 71.5)]
    assert "1 (>L:AvPanel_VNV)" in vnv.descent()                               # the panel's press code, unchanged


def test_settle_leaves_a_recalculation_alone_after_a_press_in_a_flights_first_seconds():
    # a press in a flight's first 5 s is settled without a look, so the recalculation after it is taken as one and a
    # turn of yours in the second after it stays
    settle, (watch, update) = vnv.settle(), vnv.follow()
    state = {**flight(gps=20), **FOLLOWING, f"L:{vnv.VNV_NEXT}": 33, f"L:{vnv.VNV_SETTLED}": 0,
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
    for args in ({"distances": (model.GPS_DISTANCE,), "required": None}, FAMILIES[BONANZA].VNV_ARGS,
                 FAMILIES["carenado-c182t"].VNV_ARGS):
        for code in (*vnv.follow(**args), *([vnv.on_required(args["required"])] if args["required"] else [])):
            well_formed(code)
            every_path(code)


def test_vnvs_recalculation_watches_the_rate_and_the_speed_guards():
    watch, _ = vnv.follow()
    stop = (f"L:{vnv.VNV_ACTIVE}", 0)

    def watched(**changes):
        return run(watch, {**flight(gps=20), **FOLLOWING, **changes})
    assert watched() == []                                              # within 5 s of setting the rate: not yet
    late = {"E:SIMULATION TIME": AT + 6}
    assert watched(**late) == []                                        # VS holds the rate set
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD": 0}) == [stop]   # VS ended (captured, another mode)
    assert watched(**late, **{"AUTOPILOT MASTER": 0}) == [stop]          # the autopilot off, its VS flag left on
    assert watched(**{"E:SIMULATION TIME": AT - 3600}) == [stop]           # the sim's clock gone back: no stale VNV
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD VAR:1": -700}) == [stop]      # the rate changed by hand
    assert watched(**late, **{"AUTOPILOT VERTICAL HOLD VAR:1": -430}) == []          # within 50 ft/min: the same
    descent_fast = {**late, "AIRSPEED INDICATED": 195}
    assert watched(**descent_fast) == [("K:AP_VS_VAR_SET_ENGLISH", -300), stop]      # at 95 % of Vne: ease, stop
    climb = {**late, f"L:{vnv.VNV_RATE}": 900, "AUTOPILOT VERTICAL HOLD VAR:1": 900}
    assert watched(**climb) == []
    assert watched(**climb, **{"AIRSPEED INDICATED": 75}) == [("K:AP_VS_VAR_SET_ENGLISH", 0), stop]   # level off
    assert watched(**climb, **{"AIRSPEED INDICATED": 195}) == []        # fast in a climb: fine
    assert watched(**late, **{f"L:{vnv.VNV_ACTIVE}": 0, "AUTOPILOT VERTICAL HOLD": 0}) == []   # not following


def recalculate(sim, **args):
    """Run the proposal and its consumer, preserving the simulator's state between polls."""
    watch, update = vnv.follow(**args)
    proposal = run(update, sim)
    assert all(name.startswith("L:AvPanel_VNV_") for name, _ in proposal)
    return run(watch, {**sim, **dict(proposal)})


@pytest.mark.parametrize(("selected", "held", "blocked"), [(12000, -400, 75), (4000, 400, 195)])
def test_vnv_rechecks_speed_between_proposing_a_reversal_and_flying_it(selected, held, blocked):
    watch, update = vnv.follow()
    state = {**flight(gps=10, selected=selected), **FOLLOWING, "E:SIMULATION TIME": AT + 31,
             f"L:{vnv.VNV_RATE}": held, "AUTOPILOT VERTICAL HOLD VAR:1": held}
    state.update(run(update, state))
    assert state[f"L:{vnv.VNV_PROPOSED}"] == -2 * held
    state["AIRSPEED INDICATED"] = blocked
    assert run(watch, state) == [(f"L:{vnv.VNV_ACTIVE}", 0)]


@pytest.mark.parametrize(("rate", "blocked", "safe"), [(800, 75, 0), (-800, 195, -300)])
def test_vnv_speed_guards_apply_during_engagement_too(rate, blocked, safe):
    state = {**flight(gps=10, ias=blocked), **FOLLOWING, "E:SIMULATION TIME": AT + 1.5,
             f"L:{vnv.VNV_SETTLED}": 0, f"L:{vnv.VNV_RATE}": rate, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    stop = (f"L:{vnv.VNV_ACTIVE}", 0)
    assert run(vnv.settle(), state) == [stop, (f"L:{vnv.VNV_SETTLED}", AT + 30)]
    watch, _ = vnv.follow()
    assert run(watch, state) == []          # still engaging, do not overwrite another rate
    state["AUTOPILOT VERTICAL HOLD VAR:1"] = rate
    assert run(watch, state) == [("K:AP_VS_VAR_SET_ENGLISH", safe), stop]


@pytest.mark.parametrize("source", ["press", "recalculation"])
def test_vnv_keeps_following_when_the_clock_has_not_advanced(source):
    # At this time (now + 30) - now rounds to slightly more than 30 seconds.
    now = 4085.4704403813953
    state = {**flight(gps=20), **_IN_VS, "AUTOPILOT VERTICAL HOLD VAR:1": -400,
             f"L:{vnv.VNV_DUE}": 0, f"L:{vnv.VNV_TARGET}": 0, "E:SIMULATION TIME": now}
    if source == "press":
        state.update(run(vnv.descent(), state))
    else:
        state.update({**FOLLOWING, f"L:{vnv.VNV_NEXT}": now - 0.02})
        state.update(recalculate(state))
    assert state[f"L:{vnv.VNV_ACTIVE}"] == 1
    assert state[f"L:{vnv.VNV_NEXT}"] == now + vnv.VNV_INTERVAL
    watch, _ = vnv.follow()
    assert run(watch, state) == []
    assert run(watch, {**state, "E:SIMULATION TIME": now - 0.5}) == [(f"L:{vnv.VNV_ACTIVE}", 0)]


def test_a_recalculation_checks_the_rate_again_when_sending_and_expires_on_a_new_press():
    watch, update = vnv.follow()
    state = {**flight(gps=5), **FOLLOWING, "E:SIMULATION TIME": AT + 31}
    state.update(run(update, state))
    assert state[f"L:{vnv.VNV_DUE}"] == AT + 30
    changed = {**state, "AUTOPILOT VERTICAL HOLD VAR:1": -700}
    assert run(watch, changed) == [(f"L:{vnv.VNV_ACTIVE}", 0)]
    # Another press moves the deadline. The old proposal is invalid even after the new deadline passes.
    state.update({f"L:{vnv.VNV_NEXT}": AT + 61, "E:SIMULATION TIME": AT + 62})
    assert run(watch, state) == []


@pytest.mark.parametrize("selected", [12000, 6000])
def test_a_changed_target_requires_a_fresh_proposal_without_waiting_another_interval(selected):
    watch, update = vnv.follow()
    state = {**flight(gps=10), **FOLLOWING, "E:SIMULATION TIME": AT + 30.2}
    state.update(run(update, state))
    assert state[f"L:{vnv.VNV_PROPOSED}"] == -800
    state.update({"AUTOPILOT ALTITUDE LOCK VAR:1": selected, "E:SIMULATION TIME": AT + 30.3})
    assert run(watch, state) == []
    state.update(run(update, state))
    assert run(watch, state)[0] == ("K:AP_VS_VAR_SET_ENGLISH", 800 if selected == 12000 else -400)


@pytest.mark.parametrize("selected", [12000, 8000, 7900])
def test_settle_does_not_restore_a_descent_after_the_target_moves(selected):
    state = {**flight(gps=20, selected=selected), **FOLLOWING, "E:SIMULATION TIME": AT + 1.1,
             f"L:{vnv.VNV_SETTLED}": 0, "AUTOPILOT VERTICAL HOLD VAR:1": 0}
    assert run(vnv.settle(), state) == [(f"L:{vnv.VNV_ACTIVE}", 0), (f"L:{vnv.VNV_SETTLED}", AT + 30)]


@pytest.mark.parametrize("difference", [-51, -50, -49, 49, 50, 51])
def test_settle_and_follow_agree_on_the_rate_tolerance(difference):
    state = {**flight(gps=20), **FOLLOWING, "E:SIMULATION TIME": AT + 1.1,
             f"L:{vnv.VNV_SETTLED}": 0, "AUTOPILOT VERTICAL HOLD VAR:1": -400 + difference}
    changed = abs(difference) > 50
    assert (("K:AP_VS_VAR_SET_ENGLISH", -400) in run(vnv.settle(), state)) == changed
    watch, _ = vnv.follow()
    state["E:SIMULATION TIME"] = AT + 5.1
    assert run(watch, state) == ([(f"L:{vnv.VNV_ACTIVE}", 0)] if changed else [])


@pytest.mark.parametrize(("after", "again", "stops"), [(0.9, False, False), (1.1, True, False), (4.9, True, False),
                                                       (5.1, False, True)])
def test_another_rate_after_a_press_is_set_back_between_one_and_five_seconds_then_stops_vnv(after, again, stops):
    # docs/controls.md gives the times; settle() sets the rate again, follow()'s watch stops VNV
    state = {**flight(gps=20), **FOLLOWING, "E:SIMULATION TIME": AT + after, f"L:{vnv.VNV_SETTLED}": 0,
             "AUTOPILOT VERTICAL HOLD VAR:1": -700}
    assert (("K:AP_VS_VAR_SET_ENGLISH", -400) in run(vnv.settle(), state)) == again
    assert run(vnv.follow()[0], state) == ([(f"L:{vnv.VNV_ACTIVE}", 0)] if stops else [])


def test_vnvs_recalculation_works_the_rate_out_every_30_seconds():
    def updated(**changes):
        return recalculate({**flight(gps=20), **FOLLOWING, **changes})
    assert updated(**{"E:SIMULATION TIME": AT + 29}) == []                 # not due yet
    due = AT + 31
    later = flight(7000, 4000, 120, gps=5)                              # 3000 ft in 2.5 min: 1200 ft/min
    assert recalculate({**later, **FOLLOWING, "E:SIMULATION TIME": due}) == [
        ("K:AP_VS_VAR_SET_ENGLISH", -1200), (f"L:{vnv.VNV_RATE}", -1200),
        (f"L:{vnv.VNV_NEXT}", due + vnv.VNV_INTERVAL)]
    # where the new rate may not be flown: 300 ft/min toward the selected altitude, then stop
    stop = (f"L:{vnv.VNV_ACTIVE}", 0)
    assert updated(**{"E:SIMULATION TIME": due, "AIRSPEED INDICATED": 195}) == [("K:AP_VS_VAR_SET_ENGLISH", -300), stop]
    for case, eased in ((flight(4050, 4000, gps=5), -300),             # 100 ft or less to go
                        (flight(gps=0), -300),                          # no distance any more (waypoint passed)
                        (flight(3000, 7500, gps=10, ias=70), 0)):       # a climb too slow: level off
        assert recalculate({**case, **FOLLOWING, "E:SIMULATION TIME": due}) == [
            stop, ("K:AP_VS_VAR_SET_ENGLISH", eased), (f"L:{vnv.VNV_RATE}", eased),
            (f"L:{vnv.VNV_NEXT}", due + vnv.VNV_INTERVAL)], case
    assert updated(**{"E:SIMULATION TIME": due, f"L:{vnv.VNV_ACTIVE}": 0}) == []
    # a stale VNV (another flight, or the panel's project alone) sends nothing with VS not flown; watch stops it
    assert updated(**{"E:SIMULATION TIME": due, "AUTOPILOT MASTER": 0, "AUTOPILOT VERTICAL HOLD": 0}) == [stop]
    assert updated(**{"E:SIMULATION TIME": due, "AUTOPILOT VERTICAL HOLD": 0}) == [stop]


def test_vnvs_recalculation_eases_toward_the_selected_altitude_either_way():
    # within 100 ft of it: 300 ft/min up to one above, down to one below, but level (0) in a climb too slow (below 1.3
    # times the stall speed, 78 kt here), then stop
    due, stop = AT + 31, (f"L:{vnv.VNV_ACTIVE}", 0)
    for case, eased in ((flight(4920, 5000, gps=10, ias=120), 300), (flight(4920, 5000, gps=10, ias=70), 0),
                        (flight(5080, 5000, gps=10, ias=120), -300), (flight(5080, 5000, gps=10, ias=70), -300),
                        (flight(8000, 4000, 30, gps=20), -300),           # 30 kt or less over the ground
                        (flight(3000, 7500, 25, gps=20), 300)):
        assert recalculate({**case, **FOLLOWING, "E:SIMULATION TIME": due}) == [
            stop, ("K:AP_VS_VAR_SET_ENGLISH", eased), (f"L:{vnv.VNV_RATE}", eased),
            (f"L:{vnv.VNV_NEXT}", due + vnv.VNV_INTERVAL)], case


@pytest.mark.parametrize(("speed", "distance"), [(0, 0), (0, 20), (30, 20), (31, 0), (31, -1), (31, 20)])
def test_c182t_vsr_needs_ground_speed_and_waypoint_distance(speed, distance):
    family = FAMILIES["carenado-c182t"]
    sim = {**flight(speed=speed, gps=distance), "L:WTAP_VNAV_Required_VS": -650,
           "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1}
    valid = speed > 30 and distance > 0
    for event, code in family.DEVICE[1]["VNV"].items():
        expected = vnv_sends("carenado-c182t", -700, engages=event == "press") if valid else []
        assert run(code, sim) == expected
    sent = dict(recalculate({**sim, **FOLLOWING, "E:SIMULATION TIME": AT + 31}, **family.VNV_ARGS))
    assert sent["K:AP_VS_VAR_SET_ENGLISH"] == (-700 if valid else -300)
    assert sent.get(f"L:{vnv.VNV_ACTIVE}", 1) == valid


def test_the_c182t_vnv_takes_the_g1000_nxis_required_rate_first():
    # the NXi's VSR, rounded and clamped, when it descends at 300 ft/min or more; else the calculation, also for a
    # climb, where a VSR (a descent) does not apply
    code = vnv_code(FAMILIES["carenado-c182t"].DEVICE[1]["VNV"])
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
    assert "WTAP" not in text(FAMILIES["gns"].DEVICE[1]["VNV"]) + text(shared.KAP140_AUTOPILOT.DEVICE[1]["VNV"])


def test_the_c182t_vnv_stays_on_the_vsr_once_it_follows_it():
    # from a VSR of 300 ft/min on, until the NXi has no constraint ahead (-1); a press chooses anew
    note = vnv.on_required(g1000.NAVIGATOR.REQUIRED_VS)
    for was, vsr, leg, then in ((1, -300, 3, 2), (1, -299, 3, 1), (2, -150, 3, 2), (2, 0, 0, 2), (2, 0, -1, 1),
                                (1, -650, -1, 1), (1, 650, 3, 1)):
        state = {f"L:{vnv.VNV_ACTIVE}": was, "L:WTAP_VNAV_Required_VS": vsr, f"L:{vnv.VNV_RATE}": 0,
                 "L:WTAP_VNav_Constraint_Leg_Index": leg, f"L:{vnv.VNV_NEXT}": AT, "E:SIMULATION TIME": AT}
        assert run(note, state) == [(f"L:{vnv.VNV_ACTIVE}", then)], (was, vsr, leg)
    # the VSR gone in a descent on it: recalculated at once, and no press to settle(); not past the last constraint,
    # where the distance may still be the one to the fix passed
    for was, vsr, rate, leg, due in ((2, 0, -700, 3, True), (2, -140, -700, 3, False), (1, 0, -700, 3, False),
                                     (2, 0, 0, 3, False), (2, 0, 400, 3, False), (2, 0, -700, -1, False)):
        state = {f"L:{vnv.VNV_ACTIVE}": was, "L:WTAP_VNAV_Required_VS": vsr, f"L:{vnv.VNV_RATE}": rate,
                 "L:WTAP_VNav_Constraint_Leg_Index": leg, f"L:{vnv.VNV_NEXT}": AT + 20, "E:SIMULATION TIME": AT}
        assert run(note, state)[1:] == [(f"L:{vnv.VNV_NEXT}", AT - 1),
                                        (f"L:{vnv.VNV_SETTLED}", AT - 1 - vnv.VNV_INTERVAL)] * due, (was, vsr, leg)
    assert run(note, {f"L:{vnv.VNV_ACTIVE}": 0}) == []                               # not following
    assert f"1 (>L:{vnv.VNV_ACTIVE})" in vnv_code(FAMILIES["carenado-c182t"].DEVICE[1]["VNV"])
    # its recalculation then keeps to a smaller VSR, levels off without one, and still climbs to an altitude above
    args = FAMILIES["carenado-c182t"].VNV_ARGS
    for active, vsr, case, rate in ((2, -290, {}, -300), (2, -140, {}, -100), (2, 0, {}, 0), (2, -2000, {}, -1500),
                                    (2, 0, {"selected": 12000}, 400), (2, 0, {"selected": 8500}, 300),
                                    (1, -290, {}, -400), (1, -310, {}, -300)):
        state = {**flight(gps=20, **case), **FOLLOWING, f"L:{vnv.VNV_ACTIVE}": active, "L:WTAP_VNAV_Required_VS": vsr,
                 "E:SIMULATION TIME": AT + 31}
        assert recalculate(state, **args) == [
            ("K:AP_VS_VAR_SET_ENGLISH", rate), (f"L:{vnv.VNV_RATE}", rate),
            (f"L:{vnv.VNV_NEXT}", AT + 31 + vnv.VNV_INTERVAL)], (active, vsr, case)


def fly(altitude, selected, constraints, slows):
    """A descent of the C182T with VNV held, flown by its own codes to the last constraint ({nm along the track: ft}):
    its altitude at each, and the lowest on the way to it but for its last minute. The VSR as Working Title's
    GarminVNavComputer.ts gives it: 0 above -100 ft/min and before a constraint no lower than the one before, but from
    a minute before that one the VSR of the next descent; 129 kt, less slows from 2 nm on; VS follows its rate within
    seconds."""
    p, at, low, along, rate, vs, clock = PROFILES["carenado-c182t"], {}, {}, 0, 0, 0, AT
    state = {**flight(altitude, selected), **_IN_ALT}

    def send(code):
        nonlocal rate
        for name, value in run(code, state, default=0):
            if name.startswith("L:"):
                state[name] = value
            elif name == "K:AP_PANEL_VS_ON":
                state.update(_IN_VS)
            elif name == "K:AP_VS_VAR_SET_ENGLISH":
                rate = state["AUTOPILOT VERTICAL HOLD VAR:1"] = value
    while along < max(constraints):
        speed = 129 - slows * min(1, along / 2)
        fix = min(d for d in constraints if d > along)
        before = [constraints[d] for d in constraints if d <= along]
        level = constraints[fix] in before
        if level and (fix - along) / speed * 60 <= 1:
            level, to = False, min(d for d in constraints if d > fix)
        else:
            to = fix
        vsr = (constraints[to] - altitude) / ((to - along) / speed * 60)
        state.update({"INDICATED ALTITUDE": altitude, "GROUND VELOCITY": speed, "GPS WP DISTANCE": fix - along,
                      "E:SIMULATION TIME": clock, "L:WTAP_VNav_Constraint_Leg_Index": list(constraints).index(fix),
                      "L:WTAP_VNAV_Required_VS": 0 if vsr > -100 or level else vsr})
        if clock == AT:
            for event in ("press", "hold", "release"):
                send(p.DEVICE["Button_AP_CRSR"][event])
        for light in ("AP HDG", "AP APR", "AP ALT", "AP VS"):
            send(f"{p.LEDS[light]} (>L:Out)")
        vs += (rate - vs) / 4
        altitude, along, clock = altitude + vs / 60, along + speed / 3600, clock + 1
        if (fix - along) / speed * 60 > 1:
            low[fix] = min(low.get(fix, altitude), altitude)
        if along >= fix:
            at[fix] = altitude
    return at, low


@pytest.mark.parametrize(("constraints", "slows"), [
    ({10.2: 7500, 19.0: 6000, 32.2: 3400}, 0), ({10.2: 7500, 19.0: 6000, 32.2: 3400}, 25),
    ({9.9: 7500, 18.0: 6200}, 0), ({9.9: 7500, 18.0: 6200}, 25),
    ({9.0: 7500, 15.0: 7500, 21.0: 5500}, 0), ({9.0: 7500, 15.0: 7500, 21.0: 5500}, 25),
    ({8.0: 6000, 20.0: 6000, 30.0: 4000}, 0), ({6.0: 7000, 16.0: 7000, 22.0: 5000}, 0)])
def test_the_c182t_vnv_crosses_each_constraint_at_its_altitude(constraints, slows):
    # a VSR that falls below 300 ft/min on the way down, as the aircraft slows, or with a constraint reached or level
    # with the one before, leaves VNV with the constraint: not through it to the altitude selected below. The rate at a
    # fix lasts until the next recalculation, up to 30 s, but ends at once where the VSR does. A level segment's end may
    # be crossed lower, by a minute of the next descent, whose VSR comes that early
    fixes = list(constraints)
    at, low = fly(9000, 3000, constraints, slows)
    assert all(altitude > constraints[fix] - 100 for fix, altitude in low.items())
    for fix, altitude in at.items():
        level_end = constraints[fix] in [constraints[d] for d in fixes[:fixes.index(fix)]]
        assert constraints[fix] - (750 if level_end else 200) < altitude < constraints[fix] + 200, fix


@pytest.mark.parametrize("key", ["black-square-bonanza", "gns", "gtn", "carenado-c182t"])
@pytest.mark.parametrize("reverse", [False, True])
def test_vnv_left_on_while_mobiflight_was_stopped_ends_without_a_rate(key, reverse):
    # overdue by more than 30 s: the lights did not run since, and VS on the same rate is another descent's
    lit = [PROFILES[key].LEDS[light] for light in (lights.FOLLOW[::-1] if reverse else lights.FOLLOW)] * 2
    for late, follows in ((29, True), (31, False), (900, False)):
        state = {**flight(7000, 4000, gps=5, tds=5), **_IN_VS, **FOLLOWING, "E:SIMULATION TIME": AT + 30 + late}
        sent = []
        for code in lit:
            out = run(f"{code} (>L:Out)", state, default=0)
            state.update(out)
            sent += [v for name, v in out if name == "K:AP_VS_VAR_SET_ENGLISH"]
        assert (sent, state[f"L:{vnv.VNV_ACTIVE}"]) == (([-1200], 1) if follows else ([], 0)), late


@pytest.mark.parametrize("key", sorted(set(VNV) - {BONANZA}))
def test_shift_vnv_is_vnv(key):
    # VNV has no amber legend: a stray SHIFT changes nothing (controls.md), also in a profile joined from the parts
    assert FAMILIES[key].DEVICE[1]["S_VNV"] == FAMILIES[key].DEVICE[1]["VNV"]
    joined = model.compose("x", shared.KAP140_AUTOPILOT, shared.BENDIX_KING, *navigators("gtn750-tds1", "gns430"))
    assert joined.DEVICE[1]["S_VNV"] == joined.DEVICE[1]["VNV"]


# ---------------- the IFR-1's detents and holds ----------------
@pytest.mark.parametrize("key", ["black-square-bonanza", "gns", "gtn", "carenado-c182t"])
def test_a_rate_detent_stops_vnv_before_settle_but_an_altitude_detent_does_not(key):
    p = PROFILES[key]
    for ring, window, swap in itertools.product(hardware.KNOB, (False, True), (False, True)):
        state = {**VS_ENGAGED, SIM_TIME: 1000.5, f"L:{vnv.VNV_ACTIVE}": 1, f"L:{vnv.VNV_RATE}": -400,
                 f"L:{vnv.VNV_NEXT}": 1030, f"L:{vnv.VNV_SETTLED}": 0,
                 f"L:{autopilots.AP_MODE}": 1, f"L:{autopilots.AP_WINDOW}": 1005 if window else 0,
                 f"L:{hardware.state_var('AP')}": int(swap)}
        sent = press(state, p.DEVICE[f"Button_AP_{ring}"])
        rate = window != swap
        assert state[f"L:{vnv.VNV_ACTIVE}"] == (not rate)
        assert events(sent)
        if rate:
            state.update({SIM_TIME: 1001.1, "AUTOPILOT VERTICAL HOLD VAR:1": -300})
            assert run(vnv.settle(), state) == []


def test_bonanza_altitude_and_pitch_steps_with_swap_do_not_cancel_vnv():
    ring = PROFILES["black-square-bonanza"].DEVICE["Button_AP_II"]
    for alt, vs, expected in ((1, 1, ("K:AP_ALT_VAR_INC", 100)), (0, 0, ("K:AP_PITCH_REF_INC_UP", None))):
        state = {**VS_ENGAGED, f"L:{autopilots.AP_MODE}": vs, "AUTOPILOT ALTITUDE LOCK": alt,
                 "AUTOPILOT VERTICAL HOLD": vs, "AUTOPILOT PITCH HOLD": 1, f"L:{vnv.VNV_ACTIVE}": 1,
                 f"L:{hardware.state_var('AP')}": 1}
        assert press(state, ring) == [expected]
        assert state[f"L:{vnv.VNV_ACTIVE}"] == 1


@pytest.mark.parametrize("key", ["black-square-bonanza", "gns", "gtn", "carenado-c182t"])
@pytest.mark.parametrize("reverse", [False, True])
def test_vnv_recalculation_respects_manual_changes_in_either_light_order(key, reverse):
    p = PROFILES[key]
    for master, actual, expected in ((0, -400, []), (1, -700, []), (1, -400, [-1200])):
        state = {**SPEEDS, **VS_ENGAGED, SIM_TIME: 1030.02, "AUTOPILOT MASTER": master,
                 "AUTOPILOT VERTICAL HOLD VAR:1": actual, f"L:{vnv.VNV_ACTIVE}": 1,
                 f"L:{vnv.VNV_RATE}": -400, f"L:{vnv.VNV_NEXT}": 1030, f"L:{vnv.VNV_DUE}": 1000,
                 "INDICATED ALTITUDE": 7000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000,
                 "GROUND VELOCITY": 120, "GPS WP DISTANCE": 5}
        written = []
        order = lights.FOLLOW[::-1] if reverse else lights.FOLLOW
        for light in order * 2:
            sent = run(f"{p.LEDS[light]} (>L:Out)", state, default=0)
            written.extend(v for n, v in sent if n == "K:AP_VS_VAR_SET_ENGLISH")
            state.update(sent)
        assert written == expected
        assert state[f"L:{vnv.VNV_ACTIVE}"] == bool(expected)


@pytest.mark.parametrize("key", ["gns", "gtn", "carenado-c182t"])
def test_the_kap_140s_vnv_held_sets_its_rate_again_as_it_is_let_go(key):
    # as the tables' (test_vnv_sets_its_rate_again_as_it_is_let_go): VS and the rate at once when held, the rate again a
    # frame later, as the key is let go after the hold; a tap sends nothing, and a release before the hold no second
    # rate
    entry = PROFILES[key].DEVICE["Button_AP_CRSR"]
    sim = {"INDICATED ALTITUDE": 8000, "AUTOPILOT ALTITUDE LOCK VAR:1": 4000, "GROUND VELOCITY": 120,
           "GPS WP DISTANCE": 20, "L:TDSGTNXI_NextWaypointDistanceNM": 20, "L:WTAP_VNAV_Required_VS": 0,
           "AUTOPILOT MASTER": 1, "AUTOPILOT ALTITUDE LOCK": 1, **SPEEDS}
    state = dict(sim)
    press(state, entry)
    held = events(press(state, entry, "hold"))
    assert ("K:AP_PANEL_VS_ON", 0) in held and held[-1] == ("K:AP_VS_VAR_SET_ENGLISH", -400)   # 4000 ft, 10 min
    assert events(press(state, entry, "long")) == [("K:AP_VS_VAR_SET_ENGLISH", -400)]
    assert press(state, entry, "release") == []                          # once
    assert state.get(f"L:{autopilots.AP_WINDOW}", 0) == 0                        # and no tap after the hold
    state = {**sim, **VS_ENGAGED}
    press(state, entry)
    assert press(state, entry, "release") == []
    assert state[f"L:{autopilots.AP_WINDOW}"] == state[SIM_TIME] + autopilots.WINDOW_S
    assert PROFILES["cows-da40"].USES["Button_FMS1_VNAV"]["key"].source == ifr1.Panel(1, "VNV")
    assert PROFILES["carenado-c182t"].USES["Button_FMS1_VNAV"]["key"].source.code == (
        FAMILIES["carenado-c182t"].DEVICE[1]["VNV"]["press"])
