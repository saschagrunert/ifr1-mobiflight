"""The IFR-1's rules per autopilot (Autopilot, AUTOPILOTS, by the autopilot part's key): what VS held and ⇆ held in
HDG send, the AP rings with ⇆ held, the vertical modes that open the rings' window (window_toggle(), window_watch())
and the AP lights' codes.
"""
from dataclasses import dataclass

from mobiflight.families import rpn, shared
from mobiflight.families.rpn import k
from mobiflight.ifr1.hardware import LIGHTS, STATE, state_var
from mobiflight.ifr1.sources import Own

# a deadline (an L: variable of the sim's time) further ahead than its span and this is a flight's before, the sim's
# clock having started again: cleared
STALE_S = 1


# ---------------- the autopilots ----------------
# steps of the panel's UP and DN a detent of the AP outer ring sends in its other layer (⇆ held, or in the window
# without ⇆, SWAPPED): 500 ft/min in VS (100 ft/min a step), 5 kt in FLC, five pitch steps, five altitude steps in ALT
# hold (the KAP 140's, or the Bonanza's 100 ft each); a quick change of the reference, as the inner ring trims it
AP_COARSE = 5
# the AP rings' window: for WINDOW_S after VS or FLC engages (from any key, the panel's, the cockpit's or VNV), after a
# tap of the AP knob's push, and after each detent in it, the rings swap their two layers, so they set the rate or
# speed at once, without ⇆, and with ⇆ held the altitude to level off at; after it, and as soon as the mode ends, they
# set the altitude again (knob()). L:AvPanelIFR1_APWindow keeps the sim's time it closes at (0: closed). The AP Master
# light's code, which MobiFlight runs over and over, opens it on a change into VS or FLC (window_watch()), as no key
# of the IFR-1 sees every way in (the AP VS and AP ALT lights' codes are long with VNV's recalculation); the push
# opens or closes it (window_toggle()). A change of the IFR-1's mode leaves it, so VS pressed in COM1 (the bottom row
# works in every mode but FMS1 and FMS2) still finds the rings on the rate in AP.
WINDOW_S = 5
AP_WINDOW = f"{STATE}APWindow"
AP_MODE = f"{STATE}APMode"           # the mode the light or knob saw last (Autopilot.mode)
_ENGAGED = "(A:AUTOPILOT MASTER, Bool) (A:AUTOPILOT FLIGHT DIRECTOR ACTIVE, Bool) or"
_VS_ENGAGED = f"(A:AUTOPILOT VERTICAL HOLD, Bool) {_ENGAGED} and"
_GARMIN_MODE = (f"(A:AUTOPILOT VERTICAL HOLD, Bool) (A:AUTOPILOT FLIGHT LEVEL CHANGE, Bool) 2 * + "
                f"{_ENGAGED} *")
# the KAP 140's vertical mode with the autopilot on: 1 in VS, -1 in ALT hold or on the glideslope, else (the frames
# between two modes) the one seen before; 0 with the autopilot off
_KAP140_MODE = (f"(A:AUTOPILOT MASTER, Bool) if{{ (A:AUTOPILOT VERTICAL HOLD, Bool) (A:AUTOPILOT ALTITUDE LOCK, Bool) "
                f"(A:AUTOPILOT GLIDESLOPE ACTIVE, Bool) or - sp1 l1 ! if{{ (L:{AP_MODE}, Number) sp1 }} l1 }} "
                f"els{{ 0 }}")

# what each light shows (Autopilot.leds): the sim's autopilot flags, which Garmin's autopilot (Working Title's
# directors), the KAP 140 (the sim's KAP140.js) and Black Square's KFC 150 (its keys are the sim's autopilot events)
# are taken to keep, to check on the device (docs/checks.md). The KAP 140 has no flight director, so its mode
# lights go with the autopilot; the KAP 140's and KFC 150's APR light shows BC too, as their APR annunciator does
# with REV and BC. Working Title's autopilot, which Garmin's is built on and which its GNS and G1000 NXi may run behind
# a KAP 140 or the Bonanza's KFC 150, never sets AUTOPILOT APPROACH HOLD (it only reads it: APPublisher.ts), so the APR
# light also takes: with the KAP 140 and the KFC 150 AUTOPILOT APPROACH ACTIVE, on with the glideslope, the glidepath or
# BC armed or active, and off again as that mode ends (their directors' deactivate()); with the GFC 700 the glideslope's
# own two flags, armed and active, which the glidepath sets too and BC does not (APGSDirector.ts, APGPDirector.ts); with
# the GFC 500 the state its autopilot keeps of the APR key, on until the mode ends (GarminAutopilot.ts), which the G1000
# NXi leaves on after it (G1000Autopilot.ts leaves out the update that clears it). The GFC 500's NAV light takes the NAV
# key's state too, on where NAV1 LOCK goes off with a localizer captured from GPS and NAV is pressed after it; the G1000
# NXi never sets that one. Each read is 0 or 1 (a flag, and, or).
_FLAGS = dict(zip(LIGHTS, ("AUTOPILOT MASTER", "AUTOPILOT HEADING LOCK", "AUTOPILOT NAV1 LOCK",
                           "AUTOPILOT APPROACH HOLD", "AUTOPILOT ALTITUDE LOCK", "AUTOPILOT VERTICAL HOLD"),
                  strict=True))
FLAG = {light: f"(A:{flag}, Bool)" for light, flag in _FLAGS.items()}
_BC = "(A:AUTOPILOT BACKCOURSE HOLD, Bool) or"
_APR_OR_BC = f"{FLAG['AP APR']} (A:AUTOPILOT APPROACH ACTIVE, Bool) or {_BC}"
def blinking(now):
    """1 for half a second, 0 the next, of now (seconds, RPN)"""
    return f"{now} 2 * flr 2 %"


# Garmin's AP VS light blinks in FLC, which has no light of its own (the GFC 500's IAS mode too), as VNV's does
_GARMIN_VS = {"AP VS": f"(A:AUTOPILOT FLIGHT LEVEL CHANGE, Bool) if{{ {blinking(rpn.NOW)} }} els{{ {FLAG['AP VS']} }}"}
_GFC700_LEDS = {**FLAG, **_GARMIN_VS, "AP APR": f"{FLAG['AP APR']} (A:AUTOPILOT GLIDESLOPE ARM, Bool) or "
                                                "(A:AUTOPILOT GLIDESLOPE ACTIVE, Bool) or"}
_GFC500_LEDS = {**FLAG, **_GARMIN_VS, "AP NAV": f"{FLAG['AP NAV']} (L:WTAP_Garmin_Nav_Mode_On, Bool) or",
                "AP APR": f"{FLAG['AP APR']} (L:WTAP_Garmin_Approach_Mode_On, Bool) or"}
# Garmin's UP is nose up (shared.GARMIN_SHARED), which slows FLC; a ring turned clockwise speeds FLC up, as a knob
# turned clockwise raises what it sets, and steps VS and pitch up as UP does
_GARMIN_RINGS = (
    Own("VS up, IAS faster or pitch up",
        shared.reference(k("AP_VS_VAR_INC"), k("AP_PITCH_REF_INC_UP"), flc=k("AP_SPD_VAR_INC"))),
    Own("VS down, IAS slower or pitch down",
        shared.reference(k("AP_VS_VAR_DEC"), k("AP_PITCH_REF_INC_DN"), flc=k("AP_SPD_VAR_DEC"))))

# What the IFR-1 does by the profile's autopilot part (a profile's PARTS: AUTOPILOTS):
# - vs_hold: the VS key held in the bottom row, a panel button, None for nothing. ⇆ in AP only modifies its rings,
#   with no tap or hold: a detent that comes with its press goes out without it (docs/controls.md), and ⇆ let go
#   would then send its tap, as FLC, which switches FLC off when it is the mode;
# - hdg_hold: ⇆ held in HDG, a panel button, None for nothing: Garmin's LVL, where nothing else is (the Bonanza's
#   yaw damper goes there too, bonanza_extra());
# - rings: the AP rings' reference steps (↻, ↺) where they are not the panel's UP and DN, None;
# - speed: the name of its speed mode, which the AP rings' window takes as it takes VS, None for none;
# - vnav: whether FMS1's and FMS2's VNAV key is the panel's VNV: the GFC 700's and GFC 500's VNAV, as the IFR-1's
#   VNAV key reads, not the panel's amber VNAV, which in the G1000 NXi is the MFD's Detail softkey and in the G3X a
#   touchscreen function (the C182T's KAP 140 has no VNAV: its VNV is a calculator);
# - mode: the vertical mode the AP rings' window watches (window_watch()), a number: 0 for none, 1 for VS, 2 for the
#   speed mode, each with the autopilot or the flight director on (a VS flag left on with both off opens nothing, and
#   VS on the flight director alone, as the KFC 150's VS ENG with the autopilot off, opens it, so engaging the
#   autopilot after it changes nothing); the KAP 140 has no flight director, so the sim's FD flag is another
#   instrument's (the C182T's G1000) and only the autopilot in VS counts, as its AP VS light shows;
# - opens: the test, on a change of mode (l0 the mode seen, the variable AP_MODE the one before), that opens the
#   window: VS or the speed mode, but on the KAP 140 only VS from another mode of the autopilot engaged (-1), as
#   engaging the KAP 140 enters VS itself, where the rings would set the rate unasked;
# - window_from: what the cheat sheet says of how VS opens the window, after "engages";
# - leds: {light: read};
# - vs_key: the VS key in the bottom row, a source, where it is not the panel's VS (the KAP 140's, kap140_vs());
# - blink_engaged: whether the AP VS light blinks while VNV follows only with the autopilot on (lights.blink()), as
#   its leds show VS (the KAP 140's, which has no flight director).
@dataclass(frozen=True)
class Autopilot:
    """The IFR-1's rules for an autopilot (see above)"""
    vs_hold: str | None
    hdg_hold: str | None
    rings: tuple | None
    speed: str | None
    vnav: bool
    mode: str
    opens: str
    window_from: str
    leds: dict
    vs_key: object = None
    blink_engaged: bool = False
# the modes whose rings swap their two layers while their window (an L: variable of the sim's time) is open
SWAPPED = {"AP": AP_WINDOW}


def window_open(window):
    # Reject a deadline left by a previous flight even before the first light update.
    return f"(L:{window}, Number) {rpn.NOW} - s3 0 > l3 {WINDOW_S + STALE_S} > ! and"


def _extend(window):
    return f"{rpn.NOW} {WINDOW_S} + (>L:{window})"


def _reference(autopilot):
    return "rate or speed" if AUTOPILOTS[autopilot].speed else "rate"


def _modes(autopilot):
    speed = AUTOPILOTS[autopilot].speed
    return f"VS or {speed}" if speed else "VS"


def window_text(autopilot):
    """What the cheat sheet says of the AP rings' window, by the autopilot part"""
    return (f"for {WINDOW_S} s after {_modes(autopilot)} engages{AUTOPILOTS[autopilot].window_from} or a tap of the "
            f"knob push, the rings swap: the {_reference(autopilot)} without ⇆, the altitude with it; each turn "
            f"restarts the {WINDOW_S} s")


def window_toggle(autopilot):
    """Toggle on release, so even a detent before the next light update uses the new layer. Record
    the current mode too, so the watch won't mistake it for a subsequent change of mode."""
    toggle = (f"{AUTOPILOTS[autopilot].mode} s0 (>L:{AP_MODE}) l0 0 > {window_open(AP_WINDOW)} ! and "
              f"{rpn.NOW} {WINDOW_S} + * (>L:{AP_WINDOW})")
    return Own(f"in {_modes(autopilot)}: rings on the {_reference(autopilot)} for {WINDOW_S} s, or back to the "
               "altitude", toggle)


def kap140_vs():
    """Select the rate directly after AP engagement. If VS is already active, leave its rate alone.
    Otherwise wait for VS to engage before swapping the rings. Never leave a captured glideslope."""
    code = (f"(A:AUTOPILOT MASTER, Bool) (A:AUTOPILOT GLIDESLOPE ACTIVE, Bool) ! and if{{ "
            f"(A:AUTOPILOT VERTICAL HOLD, Bool) (A:AUTOPILOT ALTITUDE LOCK, Bool) ! and if{{ "
            f"1 (>L:{AP_MODE}) {_extend(AP_WINDOW)} }} els{{ "
            f"1 neg (>L:{AP_MODE}) 0 (>L:{AP_WINDOW}) 0 (>K:AP_PANEL_VS_ON) }} }}")
    return Own(f"VS mode (AP on, not on glideslope); rings on the rate for {WINDOW_S} s", code)


AUTOPILOTS = {
    "gfc700": Autopilot("FLC", "LVL", _GARMIN_RINGS, "FLC", True, _GARMIN_MODE, "l0", "", _GFC700_LEDS),
    "gfc500": Autopilot("FLC", "LVL", _GARMIN_RINGS, "IAS", True, _GARMIN_MODE, "l0", "", _GFC500_LEDS),
    "kfc150": Autopilot("FD", None, None, None, False, _VS_ENGAGED, "l0", "", {**FLAG, "AP APR": _APR_OR_BC}),
    "kap140": Autopilot(None, None, None, None, False, _KAP140_MODE, f"l0 0 > (L:{AP_MODE}, Number) 0 < and",
                        " with the autopilot already on, a VS press",
                        {"AP Master": FLAG["AP Master"],
                         **{light: f"{FLAG['AP Master']} {read} and"
                            for light, read in {**FLAG, "AP APR": _APR_OR_BC}.items() if light != "AP Master"}},
                        vs_key=kap140_vs(), blink_engaged=True),
}


def window_watch(autopilot):
    """Ahead of the AP Master light, discard deadlines from an earlier flight, extend the window
    while ⇆ is held and open or close it on a change of vertical mode."""
    ap = AUTOPILOTS[autopilot]
    return (f"(L:{AP_WINDOW}, Number) {rpn.NOW} - {WINDOW_S + STALE_S} > if{{ 0 (>L:{AP_WINDOW}) }} "
            f"(L:{state_var('AP')}, Bool) {window_open(AP_WINDOW)} and if{{ {_extend(AP_WINDOW)} }} "
            f"{ap.mode} sp0 l0 (L:{AP_MODE}, Number) == ! if{{ {ap.opens} if{{ {_extend(AP_WINDOW)} }} "
            f"els{{ 0 (>L:{AP_WINDOW}) }} l0 (>L:{AP_MODE}) }}")
