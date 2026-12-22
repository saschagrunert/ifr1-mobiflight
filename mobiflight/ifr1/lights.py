"""The IFR-1's six AP lights (leds()): each light's read, with the codes MobiFlight runs over and over beside it: VNV's
recalculation (FOLLOW, SETTLE), the AP rings' window (autopilots.window_watch()) and an aircraft's own (settings).
"""
import re

from mobiflight import mfproj
from mobiflight.families import aircraft, rpn, vnv
from mobiflight.ifr1 import settings
from mobiflight.ifr1.autopilots import AUTOPILOTS, FLAG, STALE_S, blinking, window_watch
from mobiflight.ifr1.hardware import STATE
from mobiflight.ifr1.panel_map import part

# the DA40's standby altimeter following the PFD after a BARO step (standby_follow()): the sim's time it follows until,
# and for how long a step makes it follow (s)
STANDBY_FOLLOW = f"{STATE}StandbyFollow"
STANDBY_FOLLOW_S = 2
FOLLOW_PFD = f"{rpn.NOW} {STANDBY_FOLLOW_S} + (>L:{STANDBY_FOLLOW})"      # what a step starts it with


def standby_follow():
    """The code ahead of the light of settings.Aircraft.STANDBY_FOLLOWS: while STANDBY_FOLLOW is ahead of the sim's
    time, the standby set to the PFD's setting; one more than a second over STANDBY_FOLLOW_S ahead (a flight reloaded,
    which starts the sim's clock again) cleared. Leaves nothing on the stack."""
    return (f"(L:{STANDBY_FOLLOW}, Number) {rpn.NOW} - s0 0 > if{{ l0 {STANDBY_FOLLOW_S + STALE_S} > "
            f"if{{ 0 (>L:{STANDBY_FOLLOW}) }} els{{ {aircraft.STANDBY_TO_PFD} }} }}")


# ---------------- the lights ----------------
READS = re.compile(r"\([AL]:([^),]+)")           # the variables a light reads
# the lights that also carry VNV's recalculation (vnv.follow()), as MobiFlight runs a light's code over and over:
# the AP VS light watches the rate and the speed guards, the AP ALT light works the rate out anew. While VNV follows,
# the AP VS light blinks, half a second on and half off by the sim's clock (blink()), and shows its flag again after.
FOLLOW = ("AP VS", "AP ALT")
SETTLE = "AP HDG"           # the light whose code carries VNV's rate set once more as VS engages (vnv.settle())
# the light whose code forgets what the flight before kept (rpn.forget()), by the sim's clock it saw last (FORGET_AT),
# and where VNV reads a required rate notes whether it follows it (vnv.on_required())
FORGET, FORGET_AT = "AP APR", f"{STATE}Clock"


def blink(autopilot):
    """Blink when VNV follows with VS engaged. Otherwise show the autopilot's usual VS indication."""
    # vnv.follow() already read VS, the master and the clock. This replaces the autopilot's own read, so it would
    # drop the Garmin AP VS light's FLC blink: no Garmin autopilot has the calculator (its VNV is VNAV).
    ap = AUTOPILOTS[autopilot]
    if ap.leds["AP VS"] != FLAG["AP VS"] and not ap.blink_engaged:
        raise ValueError(f"{autopilot}: VNV's blink would replace its own AP VS read")
    read = vnv.FOLLOW_VS_ON if ap.blink_engaged else vnv.FOLLOW_VS
    return f"l{read} (L:{vnv.VNV_ACTIVE}, Bool) if{{ {blinking(f'l{vnv.FOLLOW_CLOCK}')} * }}"


def leds(family, key=None):
    """{light: code} of a profile (Autopilot.leds), with VNV's recalculation ahead of the two lights of
    FOLLOW where its VNV is the vertical speed calculator (family.VNV_ARGS), and its rate set once more as VS engages
    ahead of SETTLE's (vnv.settle(): those two lights' codes have no room left), what the flight before kept
    forgotten and VNV's required rate noted ahead of FORGET's, the AP rings' window watched ahead of the AP Master
    light (window_watch()), and in the profile of key the standby following the PFD ahead of
    its light of STANDBY_FOLLOWS (standby_follow()) and the displays kept full ahead of its light of DISPLAYS_FULL
    (aircraft.C182T_DISPLAYS): each leaves nothing on the stack, so the light still shows its
    read, but for the AP VS light's blinking while VNV follows (blink())"""
    autopilot = part(family, "autopilot")
    out = dict(AUTOPILOTS[autopilot].leds)
    if family.VNV_ARGS:
        for light, code in zip(FOLLOW, vnv.follow(**family.VNV_ARGS), strict=True):
            read = blink(autopilot) if light == "AP VS" else out[light]
            out[light] = f"{code} {read}"
        out[SETTLE] = f"{vnv.settle()} {out[SETTLE]}"
        if required := family.VNV_ARGS["required"]:
            out[FORGET] = f"{vnv.on_required(required)} {out[FORGET]}"
    codes = " ".join(code for buttons in family.DEVICE.values() for entry in buttons.values()
                     for code in mfproj.actions(entry).values())
    out[FORGET] = f"{rpn.forget(codes, FORGET_AT)} {out[FORGET]}"
    out["AP Master"] = f"{window_watch(autopilot)} {out['AP Master']}"
    own = settings.of(key)
    if light := own.STANDBY_FOLLOWS:
        out[light] = f"{standby_follow()} {out[light]}"
    if light := own.DISPLAYS_FULL:
        out[light] = f"{aircraft.C182T_DISPLAYS} {out[light]}"
    return out


def light_name(ifr1_profile, light):
    """An AP light item's name in MobiFlight's list: the flags it shows, VNV's codes where it carries one, what the
    flight before kept forgotten on FORGET, and the AP rings' window on the AP Master light"""
    flags = ", ".join(dict.fromkeys(READS.findall(AUTOPILOTS[ifr1_profile.AUTOPILOT].leds[light])))
    vnv_args = ifr1_profile.FAMILY.VNV_ARGS
    follows = "; VNV recalculation" if vnv_args and light in FOLLOW else "; VNV's rate as VS engages" if (
        vnv_args and light == SETTLE) else "; VNV on the VSR" if (
        vnv_args and vnv_args["required"] and light == FORGET) else ""
    forgets = "; the flight before's settings forgotten" if light == FORGET else ""
    window = "; AP rings' window" if light == "AP Master" else ""
    own = settings.of(ifr1_profile.KEY)
    standby = "; standby altimeter follows the PFD" if light == own.STANDBY_FOLLOWS else ""
    displays = "; G1000 displays kept full" if light == own.DISPLAYS_FULL else ""
    return f"{light} light: {flags}{follows}{forgets}{window}{standby}{displays}"
