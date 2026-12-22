"""The vertical speed calculator VNV is for an autopilot without VNAV (the KAP 140, the KFC 150): the code of its
press (descent()), the IFR-1's recalculation and settling (follow(), settle()) and the KAP 140's push of two steps
(kap140_push()), with the L: variables they keep (VNV_*)."""
from mobiflight.families.model import GPS_DISTANCE
from mobiflight.families.rpn import NOW, k

# ---------------- VNV without VNAV: the vertical speed calculator ----------------
# For an autopilot without VNAV (the KAP 140, the KFC 150), VNV works out the vertical speed that reaches the selected
# altitude at the navigator's active waypoint: Δ / (distance / ground speed in minutes), up or down. Δ is the selected
# altitude (AUTOPILOT ALTITUDE LOCK VAR:1, the slot the sim's SimPlane.js names the selected one, which KAP140.js leaves
# alone in ALT hold, where it holds its altitude in slot 2) less the altimeter's (INDICATED ALTITUDE); the ground speed
# is the aircraft's own (GROUND VELOCITY), whatever the navigator. It rounds the rate to 100 ft/min, keeps it between
# 300 and 1500 ft/min down or 2000 ft/min up and sets it with the SDK's AP_VS_VAR_SET_ENGLISH, after the autopilot's
# code that enters VS (before) or before the one that engages it (after), so the autopilot flies VS at that rate: the
# KAP 140 takes the present vertical speed as it enters VS, and the KAS 297B's VS ENG takes the rate it shows. These
# autopilots hold a rate with no care for the airspeed, so VNV guards it by the aircraft's own speeds (_GUARDS): a climb
# only at 1.3 times the stall speed or faster, a descent only below 95 % of Vne. It does nothing without a distance, at
# 30 knots or less (below which TDS's GTNXi and Working Title's VNAV work out no times or rates either) or within 100 ft
# of the selected altitude. After a press it follows: follow() works the rate out anew every 30 s, run over and over by
# the IFR-1's lights. The distance is the first above 0 of distances (RPN reads, in nautical miles), which the
# navigators declare: TDS's GTNXi's (gtn.py), or the simulator's GPS WP DISTANCE, which Working Title's GNS and G1000
# NXi write from their own LNAV (GpsSynchronizer.ts in microsoft/msfs-avionics-mirror's sdk/autopilot, run by the GNS's
# MainScreen.tsx and the NXi's WTG1000_MFD.tsx); Working Title publishes no L: variable of its own for it. A profile
# reads its navigators' (the autopilot part's VNV, model.compose). A required rate (required: an RPN read in ft/min, 0
# for none, as the G1000 NXi gives one, g1000.py) goes first when it is a descent of 300 ft/min or more and the selected
# altitude is below; a smaller one, as for a constraint far ahead, gives way to the rate worked out, but not in a
# descent already on it (on_required()), which would dive through the constraint to the selected altitude. VNV and
# SHIFT, VNV are the same: the key has no amber legend, so a stray SHIFT changes nothing.
_SET_VS = k("AP_VS_VAR_SET_ENGLISH")
_SELECTED = "(A:AUTOPILOT ALTITUDE LOCK VAR:1, feet)"
# the speed guards, from the aircraft's own data, read once into registers: 6 is 1 for a climb too slow (below 1.3
# times the stall speed, clean), 5 is 1 for a descent too fast (at 95 % of Vne, the airspeed indicator's barber pole,
# or faster; register 7 holds that speed). A speed the aircraft does not give (0) guards nothing: a barber pole of 0
# must not stop every descent
_GUARDS = ("(A:AIRSPEED INDICATED, knots) s5 (A:DESIGN SPEED VS1, knots) 1.3 * < sp6 "
           "(A:AIRSPEED BARBER POLE, knots) 0.95 * s7 0 > l5 l7 < ! and sp5")
# what VNV keeps for the recalculation (follow()): that it follows, the rate it set last (ft/min, signed) and when it
# next works the rate out (seconds of the sim's clock)
VNV_ACTIVE, VNV_RATE, VNV_NEXT = "AvPanel_VNV", "AvPanel_VNV_Rate", "AvPanel_VNV_Next"
# VNV_ACTIVE's value while VNV follows the required rate, 1 otherwise (on_required()): read as a number where the two
# differ, as a flag elsewhere
VNV_ON_REQUIRED = 2
# the flight plan leg of the constraint ahead, -1 for none: the G1000 NXi's, beside its required rate
# (GarminVNavComputer.ts), which it leaves at 0 with a constraint ahead too: at or below its altitude, or less than
# 100 ft/min above it
_CONSTRAINT = "(L:WTAP_VNav_Constraint_Leg_Index, Number)"
# the VNV_NEXT settle() has looked at last, or a recalculation set (follow()), 0 while VNV is off: a press since, of
# either device's (VNV_NEXT moved), is looked at once more
VNV_SETTLED = "AvPanel_VNV_Settled"
# A proposed rate and whether it ends VNV, for this deadline only. Moving VNV_NEXT invalidates it.
VNV_DUE, VNV_PROPOSED, VNV_END = "AvPanel_VNV_Due", "AvPanel_VNV_Proposed", "AvPanel_VNV_End"
VNV_TARGET = "AvPanel_VNV_Target"
VNV_INTERVAL = 30           # seconds between recalculations
_GRACE = 5                  # seconds after a rate is set before follow() looks whether VS still holds it
_SETTLE_S = 1               # seconds after a rate is set before settle() looks whether VS took it


def _rate(distances, required, selected=_SELECTED, keeps=False):
    """The vertical speed to the selected altitude at the active waypoint, by registers 0 (Δ, ft), 1 (the distance,
    nm), 2 (the ground speed, kt) and 3 (the rate, ft/min, signed: below 0 a descent), then register 4: the rate
    rounded to 100 ft/min and kept between 300 and 1500 ft/min down or 2000 ft/min up; and the speed guards in 5 and 6
    (_GUARDS). The required rate (a descent) goes first in a descent of 300 ft/min or more; without one the rate is
    worked out alone, the test that would give way to it left out, so the code stays short. keeps (the
    recalculation's): a descent already on the required rate (VNV_ON_REQUIRED) stays on it below 300 ft/min too, to
    its nearest 100 ft/min, and levels off (0) while there is none. Leaves nothing on the stack."""
    first, *rest = distances
    worked_out = "l0 l2 * l1 60 * /"
    keep, least = "", "300"
    if required and keeps:
        # register 7 (the guards' afterwards): 0 while it stays on the required rate; -1 rounds to 0 but counts as a
        # descent to _FLYABLE
        keep = f"(L:{VNV_ACTIVE}, Number) {VNV_ON_REQUIRED} < l0 0 > or sp7 "
        worked_out = f"{required} s3 neg 300 < l7 and l0 0 > or if{{ {worked_out} }} els{{ l3 1 neg min }}"
        least = "300 l7 *"
    elif required:
        worked_out = f"{required} s3 neg 300 < l0 0 > or if{{ {worked_out} }} els{{ l3 }}"
    return " ".join([
        f"{first} sp1", *(f"l1 0 > ! if{{ {d} sp1 }}" for d in rest),
        f"{selected} (A:INDICATED ALTITUDE, feet) - sp0 {keep}(A:GROUND VELOCITY, knots) s2 30 >",
        f"l1 0 > and if{{ {worked_out} }} els{{ 0 }}",
        f"s3 abs 100 / near 100 * {least} max l3 0 < if{{ 1500 min neg }} els{{ 2000 min }} sp4", _GUARDS,
    ])


# a rate worked out by _rate() that VNV may fly: more than 100 ft to go, a descent not too fast, a climb not too slow
_FLYABLE = "l3 l0 abs 100 > and l3 0 < if{ l5 } els{ l6 } ! and"


def _fly(before="", after="", start=True, now=NOW):
    """Register 4's rate set between the autopilot's codes before and after, kept for follow(); start: also starts
    following. The periodic recalculation reuses its clock reading (now) and is already following."""
    return " ".join(filter(None, (before, f"l4 {_SET_VS}", after, f"l4 (>L:{VNV_RATE})",
                                  f"1 (>L:{VNV_ACTIVE})" if start else "",
                                  f"{now} {VNV_INTERVAL} + (>L:{VNV_NEXT})")))


def descent(before="", after="", distances=(GPS_DISTANCE,), required=None):
    """VNV's code: the vertical speed to the selected altitude at the active waypoint (_rate()), set between the
    autopilot's codes before and after when it may be flown (_FLYABLE), and followed from then on (follow())"""
    return f"{_rate(distances, required)} {_FLYABLE} if{{ {_fly(before, after)} }}"


_STOP = f"0 (>L:{VNV_ACTIVE})"
_ENGAGED_VS = "(A:AUTOPILOT VERTICAL HOLD, Bool) (A:AUTOPILOT MASTER, Bool) and"
_DIFFERENCE = f"(A:AUTOPILOT VERTICAL HOLD VAR:1, feet per minute) (L:{VNV_RATE}, Number) s4 - abs 50 >"
_BLOCKED = "l4 0 > l6 and l4 0 < l5 and or"   # the rate in register 4 against the current speed guards


def settle():
    """VNV's rate set once more as VS engages with another, run over and over (the IFR-1's AP HDG light): a press
    from ALT hold enters VS by the autopilot's own key (the KAS 297B's VS ENG), which takes the rate it showed, not
    VNV's, set in the same code (from ALT hold it shows the altitude); follow() would then stop VNV, its rate never
    flown, where a second press sets it. So after a press (VNV_NEXT moved since it last looked, VNV_SETTLED), from
    _SETTLE_S on, as the KAS 297B may write its rate a frame after VS engages, and within _GRACE, once VS is engaged
    with the autopilot on it looks once. If VS holds another rate it sets VNV's again. After that a turn of
    yours stays. A recalculation moves VNV_NEXT too, but it runs only once VNV_NEXT has passed, so moves it on by
    more than VNV_INTERVAL, where a press while VNV follows moves it by less: settle() takes its rate as settled
    without a look, so a turn of yours in the second after it stays (follow() then stops VNV). After VNV stopped,
    VNV_SETTLED is 0, so the next press is one. The press's code stays the panel's (the tables), so a press of the
    panel's flown with the IFR-1 counts too, and the recalculation's code has no room for a mark of its own.
    Nothing before the rate was set (the sim's clock gone back, a flight loaded: follow() stops VNV), and a press in a
    flight's first _GRACE seconds is taken as settled without a look: the sim's clock starts anew with each flight,
    so one loaded within seconds of a press in the flight before would find that press ahead, before follow()
    stopped VNV; settled, so the recalculation after it is one. Leaves nothing on the stack."""
    # Cache the two deadlines in registers 1 and 2. A retry is a new write, so check the speed again
    # even inside the grace period. Don't restore a rate toward an altitude already reached or passed.
    wrong_way = f"{_SELECTED} (A:INDICATED ALTITUDE, feet) - l4 0 < if{{ neg }} 100 > !"
    settled = f"l1 (>L:{VNV_SETTLED})"
    return " ".join([
        f"(L:{VNV_SETTLED}, Number) sp2 (L:{VNV_ACTIVE}, Bool) ! if{{ l2 if{{ 0 (>L:{VNV_SETTLED}) }} }}",
        f"els{{ (L:{VNV_NEXT}, Number) s1 l2 == ! if{{",
        f"l1 l2 - {VNV_INTERVAL} > l2 and l1 {VNV_INTERVAL + _GRACE} > ! or if{{ {settled} }}",
        f"els{{ l1 {NOW} - sp0 l0 {VNV_INTERVAL - _SETTLE_S} < l0 0 > and if{{",
        f"l0 {VNV_INTERVAL - _GRACE} > ! if{{ {settled} }} els{{ {_ENGAGED_VS} if{{",
        f"{_DIFFERENCE} if{{",
        f"{_GUARDS} {_BLOCKED} {wrong_way} or if{{ {_STOP} }} els{{ l4 {_SET_VS} }} }} {settled} }} }} }} }} }} }}",
    ])


# the registers follow()'s watch leaves for the AP VS light's read after it (lights.blink()): the sim's clock, VS, and
# VS with the autopilot on
FOLLOW_CLOCK, FOLLOW_VS, FOLLOW_VS_ON = 8, 9, 2


def follow(distances=(GPS_DISTANCE,), required=None):
    """The recalculation after VNV, in two codes run over and over (the IFR-1's AP lights), each short enough
    for MobiFlight's message: (watch, update). watch stops at once when the sim's clock has gone back (a flight loaded
    at an earlier time: VNV_NEXT would otherwise lie far ahead), and from _GRACE seconds after a rate is set when VS
    ends (the altitude captured, another mode, the autopilot off) or holds another rate than the one set (changed by
    hand), and with a speed guard: a climb too slow levels off (0 ft/min), a descent too fast eases to 300 ft/min
    (_GUARDS). update proposes a rate for the current deadline once it passes. Only watch sends it, after
    checking the actual rate and autopilot state in the same code. The lights can run in either order. If watch
    runs first it takes the proposal on its next poll. A press or a recalculation moves VNV_NEXT and invalidates
    the old proposal. A change of selected altitude also needs a fresh proposal. Each leaves nothing on the
    stack. The AP VS light reuses the clock, VS and VS with AP on (FOLLOW_CLOCK and so on) to fit in the same
    message."""
    # Compare clock + interval with the deadline to avoid subtraction rounding. Only the test for
    # disengagement or a different rate has a grace period. A speed guard on the rate actually held
    # acts immediately. Check a proposed reversal against the new direction too, at the time of writing.
    watch = " ".join([
        f"{NOW} sp{FOLLOW_CLOCK} (A:AUTOPILOT VERTICAL HOLD, Bool) s{FOLLOW_VS} (A:AUTOPILOT MASTER, Bool) and",
        f"sp{FOLLOW_VS_ON}",
        f"(L:{VNV_ACTIVE}, Bool) if{{ l8 {VNV_INTERVAL} + (L:{VNV_NEXT}, Number) s1 <",
        f"l2 {_DIFFERENCE} ! and s0 ! l8 l1 {VNV_INTERVAL - _GRACE} - > and or if{{ {_STOP} }}",
        f"els{{ l0 if{{ {_GUARDS} {_BLOCKED} if{{ l4 0 < 300 * neg {_SET_VS} {_STOP} }}",
        f"els{{ l8 l1 > l1 (L:{VNV_DUE}, Number) == and",
        f"{_SELECTED} (L:{VNV_TARGET}, Number) == and if{{ (L:{VNV_PROPOSED}, Number) sp4",
        f"{_BLOCKED} s0 (L:{VNV_END}, Bool) or if{{ {_STOP} }} l0 ! if{{",
        f"{_fly(start=False, now='l8')} }} }} }} }} }} }}",
    ])
    # If the rate cannot be flown, ease toward the selected altitude at 300 ft/min, or level off in a slow
    # climb. The sign is (climb not too slow) minus (descent). Write the deadline last.
    ease = "l0 0 > l6 ! and l0 0 < - 300 * sp4"
    # Overdue by more than another interval, MobiFlight was stopped meanwhile: VNV does not start again by itself.
    update = (f"(L:{VNV_ACTIVE}, Bool) {NOW} (L:{VNV_NEXT}, Number) s8 > and if{{ "
              f"{NOW} l8 - {VNV_INTERVAL} > if{{ {_STOP} }} "
              f"{_rate(distances, required, _SELECTED + ' s9', keeps=True)} {_FLYABLE} ! if{{ {ease} 1 }} els{{ 0 }} "
              f"(>L:{VNV_END}) l9 (>L:{VNV_TARGET}) "
              f"l4 (>L:{VNV_PROPOSED}) l8 (>L:{VNV_DUE}) }}")
    return watch, update


def on_required(required):
    """Whether VNV follows the required rate, kept in VNV_ACTIVE and run over and over (the IFR-1's AP APR light, as
    follow()'s two have no room): VNV_ON_REQUIRED from a descent of 300 ft/min or more on, so the recalculation stays
    with it below that (_rate()), until no constraint is ahead (_CONSTRAINT). A press writes 1, so it chooses anew.
    As the required rate ends in a descent on it with a constraint still ahead, the recalculation is due at once
    rather than up to VNV_INTERVAL later, below the constraint: VNV_NEXT a second ago, and VNV_SETTLED before that, so
    settle() takes it for no press. Past the last constraint it comes at its time: the NXi may write the distance to
    the next fix after its required rate. Leaves nothing on the stack."""
    ended = (f"(L:{VNV_ACTIVE}, Number) {VNV_ON_REQUIRED} == {required} 0 == and (L:{VNV_RATE}, Number) 0 < and "
             f"(L:{VNV_NEXT}, Number) {NOW} > and")
    return (f"(L:{VNV_ACTIVE}, Number) s0 if{{ {required} neg 300 < ! l0 {VNV_ON_REQUIRED} == or "
            f"{_CONSTRAINT} 0 < ! and 1 + (>L:{VNV_ACTIVE}) "
            f"{ended} if{{ {NOW} 1 - s0 (>L:{VNV_NEXT}) l0 {VNV_INTERVAL} - (>L:{VNV_SETTLED}) }} }}")


# the KAP 140 flies VS whenever it is engaged without ALT: VNV leaves ALT hold as its ALT key does, which the sim's
# KAP140.js turns into AP_PANEL_VS_ON with the autopilot engaged. VNV sends that event itself, ahead of the rate: an
# H: event runs in the gauge after the code's K: events, so its VS would take the present vertical speed after the
# rate. The rate it holds is assumed to be the simulator's, which AP_VS_VAR_SET_ENGLISH sets. Behind Working Title's
# G1000 NXi or GNS, their autopilot state manager takes AP_PANEL_VS_ON and enters VS a frame later, its VS director
# then writing the present vertical speed over the rate (GarminAPStateManager.ts, APVSDirector.ts in
# microsoft/msfs-avionics-mirror): VNV sets the rate again as the key is let go (to check in the sim:
# docs/checks.md, KAP 140).
_FROM_ALT = "(A:AUTOPILOT ALTITUDE LOCK, Bool) and if{ 0 (>K:AP_PANEL_VS_ON) }"
KAP140_VS = f"(A:AUTOPILOT MASTER, Bool) {_FROM_ALT}"


def KAP140_VNV(**kwargs):    # named as the other autopilots' VNV
    """VNV's entry, of the distances and required rate (model.compose): VS and the rate pressed, the rate again let
    go"""
    return {"press": descent(before=KAP140_VS, **kwargs), "release": descent(**kwargs)}


def kap140_push(flag, tap, distances=(GPS_DISTANCE,), required=None):
    """The IFR-1 AP push. The flag is 1 until the hold fires, then the deadline of a successful
    start, or 0 if cancelled or refused. A long release can beat MobiFlight's timer. Start once in
    that case. Otherwise only repeat the rate of this hold, before settle() takes over, without
    restarting VNV or postponing its next check. Register 9 survives _rate()."""
    read, clear = f"(L:{flag}, Number)", f"0 (>L:{flag})"
    remember = f"(L:{VNV_NEXT}, Number) (>L:{flag})"
    start = _fly(KAP140_VS)
    rate = _rate(distances, required)
    hold = f"{read} 1 == if{{ {clear} {rate} {_FLYABLE} if{{ {start} {remember} }} }}"
    # Keep the press mark on the stack through _rate(). After the first second settle() owns
    # any correction, so releasing a long hold cannot overwrite an already settled rate.
    retry = (f"l9 (L:{VNV_NEXT}, Number) == (L:{VNV_ACTIVE}, Bool) and (A:AUTOPILOT MASTER, Bool) s2 and "
             f"l4 (L:{VNV_RATE}, Number) == and "
             f"l9 {NOW} s8 - {VNV_INTERVAL - _SETTLE_S} > and l8 {VNV_INTERVAL} + l9 < ! and")
    long = (f"{read} s9 {clear} {rate} 1 == s7 {retry} or {_FLYABLE} and if{{ "
            f"l7 if{{ l2 {_FROM_ALT} 1 (>L:{VNV_ACTIVE}) l8 {VNV_INTERVAL} + (>L:{VNV_NEXT}) "
            f"l4 (>L:{VNV_RATE}) }} l4 {_SET_VS} }}")
    return {"press": f"1 (>L:{flag})", "hold": hold, "long": long,
            "release": f"{read} 1 == if{{ {tap} }} {clear}"}
