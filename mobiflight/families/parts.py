"""The rows several parts share: {button: code} rows, and {button: reason} for the buttons a part leaves unmapped,
joined into the parts' DEVICE and UNMAPPED dicts (part.py); and the parts round the KAP 140, its autopilot and the
Bendix/King cockpit.

The radios, ADF, transponder, audio panel and the instruments around a Bendix/King autopilot take the simulator's
own key events (the MSFS 2024 SDK's Key Events) and, for the transponder's mode, its simulation variable, which act
the same in every aircraft and whatever unit shows them; the KAP 140 takes the H: events of the one MSFS ships, the
ones its instrument (KAP140.js) handles. Garmin's autopilot, as Working Title's G1000 NXi and G3X Touch build it,
takes the simulator's autopilot key events (GARMIN_SHARED).
"""
import re

from mobiflight.families.part import GPS_DISTANCE, part
from mobiflight.families.rpn import h, k, turn

VFR = "7000"                     # the squawk the VFR key sets (EASA), unless a profile is made with another (--vfr)
# the sim's clock, as gauges and MobiFlight's own blinking read it: seconds since the flight started, which starts
# anew with each flight loaded (follow() stops VNV when it went back)
NOW = "(E:SIMULATION TIME, seconds)"
# the sim's date and time (seconds since the year 1), which runs with NOW (keep())
WHEN = "(E:ABSOLUTE TIME, seconds)"
KEPT_AT = "_KeptAt"              # of an L: variable keep() keeps a value in, the variable it keeps WHEN in
_SLACK_S = 30                    # how far the two clocks may part in a flight


def keep(variable, value):
    """Keeps a value (an RPN value) in an L: variable, and when (WHEN) in the variable's KEPT_AT, for kept()"""
    return f"{value} (>L:{variable}) {WHEN} (>L:{variable}{KEPT_AT})"


def kept(variable):
    """The test that keep() kept its value in this flight: no longer ago than the flight has run (NOW), and not
    ahead, within _SLACK_S. L: variables outlive a flight, so a VFR code or STD of the flight before leaves nothing to
    return to: one of another date or time is too far off, and one of a flight that started at the same time was
    kept later in it than this one has run, but for one kept before this flight's own time. Setting the sim's clock
    by hand forgets a value too, which does no harm. As an interval round half of NOW, without a register."""
    return f"{WHEN} (L:{variable}{KEPT_AT}, Number) - {NOW} 2 / - abs {NOW} 2 / {_SLACK_S} + <"


def transmit(com):
    """MIC: the pilot and copilot transmit on COM 1 or 2 (the SDK's PILOT_TRANSMITTER_SET and
    COPILOT_TRANSMITTER_SET take 0 for COM 1, 1 for COM 2), and listen to it, as an audio panel's MIC key selects
    that radio's audio too (Garmin's GMA 1347)"""
    return (f"{com - 1} (>K:PILOT_TRANSMITTER_SET) {com - 1} (>K:COPILOT_TRANSMITTER_SET) "
            f"1 (>K:COM{com}_RECEIVE_SELECT)")


def receive(com):
    """COM: listen to COM 1 or 2, or stop (the SDK's COMn_RECEIVE_SELECT, set to the opposite of COM RECEIVE EX1),
    but never stop listening to the radio transmitted on (COM TRANSMIT), whose audio an audio panel always plays"""
    return f"(A:COM RECEIVE EX1:{com}, bool) ! (A:COM TRANSMIT:{com}, bool) or (>K:COM{com}_RECEIVE_SELECT)"


# The squawk: TRANSPONDER CODE:1 read as a number is its four digits as a decimal one (1200), and XPNDR_SET takes the
# code in the simulator's unit Bco16, a digit in each hex digit (0x1200), keeping three bits of each (MSFS DevSupport
# "Faulty unit for SimVar TRANSPONDER CODE"). Code works with the digits; squawk() packs them itself (BCO16). The
# simulator does not convert them for an L: variable set as a number and read as Bco16: in flight that sent 7000 as it
# is, 0x1B58, which the transponder took as 1350 (0x1B58 with three bits of each hex digit).
#
# VFR toggles the VFR code: from another code it keeps that code in L:AvionicsPanel_Squawk (its digits), squawks the
# VFR code and selects ALT (alt: the code that selects it); on the VFR code it squawks the code kept, once, as a GTX
# 327's VFR key does, and leaves the mode as it is. The VFR code goes to register 0 at the start, so it stands in the
# code once (docs/setup.md, The VFR code). L:AvionicsPanel_Squawk_Kept says a code is kept (0000 is a code too), in
# this flight (kept()).
ALT = "4 (>A:TRANSPONDER STATE:1, Enum)"         # the simulator's mode ALT (XPDR_MODE below)
CODE = "(A:TRANSPONDER CODE:1, number)"          # the squawk's digits, 1200 for 1200
_KEPT, _KEEPS = "AvionicsPanel_Squawk", "AvionicsPanel_Squawk_Kept"
# the digits on the stack (1200) packed a digit to a hex digit (0x1200), register 5 holding them meanwhile
BCO16 = "s5 1000 / flr 4096 * l5 100 / flr 10 % 256 * + l5 10 / flr 10 % 16 * + l5 10 % +"


def squawk(digits=""):
    """XPNDR_SET of a code's digits as a decimal number (an RPN value, "" for the top of the stack), in Bco16"""
    return " ".join(filter(None, (digits, BCO16, k("XPNDR_SET"))))


def vfr(code=VFR, alt=ALT):
    """VFR: toggle this code, four digits of 0 to 7, in any aircraft (above); alt selects ALT"""
    if not re.fullmatch("[0-7]{4}", str(code)):
        raise ValueError(f"not a squawk code (four digits, each 0 to 7): {code!r}")
    return (f"{int(code)} sp0 {CODE} l0 == if{{ (L:{_KEEPS}, Bool) {kept(_KEPT)} and "
            f"if{{ {squawk(f'(L:{_KEPT}, Number)')} 0 (>L:{_KEEPS}) }} els{{ {alt} }} }} "
            f"els{{ {keep(_KEPT, CODE)} 1 (>L:{_KEEPS}) {squawk('l0')} {alt} }}")


_SQUAWK_ENTRY = re.compile(re.escape(vfr("7777", "@ALT@")).replace("7777", "[0-7]{1,4}", 1)
                           .replace("@ALT@", "(?P<alt>.+)", 1).replace("@ALT@", "(?P=alt)"))


def vfr_toggle(entry):
    """A table entry as the VFR toggle vfr() makes, the row --vfr replaces: its match, whose "alt" is the code that
    selects ALT, or None"""
    return _SQUAWK_ENTRY.fullmatch(entry) if isinstance(entry, str) else None


# ---------------- the simulator's radios, tuned directly ----------------
# COM 1 / NAV 1 from unit 1 and COM 2 / NAV 2 from unit 2, whichever unit or tuning box shows them; 121.5 tunes
# the unit's COM radio to 121.5 MHz, as holding a COM flip-flop does (COM_RADIO_SET_HZ takes Hz)
RADIO = {
    1: {
        "COM_SWAP": k("COM1_RADIO_SWAP"),
        "COM_121_5": k("COM_RADIO_SET_HZ", 121500000),
        "NAV_SWAP": k("NAV1_RADIO_SWAP"),
        "COM_MHZ_UP": k("COM_RADIO_WHOLE_INC"),
        "COM_MHZ_DN": k("COM_RADIO_WHOLE_DEC"),
        "COM_KHZ_UP": k("COM_RADIO_FRACT_INC"),
        "COM_KHZ_DN": k("COM_RADIO_FRACT_DEC"),
        "NAV_MHZ_UP": k("NAV1_RADIO_WHOLE_INC"),
        "NAV_MHZ_DN": k("NAV1_RADIO_WHOLE_DEC"),
        "NAV_KHZ_UP": k("NAV1_RADIO_FRACT_INC"),
        "NAV_KHZ_DN": k("NAV1_RADIO_FRACT_DEC"),
    },
    2: {
        "COM_SWAP": k("COM2_RADIO_SWAP"),
        "COM_121_5": k("COM2_RADIO_SET_HZ", 121500000),
        "NAV_SWAP": k("NAV2_RADIO_SWAP"),
        "COM_MHZ_UP": k("COM2_RADIO_WHOLE_INC"),
        "COM_MHZ_DN": k("COM2_RADIO_WHOLE_DEC"),
        "COM_KHZ_UP": k("COM2_RADIO_FRACT_INC"),
        "COM_KHZ_DN": k("COM2_RADIO_FRACT_DEC"),
        "NAV_MHZ_UP": k("NAV2_RADIO_WHOLE_INC"),
        "NAV_MHZ_DN": k("NAV2_RADIO_WHOLE_DEC"),
        "NAV_KHZ_UP": k("NAV2_RADIO_FRACT_INC"),
        "NAV_KHZ_DN": k("NAV2_RADIO_FRACT_DEC"),
    },
}
RADIO_UNMAPPED = {               # both units
    "FREQ_PUSH": "the FREQ knob's mode is the panel's: each mode sends buttons of its own",
}
# the one ADF receiver, from both units: the knob tunes the active frequency, ADF ⇆ swaps it with the standby
ADF = {
    "ADF_SWAP": k("ADF1_RADIO_SWAP"),
    "ADF_100_UP": k("ADF_100_INC"),
    "ADF_100_DN": k("ADF_100_DEC"),
    "ADF_1_UP": k("ADF_1_INC"),
    "ADF_1_DN": k("ADF_1_DEC"),
    "ADF_10_UP": k("ADF_10_INC"),
    "ADF_10_DN": k("ADF_10_DEC"),
}
# the transponder (device 1): squawk, digit 1 is the thousands. XPDR mode switches between standby and ALT through
# the simulator's TRANSPONDER STATE:1 (the SDK: settable, 0 off, 1 standby, 2 test, 3 on, 4 ALT, 5 ground), which
# holds the mode of Working Title's units (XPDR.ts) and of the KT 76, whose knob sets it and turns with it
# (ASOBO_Transponder_Knob_Setting_Template in the SDK's Asobo\Transponder\Transponder.xml, with this statement):
# standby or off goes to ALT, any other mode to standby. A code entered with the squawk digits forgets the code VFR
# kept, so VFR on the VFR code never returns to an old one
FORGET_SQUAWK = f"0 (>L:{_KEEPS})"
SQUAWK = {
    **{f"SQK_D{d}_{way}": f"{k(f'XPNDR_{step}_{event}')} {FORGET_SQUAWK}"
       for d, step in ((1, 1000), (2, 100), (3, 10), (4, 1)) for way, event in (("UP", "INC"), ("DN", "DEC"))},
    "IDENT": k("XPNDR_IDENT_ON"),
    "VFR": vfr(),
    "XPDR_MODE": "(A:TRANSPONDER STATE:1, Enum) 1 > if{ 1 } els{ 4 } (>A:TRANSPONDER STATE:1, Enum)",
}
# the cockpit lighting (device 1): TOGGLE_CABIN_LIGHTS sent without the circuit the SDK lets it name, assumed to
# toggle the aircraft's cabin lights as a whole
LIGHTS = {
    "CABIN_LT": k("TOGGLE_CABIN_LIGHTS"),
}


def dimmer(read, writes, step, switches=()):
    """A dimmer a step up or down, from 0 to 100 (20 detents end to end): read, the variable it steps (RPN, as
    "(L:name, Number)" or "(B:NAME)"), set in register 0 and written to every one of writes (as "L:name" or
    "B:NAME_Set"), and the lights' switches on above 0 and off at 0"""
    sign, limit = ("+", "100 min") if step > 0 else ("-", "0 max")
    return " ".join([f"{read} {abs(step)} {sign} {limit} sp0", *(f"l0 (>{w})" for w in writes),
                     *(f"l0 0 > (>{s})" for s in switches)])


def toggle(read, writes, on=1):
    """A light pushed on or off: read, its state (RPN), and every one of writes set to on or 0 as it goes"""
    return " ".join([f"{read} 0 > ! {on} * sp0", *(f"l0 (>{w})" for w in writes)])


_DIMMERS = "the dimmers differ by aircraft: their key events take the aircraft's own circuit or potentiometer"
LIGHTS_UNMAPPED = dict.fromkeys(("PANEL_LT_UP", "PANEL_LT_DN", "FLOOD_LT_UP", "FLOOD_LT_DN"), _DIMMERS)
# the RANGE knob (device 1): its tilts and push pan the map and work its pointer
PAN = ("PAN_UP", "PAN_DN", "PAN_LEFT", "PAN_RIGHT", "PTR", "S_PAN_UP", "S_PAN_DN", "S_PAN_LEFT", "S_PAN_RIGHT",
       "S_PTR")
RANGE_KNOB = ("RANGE_CW", "RANGE_CCW", "S_RANGE_CW", "S_RANGE_CCW", *PAN)

# ---------------- the heading bug, the course of NAV 1, the autopilot's level mode ----------------
# the heading bug of slot 1 and the heading indicator of index 1 (Working Title's APPublisher.ts and Ahrs.ts read
# both by index)
HEADING_VAR, COURSE = "AUTOPILOT HEADING LOCK DIR:1", "NAV OBS:1"
# the fast step of the heading bug, 10° (docs/using/controls.md#knobs)
HEADING_FAST = {
    "HDG_10_UP": turn(HEADING_VAR, "HEADING_BUG_SET", 10),
    "HDG_10_DN": turn(HEADING_VAR, "HEADING_BUG_SET", -10),
}
SYNC = "(A:HEADING INDICATOR:1, degrees) near dnor (>K:HEADING_BUG_SET)"         # the bug to the heading shown
# the ALT/HDG knob's heading: the heading bug, whose push syncs it to the heading, in every autopilot part
HEADING = {"HDG_1_UP": k("HEADING_BUG_INC"), "HDG_1_DN": k("HEADING_BUG_DEC"), **HEADING_FAST, "HDG_SYNC": SYNC}


def nav(code):
    """The code for the NAV radio the CDI shows, # for its number, by AUTOPILOT NAV SELECTED, which the G3X Touch
    keeps on its CDI with an autopilot (its ActiveNavSourceManager.ts)"""
    return f"(A:AUTOPILOT NAV SELECTED, Number) 2 == if{{ {code.replace('#', '2')} }} els{{ {code.replace('#', '1')} }}"


def cdi(gps, radio):
    """The code for what the G3X Touch's CDI shows: gps for its GPS, radio for a NAV radio (# for its number)"""
    return f"(A:GPS DRIVES NAV1, Bool) if{{ {gps} }} els{{ {nav(radio)} }}"


def course_fast(shows):
    """The fast step of the course, 10°, on what the CDI shows, by shows(gps, radio) (cdi() or the G1000's): the
    GPS's OBS course, which Working Title's units take from the simulator's (LNavObsManager.ts,
    GarminObsLNavModule.ts), or the course of the NAV radio"""
    return {
        "CRS_10_UP": shows(turn("GPS OBS VALUE", "GPS_OBS_SET", 10), turn("NAV OBS:#", "VOR#_SET", 10)),
        "CRS_10_DN": shows(turn("GPS OBS VALUE", "GPS_OBS_SET", -10), turn("NAV OBS:#", "VOR#_SET", -10)),
    }
# LVL engages the autopilot in level lateral and vertical modes, as the GMC 507's and GFC 700's LVL keys; Garmin's
# autopilot takes both leveler events (GarminAPStateManager.ts)
LEVEL = "(>K:AP_WING_LEVELER_ON) (>K:AP_PITCH_LEVELER_ON) (>K:AUTOPILOT_ON)"
# CRS CTR on NAV radio #: the course to the VOR (its radial + 180°) or the localizer's, in whole degrees, as the
# G3X's Course knob push sets it; nothing without a signal
CENTRE = ("(A:NAV HAS LOCALIZER:#, Bool) if{ (A:NAV LOCALIZER:#, degrees) near dnor (>K:VOR#_SET) } "
          "els{ (A:NAV HAS NAV:#, Bool) if{ (A:NAV RADIAL:#, degrees) 180 + near dnor (>K:VOR#_SET) } }")

# ---------------- the rows Working Title's G1000 NXi and G3X Touch share ----------------
# Working Title builds the GFC 700 of the G1000 NXi and the GFC 500 of the G3X Touch from Garmin's autopilot
# (GarminAPStateManager.ts, GarminAPConfig.ts in garminsdk), which takes the simulator's autopilot key events, as the
# G3X's own AFCS page sends them (MFD/Views/AfcsControlsView/AfcsControlsView.tsx), and toggles VNAV on an H: event
_VS_KEY = k("AP_VS_HOLD")
_FLC_KEY = k("FLIGHT_LEVEL_CHANGE")
_VNV_KEY = h("AS1000_VNAV_TOGGLE")


def reference(vs, pitch, alt=None, flc=None):
    """UP or DN: the code that steps the reference of the active vertical mode, by the simulator's A: flags of the
    modes, which Working Title's directors set (APVSDirector.ts, APFLCDirector.ts, APPitchDirector.ts): alt in ALT
    hold, vs in VS, flc in FLC and pitch in pitch mode, the first of them that is on; nothing in another mode or in
    one without a code"""
    modes = (("AUTOPILOT ALTITUDE LOCK", alt), ("AUTOPILOT VERTICAL HOLD", vs), ("AUTOPILOT FLIGHT LEVEL CHANGE", flc),
             ("AUTOPILOT PITCH HOLD", pitch))
    out = ""
    for flag, code in reversed([mode for mode in modes if mode[1]]):
        out = f"(A:{flag}, Bool) if{{ {code} }}" + (f" els{{ {out} }}" if out else "")
    return out


# the GMC 507's nose up/down wheel and the GFC 700's NOSE UP and NOSE DN keys set the reference of the active
# vertical mode, as the G3X's AFCS page does: VS, then IAS (nose up slows it), then pitch
_NOSE_UP = reference(k("AP_VS_VAR_INC"), k("AP_PITCH_REF_INC_UP"), flc=k("AP_SPD_VAR_DEC"))
_NOSE_DN = reference(k("AP_VS_VAR_DEC"), k("AP_PITCH_REF_INC_DN"), flc=k("AP_SPD_VAR_INC"))
# the autopilot keys, the yaw damper and the ALT/HDG knob
GARMIN_SHARED = {
    # autopilot keys
    "AP": k("AP_MASTER"),
    "ALT": k("AP_ALT_HOLD"),
    "HDG": k("AP_HDG_HOLD"),
    # Garmin's FD key does nothing while the autopilot is engaged
    "FD": "(A:AUTOPILOT MASTER, Bool) ! if{ (>K:TOGGLE_FLIGHT_DIRECTOR) }",
    "VS": _VS_KEY,
    "NAV": k("AP_NAV1_HOLD"),
    "UP": _NOSE_UP,
    "FLC": _FLC_KEY,
    "APR": k("AP_APR_HOLD"),
    "DN": _NOSE_DN,
    "VNV": _VNV_KEY,
    "LVL": LEVEL,
    # shifted keys
    "YD": k("YAW_DAMPER_TOGGLE"),
    "S_VS": _VS_KEY,
    "S_UP": _NOSE_UP,
    "S_FLC": _FLC_KEY,
    "S_DN": _NOSE_DN,
    "S_VNV": _VNV_KEY,
    # ALT/HDG knob: the selected altitude, 100 ft for a value up to 999 and 1000 ft above (AltitudeSelectManager.ts,
    # GarminAutopilot.ts), and the heading bug, whose push syncs it to the heading
    # An explicit small step keeps the NXi from accelerating a burst of zero-valued events.
    "ALT_100_UP": k("AP_ALT_VAR_INC", 100),
    "ALT_100_DN": k("AP_ALT_VAR_DEC", 100),
    "ALT_1000_UP": k("AP_ALT_VAR_INC", 1000),
    "ALT_1000_DN": k("AP_ALT_VAR_DEC", 1000),
    **HEADING,
}
STD = {"BARO_STD": k("BAROMETRIC_STD_PRESSURE", 1)}         # the altimeter of index 1
# STD toggled, for an altimeter that BAROMETRIC_STD_PRESSURE only ever sets to STD: from another setting it keeps
# that setting in L:AvionicsPanel_Baro (millibars) and sets STD; on STD it sets the setting kept with KOHLSMAN_SET
# (millibars * 16), once. STD is 1013.25 hPa, and 29.92 inHg reads 1013.21: within 0.1 hPa of 1013.23 takes both and
# leaves out a QNH of 1013 hPa, 29.91 or 29.93 inHg, where a press sets STD. KOHLSMAN_SET goes without the
# altimeter's index, as KOHLSMAN_INC and _DEC do: the SDK does not say in which order RPN gives an event two
# parameters. A turn of the BARO ring forgets the setting kept (NAV1_KNOBS), so a press never returns to an old one,
# nor to one kept in the flight before (kept()); the Bonanza and the DA40's standby toggle theirs alike (std_toggle())
BARO, KEPT_BARO = "(A:KOHLSMAN SETTING MB:1, millibars)", "AvionicsPanel_Baro"
AT_STD = "1013.23 - abs 0.1 <"                 # of a setting in millibars: 1 on STD
FORGET_BARO = f"0 (>L:{KEPT_BARO})"


def std_toggle(variable, keeps, std, restore, nothing_kept=""):
    """STD toggled, as STD_TOGGLE and the profiles that toggle another altimeter too: from another setting it keeps
    keeps (an RPN value) in the L: variable (keep()) and sends std; on STD it sends restore with the setting kept on
    the stack, then forgets it, or with none kept in this flight nothing_kept"""
    setting = f"(L:{variable}, Number)"
    otherwise = f" els{{ {nothing_kept} }}" if nothing_kept else ""
    return (f"{BARO} {AT_STD} if{{ {setting} 0 > {kept(variable)} and if{{ {setting} {restore} 0 (>L:{variable}) }}"
            f"{otherwise} }} els{{ {keep(variable, keeps)} {std} }}")


STD_TOGGLE = {"BARO_STD": std_toggle(KEPT_BARO, BARO, STD["BARO_STD"], f"16 * near {k('KOHLSMAN_SET')}")}

# ---------------- the instruments round a Bendix/King autopilot (device 1) ----------------
# with SHIFT, the course of NAV 1 and the altimeter (KOHLSMAN_INC and _DEC without an index, as the SDK's Key Events
# list them; STD names the first altimeter, and pressed again returns to the setting before: STD_TOGGLE), as the
# simulator's key events; CRS CTR centres the course of NAV 1
NAV1_KNOBS = {
    "CRS_CTR": CENTRE.replace("#", "1"),
    "CRS_1_UP": k("VOR1_OBI_INC"),
    "CRS_1_DN": k("VOR1_OBI_DEC"),
    "CRS_10_UP": turn(COURSE, "VOR1_SET", 10),
    "CRS_10_DN": turn(COURSE, "VOR1_SET", -10),
    "BARO_UP": f"{k('KOHLSMAN_INC')} {FORGET_BARO}",
    "BARO_DN": f"{k('KOHLSMAN_DEC')} {FORGET_BARO}",
    **STD_TOGGLE,
}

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
# joined from parts reads its navigators' (the autopilot part's VNV, part.compose), the part alone every navigator's
# (families/__init__.py). A required rate (required: an RPN read in ft/min, 0 for none, as the G1000 NXi gives one,
# g1000.py) goes first when it is a descent of 300 ft/min or more and the selected altitude is below; a smaller one, as
# for a constraint far ahead, gives way to the rate worked out. VNV and SHIFT, VNV are the same: the key has no amber
# legend, so a stray SHIFT changes nothing.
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
# the VNV_NEXT settle() has looked at last, or a recalculation set (follow()), 0 while VNV is off: a press since, of
# either device's (VNV_NEXT moved), is looked at once more
VNV_SETTLED = "AvPanel_VNV_Settled"
# A proposed rate and whether it ends VNV, for this deadline only. Moving VNV_NEXT invalidates it.
VNV_DUE, VNV_PROPOSED, VNV_END = "AvPanel_VNV_Due", "AvPanel_VNV_Proposed", "AvPanel_VNV_End"
VNV_TARGET = "AvPanel_VNV_Target"
VNV_INTERVAL = 30           # seconds between recalculations
_GRACE = 5                  # seconds after a rate is set before follow() looks whether VS still holds it
_SETTLE_S = 1               # seconds after a rate is set before settle() looks whether VS took it


def _rate(distances, required, selected=_SELECTED):
    """The vertical speed to the selected altitude at the active waypoint, by registers 0 (Δ, ft), 1 (the distance,
    nm), 2 (the ground speed, kt) and 3 (the rate, ft/min, signed: below 0 a descent), then register 4: the rate
    rounded to 100 ft/min and kept between 300 and 1500 ft/min down or 2000 ft/min up; and the speed guards in 5 and 6
    (_GUARDS). The required rate (a descent) goes first in a descent of 300 ft/min or more; without one the rate is
    worked out alone, the test that would give way to it left out, so the code stays short. Leaves nothing on the
    stack."""
    first, *rest = distances
    worked_out = "l0 l2 * l1 60 * /"
    if required:
        worked_out = f"{required} s3 neg 300 < l0 0 > or if{{ {worked_out} }} els{{ l3 }}"
    return " ".join([
        f"{first} sp1", *(f"l1 0 > ! if{{ {d} sp1 }}" for d in rest),
        f"{selected} (A:INDICATED ALTITUDE, feet) - sp0 (A:GROUND VELOCITY, knots) s2 30 >",
        f"l1 0 > and if{{ {worked_out} }} els{{ 0 }}",
        "s3 abs 100 / near 100 * 300 max l3 0 < if{ 1500 min neg } els{ 2000 min } sp4", _GUARDS,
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
    stack. The AP VS light reuses the clock (8), VS (9) and VS with AP on (2) to fit in the same message."""
    # Compare clock + interval with the deadline to avoid subtraction rounding. Only the test for
    # disengagement or a different rate has a grace period. A speed guard on the rate actually held
    # acts immediately. Check a proposed reversal against the new direction too, at the time of writing.
    watch = " ".join([
        f"{NOW} sp8 (A:AUTOPILOT VERTICAL HOLD, Bool) s9 (A:AUTOPILOT MASTER, Bool) and sp2",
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
    update = (f"(L:{VNV_ACTIVE}, Bool) {NOW} (L:{VNV_NEXT}, Number) s8 > and if{{ "
              f"{_rate(distances, required, _SELECTED + ' s9')} {_FLYABLE} ! if{{ {ease} 1 }} els{{ 0 }} "
              f"(>L:{VNV_END}) l9 (>L:{VNV_TARGET}) "
              f"l4 (>L:{VNV_PROPOSED}) l8 (>L:{VNV_DUE}) }}")
    return watch, update


# ---------------- the KAP 140 and the instruments round it (device 1) ----------------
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
    """VNV's entry, of the distances and required rate (part.compose): VS and the rate pressed, the rate again let go"""
    return {"press": descent(before=KAP140_VS, **kwargs), "release": descent(**kwargs)}


def kap140_push(flag, tap, distances, required):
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


# The KAP 140 comes in two kinds, each deaf to the other's H: events. The sim's KAP140.js takes a key as
# KAP140_Push_<KEY> and the knob as KAP140_Knob_Inner_INC and the like. The newer one, as in WB Sim's Cessna 172
# Classic, takes a key as KAP140_<KEY>_PRESS as it goes down and KAP140_<KEY>_RELEASE as it comes up, as its own buttons
# send them, and the knob as KAP140_KNOB_INNER_INC and the like (HubHop's presets list both). A key and a detent send
# both kinds, so either KAP 140 takes them once (to check in the sim: docs/checks.md, KAP 140). Carenado's C182T takes
# neither: its own keys and knob are in aircraft.py.
def kap140_key(key):
    """A KAP 140 key (AP, ALT, HDG, NAV, APR, REV, UP or DN) for both KAP 140s: pressed and let go"""
    return {"press": f"{h(f'KAP140_{key}_PRESS')} {h(f'KAP140_Push_{key}')}", "release": h(f"KAP140_{key}_RELEASE")}


def kap140_knob(ring, way):
    """A detent of the KAP 140's altitude knob (ring Inner or Outer, way INC or DEC) for both KAP 140s"""
    return f"{h(f'KAP140_KNOB_{ring.upper()}_{way}')} {h(f'KAP140_Knob_{ring}_{way}')}"


KAP140 = {
    # autopilot keys
    "AP": kap140_key("AP"),
    "ALT": kap140_key("ALT"),
    "HDG": kap140_key("HDG"),
    "NAV": kap140_key("NAV"),
    "UP": kap140_key("UP"),
    "APR": kap140_key("APR"),
    "DN": kap140_key("DN"),
    # VS, which the KAP 140 has no key for: leaves ALT hold for VS, as its ALT key does (KAP140_VS); SHIFT does the same
    "VS": KAP140_VS,
    "S_VS": KAP140_VS,
    # shifted keys
    "S_UP": kap140_key("UP"),
    "BC": kap140_key("REV"),
    "S_DN": kap140_key("DN"),
    # ALT/HDG knob: the KAP 140's altitude knob (inner 100 ft, outer 1000 ft) and the heading bug
    "ALT_100_UP": kap140_knob("Inner", "INC"),
    "ALT_100_DN": kap140_knob("Inner", "DEC"),
    "ALT_1000_UP": kap140_knob("Outer", "INC"),
    "ALT_1000_DN": kap140_knob("Outer", "DEC"),
    **HEADING,
}
_FLC = "the KAP 140 has no FLC mode"
KAP140_UNMAPPED = {
    "TEST": "the KAP 140 tests itself at power-up: it has no TEST key",
    "ARM": "the sim's KAP 140 does nothing on ARM: its KAP140.js handles KAP140_Push_ARM with an empty case",
    "FD": "the KAP 140 has no flight director",
    "YD": "the KAP 140 has no yaw damper",
    "FLC": _FLC,
    "S_FLC": _FLC,
    "LVL": "the KAP 140 has no level mode",
    "HALF_BANK": "the KAP 140 has no low-bank mode",
    "GPSS": "the KAP 140 has no GPSS key: NAV follows the CDI, on GPS or VLOC",
}
# the audio panel (KMA 28, GMA 1347 and the like): MIC selects the transmitter, COM the receivers
AUDIO = {
    "MIC1": transmit(1),
    "COM1": receive(1),
    "MIC2": transmit(2),
    "COM2": receive(2),
    "ADF_AUDIO": k("RADIO_ADF_IDENT_TOGGLE"),
    "NAV1_AUDIO": k("RADIO_VOR1_IDENT_TOGGLE"),
    "DME_AUDIO": k("RADIO_DME1_IDENT_TOGGLE"),
    "NAV2_AUDIO": k("RADIO_VOR2_IDENT_TOGGLE"),
}


def cockpit(key, name, knobs):
    """A cockpit part: the ALT/HDG knob with SHIFT (knobs), the audio panel, transponder and lighting, and the
    radios and ADF of both units (an aircraft's own lights go over it in its profile: compose(rows=))"""
    device = {1: {**knobs, **AUDIO, **SQUAWK, **LIGHTS, **RADIO[1], **ADF}, 2: {**RADIO[2], **ADF}}
    unmapped = {1: {**LIGHTS_UNMAPPED, **RADIO_UNMAPPED}, 2: dict(RADIO_UNMAPPED)}
    return part(key, name, "cockpit", device, unmapped)


# the autopilot and cockpit parts round the KAP 140, as in the Cessna 172 Skyhawk Classic and Carenado's C182T; VNV
# and SHIFT, VNV are the vertical speed calculator, of the distances the part reads alone (part.alone) or in a profile
# (part.compose)
KAP140_AUTOPILOT = part("kap140", "KAP 140", "autopilot", {1: KAP140}, {1: KAP140_UNMAPPED}, VNV=KAP140_VNV)
BENDIX_KING = cockpit("bendix-king", "Bendix/King", NAV1_KNOBS)
