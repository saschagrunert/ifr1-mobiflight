"""The Octavi IFR-1's MobiFlight profiles, made from the panel's (README.md): for every profile of families.FAMILIES, a
project for the IFR-1 that sends what the panel's buttons send in that profile.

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
- A key with a hold (an amber function of AMBER of its panel key, TOG_HOLDS, MODE's cabin light, HDG's sync of the bug,
  VS's FLC or FD and ⇆ in HDG's LVL (Autopilot), the profile's own (settings), or VNV on the AP knob's push) sends its
  hold at once when held HOLD_MS, while still down, and its plain function on a tap, on its release; every other key
  sends on press as the panel's does, a key of TDS's GTN its key-up on release. A key may also hold a key of TDS's GTN
  down as long as it is held (a bezel use: its key-down on press, its key-up on any release, after a hold too), so the
  GTN tells its own tap from its long press. ⇆ in COM1 and COM2 sends its hold, the panel's COM 1 or COM 2 audio, when
  let go after HOLD_MS, and a longer one, its MIC 1 or MIC 2 (TALK), at once after TALK_MS. A hold of two steps (the KAP
  140's VNV) sends its first at once and repeats the rate only during engagement (vnv.kap140_push).
- MobiFlight sends a release to the button of the mode the IFR-1 is in by then, and Button_UNSHIFT_SW on every change of
  mode and on leaving shift. That button lets go of every ⇆ and every key with a hold (clear()), so one let go, or still
  held, after a change of mode sends nothing (but the key-up of a GTN key it holds down: a bezel use, as below), and a
  GTN key let go in any mode sends its key-up to the unit it went down on (its own button, a key on the right that
  shares its L: variable, or the other FMS key's buttons: build()), so to no other unit. Button_SHIFT_SW, on entering
  shift, lets go of ⇆ in the modes with a shift (clear(shifting=True)), whose release reaches the shifted button, so a
  hold of COM1 or COM2 sends nothing in HDG or BARO.
- The keys on the right (RIGHT_KEYS) in a mode other than FMS1 and FMS2, which MobiFlight reports from 11.3.1.5 on, do
  what they do in FMS1, but in COM2, NAV2 and their shifted modes in FMS2 (like()): the FMS key's uses, and its L:
  variable that keeps a key with a hold down, so clear() lets go of them with the FMS key's; each sets it to a number of
  its own, which its hold tests (key_mark()).
- A panel button the profile leaves unmapped leaves the IFR-1's unmapped too, with the profile's reason.

The layers: the AP rings set the selected altitude 1000 ft (outer) and 100 ft (inner), with ⇆ held the inner ring the
panel's UP and DN (on Garmin's autopilots, clockwise a faster FLC or IAS: Autopilot.rings) and the outer ring AP_COARSE
of them at once (a Times source), the other way round for WINDOW_S after VS or the speed mode engages (the KAP 140's VS
from ALT hold or the glideslope, or on an explicit VS press after AP engagement) or a tap of the knob push in them
(SWAPPED; Garmin's AP VS light blinks in FLC, which has no light); BARO's outer ring sends ten of the inner ring's steps
(baro_coarse()); XPDR's outer ring selects a squawk digit and its inner ring steps it, with ⇆ held the panel and flood
dimmers and ⇆ tapped the VFR code and back (no IDENT, which a tap sent too easily); MODE (XPDR shifted) the
transponder's mode, ALT one way and standby the other (transponder_mode()), its ⇆ the VFR code too. In every profile ⇆
held in NAV1 and NAV2 is the panel's NAV 1 and NAV 2 audio, in CRS1 the simulator's marker audio event, in CRS2 the
panel's DME audio and in BARO the simulator's pitot heat event (TOG_HOLDS); with ⇆ held in FMS1 and FMS2, the outer ring
of a GNS or a GTN is its volume (the GNS's that of its COM, volume_knob()), and TDS's GTN takes its HOME on MENU and its
volume push on ENT, CLR left free (tds_gtn()). Per profile, settings.Aircraft.EXTRA puts IFR-1 uses of their own over
the panel's (Plus and Own sources): in the Black Square Bonanza the EDM 800 and the vertical speed calculator on keys of
FMS1, each navigator's range or volume on the outer ring with ⇆ held, the HSI's course with the heading bug (⇆ in HDG
and HDG held), the HSI's NAV 1 / RNAV source on NAV held, the go-around on APR held (and the three on FMS1's OBS, MSG
and FPL held, the keys in their positions), BC on FMS1's CDI held, the yaw damper on ⇆ held in HDG, and the cockpit's
self-test, DME selector, oxygen, tip tanks, prop heat, fuel pump and air conditioner on keys of FMS2 (bonanza_extra());
in the COWS DA40 its fuel pump, the NG's fuel transfer pump and pitot heat on keys held in FMS1 and FMS2 (da40_extra()),
in the C182T its fuel pump on a key held in FMS1 and FMS2 (c182t_extra()). New code, which no panel button sends (Own
sources): the squawk digit selected and stepped (squawk_select(), squawk_digit()), NAV 2's course (NAV2_COURSE), the
transponder's mode one way (transponder_mode()), the modifier (modifier(), knob()), the AP rings' window
(window_toggle(), window_watch()) and Garmin's reference steps (Autopilot.rings), BARO's ten steps of the Bonanza's
(baro_coarse()) and the DA40's standby following the PFD (standby_follow()), the marker audio and pitot heat
(TOG_HOLDS), the buttons that let go of the held keys (clear()) and the aircraft's own codes (settings). project()
writes the project.

Each module imports only those listed before it: hardware.py (the IFR-1 itself), sources.py (what a button sends, by
its source), autopilots.py, panel_map.py (the IFR-1's buttons over the panel's), extras.py and settings.py (an
aircraft's own), lights.py, layout.py (every button's uses), codegen.py (the code each sends), export.py (project()) and
profile.py (build(), which checks the sizes export.py's project() would refuse). The names below are the package's
public ones, as the pages, the command line and the tests use them.
"""
from mobiflight.ifr1.autopilots import SWAPPED, window_text
from mobiflight.ifr1.codegen import hold_codes
from mobiflight.ifr1.export import filename, pieces, project
from mobiflight.ifr1.hardware import (
    AP_ROW,
    FMS_KEYS,
    FMS_MODES,
    HOLD_MS,
    MODES,
    MODIFIED,
    NAME,
    QUICK,
    RIGHT_KEYS,
    SERIAL,
    SHIFTED,
    TALK_MS,
    like,
    mode,
)
from mobiflight.ifr1.layout import baro_coarse
from mobiflight.ifr1.panel_map import BARO_COARSE, TENFOLD, TENFOLD_STEPS, part
from mobiflight.ifr1.profile import build
from mobiflight.ifr1.sources import Own, Panel, Plus, Times, tapped

__all__ = [
    "AP_ROW", "BARO_COARSE", "FMS_KEYS", "FMS_MODES", "HOLD_MS", "MODES", "MODIFIED", "NAME", "QUICK", "RIGHT_KEYS",
    "SERIAL", "SHIFTED", "SWAPPED", "TALK_MS", "TENFOLD", "TENFOLD_STEPS", "Own", "Panel", "Plus", "Times",
    "baro_coarse", "build", "filename", "hold_codes", "like", "mode", "part", "pieces", "project",
    "tapped", "window_text",
]
