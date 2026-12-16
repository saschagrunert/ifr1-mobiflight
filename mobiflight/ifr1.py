"""The Octavi IFR-1's MobiFlight profiles, made from the panel's (README.md): for every profile of
families.FAMILIES, a project for the IFR-1 that sends what the panel's buttons send in that profile.

MobiFlight reads the IFR-1 itself (src/MobiFlightConnector/MobiFlight/Joysticks/Octavi/ in its repository at 11.3.1.5:
OctaviHandler.cs, Octavi.cs, and Joysticks/octavi/octavi.joystick.json). The device keeps one of eight modes, which its
mode keys select, and reports it with every input; MobiFlight turns each input into one of 140 named buttons (BUTTONS)
by that mode and a shift of its own, which the knob push toggles in COM1, COM2, NAV1, NAV2 and XPDR and every change of
mode ends (sending Button_UNSHIFT_SW). Its keys send a press and a release, and (MobiFlight 11.2 on) a release after a
hold (onLongRelease) and a hold while still down (onHold), each after a delay of the item's; a knob sends one press per
detent and nothing else. Its six AP lights each take 0 or 1 (leds()): MobiFlight shifts the value into the lights' byte
as it is, so a 2 would light the next light too.

Every IFR-1 button sends what a panel button sends in the profile (uses(): Panel sources, by the table TABLE), with
these rules over it:

- ⇆ in FMS1, FMS2, AP and XPDR is a modifier of its mode's knob (MODIFIED): pressed, it sets the mode's L: variable; a
  detent while it is held sends the knob's held code; let go without a detent between, it sends its tap, however long it
  was held (in XPDR only before HOLD_MS: QUICK); then it clears the variable. It has no hold: a detent that comes with
  its press goes out without it, and ⇆ let go would send the hold (Autopilot). The state lives in L: variables of the
  IFR-1's own (STATE), as the panel keeps its own, so the two devices can fly together.
- A key with a hold (an amber function of AMBER of its panel key, HOLDS, MODE's cabin light, HDG's sync of the bug, VS's
  FLC or FD and ⇆ in HDG's LVL (Autopilot), the profile's EXTRA, or VNV on the AP knob's push) sends its hold at once
  when held HOLD_MS, while still down, and its plain function on a tap, on its release; every other key sends on press
  as the panel's does, a key of TDS's GTN its key-up on release. A key may also hold a key of TDS's GTN down as long as
  it is held (a bezel use: its key-down on press, its key-up on any release, after a hold too), so the GTN tells its own
  tap from its long press. ⇆ in COM1 and COM2 sends its hold, the panel's COM 1 or COM 2 audio, when let go after
  HOLD_MS, and a longer one, its MIC 1 or MIC 2 (TALK), at once after TALK_MS. A hold of two steps (the KAP 140's VNV)
  sends its first at once and repeats the rate only during engagement (parts.kap140_push).
- MobiFlight sends a release to the button of the mode the IFR-1 is in by then, and Button_UNSHIFT_SW on every change
  of mode and on leaving shift. That button lets go of every ⇆ and every key with a hold (clear()), so one let go,
  or still held, after a change of mode sends nothing (but the key-up of a GTN key it holds down: a bezel use, as
  below), and a GTN key let go in any mode sends its key-up to the unit it went down on (its own button, a key
  on the right that shares its L: variable, or the other FMS key's buttons: build()), so to no other unit.
  Button_SHIFT_SW, on entering shift, lets go of ⇆ in the modes with a shift (clear(shifting=True)), whose release
  reaches the shifted button, so a hold of COM1 or COM2 sends nothing in HDG or BARO.
- The keys on the right (RIGHT_KEYS) in a mode other than FMS1 and FMS2, which MobiFlight reports from 11.3.1.5 on, do
  what they do in FMS1, but in COM2, NAV2 and their shifted modes in FMS2 (like()): the FMS key's uses, and its L:
  variable that keeps a key with a hold down, so clear() lets go of them with the FMS key's; each sets it to a number
  of its own, which its hold tests (_key_mark()).
- A panel button the profile leaves unmapped leaves the IFR-1's unmapped too, with the profile's reason.

The layers: the AP rings set the selected altitude 1000 ft (outer) and 100 ft (inner), with ⇆ held the inner ring the
panel's UP and DN (on Garmin's autopilots, clockwise a faster FLC or IAS: Autopilot.rings) and the outer ring AP_COARSE
of them at once (a Times source), the other way round for WINDOW_S after VS or the speed mode engages (the KAP 140's VS
from ALT hold or the glideslope, or on an explicit VS press after AP engagement) or a tap of the knob push in them
(SWAPPED; Garmin's AP VS light blinks in FLC, which has no light); BARO's outer ring sends ten of the inner ring's steps
(baro_coarse());
XPDR's outer ring selects a squawk digit and its inner ring steps it, with ⇆ held the panel and flood dimmers and ⇆
tapped the VFR code and back (no IDENT, which a tap sent too easily); MODE (XPDR shifted) the transponder's mode, ALT
one way and standby the other (transponder_mode()), its ⇆ the VFR code too. In every profile ⇆ held in NAV1 and NAV2 is
the panel's NAV 1 and NAV 2 audio, in CRS1 the simulator's marker audio event, in CRS2 the panel's DME audio and in BARO
the simulator's pitot heat event (HOLDS); with ⇆ held in FMS1 and FMS2, the outer ring of a GNS or a GTN is its volume
(the GNS's that of its COM, volume_knob()), and TDS's GTN takes its HOME on MENU and its volume push on ENT, CLR left
free (tds_gtn()). Per profile, EXTRA puts IFR-1 uses of their own over the panel's (Plus and Own sources): in the Black
Square Bonanza the EDM 800 and the vertical speed calculator on keys of FMS1, each navigator's range or volume on the
outer ring with ⇆ held, the HSI's course with the heading bug (⇆ in HDG and HDG held), the HSI's NAV 1 / RNAV source on
NAV held, the go-around on APR held (and the three on FMS1's OBS, MSG and FPL held, the keys in their positions), BC on
FMS1's CDI held, the yaw damper on ⇆ held in HDG, and the cockpit's self-test, DME selector, oxygen, tip tanks, prop
heat, fuel pump and air conditioner on keys of FMS2 (bonanza_extra()); in the COWS DA40 its fuel pump, the NG's fuel
transfer pump and pitot heat on keys held in FMS1 and FMS2 (da40_extra()), in the C182T its fuel pump on a key held in
FMS1 and FMS2 (c182t_extra()). New code, which no panel button sends (Own sources): the squawk digit selected and
stepped (squawk_select(), squawk_digit()), NAV 2's course (NAV2_COURSE), the transponder's mode one way
(transponder_mode()), the modifier (held(), knob()), the AP rings' window (window_toggle(), window_watch()) and Garmin's
reference steps (Autopilot.rings), BARO's ten steps of the Bonanza's (baro_coarse()) and the DA40's standby following
the PFD (standby_follow()), the marker audio and pitot heat (HOLDS), the buttons that let go of the held keys (clear())
and the aircraft's own codes of EXTRA. project() writes the project.
"""
import re
import uuid
from collections import namedtuple

from mobiflight import profile
from mobiflight.families import FAMILIES, aircraft, black_square_bonanza, g1000, parts
from mobiflight.families.rpn import k, lset

BM = profile.BM

# ---------------- the device, as MobiFlight 11.3.1.5 names it ----------------
NAME = "IFR1"                    # its DirectInput instance name, which MobiFlight binds a project's controller by
# the serial Octavi's registry fix gives it (Octavi_GUID_fix.reg); MobiFlight 11's auto binder binds the project to
# the one IFR-1 connected whatever its own (ControllerAutoBinder.cs), so the fix is not needed
SERIAL = "JS-096db160-8ba2-11ed-8002-444553540000"
# the aircraft a profile's project is for, by HubHop's names of the aircraft its presets are for (profile.project():
# MobiFlight's wizard offers their presets first), where the profile is one aircraft's and the project MobiFlight saved
# for it names it so
AIRCRAFT = {"black-square-bonanza": ({"Name": "Bonanza A36 Pro", "Vendor": "Black Square"},)}
MODES = ("COM1", "COM2", "NAV1", "NAV2", "FMS1", "FMS2", "AP", "XPDR")
FMS_MODES = ("FMS1", "FMS2")                          # the modes of the two units, with the FMS keys
SHIFTED = ("COM1", "COM2", "NAV1", "NAV2", "XPDR")    # the modes with a shift (octavi.joystick.json's Inputs)
SHIFT_BUTTONS = ("Button_SHIFT_SW", "Button_UNSHIFT_SW")   # entering and leaving shift (clear())
KNOB = ("OI", "OD", "II", "ID")                       # outer ↻, outer ↺, inner ↻, inner ↺
FMS_KEYS = ("DCT", "MENU", "CLR", "ENT", "CDI", "OBS", "MSG", "FPL", "VNAV", "PROC")
AP_ROW = ("AP", "HDG", "NAV", "APR", "ALT", "VS")     # the bottom row, outside FMS1 and FMS2
RIGHT_KEYS = FMS_KEYS[:4]                             # the keys on the right, in every mode
UNIT2_MODES = ("COM2", "NAV2")                        # the modes whose keys on the right are FMS2's (like())
# the AP lights, by their labels, which an output names as its Pin (Joystick.SetOutputDeviceState matches the label);
# octavi.joystick.json's seventh, "Auto Blink Context", is MobiFlight's own: it writes its shift there
LIGHTS = ("AP Master", "AP HDG", "AP NAV", "AP APR", "AP ALT", "AP VS")


def buttons():
    """The 140 buttons in MobiFlight's order, as OctaviHandler's constructor makes them: SHIFT_SW and UNSHIFT_SW; then
    each mode and each shifted mode (COM1^ and so on): its knob and ⇆ (TOG), its push (CRSR) where it has no shift,
    FMS1's and FMS2's keys, AP's bottom row; the bottom row, already made, for every other mode; last, added in 11.3.1.5
    after the others, the keys on the right of every mode and shifted mode but FMS1 and FMS2"""
    out = list(SHIFT_BUTTONS)
    names = (*MODES, *(f"{m}^" for m in SHIFTED))
    for name in names:
        out += [f"Button_{name}_{ring}" for ring in (*KNOB, "TOG")]
        if name.rstrip("^") not in SHIFTED:
            out.append(f"Button_{name}_CRSR")
        if name in FMS_MODES:
            out += [f"Button_{name}_{key}" for key in FMS_KEYS]
        if name == "AP":
            out += [f"Button_AP_{key}" for key in AP_ROW]
    out += [f"Button_{name}_{key}" for name in names if name not in FMS_MODES for key in RIGHT_KEYS]
    return tuple(out)


BUTTONS = buttons()

# ---------------- the sources ----------------
Panel = namedtuple("Panel", "device button")   # a panel button: what it sends in the profile
Own = namedtuple("Own", "name code")           # code no panel button sends, and what it does
Plus = namedtuple("Plus", "panel own")         # a panel button and an Own after it, on one event (at once)
Times = namedtuple("Times", "panel count")     # a panel button (or an Own) sent count times on one event (at once)


# the prefix of the IFR-1's own L: variables, short as Button_UNSHIFT_SW names one per key with a hold (clear()) and
# a code has MobiFlight's message of 1024 bytes (MESSAGE)
STATE = "AvPanelIFR1_"


def _var(name, turned=False):
    return f"{STATE}{name}{'_Turned' if turned else ''}"


MODIFIED = (*FMS_MODES, "AP", "XPDR")          # the modes whose ⇆ is a modifier of their knob


def _down(key):
    """the L: variable that keeps a key down (entry()), named by its mode and key alone, as clear() lets go of each by
    name in one message, "^" of a shifted mode spelt out (an L: variable's name takes letters, digits and _): a release
    that MobiFlight delivers to another mode, the one the user changed to with the key held, sends nothing there. A
    key with a hold keeps it so, and a key of TDS's GTN, so its key-up goes only to the unit its key-down went to."""
    return f"{STATE}{key.replace('^', '_Shifted')}"


def clear(keys, shifting=False, key_ups=()):
    """Button_UNSHIFT_SW, which MobiFlight sends on every change of mode and on leaving shift: every modifier and each
    of keys (the profile's keys with a hold, by their mode and key) let go, so the release of a ⇆ or key pressed in the
    mode left sends nothing in the new one (held(), entry()). Only the profile's own keys, in as many items as the
    code needs (pieces()); and the squawk entry back at digit 1 (SQUAWK_DIGIT). The bottom row's keys, the same
    button in every mode but FMS1 and FMS2, are let go of too: a hold of HDG across a push of the knob sends nothing,
    but a key let go in FMS1 cannot leave its flag set and its hold fire late. key_ups: the key-ups of TDS's GTN keys
    that a release in another mode may not reach (the knob push and keys without a matching GTN key on the
    other unit, build()), each where its key is down. shifting:
    Button_SHIFT_SW, which MobiFlight sends on entering shift, where only ⇆ of the modes with a shift (SHIFTED) changes
    button: it lets go of those alone, so the longer hold MobiFlight sends while ⇆ is still down (TALK_MS) sends nothing
    in the shifted mode."""
    if shifting:
        return Own("lets go of ⇆ in the modes with a shift",
                   " ".join([*(lset(_var(m), 0) for m in MODIFIED if m in SHIFTED),
                             *(lset(_down(key), 0) for key in keys if mode(f"Button_{key}") in SHIFTED)]))
    return Own("lets go of ⇆ and the held keys of every mode, squawk digit 1 again",
               " ".join([*(lset(_var(m), 0) for m in MODIFIED), *(lset(_down(key), 0) for key in keys),
                         lset(SQUAWK_DIGIT, 0),
                         *(f"{test} if{{ {code} }} {lset(flag, 0)}" for test, code, flag in key_ups)]))


# the squawk one digit at a time, as the panel enters it (the panel's docs/using/controls.md): the outer ring
# selects the digit, stopping at 1 and 4 so a turn far counter-clockwise always finds digit 1, and the inner ring
# steps the digit selected with the panel's SQK_Dn_UP and _DN, the simulator's XPNDR_1000_INC and the like, which
# read nothing of the code. The digit selected lives in L:AvPanelIFR1_SquawkDigit, 0 to 3 for digits 1 to 4; a
# change of mode sets it back to 0 (clear()), so every entry starts at digit 1, as the panel's does.
SQUAWK_DIGIT = f"{STATE}SquawkDigit"


def squawk_select(step):
    """A detent of XPDR's outer ring: the next digit (step 1) or the one before (step -1), stopping at 1 and 4"""
    limit = "3 min" if step > 0 else "0 max"
    return Own("selects the squawk digit, 1 to 4 (stops at both ends)",
               f"(L:{SQUAWK_DIGIT}, Number) 1 {'+' if step > 0 else '-'} {limit} (>L:{SQUAWK_DIGIT})")


def squawk_digit(table, way):
    """A detent of XPDR's inner ring: the panel's SQK_Dn_UP or _DN (way) of the digit selected, from its table
    (profile.tables()), each at once (tapped()); a digit the profile leaves unmapped steps nothing"""
    codes = [tapped(table[1].get(f"SQK_D{d}_{way}")) or "" for d in (1, 2, 3, 4)]
    code = codes[3]
    for d in (2, 1, 0):
        code = f"l0 {d} == if{{ {codes[d]} }} els{{ {code} }}"
    return Own("steps the squawk digit selected", f"(L:{SQUAWK_DIGIT}, Number) sp0 {code}")


# the outer rings of HDG and CRS1, 10° a detent: the panel's 1° step sent TENFOLD_STEPS times at once (a Times source)
# in place of its 10° step, which reads the bug or course and sets it 10° on (parts.HEADING_FAST, course_fast()):
# MobiFlight sends each detent of a fast spin as its own command at once, and several reading the sim's value in one
# frame would step it once. Where the 1° step is no plain event (the G3X's course follows its CDI by tests of a value:
# _repeatable()), the panel's 10° step stays. NAV 2's course steps the same way (NAV2_COURSE), and BARO's outer ring
# ten of the inner ring's steps (baro_coarse()).
TENFOLD_STEPS = 10
TENFOLD = {("Button_COM1^_OI", "HDG_10_UP"): "HDG_1_UP", ("Button_COM1^_OD", "HDG_10_DN"): "HDG_1_DN",
           ("Button_NAV1^_OI", "CRS_10_UP"): "CRS_1_UP", ("Button_NAV1^_OD", "CRS_10_DN"): "CRS_1_DN"}
# NAV 2's course (CRS2), from the statements the panel sets NAV 1's with (parts.NAV1_KNOBS, parts.CENTRE), NAV 2 for
# NAV 1: the sim's own events, which the G1000 NXi and the Bonanza's NAV 2 indicator are taken to follow; 10° as ten
# 1° steps (TENFOLD)
NAV2_COURSE = {
    "OI": Times(Own("NAV 2 course 1°", k("VOR2_OBI_INC")), TENFOLD_STEPS),      # ×10 on the card, as CRS1's
    "OD": Times(Own("NAV 2 course 1°", k("VOR2_OBI_DEC")), TENFOLD_STEPS),
    "II": Own("NAV 2 course 1°", k("VOR2_OBI_INC")),
    "ID": Own("NAV 2 course 1°", k("VOR2_OBI_DEC")),
    "TOG": Own("NAV 2 course to the VOR or LOC", parts.CENTRE.replace("#", "2")),
}
# BARO's outer ring: ten of the inner ring's steps at once. The panel's BARO_UP or _DN TENFOLD_STEPS times where it is
# a plain event (the G1000 NXi's, the G3X's), its events alone ten times and the setting STD kept forgotten once where
# the step forgets it too (the Bendix/King cockpit's, parts.NAV1_KNOBS); where a step reads the setting and writes it
# anew (the Bonanza's two altimeters), ten in one frame would read the same setting and step it once, so one code
# steps it ten at once (the profile's function of the steps: BARO_STEPS). The DA40's standby (STANDBY_FOLLOWS) follows
# the PFD instead.
BARO_STEPS = {"black-square-bonanza": black_square_bonanza.baro_steps}
BARO_COARSE = "altimeter setting ×10"
# the COWS DA40's standby altimeter (aircraft.DA40_STANDBY), which a step of the panel's sets from the PFD's setting
# one hundredth of an inHg on, as the NXi steps its own only a frame or so later and in a unit the code cannot read
# (0.01 inHg or 1 hPa). Ten steps so would leave it 0.2 inHg off the PFD's 10 hPa. So BARO's outer ring sends the
# PFD's ten steps alone, forgets the setting STD kept as a step does, and starts STANDBY_FOLLOW_S of following
# (STANDBY_FOLLOW keeps the sim's time it ends at): the light's code of STANDBY_FOLLOWS, which MobiFlight runs over and
# over, sets the standby to the PFD's setting, to 0.01 inHg, while it runs (standby_follow()), once the NXi has set it,
# in either unit. It overwrites a standby set apart with its own knob.
STANDBY_FOLLOWS = {"cows-da40": "AP HDG"}
# Carenado's C182T: its avionics dimmer full, so the G1000's displays are never dimmed (aircraft.C182T_DISPLAYS), by
# the code of the light of DISPLAYS_FULL, which MobiFlight runs over and over, and not only on a step of the dimmers
DISPLAYS_FULL = {"carenado-c182t": "AP NAV"}
STANDBY_FOLLOW = f"{STATE}StandbyFollow"
STANDBY_FOLLOW_S = 2


def standby_follow():
    """The code ahead of the light of STANDBY_FOLLOWS: while STANDBY_FOLLOW is ahead of the sim's time, the standby
    set to the PFD's setting; one more than a second over STANDBY_FOLLOW_S ahead (a flight reloaded, which starts the
    sim's clock again) cleared. Leaves nothing on the stack."""
    return (f"(L:{STANDBY_FOLLOW}, Number) {parts.NOW} - s0 0 > if{{ l0 {STANDBY_FOLLOW_S + 1} > "
            f"if{{ 0 (>L:{STANDBY_FOLLOW}) }} els{{ {aircraft._standby(aircraft._PFD_HUNDREDTHS)} }} }}")


def baro_coarse(key, table, way):
    """A detent of BARO's outer ring, way "UP" or "DN": the source of ten of the inner ring's steps at once, of the
    profile of this key, whose DEVICE tables are table (profile.tables()); the panel's step, with its reason, where the
    profile leaves it unmapped"""
    button = f"BARO_{way}"
    code = tapped(table[1].get(button))
    if code is None:
        return Panel(1, button)
    if key in BARO_STEPS:
        one, ten = (BARO_STEPS[key](steps)[button] for steps in (1, TENFOLD_STEPS))
        assert one == code, (key, button)                  # the profile's own step, ten at once
        return Own(BARO_COARSE, ten)
    if key in STANDBY_FOLLOWS:
        pfd = g1000.COCKPIT.DEVICE[1][button]
        assert code.startswith(f"{pfd} ") and aircraft._STANDBY_KEPT in code, (key, button)   # the PFD's, then its own
        return Own(BARO_COARSE, f"{repeated(pfd, TENFOLD_STEPS)} {lset(aircraft._STANDBY_KEPT, 0)} "
                                f"{parts.NOW} {STANDBY_FOLLOW_S} + (>L:{STANDBY_FOLLOW})")
    if _repeatable(code):
        return Times(Panel(1, button), TENFOLD_STEPS)
    events = code.removesuffix(f" {parts.FORGET_BARO}")
    if events != code and _repeatable(events):
        return Own(BARO_COARSE, f"{repeated(events, TENFOLD_STEPS)} {parts.FORGET_BARO}")
    raise ValueError(f"{key}: {button} cannot step ten at once: {code!r}")


# ⇆ held where it sends nothing else in every profile: the panel's audio of the station tuned in NAV1 and NAV2, to hear
# its ident, and of the DME in CRS2; the simulator's own events, which an aircraft may ignore, for the marker audio in
# CRS1, for an approach, and pitot heat in BARO, of the pitot-static system the altimeter reads (1, as Black Square's
# guide sends it). HDG's is the autopilot's (Autopilot.hdg_hold).
HOLDS = {
    "Button_NAV1_TOG": Panel(1, "NAV1_AUDIO"),
    "Button_NAV2_TOG": Panel(1, "NAV2_AUDIO"),
    "Button_NAV1^_TOG": Own("marker audio on or off", k("MARKER_SOUND_TOGGLE")),
    "Button_NAV2^_TOG": Panel(1, "DME_AUDIO"),
    "Button_COM2^_TOG": Own("pitot heat on or off", k("PITOT_HEAT_TOGGLE", 1)),
}

# the amber functions a held key sends (the panel's legends under the key, buttonmap.shifted): BC on APR, ARM on ALT
# and, in FMS1 and FMS2, MAP on CLR, NRST on MENU and TERR on PROC. AP keeps its press (disengaging cannot wait for the
# release) and NAV too; TEST and GPSS have no key of their own (the Bonanza's go on keys held, bonanza_extra()). The COM
# flip-flop's amber 121.5 gives way to the panel's COM 1 and COM 2 audio and, held longer, its MIC 1 and MIC 2 (TALK),
# as choosing the radios to listen to and talk on matters more in flight and the IFR-1 has no audio panel.
AMBER = ("BC", "ARM", "MAP", "NRST", "TERR")
TALK = {1: "MIC1", 2: "MIC2"}                  # ⇆ held TALK_MS in COM1 and COM2: talk on that radio
TALK_MS = 2000
# a hold: a key held HOLD_MS sends its hold at once, while still down (onHold), and nothing when let go (but the
# second step of a hold of two, the KAP 140's VNV, entry()); ⇆ of COM1 and COM2, whose onHold is TALK,
# and a modifier ⇆ tell a hold from a tap when let go (onLongRelease) after as long. Twice the 0.35 s of the panel's
# keys: a hold that switches something off unseen (a radio's audio, pitot heat, a pump) must not come from a press a
# little slow.
HOLD_MS = 700
# the modes whose ⇆ sends its tap only when let go before HOLD_MS: XPDR's, whose tap squawks VFR over the code, so a
# press of the dimmers given up without a turn leaves the code alone
QUICK = ("XPDR",)
# why a ⇆ with neither a tap nor a ring that uses it held sends nothing, where its sources give no reason (none of
# them is a panel button the profile leaves unmapped)
NOTHING_TO_DO = "⇆ has nothing to do in this mode: no tap, and its rings take nothing with it held"


def _knob(device, *names):
    return {ring: {"turn": Panel(device, name)} for ring, name in zip(KNOB, names, strict=True)}


# the modes whose rings and ⇆ are panel buttons alone: {mode: {ring: {use: source}}}. ⇆ in COM1 and COM2 has the
# audio and MIC holds besides (TALK, _table_modes()).
TABLE = {
    "COM1": _knob(1, "COM_MHZ_UP", "COM_MHZ_DN", "COM_KHZ_UP", "COM_KHZ_DN"),
    "COM2": _knob(2, "COM_MHZ_UP", "COM_MHZ_DN", "COM_KHZ_UP", "COM_KHZ_DN"),
    "NAV1": {**_knob(1, "NAV_MHZ_UP", "NAV_MHZ_DN", "NAV_KHZ_UP", "NAV_KHZ_DN"), "TOG": {"key": Panel(1, "NAV_SWAP")}},
    "NAV2": {**_knob(2, "NAV_MHZ_UP", "NAV_MHZ_DN", "NAV_KHZ_UP", "NAV_KHZ_DN"), "TOG": {"key": Panel(2, "NAV_SWAP")}},
    # HDG: the heading bug, 10° on the outer ring (the panel's quick turn, sent as ten 1° steps: TENFOLD), 1° on the
    # inner; ⇆ syncs it
    "COM1^": {**_knob(1, "HDG_10_UP", "HDG_10_DN", "HDG_1_UP", "HDG_1_DN"), "TOG": {"key": Panel(1, "HDG_SYNC")}},
    # BARO: the altimeter setting, ten steps a detent on the outer ring (baro_coarse()) and one on the inner; ⇆ STD,
    # and pressed again the setting before where the panel does so
    "COM2^": {**_knob(1, "BARO_UP", "BARO_DN", "BARO_UP", "BARO_DN"), "TOG": {"key": Panel(1, "BARO_STD")}},
    # CRS1: the panel's course, which follows the CDI where the cockpit's does (the G1000 NXi's CRS knob); ⇆ CRS CTR
    "NAV1^": {**_knob(1, "CRS_10_UP", "CRS_10_DN", "CRS_1_UP", "CRS_1_DN"), "TOG": {"key": Panel(1, "CRS_CTR")}},
    "NAV2^": {ring: {"turn" if ring in KNOB else "key": own} for ring, own in NAV2_COURSE.items()},
    # MODE, the transponder's, as the IFR-1's legend has it: either ring clockwise ALT, counter-clockwise standby
    # (transponder_mode()); ⇆ the VFR code, held the cabin light
    "XPDR^": {"TOG": {"key": Panel(1, "VFR"), "hold": Panel(1, "CABIN_LT")}},
}
FMS = {"DCT": "DIRECT", "MENU": "MENU", "CLR": "CLR", "ENT": "ENT", "CDI": "CDI", "OBS": "OBS", "MSG": "MSG",
       "FPL": "FPL", "VNAV": "VNAV", "PROC": "PROC", "CRSR": "FMS_CRSR"}
FMS_KNOB = dict(zip(KNOB, ("FMS_OUTER_CW", "FMS_OUTER_CCW", "FMS_INNER_CW", "FMS_INNER_CCW"), strict=True))
MAP = dict(zip(KNOB, ("RANGE_CW", "RANGE_CCW", "RANGE_CW", "RANGE_CCW"), strict=True))   # clockwise zooms out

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
# lights go with the autopilot; the KAP 140's and KFC 150's APR light shows BC too, as their APR annunciator does with
# REV and BC. Each read is 0 or 1 (a flag, and, or).
_FLAGS = dict(zip(LIGHTS, ("AUTOPILOT MASTER", "AUTOPILOT HEADING LOCK", "AUTOPILOT NAV1 LOCK",
                           "AUTOPILOT APPROACH HOLD", "AUTOPILOT ALTITUDE LOCK", "AUTOPILOT VERTICAL HOLD"),
                  strict=True))
_FLAG = {light: f"(A:{flag}, Bool)" for light, flag in _FLAGS.items()}
_APR_OR_BC = f"{_FLAG['AP APR']} (A:AUTOPILOT BACKCOURSE HOLD, Bool) or"
# Garmin's AP VS light blinks in FLC, which has no light of its own (the GFC 500's IAS mode too), as VNV's does
_GARMIN_LEDS = {**_FLAG, "AP VS": f"(A:AUTOPILOT FLIGHT LEVEL CHANGE, Bool) if{{ {parts.NOW} 2 * flr 2 % }} "
                                  f"els{{ {_FLAG['AP VS']} }}"}
# Garmin's UP is nose up (parts.GARMIN_SHARED), which slows FLC; a ring turned clockwise speeds FLC up, as a knob
# turned clockwise raises what it sets, and steps VS and pitch up as UP does
_GARMIN_RINGS = (
    Own("VS up, IAS faster or pitch up",
        parts.reference(k("AP_VS_VAR_INC"), k("AP_PITCH_REF_INC_UP"), flc=k("AP_SPD_VAR_INC"))),
    Own("VS down, IAS slower or pitch down",
        parts.reference(k("AP_VS_VAR_DEC"), k("AP_PITCH_REF_INC_DN"), flc=k("AP_SPD_VAR_DEC"))))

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
# - leds: {light: read}.
Autopilot = namedtuple("Autopilot", "vs_hold hdg_hold rings speed vnav mode opens window_from leds")
AUTOPILOTS = {
    "gfc700": Autopilot("FLC", "LVL", _GARMIN_RINGS, "FLC", True, _GARMIN_MODE, "l0", "", _GARMIN_LEDS),
    "gfc500": Autopilot("FLC", "LVL", _GARMIN_RINGS, "IAS", True, _GARMIN_MODE, "l0", "", _GARMIN_LEDS),
    "kfc150": Autopilot("FD", None, None, None, False, _VS_ENGAGED, "l0", "", {**_FLAG, "AP APR": _APR_OR_BC}),
    "kap140": Autopilot(None, None, None, None, False, _KAP140_MODE, f"l0 0 > (L:{AP_MODE}, Number) 0 < and",
                        " with the autopilot already on, a VS press",
                        {"AP Master": _FLAG["AP Master"],
                         **{light: f"{_FLAG['AP Master']} {read} and"
                            for light, read in {**_FLAG, "AP APR": _APR_OR_BC}.items() if light != "AP Master"}}),
}
# the modes whose rings swap their two layers while their window (an L: variable of the sim's time) is open
SWAPPED = {"AP": AP_WINDOW}


def _open(window):
    # Reject a deadline left by a previous flight even before the first light update.
    return f"(L:{window}, Number) {parts.NOW} - s3 0 > l3 {WINDOW_S + 1} > ! and"


def _extend(window):
    return f"{parts.NOW} {WINDOW_S} + (>L:{window})"


def _reference(autopilot):
    return "rate or speed" if AUTOPILOTS[autopilot].speed else "rate"


def _modes(autopilot):
    speed = AUTOPILOTS[autopilot].speed
    return f"VS or {speed}" if speed else "VS"


def window_text(autopilot):
    """What the cheat sheet says of the AP rings' window, by the autopilot part"""
    return (f"for {WINDOW_S} s after {_modes(autopilot)} engages{AUTOPILOTS[autopilot].window_from} or a tap of the "
            f"knob push in it, each turn restarting it, the other way round: the {_reference(autopilot)} without ⇆")


def window_toggle(autopilot):
    """Toggle on release, so even a detent before the next light update uses the new layer. Record
    the current mode too, so the watch won't mistake it for a subsequent change of mode."""
    toggle = (f"{AUTOPILOTS[autopilot].mode} s0 (>L:{AP_MODE}) l0 0 > {_open(AP_WINDOW)} ! and "
              f"{parts.NOW} {WINDOW_S} + * (>L:{AP_WINDOW})")
    return Own(f"in {_modes(autopilot)}: rings on the {_reference(autopilot)} for {WINDOW_S} s, or back to the "
               "altitude", toggle)


def kap140_vs():
    """Select the rate directly after AP engagement. If VS is already active, leave its rate alone.
    Otherwise wait for VS to engage before swapping the rings. Never leave a captured glideslope."""
    code = (f"(A:AUTOPILOT MASTER, Bool) (A:AUTOPILOT GLIDESLOPE ACTIVE, Bool) ! and if{{ "
            f"(A:AUTOPILOT VERTICAL HOLD, Bool) (A:AUTOPILOT ALTITUDE LOCK, Bool) ! and if{{ "
            f"1 (>L:{AP_MODE}) {_extend(AP_WINDOW)} }} els{{ "
            f"1 neg (>L:{AP_MODE}) 0 (>L:{AP_WINDOW}) 0 (>K:AP_PANEL_VS_ON) }} }}")
    return Own(f"with AP on, press VS to set rate with rings for {WINDOW_S} s (except on glideslope)", code)


def window_watch(autopilot):
    """Ahead of the AP Master light, discard deadlines from an earlier flight, extend the window
    while ⇆ is held and open or close it on a change of vertical mode."""
    ap = AUTOPILOTS[autopilot]
    return (f"(L:{AP_WINDOW}, Number) {parts.NOW} - {WINDOW_S + 1} > if{{ 0 (>L:{AP_WINDOW}) }} "
            f"(L:{_var('AP')}, Bool) {_open(AP_WINDOW)} and if{{ {_extend(AP_WINDOW)} }} "
            f"{ap.mode} sp0 l0 (L:{AP_MODE}, Number) == ! if{{ {ap.opens} if{{ {_extend(AP_WINDOW)} }} "
            f"els{{ 0 (>L:{AP_WINDOW}) }} l0 (>L:{AP_MODE}) }}")


# per navigator part: the panel's units of FMS1 and FMS2 where they are not 1 and 2. The G1000 NXi's unit 1 is its MFD
# (with the panel's COM 1, the radios sharing a knob); the IFR-1 has modes for its radios, so FMS1 is the PFD, as the
# G1000 numbers its displays.
FMS_UNITS = {"navigator-g1000": (2, 1)}
# the navigators whose map's tilt up and down (the panel's PAN_UP and PAN_DN, on the RANGE knob) is their volume knob,
# up and down: the GNS (its COM radio's, gns.navigator()) and the GTN (TDS's, gtn._map(), and PMS50's), by their keys'
# start. The outer ring with ⇆ held turns it (↻, ↺), in place of the map's range, which the inner ring keeps; the
# Bonanza's sends each of its navigators' own (bonanza_extra()).
VOLUME_KNOB = ("gns", "gtn")
VOLUME = ("PAN_UP", "PAN_DN")
# TDS's GTN in a unit of its own (a navigator part gtn750-tds1 and the like): MENU its HOME (the panel's), held down as
# long as the key, so the GTN times the press itself, held 2 s its map, as the Bonanza's MENU (bonanza_extra()); and
# ENT, which it takes only on its touchscreen, its volume knob's push (the panel's RANGE push: squelch with COM
# selected, ident with NAV), a tap, as the panel sends it: held 2 s, it would tune 121.5 (gtn._map()). CLR, on its
# touchscreen too, stays unmapped.
TDS_PUSH = "PTR"


def tds_gtn(family, unit):
    """The name of TDS's GTN in a unit of the profile ("GTN 750"), None for another navigator"""
    found = next((p for p in family.PIECES if p.KIND == "navigator" and (unit,) == p.UNITS
                  and p.KEY.startswith("gtn") and "-tds" in p.KEY), None)
    return found and f"GTN {found.KEY[3:6]}"


def volume_knob(family, unit):
    """Whether the navigator of a unit of the profile turns its volume on its map's tilt (VOLUME_KNOB)"""
    return any(p.KIND == "navigator" and (unit,) == p.UNITS and p.KEY.startswith(VOLUME_KNOB) for p in family.PIECES)


_MODE_TEST = "(A:TRANSPONDER STATE:1, Enum) 1 >"           # on, ALT or another mode past standby
# XPDR MODE as the tables have it: by that test the way to standby, else the way to ALT, then what both do
_MODE_WAYS = re.compile(re.escape(_MODE_TEST) + r" if\{ ([^{}]*) \} els\{ ([^{}]*) \}(.*)")


def transponder_mode(family, alt):
    """A detent of a MODE ring: the panel's XPDR MODE, which switches between standby and ALT, only from standby or
    off (alt) or only from ALT or on (not alt), so each way takes the transponder one way however far it turns: of a
    code of the tables' shape (_MODE_WAYS) the one way alone; ValueError for a code of another shape"""
    code = family.DEVICE[1].get("XPDR_MODE")
    if code is None:
        return Panel(1, "XPDR_MODE")                  # its reason
    ways = _MODE_WAYS.fullmatch(tapped(code))
    if not ways:
        raise ValueError(f"{family.NAME}: XPDR_MODE is not of the tables' shape: {code!r}")
    test = _MODE_TEST + (" !" if alt else "")
    return Own("transponder to ALT" if alt else "to standby", f"{test} if{{ {ways[2 if alt else 1]}{ways[3]} }}")


def part(family, kind):
    """The key of the profile's part of this kind (its PARTS, as "autopilot-kap140" -> "kap140")"""
    found = next((p.KEY for p in family.PIECES if kind == p.KIND), None)
    if found is None:
        raise ValueError(f"{family.NAME} has no {kind} part")
    return found


def fms_units(family):
    """(FMS1's unit, FMS2's unit) in the profile"""
    return next((units for p, units in FMS_UNITS.items() if p in family.PARTS), (1, 2))


def amber(device, button):
    """A key's use: the panel key, and held its amber function where that is one of AMBER"""
    shifted = BM.shifted(button)
    return {"key": Panel(device, button), **({"hold": Panel(device, shifted)} if shifted in AMBER else {})}


def _table_modes(key, table, autopilot):
    """The uses of the modes of TABLE, with the IFR-1's rules over the panel's: the 10° rings as ten 1° steps
    (TENFOLD), BARO's outer ring ten steps (baro_coarse()), the holds of ⇆ (HOLDS, the autopilot's in HDG, TALK in
    COM1 and COM2: the panel's audio of that radio, held longer its MIC) and MODE's rings each one way
    (transponder_mode())"""
    family = FAMILIES[key]
    out = {f"Button_{name}_{ring}": dict(use) for name, rings in TABLE.items() for ring, use in rings.items()}
    for (button, coarse), fine in TENFOLD.items():
        assert out[button]["turn"] == Panel(1, coarse), (button, out[button]["turn"])
        if fine in table[1] and _repeatable(tapped(table[1][fine])):    # else the panel's 10° (the G3X's course)
            out[button]["turn"] = Times(Panel(1, fine), TENFOLD_STEPS)
    for ring, way in (("OI", "UP"), ("OD", "DN")):
        out[f"Button_COM2^_{ring}"]["turn"] = baro_coarse(key, table, way)
    for button, source in HOLDS.items():
        out[button]["hold"] = source
    if hold := autopilot.hdg_hold:
        out["Button_COM1^_TOG"]["hold"] = Panel(1, hold)
    for com, talk in TALK.items():
        out[f"Button_COM{com}_TOG"] = {"key": Panel(com, "COM_SWAP"), "hold": Panel(1, f"COM{com}"),
                                       "long_hold": Panel(1, talk)}
    for ring, alt in zip(KNOB, (True, False, True, False), strict=True):
        out[f"Button_XPDR^_{ring}"] = {"turn": transponder_mode(family, alt)}
    return out


def _ap(autopilot_key):
    """The uses of AP and the bottom row: the selected altitude 1000 ft on the outer ring and 100 ft on the inner, as
    the selectors the profiles drive have them; with ⇆ held the inner ring is the panel's UP and DN (the rate or speed;
    Autopilot.rings where they are not), the outer ring AP_COARSE of them at once, in the window the other way round
    (SWAPPED); the push tapped opens or closes the window, held VNV, and a detent while it is down lets go of it, as a
    push comes easily with a turn of the rings (build()). The bottom row's keys, ALT's and APR's amber held; HDG held
    the heading bug to the heading (the panel's HDG SYNC, ⇆ in HDG), as it is set just before HDG is pressed, HDG then
    sending on its release, as every key with a hold; VS held Autopilot.vs_hold."""
    autopilot = AUTOPILOTS[autopilot_key]
    out = {f"Button_AP_{ring}": {"turn": Panel(1, button)} for ring, button in
           zip(KNOB, ("ALT_1000_UP", "ALT_1000_DN", "ALT_100_UP", "ALT_100_DN"), strict=True)}
    up, down = autopilot.rings or (Panel(1, "UP"), Panel(1, "DN"))
    for ring, step in (("OI", Times(up, AP_COARSE)), ("OD", Times(down, AP_COARSE)), ("II", up), ("ID", down)):
        out[f"Button_AP_{ring}"]["held"] = step
    out["Button_AP_CRSR"] = {"key": window_toggle(autopilot_key), "hold": Panel(1, "VNV")}
    out["Button_AP_TOG"] = {"tap": None, "hold": None}
    for name in AP_ROW:
        out[f"Button_AP_{name}"] = amber(1, name) if name in ("APR", "ALT") else {"key": Panel(1, name)}
    out["Button_AP_HDG"]["hold"] = Panel(1, "HDG_SYNC")
    if autopilot_key == "kap140":
        out["Button_AP_VS"]["key"] = kap140_vs()
    if hold := autopilot.vs_hold:
        out["Button_AP_VS"]["hold"] = Panel(1, hold)
    return out


def _fms(family, autopilot):
    """The uses of FMS1 and FMS2: the unit's keys and knob, with ⇆ held its map's range, or the outer ring the volume
    where the navigator turns it on the map's tilt (volume_knob()); ⇆ tapped the unit's HOME; TDS's GTN's MENU and ENT
    (tds_gtn(), TDS_PUSH); VNAV the panel's VNV where Autopilot.vnav"""
    out = {}
    for name, unit in zip(FMS_MODES, fms_units(family), strict=True):
        shift = "S_" if unit == 2 else ""          # a unit's map: unit 2's is on device 1 with SHIFT (part.place)
        held = {**MAP, **(dict(zip(KNOB[:2], VOLUME, strict=True)) if volume_knob(family, unit) else {})}
        for ring, button in FMS_KNOB.items():
            out[f"Button_{name}_{ring}"] = {"turn": Panel(unit, button), "held": Panel(1, shift + held[ring])}
        for ifr1_key, button in FMS.items():
            out[f"Button_{name}_{ifr1_key}"] = amber(unit, button)
        if gtn := tds_gtn(family, unit):
            out[f"Button_{name}_MENU"]["key"] = Own(f"{gtn} HOME (held 2 s: the map)", family.DEVICE[unit]["HOME"])
            code = family.DEVICE[1].get(shift + TDS_PUSH)
            out[f"Button_{name}_ENT"]["key"] = (
                Own(f"{gtn} volume push: squelch, or ident with NAV", tapped(code)) if code else
                Panel(1, shift + TDS_PUSH))
        out[f"Button_{name}_TOG"] = {"tap": Panel(unit, "HOME"), "hold": None}
        if autopilot.vnav:
            out[f"Button_{name}_VNAV"] = {"key": Panel(1, "VNV")}
    return out


def _xpdr(table):
    """The uses of XPDR: the outer ring selects the squawk digit, the inner ring steps it; with ⇆ held the panel
    dimmer on the outer ring and the flood dimmer on the inner; ⇆ tapped the VFR code and back, as MODE's ⇆. No IDENT:
    a tap sent it too easily, and a detent that came with the press changed the squawk unseen before it"""
    out = {f"Button_XPDR_{ring}": {"turn": own} for ring, own in (
        ("OI", squawk_select(1)), ("OD", squawk_select(-1)),
        ("II", squawk_digit(table, "UP")), ("ID", squawk_digit(table, "DN")))}
    for ring, button in zip(KNOB, ("PANEL_LT_UP", "PANEL_LT_DN", "FLOOD_LT_UP", "FLOOD_LT_DN"), strict=True):
        out[f"Button_XPDR_{ring}"]["held"] = Panel(1, button)
    out["Button_XPDR_TOG"] = {"tap": Panel(1, "VFR"), "hold": None}
    return out


def uses(key):
    """{IFR-1 button: {use: source}} for the profile of this key. A use is "turn" (a detent), "held" (a detent with
    ⇆ held), "key" (a key's press, or its tap where it has a hold), "hold" (a key held HOLD_MS, sent while still
    down; for ⇆ of COM1 and COM2 sent when let go after HOLD_MS), "long_hold" (⇆ of COM1 and COM2 held TALK_MS, sent
    at once, its release then sending nothing), "tap" (⇆ as a modifier, let go at once), "bezel" (a key of TDS's GTN,
    {"press": key-down, "release": key-up}, held as long as the key is, beside its tap and hold, if any: entry()); a
    source is a Panel button, an Own code, a Plus of both, a Panel button or an Own Times over, or None for nothing.
    The modes of TABLE (_table_modes()), AP and the bottom row (_ap()), FMS1 and FMS2 (_fms()) and XPDR (_xpdr()), the
    buttons that let go of the held keys (build()), the profile's own uses (EXTRA) over them, and the keys on the right
    in every other mode (like())."""
    family = FAMILIES[key]
    table = profile.tables(family)
    autopilot = part(family, "autopilot")
    out = {**_table_modes(key, table, AUTOPILOTS[autopilot]), **_ap(autopilot), **_fms(family, AUTOPILOTS[autopilot]),
           **_xpdr(table), **{button: {"key": None} for button in SHIFT_BUTTONS}}    # clear(), by build()
    for (button, use), source in (EXTRA[key]() if key in EXTRA else {}).items():
        out[button][use] = source
    # the keys on the right in every other mode: the FMS key's uses, the profile's own of EXTRA too (like())
    for button in BUTTONS:
        if fms := like(button):
            out[button] = dict(out[fms])
    assert set(out) == set(BUTTONS), sorted(set(out) ^ set(BUTTONS))
    return {button: out[button] for button in BUTTONS}


def tapped(entry):
    """A table entry sent at once, as a tap: its press code, then its release code (a key held as long as the panel's,
    as TDS's GTN keys); None stays None"""
    if entry is None or isinstance(entry, str):
        return entry
    if "long" in entry:
        raise ValueError(f"an entry that tells a tap from a hold cannot go out at once: {entry!r}")
    return " ".join(filter(None, (entry.get("press"), entry.get("release"))))


# ---------------- the Black Square Bonanza's own uses ----------------
def _codes(navigators, button, kind):
    """What the navigators of a kind (a part of their key: "gtn" TDS's and PMS50's GTN, "gns" the GNS) among a unit's
    send for a panel button of their map, joined, each at once (tapped()): "" where none takes it"""
    return " ".join(tapped(n.DEVICE[1][button]) for n in navigators if kind in n.KEY and button in n.DEVICE[1])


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
    units = {1: ("GTN 750", "", black_square_bonanza.UNIT1_NAVIGATORS),
             2: ("GTN 650", "S_", black_square_bonanza.UNIT2_NAVIGATORS)}
    out = {}
    for ring, kln, way, volume in (("OI", "PAN_RIGHT", "CW", "UP"), ("OD", "PAN_LEFT", "CCW", "DN")):
        for mode, unit in (("FMS1", 1), ("FMS2", 2)):
            gtn, shift, navigators = units[unit]
            gns = f"GNS {('530', '430')[unit - 1]}"
            code = (f"{_codes(navigators, f'{shift}RANGE_{way}', 'gns')} "
                    f"{_codes(navigators, f'{shift}PAN_{volume}', 'gtn')}")
            own = Own(f"{gns} map range; {gtn} volume", code)
            out[f"Button_{mode}_{ring}", "held"] = Plus(Panel(1, kln), own) if unit == 1 else own
    gtn750_home, gtn650_home = _tds_homes()
    edm = {side: FAMILIES["black-square-bonanza"].DEVICE[1][f"S_{way}"]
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
    in FMS2 is the Bonanza's tip tank pumps, and OBS pitot heat (as ⇆ held in BARO, HOLDS), as OBS held in FMS2 is
    the Bonanza's prop heat. Those keys then send their tap on release, their hold at once (HOLD_MS). The fuel
    selector stays the cockpit's (bonanza_extra()); the DA40 has no oxygen, tip tanks or prop heat."""
    holds = {"CDI": _ELECTRIC_PUMP,
             "FPL": Own("NG fuel transfer pump on or off", "(L:XFER_SWITCH, Bool) ! (>L:XFER_SWITCH)"),
             "OBS": HOLDS["Button_COM2^_TOG"]}
    return {(f"Button_{fms}_{key}", "hold"): own for fms in ("FMS1", "FMS2") for key, own in holds.items()}


def c182t_extra():
    """{(IFR-1 button, use): source} over the panel's, for Carenado's C182T (EXTRA): CDI held in FMS1 and FMS2 alike,
    which the G1000 NXi leaves free, the electric fuel pump, as the project the C182T is flown with switches it and as
    in the DA40 (da40_extra()); CDI then sends its tap on release, its hold at once (HOLD_MS). VNAV, in FMS1 and FMS2
    alike, is the vertical speed calculator (the panel's VNV), as the AP knob's push held, as the KAP 140 has no
    VNAV, and held the MFD's Detail softkey (the panel's VNAV). Its tap goes on release: VNV's press alone, VS and the
    rate (both steps would not fit MobiFlight's message), as the AP HDG light's code sets the rate once more as VS
    engages a moment later (parts.settle())."""
    vnv = Own("VNV, to waypoint: NXi VSR or works it out", FAMILIES["carenado-c182t"].DEVICE[1]["VNV"]["press"])
    return {**{(f"Button_{fms}_{key}", "hold"): source for fms in ("FMS1", "FMS2")
               for key, source in (("CDI", _ELECTRIC_PUMP), ("VNAV", Panel(1, "VNAV")))},
            **{(f"Button_{fms}_VNAV", "key"): vnv for fms in ("FMS1", "FMS2")}}


# per profile: the IFR-1's uses over the panel's, as a function of no arguments (uses())
EXTRA = {"black-square-bonanza": bonanza_extra, "cows-da40": da40_extra, "carenado-c182t": c182t_extra}


_OF_A_MODE = re.compile(rf"Button_([A-Z0-9]+\^?)_({'|'.join((*KNOB, 'TOG', 'CRSR', *FMS_KEYS))})")


def mode(button):
    """The mode an IFR-1 button belongs to, shifted ones with ^ ("Button_COM1^_OI" -> "COM1^"), None for the bottom
    row and SHIFT_SW and UNSHIFT_SW, which every mode shares"""
    match = _OF_A_MODE.fullmatch(button)
    return match[1] if match else None


def like(button):
    """The FMS key whose uses a key on the right has in a mode other than FMS1 and FMS2 ("Button_COM2^_CLR" ->
    "Button_FMS2_CLR"): FMS2's in COM2, NAV2 and their shifted modes, as the second radios go with the second unit,
    FMS1's in every other mode; None for any other button"""
    name, key = mode(button), button.rsplit("_", 1)[1]
    if name is None or name in ("FMS1", "FMS2") or key not in RIGHT_KEYS:
        return None
    return f"Button_{'FMS2' if name.rstrip('^') in UNIT2_MODES else 'FMS1'}_{key}"


def _key_down(button):
    """The L: variable that keeps an IFR-1 key down (_down()): a key on the right in another mode shares its FMS key's
    (like()), as it does the same, so clear() lets go of both by one name and its message stays as long"""
    return _down((like(button) or button).removeprefix("Button_"))


def _shared_marks():
    """Number the buttons sharing each FMS key once, in BUTTONS order."""
    groups = {}
    for button in BUTTONS:
        if fms := like(button):
            groups.setdefault(fms, [fms]).append(button)
    return {button: i for group in groups.values() for i, button in enumerate(group, 1)}


_SHARED_MARKS = _shared_marks()


def _key_mark(button):
    """What a key's press sets its L: variable (_key_down()) to: 1, or for a key whose variable the keys on the right
    of other modes share, a number of its own (the FMS key 1, the others 2 on, in BUTTONS' order), which its hold
    tests (_went_down()). MobiFlight fires a hold on the button the key went down on HOLD_MS after the press, even
    when its release went to another mode's button: a press of the key in another mode within HOLD_MS, after a change
    of mode let go of the first, then takes no hold of the first press for its own."""
    return _SHARED_MARKS.get(button, 1)


def _shared(button):
    """Whether a key's L: variable (_key_down()) is shared by the keys on the right of several modes"""
    return button in _SHARED_MARKS


def _is_down(button):
    """The read of a key's L: variable as a test that it is down: a flag, or the number of the button it went down on
    where several share it (_key_mark()), or the KAP 140's retry deadline (parts.kap140_push)"""
    return f"(L:{_key_down(button)}, {'Number' if _shared(button) or button == 'Button_AP_CRSR' else 'Bool'})"


def _went_down(button):
    """The test that the key went down on this button, for its hold (_key_mark()): its L: variable set, by this button
    where others share it"""
    return f"{_is_down(button)} {_key_mark(button)} ==" if _shared(button) else _is_down(button)


def is_modifier(button):
    """Whether a button is ⇆ of a mode whose knob it modifies (MODIFIED)"""
    return button.endswith("_TOG") and mode(button) in MODIFIED


def is_ring(button):
    """Whether a button is a detent of a ring"""
    return button.rsplit("_", 1)[1] in KNOB


def held(name, tap):
    """⇆ of the mode name as a modifier: pressed, it sets its L: variable (_var()) and clears its _Turned; let go, it
    sends tap (None: nothing) unless a detent came between or the mode changed since the press (clear() let go of it),
    however long it was held, then clears the modifier. It has no hold (Autopilot.vs_hold). Its long release is its
    release, so a slow tap counts, but in a mode of QUICK, where it only clears the modifier; either way the ring leaves
    its held layer whatever MobiFlight sends on a release after a hold."""
    on, turned = _var(name), _var(name, True)
    release = f"(L:{on}, Bool) (L:{turned}, Bool) ! and if{{ {tap} }} {lset(on, 0)}" if tap else lset(on, 0)
    return {"press": f"{lset(on, 1)} {lset(turned, 0)}", "release": release,
            "long": lset(on, 0) if name in QUICK else release}


def knob(name, turn_code, held_code=None, mark=True, autopilot=None):
    """A detent of the knob of the mode name, whose ⇆ is a modifier: turn_code, or held_code while ⇆ is held; in a
    mode of SWAPPED while its window is open, the other way round, and each detent then keeps it open WINDOW_S more,
    with ⇆ held too, so a ring held on the altitude through the window's end stays on it. Without held_code (no use
    with ⇆ held, or one the profile leaves unmapped) it sends turn_code either way, except in XPDR, where a
    missing dimmer must never change the squawk. Every detent marks the knob turned, so ⇆ let go sends nothing
    (but where ⇆ sends nothing at all: not mark). A detent that sends nothing at all is None."""
    on, turned = f"(L:{_var(name)}, Bool)", _var(name, True)
    window = SWAPPED.get(name)
    held_layer = on
    if held_code and window:       # with the window open, swap the layers and extend it
        ap = AUTOPILOTS[autopilot]
        # The first detent can beat the AP Master light. Use the same transition rule here,
        # record the mode and extend the window once, whichever saw the change first.
        previous = f"(L:{AP_MODE}, Number)"
        mode_code = ap.mode.replace(previous, "l2")
        opens = ap.opens.replace(previous, "l2")
        # Cache the flags shared by the mode, VNV cancellation and the reference selector.
        # The Bonanza's five-step detent would otherwise exceed the message size.
        reads = []
        for register, flag in enumerate((_FLAG["AP VS"], _FLAG["AP ALT"]), 4):
            if (mode_code + held_code).count(flag) > 1:
                reads.append(f"{flag} sp{register}")
                mode_code = mode_code.replace(flag, f"l{register}")
                held_code = held_code.replace(flag, f"l{register}")
        layer = (f"{previous} sp2 {mode_code} s0 (>L:{AP_MODE}) l0 l2 == if{{ {_open(window)} }} "
                 f"els{{ {opens} 0 > }} s0 {parts.NOW} {WINDOW_S} + * (>L:{window}) l0 {on} == !")
        held_layer = " ".join([*reads, layer])
    if held_code and turn_code:
        code = f"{held_layer} if{{ {held_code} }} els{{ {turn_code} }}"
    elif held_code:
        code = f"{held_layer} if{{ {held_code} }}"
    elif name == "XPDR" and turn_code:
        code = f"{on} ! if{{ {turn_code} }}"
    else:
        code = turn_code
    return f"{code} {lset(turned, 1)}" if code and mark else code or None


# ---------------- the lights ----------------
READS = re.compile(r"\(A:([^),]+)")              # the variables a light reads
# the lights that also carry VNV's recalculation (parts.follow()), as MobiFlight runs a light's code over and over:
# the AP VS light watches the rate and the speed guards, the AP ALT light works the rate out anew. While VNV follows,
# the AP VS light blinks, half a second on and half off by the sim's clock (blink()), and shows its flag again after.
FOLLOW = ("AP VS", "AP ALT")
SETTLE = "AP HDG"           # the light whose code carries VNV's rate set once more as VS engages (parts.settle())


def blink(autopilot):
    """Blink when VNV follows with VS engaged. Otherwise show the autopilot's usual VS indication."""
    # parts.follow() already read VS, the master and the clock.
    read = "l2" if autopilot == "kap140" else "l9"
    return f"{read} (L:{parts.VNV_ACTIVE}, Bool) if{{ l8 2 * flr 2 % * }}"


def leds(family, key=None):
    """{light: code} of a profile (Autopilot.leds), with VNV's recalculation ahead of the two lights of
    FOLLOW where its VNV is the vertical speed calculator (family.VNV_ARGS), and its rate set once more as VS engages
    ahead of SETTLE's (parts.settle(): those two lights' codes have no room left), the AP rings' window watched
    ahead of the AP Master light (window_watch()), and in the profile of key the standby following the PFD ahead of
    its light of STANDBY_FOLLOWS (standby_follow()) and the displays kept full ahead of its light of DISPLAYS_FULL
    (aircraft.C182T_DISPLAYS): each leaves nothing on the stack, so the light still shows its
    read, but for the AP VS light's blinking while VNV follows (blink())"""
    autopilot = part(family, "autopilot")
    out = dict(AUTOPILOTS[autopilot].leds)
    if family.VNV_ARGS:
        for light, code in zip(FOLLOW, parts.follow(**family.VNV_ARGS), strict=True):
            read = blink(autopilot) if light == "AP VS" else out[light]
            out[light] = f"{code} {read}"
        out[SETTLE] = f"{parts.settle()} {out[SETTLE]}"
    out["AP Master"] = f"{window_watch(autopilot)} {out['AP Master']}"
    if key in STANDBY_FOLLOWS:
        light = STANDBY_FOLLOWS[key]
        out[light] = f"{standby_follow()} {out[light]}"
    if key in DISPLAYS_FULL:
        light = DISPLAYS_FULL[key]
        out[light] = f"{aircraft.C182T_DISPLAYS} {out[light]}"
    return out


def light_name(ifr1_profile, light):
    """An AP light item's name in MobiFlight's list: the flags it shows, VNV's codes where it carries one, and
    the AP rings' window on the AP Master light"""
    flags = ", ".join(dict.fromkeys(READS.findall(AUTOPILOTS[ifr1_profile.AUTOPILOT].leds[light])))
    vnv = ifr1_profile.FAMILY.VNV_ARGS
    follows = "; VNV recalculation" if vnv and light in FOLLOW else "; VNV's rate as VS engages" if (
        vnv and light == SETTLE) else ""
    window = "; AP rings' window" if light == "AP Master" else ""
    standby = "; standby altimeter follows the PFD" if STANDBY_FOLLOWS.get(ifr1_profile.KEY) == light else ""
    displays = "; G1000 displays kept full" if DISPLAYS_FULL.get(ifr1_profile.KEY) == light else ""
    return f"{light} light: {flags}{follows}{window}{standby}{displays}"


# ---------------- a profile ----------------
Use = namedtuple("Use", "source entry reason")   # a source, what it sends in the profile (None: nothing) and why not
NO_USE = Use(None, None, None)                   # no source: nothing sent, for no reason of the profile's
# what entry() makes of a button: its table entry (code), the keys whose L: variables clear() lets go of on a change
# of mode (held: the key's own, by its mode and key), the key-up of a key of TDS's GTN (key_up, a
# KeyUp, sent by the other FMS key's buttons, build()) and the delay of its hold (hold_ms)
Sent = namedtuple("Sent", "code held key_up hold_ms", defaults=((), None, None))
KeyUp = namedtuple("KeyUp", "test code flag")    # a key-up: the test that the key is down, the key-up, the key's flag


def taken(reason):
    """A reason without its offer of the button for a mapping of the user's own, for a button the profile maps"""
    return reason.removesuffix(": free for your own mapping")


def own_words(reason):
    """A reason of the profile's tables without the panel's docs it names, "(docs/using/....md)", which are not
    in this repository"""
    return re.sub(r" \(docs/[^)]*\)", "", reason)


def resolve(table, family, source):
    """A source's Use in the profile, whose DEVICE tables are table (profile.tables())"""
    if source is None:
        return NO_USE
    if isinstance(source, Own):
        return Use(source, source.code, None)
    if isinstance(source, Plus):
        panel = resolve(table, family, source.panel)
        code = " ".join(filter(None, (tapped(panel.entry), source.own.code)))
        return Use(source, code or None, None if code else panel.reason)
    if isinstance(source, Times):
        panel = resolve(table, family, source.panel)
        code = panel.entry and repeated(tapped(panel.entry), source.count)
        return Use(source, code or None, None if code else panel.reason)
    if source.button in table[source.device]:
        return Use(source, table[source.device][source.button], None)
    return Use(source, None, own_words(family.UNMAPPED[source.device][source.button]))


_TOKEN = re.compile(r"\([^)]*\)|\S+")                     # a code's tokens: a variable read or set, or a word
_REPEATABLE = re.compile(r"\(>[KHB]:[^\d)][^)]*\)")        # an event of one value or none (not K:2:)
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def repeated(code, count):
    """A code that sends each run of its events count times where it sends it once, a run whole, so a press and its
    release stay in order: its tests (the autopilot's mode) run once, and it stays short enough for MobiFlight's
    message, where the whole code count times would not. Only for a code of the UP and DN keys' shape: events, each of
    no value or (a K: event or B: input event) a number just before it, in blocks of if{, els{ and }, each if{ after
    one read, its test. Anything else could set a variable once for count events or leave an event's computed value to
    its first send alone, so it raises ValueError."""
    tokens = _TOKEN.findall(code)
    out, run = [], []
    for token, after in zip(tokens, [*tokens[1:], None], strict=True):
        if _REPEATABLE.fullmatch(token) or (_NUMBER.fullmatch(token) and after and _REPEATABLE.fullmatch(after)
                                            and after.startswith(("(>K:", "(>B:"))):
            run.append(token)
            continue
        if not (token in ("if{", "els{", "}") or (token.startswith("(") and token[1] != ">" and after == "if{")):
            raise ValueError(f"a code that is not events in tests cannot repeat ({token!r}): {code!r}")
        out += run * count + [token]
        run = []
    return " ".join(out + run * count)


def _repeatable(code):
    """Whether a code may go out many times at once as repeated() sends it"""
    try:
        repeated(code, 2)
    except ValueError:
        return False
    return True


def holds(used):
    """A key's (tap, hold, longer hold) codes, each sent at once (tapped()), from its Uses; a longer hold takes the
    place of a hold that sends nothing or only the tap (TALK where a profile leaves the radio's audio unmapped)"""
    plain, hold, longer = (tapped(used[use].entry) if use in used else None for use in ("key", "hold", "long_hold"))
    if longer is not None and (hold is None or hold == plain):
        hold, longer = longer, None
    return plain, (hold if hold != plain else None), longer


def entry(button, used, inert=False, vnv=None, autopilot=None):
    """What an IFR-1 button sends (Sent) from its Uses ({use: Use}), or None where it sends nothing. inert: its mode's
    ⇆ is a modifier with nothing to do (inert()), which sends nothing and whose rings mark no turn for it. A key with
    a hold goes to _with_hold(). One without sends its entry as it is (_plain_key()), so an entry that tells a tap from
    a hold itself ("long") keeps MobiFlight's long release. vnv gives the vertical speed calculator's inputs.
    The AP rings use autopilot to check the current vertical mode on every detent."""
    sent = {use: u.entry for use, u in used.items()}
    name = mode(button)
    if sent.get("bezel") is not None and (is_modifier(button) or is_ring(button)):
        raise ValueError(f"{button}: a bezel key goes only with a key, not with ⇆ or a ring")
    if is_modifier(button):
        if sent.get("hold") is not None:
            raise ValueError(f"{button}: a modifier has no hold, as a detent that comes with its press would send it")
        return None if inert else Sent(held(name, tapped(sent.get("tap"))))
    if is_ring(button):
        turn_code = tapped(sent.get("turn"))
        held_code = tapped(sent.get("held"))
        if vnv and name == "AP" and held_code:
            # Give a manual rate step priority even while settle() is waiting for VS to engage.
            # ALT takes precedence over VS on the KFC 150 (parts.reference).
            cancel = (f"(L:{parts.VNV_ACTIVE}, Bool) (A:AUTOPILOT VERTICAL HOLD, Bool) and "
                      "(A:AUTOPILOT ALTITUDE LOCK, Bool) ! and")
            held_code = f"{cancel} if{{ {lset(parts.VNV_ACTIVE, 0)} }} {held_code}"
        code = turn_code
        if name in MODIFIED:
            # AP's modifier has no tap to suppress.
            code = knob(name, turn_code, held_code, mark=not inert and name != "AP", autopilot=autopilot)
        return code and Sent(code)
    plain = hold = longer = None
    if sent.get("hold") is not None or sent.get("long_hold") is not None:
        plain, hold, longer = holds(used)
    bezel = sent.get("bezel")
    if bezel is not None and (longer is not None or set(bezel) != {"press", "release"}):
        raise ValueError(f"{button}: a bezel key goes only with a key that has one hold or none: {bezel!r}")
    if hold is not None:
        return _with_hold(button, used, plain, hold, longer, bezel, vnv)
    return _plain_key(button, sent.get("key"), bezel)


def _with_hold(button, used, plain, hold, longer, bezel, vnv):
    """A key with a hold (entry()): a tap on its release, a hold at once, each only if the key went down here; with a
    hold of two steps, a bezel key or a longer hold (⇆ of COM1 and COM2) as below"""
    down, mark, mine = _key_down(button), _key_mark(button), _went_down(button)
    key_name = button.removeprefix("Button_")
    # the keys clear() lets go of: a key with a hold, by its own name; not a key on the right in another mode, whose
    # FMS key's L: variable it shares (_key_down())
    own = () if like(button) else (key_name,)

    def end(code):
        """A release: code where the key is down (any release, as one after a shift goes to the shifted mode's
        button), and the key let go"""
        return f"{_is_down(button)} if{{ {code} }} {lset(down, 0)}" if code else lset(down, 0)

    def at_hold(code):
        """A hold: code where the key went down on this button, as MobiFlight sends it, and the key let go; where
        the variable is shared, only then, so a late hold of a press let go of in another mode leaves a new
        press of the key there alone (_key_mark())"""
        if _shared(button):
            return f"{mine} if{{ {' '.join(filter(None, (code, lset(down, 0))))} }}"
        return end(code)
    # only VNV's hold has two steps: another entry of a press and a release (a KAP 140 key, parts.kap140_key()) goes
    # at once, as holds() taps it
    two = used["hold"].entry if "hold" in used and used["hold"].source == Panel(1, "VNV") else None
    if longer is None and isinstance(two, dict) and set(two) == {"press", "release"}:
        if bezel is not None:
            raise ValueError(f"{button}: a bezel key goes only with a hold of one step: {bezel!r}")
        return Sent(parts.kap140_push(down, plain, **vnv), held=own)
    # A long release may precede the timer. Both paths consume the same press, so only one fires.
    # A release after entering shift may reach another button sharing the same key. As for a tap,
    # consume any mark there. Only the timer needs to check which button started the hold.
    if longer is None and bezel is not None:
        # and a key of TDS's GTN held as long as the key (HOME, whose long press the GTN times itself): its key-down
        # on press, its key-up on any release, after the hold too, by a flag of its own, as the hold lets go of the
        # key's. Its key-up from a button that shares the key's flag (_key_down()), as a GTN key's without a hold
        # (_plain_key()), and clear() leaves the flag alone likewise.
        gtn = f"{down}_Bezel"
        up = f"(L:{gtn}, Bool) if{{ {bezel['release']} }} {lset(gtn, 0)}"
        return Sent({"press": f"{lset(down, mark)} {lset(gtn, 1)} {bezel['press']}",
                     "release": f"{end(plain)} {up}", "long": f"{end(hold)} {up}",
                     "hold": at_hold(hold)},
                    held=own, key_up=KeyUp(f"(L:{gtn}, Bool)", bezel["release"], gtn))
    if longer is None:
        return Sent({"press": lset(down, mark), "release": end(plain), "long": end(hold),
                     "hold": at_hold(hold)}, held=own)
    # ⇆ of COM1 and COM2: the hold when let go after HOLD_MS, the longer hold at once after TALK_MS
    return Sent({"press": lset(down, mark), "release": end(plain), "long": end(hold), "hold": at_hold(longer)},
                held=own, hold_ms=TALK_MS)


def _plain_key(button, plain, bezel):
    """A key without a hold (entry()): its entry as it is, or None. A bezel key's key-down on press, then the tap,
    and its key-up on release, as a GTN key's. A key held as long as the panel's (TDS's GTN): its key-up only from a
    button that shares the flag of the one that sent its key-down (_key_down()), so a release MobiFlight delivers to
    another mode reaches no other unit; one delivered to the other FMS key's buttons sends it there (build()).
    clear() releases a knob push or a key with no matching GTN key on the other unit. An entry that tells a tap from
    a hold ("long") goes as it is, with MobiFlight's long release after HOLD_MS (project())."""
    if bezel is not None:
        plain = {"press": " ".join(filter(None, (bezel["press"], tapped(plain)))), "release": bezel["release"]}
    if isinstance(plain, dict) and "release" in plain and "long" not in plain:
        down = _key_down(button)
        return Sent({**plain, "press": " ".join(filter(None, (lset(down, 1), plain.get("press")))),
                     "release": f"{_is_down(button)} if{{ {plain['release']} }} {lset(down, 0)}"},
                    key_up=KeyUp(_is_down(button), plain["release"], down))
    return plain and Sent(plain)


def inert(button, used_by):
    """Whether ⇆ of a modified mode (MODIFIED) has nothing to do: no tap, and no ring with a use while it is held (the
    G3X's FMS), so it sends nothing and its rings mark no turn for it"""
    name = mode(button)
    return (name in MODIFIED and used_by[f"Button_{name}_TOG"]["tap"].entry is None and
            not any(used_by[f"Button_{name}_{ring}"].get("held", NO_USE).entry for ring in KNOB))


def other_fms(button):
    """The button in the same place of the other FMS mode, for a button of FMS1 or FMS2 or a key on the right that
    has an FMS key's uses ("Button_FMS1_CRSR" -> "Button_FMS2_CRSR", "Button_COM2_DCT" -> "Button_FMS1_DCT"), None for
    any other button"""
    fms = like(button) or button
    name = mode(fms)
    if name not in FMS_MODES:
        return None
    return fms.replace(f"_{name}_", f"_{FMS_MODES[1 - FMS_MODES.index(name)]}_", 1)


# an IFR-1 profile (build()): its KEY, NAME (the panel's), USES ({button: {use: Use}}), DEVICE ({button: entry}),
# UNMAPPED ({button: reason}, every other button, with the reason of its first use the profile leaves unmapped), LEDS
# ({light: read}), UNITS (FMS1's and FMS2's panel units), HOLD_DELAYS ({button: ms}, a hold's delay other than
# HOLD_MS), and its FAMILY (FAMILIES[KEY]) and the keys of its AUTOPILOT and COCKPIT parts (part())
Profile = namedtuple("Profile", "KEY NAME USES DEVICE UNMAPPED LEDS UNITS HOLD_DELAYS FAMILY AUTOPILOT COCKPIT")


def _ring_lets_go(held_keys):
    """What a detent of the AP rings adds: the AP knob's push let go, and the second step of its hold of two (the
    KAP 140's VNV) too, so neither its tap nor its hold, nor that step on its release, comes with a turn"""
    return lset(_down("AP_CRSR"), 0) if "AP_CRSR" in held_keys else ""


def build(key, vfr=None):
    """The IFR-1 profile (Profile) of a panel profile (FAMILIES[key]). vfr: the VFR code ⇆ in XPDR and MODE squawks
    (profile.tables())."""
    family = FAMILIES[key]
    table = profile.tables(family, vfr)
    autopilot = part(family, "autopilot")
    used_by = {button: {use: resolve(table, family, source) for use, source in sources.items()}
               for button, sources in uses(key).items()}
    made = {button: entry(button, used, inert(button, used_by), vnv=family.VNV_ARGS,
                          autopilot=autopilot)
            for button, used in used_by.items()}
    device, unmapped, held_keys, hold_delays, alone = {}, {}, [], {}, []
    for button, sent in made.items():
        if sent is None:
            if button not in SHIFT_BUTTONS:
                unmapped[button] = next((u.reason for u in used_by[button].values() if u.reason), NOTHING_TO_DO)
            continue
        device[button] = sent.code
        held_keys += sent.held
        if sent.hold_ms is not None:
            hold_delays[button] = sent.hold_ms
        # a key of TDS's GTN let go in a mode of the other FMS key, after a change of mode with it down: its key-up
        # there, as no button of its own gets the release (and the key's own, after the hold too)
        twin = made.get(other_fms(button))
        if sent.key_up and not like(button) and (not _shared(button) or not (twin and twin.key_up)):
            # A knob push or a GTN paired with a different navigator has no guaranteed release in the new mode.
            alone.append(sent.key_up)
        if sent.key_up and twin and twin.key_up and twin.key_up.flag != sent.key_up.flag:
            test, key_up, flag = twin.key_up
            up = f"{test} if{{ {key_up} }} {lset(flag, 0)}"
            device[button] = {event: f"{code} {up}" if event in ("release", "long") else code
                              for event, code in sent.code.items()}
    if lets_go := _ring_lets_go(held_keys):        # a detent lets go of the AP knob's push (_ring_lets_go())
        for ring in KNOB:
            if (ring_button := f"Button_AP_{ring}") in device:
                device[ring_button] = f"{device[ring_button]} {lets_go}"
    for button, let_go in zip(SHIFT_BUTTONS, (clear(held_keys, shifting=True), clear(held_keys, key_ups=alone)),
                              strict=True):
        used_by[button] = {"key": Use(let_go, let_go.code, None)}
        device[button] = let_go.code
    device = {button: device[button] for button in BUTTONS if button in device}
    for button in device:               # a button that sends something is not free for a mapping of the user's own
        used_by[button] = {use: u._replace(reason=u.reason and taken(u.reason)) for use, u in used_by[button].items()}
    return Profile(KEY=key, NAME=family.NAME, USES=used_by, DEVICE=device, UNMAPPED=unmapped, LEDS=leds(family, key),
                   UNITS=fms_units(family), HOLD_DELAYS=hold_delays, FAMILY=family,
                   AUTOPILOT=autopilot, COCKPIT=part(family, "cockpit"))


def filename(key):
    """An IFR-1 project's file name, by its panel profile's key"""
    return f"avionics-panel-ifr1-{key}.mfproj"


def item_label(ifr1_profile, button, acts):
    """What an item is named by in MobiFlight's list: as the panel's (profile.label()), without the IFR-1's own flags,
    which every key with a hold and every modifier sets, but with the squawk digit the XPDR outer ring selects and
    the AP knob's push (what those set); the buttons that let go of the flags by what they do"""
    if button.endswith("SHIFT_SW"):
        return ifr1_profile.USES[button]["key"].source.name
    return ", ".join(name for name in profile.label(" ".join(acts.values())).split(", ")
                     if not name.startswith(STATE) or name == SQUAWK_DIGIT or
                     (button == "Button_AP_CRSR" and name == AP_WINDOW)) or "modifier of the rings"


# a code MobiFlight takes is shorter: its WASM module's message of 1024 bytes holds "MF.SimVars.Set." and the code,
# with room to spare (tests/rpn.py's well_formed())
MESSAGE = 1000


def _check_size(code, where):
    size = len(code.encode())
    if size >= MESSAGE:
        raise ValueError(f"{where}: {size} bytes, MobiFlight code must be shorter than {MESSAGE} bytes")


def pieces(code):
    """A code of Button_SHIFT_SW or Button_UNSHIFT_SW (clear(): statements that each end in a write outside a block
    and leave the stack as they found it) in pieces that each fit MobiFlight's message (MESSAGE), for an item each:
    MobiFlight runs every item of a button (InputEventExecutor.GetMatchingInputConfigs), so the profile's held keys
    never run out of room"""
    statements, current, depth = [], [], 0
    for token in _TOKEN.findall(code):
        current.append(token)
        depth += token.endswith("{") - (token == "}")
        if depth == 0 and token.startswith("(>"):
            statements.append(" ".join(current))
            current = []
    if current or not statements or " ".join(statements) != code:
        raise ValueError(f"not statements that each end in a write: {code!r}")
    for statement in statements:
        _check_size(statement, "mode change statement")
    out = [statements[0]]
    for statement in statements[1:]:
        if len(f"{out[-1]} {statement}".encode()) < MESSAGE:
            out[-1] = f"{out[-1]} {statement}"
        else:
            out.append(statement)
    return out


def _bindings(button, acts, hold_ms):
    """The actions, long release delay and GUID suffix of each item, in dispatch order.
    ButtonInputConfig compares whole milliseconds with > for long releases, but the hold timer uses >=.
    For COM ⇆, InputEventExecutor walks matching items in project order. Check the talk threshold
    first on release. Like the timer, it consumes the press before the listen threshold sees it."""
    if button.endswith("SHIFT_SW"):
        return [({"onPress": code}, HOLD_MS, f"/{i}" if i else "") for i, code in enumerate(pieces(acts["onPress"]))]
    bindings = [(acts, HOLD_MS - 1 if "onLongRelease" in acts else HOLD_MS, "")]
    if hold_ms > HOLD_MS:
        bindings.insert(0, ({"onLongRelease": acts["onHold"]}, hold_ms - 1, "/talk"))
    return bindings


def project(ifr1_profile, stamp=None, serial=SERIAL):
    """The project of an IFR-1 profile (ifr1.build()) as a dict: an InputConfigItem for each of its buttons, by the
    name MobiFlight gives it (Device {"Type": "Button", "Name": "Button_COM1_OI"}), and an OutputConfigItem for each AP
    light, its read as custom code (SimConnectValue VarType 2, CODE) to the light by its label (Device {"Type":
    "Output", "Pin": "AP HDG"}), as MobiFlight 11.3.1 writes a joystick's light (OutputConfigItem.cs,
    OutputConfig/Output.cs; its own IFR-1 sample, Samples/Test Autoshift.mfproj, without the DeviceType and DeviceName
    the sample also has, which MobiFlight no longer reads), its keys in the order MobiFlight writes them. Every item
    names the IFR-1 as its controller, which MobiFlight 11 binds to the one connected: SERIAL, or serial (one IFR-1's
    own, so MobiFlight need not bind it, profile.serial()). stamp: the text in brackets after the project's name, as
    the commit of the files (profile.VERSION). Button_SHIFT_SW and Button_UNSHIFT_SW take as many items as their code
    needs (pieces()). COM ⇆ has two release thresholds (_bindings()). The project is for the aircraft of AIRCRAFT,
    any for another profile."""
    controller = {"Name": NAME, "Serial": serial}
    title = f"{profile.NAME} for the IFR-1: {ifr1_profile.NAME}"
    items = []
    for button in BUTTONS:
        if button not in ifr1_profile.DEVICE:
            continue
        acts = profile.actions(ifr1_profile.DEVICE[button])
        label = item_label(ifr1_profile, button, acts)
        hold_ms = ifr1_profile.HOLD_DELAYS.get(button, HOLD_MS)
        split = _bindings(button, acts, hold_ms)
        for i, (piece, long_ms, suffix) in enumerate(split):
            for event, code in piece.items():
                _check_size(code, f"{button} {event}")
            of = f" ({i + 1} of {len(split)})" if len(split) > 1 else ""
            items.append({
                "button": profile.button_config(piece, long_delay=long_ms, hold_delay=hold_ms),
                "Device": {"Type": "Button", "Name": button},
                "GUID": str(uuid.uuid5(profile.ITEMS, f"ifr1/{ifr1_profile.NAME}/{button}{suffix}")),
                "Active": True,
                "Name": f"{button.removeprefix('Button_')}: {label}{of}",
                "Type": "InputConfigItem",
                "Controller": controller,
            })
    for light in LIGHTS:
        read = ifr1_profile.LEDS[light]
        _check_size(read, light)
        items.append({
            "Source": {"SimConnectValue": {"UUID": "", "Value": read, "VarType": 2}, "Type": "SimConnectSource"},
            "TestValue": {"type": 1, "Float64": 1.0},
            "Device": {"Name": light, "Pin": light, "Brightness": 255, "PwmMode": False, "Type": "Output"},
            "GUID": str(uuid.uuid5(profile.ITEMS, f"ifr1/{ifr1_profile.NAME}/{light}")),
            "Active": True,
            "Name": light_name(ifr1_profile, light),
            "Type": "OutputConfigItem",
            "Controller": controller,
        })
    return profile.project(f"{title}{f' ({stamp})' if stamp else ''}", title, items,
                           AIRCRAFT.get(ifr1_profile.KEY, ()))
