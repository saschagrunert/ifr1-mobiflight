"""The uses of every IFR-1 button in a profile (uses()): the panel buttons, own codes and holds each ring, push and key
sends, mode by mode, with the profile's own (settings.extra()) over them; and the check that a button takes its uses
(check_uses()).
"""

from mobiflight import buttonmap
from mobiflight.families import FAMILIES, aircraft, g1000, shared
from mobiflight.families.model import unit_map
from mobiflight.ifr1 import settings
from mobiflight.ifr1.autopilots import AP_COARSE, AUTOPILOTS, window_toggle
from mobiflight.ifr1.hardware import (
    AP_ROW,
    BUTTONS,
    FMS_MODES,
    KNOB,
    MODIFIED,
    SHIFT_BUTTONS,
    is_modifier,
    is_ring,
    like,
    mode,
)
from mobiflight.ifr1.lights import FOLLOW_PFD
from mobiflight.ifr1.panel_map import (
    AMBER,
    BARO_COARSE,
    FMS,
    FMS_KNOB,
    MAP,
    TABLE,
    TALK,
    TDS_PUSH,
    TENFOLD,
    TENFOLD_STEPS,
    TOG_HOLDS,
    VOLUME,
    fms_units,
    part,
    squawk_digit,
    squawk_select,
)
from mobiflight.ifr1.sources import Own, Panel, Plus, Times, repeatable, repeated, tapped


def baro_coarse(key, table, way):
    """A detent of BARO's outer ring, way "UP" or "DN": the source of ten of the inner ring's steps at once, of the
    profile of this key, whose DEVICE tables are table (families.tables()); the panel's step, with its reason, where the
    profile leaves it unmapped"""
    button = f"BARO_{way}"
    code = tapped(table[1].get(button))
    if code is None:
        return Panel(1, button)
    own = settings.of(key)
    if own.BARO_STEPS:
        one, ten = (own.BARO_STEPS(steps)[button] for steps in (1, TENFOLD_STEPS))
        if one != code:                                    # the profile's own step, ten at once
            raise ValueError(f"{key}: {button} is not the profile's own step: {code!r}")
        return Own(BARO_COARSE, ten)
    if own.STANDBY_FOLLOWS:
        pfd = g1000.COCKPIT.DEVICE[1][button]
        if code != aircraft.DA40_STANDBY[button]:                         # the PFD's, then the standby's
            raise ValueError(f"{key}: {button} is not the PFD's step and the standby's: {code!r}")
        return Own(BARO_COARSE, f"{repeated(pfd, TENFOLD_STEPS)} {aircraft.FORGET_STANDBY} {FOLLOW_PFD}")
    if repeatable(code):
        return Times(Panel(1, button), TENFOLD_STEPS)
    events = code.removesuffix(f" {shared.FORGET_BARO}")   # the sim's step, and the setting STD kept forgotten
    if repeatable(events):
        return Own(BARO_COARSE, f"{repeated(events, TENFOLD_STEPS)} {shared.FORGET_BARO}")
    raise ValueError(f"{key}: {button} cannot step ten at once: {code!r}")


def tds_gtn(family, unit):
    """The name of TDS's GTN in a unit of the profile ("GTN 750"; "GTN" for one of either model, gtn.tds_second()), None
    for another navigator"""
    found = next((p for p in family.PIECES if p.KIND == "navigator" and (unit,) == p.UNITS
                  and p.KEY.startswith("gtn") and "-tds" in p.KEY), None)
    return found and f"GTN {found.KEY.split('-')[0].removeprefix('gtn')}".strip()


def volume_knob(family, unit):
    """Whether the navigator of a unit of the profile turns its volume on its map's tilt (Part.VOLUME_ON_TILT): the
    GNS (its COM radio's, gns.navigator()) and the GTN (TDS's, gtn._map(), and PMS50's). The outer ring with ⇆ held
    turns it (↻, ↺), in place of the map's range, which the inner ring keeps; the Bonanza's sends each of its
    navigators' own (bonanza_extra())."""
    return any(p.KIND == "navigator" and (unit,) == p.UNITS and p.VOLUME_ON_TILT for p in family.PIECES)


def transponder_mode(family, alt, table=None):
    """A detent of a MODE ring: the panel's XPDR MODE, which switches between standby and ALT, only from below ALT
    (alt: off, standby, test or on; not from ground, which the G3X Touch leaves for ALT by itself) or only from past
    standby (not alt), so each way takes the transponder one way however far it turns:
    the one way alone of the tables' XPDR_MODE (shared.SQUAWK); ValueError for a code of another. table: the
    profile's (families.tables()), else its family's DEVICE"""
    code = (table or family.DEVICE)[1].get("XPDR_MODE")
    if code is None:
        return Panel(1, "XPDR_MODE")                  # its reason
    if tapped(code) != shared.SQUAWK["XPDR_MODE"]:
        raise ValueError(f"{family.NAME}: XPDR_MODE is not the tables' standby and ALT: {code!r}")
    if alt:
        return Own("transponder to ALT", f"{shared.XPDR_BELOW_ALT} if{{ {shared.xpdr_set(shared.XPDR_ALT)} }}")
    return Own("to standby", f"{shared.XPDR_PAST_STANDBY} if{{ {shared.xpdr_set(shared.XPDR_STANDBY)} }}")


def amber(device, button):
    """A key's use: the panel key, and held its amber function where that is one of AMBER"""
    shifted = buttonmap.shifted(button)
    out: dict[str, object] = {"key": Panel(device, button)}
    if shifted in AMBER:
        out["hold"] = Panel(device, shifted)
    return out


def _table_modes(key, table, autopilot):
    """The uses of the modes of TABLE, with the IFR-1's rules over the panel's: the 10° rings as ten 1° steps
    (TENFOLD), BARO's outer ring ten steps (baro_coarse()), its inner ring's step followed by the DA40's standby
    (settings.Aircraft.STANDBY_FOLLOWS), the holds of ⇆ (TOG_HOLDS, the autopilot's in HDG, TALK in
    COM1 and COM2: the panel's audio of that radio, held longer its MIC) and MODE's rings each one way
    (transponder_mode())"""
    family = FAMILIES[key]
    out = {f"Button_{name}_{ring}": dict(use) for name, rings in TABLE.items() for ring, use in rings.items()}
    for (button, coarse), fine in TENFOLD.items():
        if out[button]["turn"] != Panel(1, coarse):
            raise ValueError(f"{button} turns {out[button]['turn']}, not the panel's {coarse}")
        if fine in table[1] and repeatable(tapped(table[1][fine])):    # else the panel's 10° (the G3X's course)
            out[button]["turn"] = Times(Panel(1, fine), TENFOLD_STEPS)
    for ring, way in (("OI", "UP"), ("OD", "DN")):
        out[f"Button_COM2^_{ring}"]["turn"] = baro_coarse(key, table, way)
    if settings.of(key).STANDBY_FOLLOWS:
        for ring, way in (("II", "UP"), ("ID", "DN")):                    # in the step's own words: no name
            out[f"Button_COM2^_{ring}"]["turn"] = Plus(Panel(1, f"BARO_{way}"), Own("", FOLLOW_PFD))
    for button, source in TOG_HOLDS.items():
        out[button]["hold"] = source
    if hold := autopilot.hdg_hold:
        out["Button_COM1^_TOG"]["hold"] = Panel(1, hold)
    for com, talk in TALK.items():
        out[f"Button_COM{com}_TOG"] = {"key": Panel(com, "COM_SWAP"), "hold": Panel(1, f"COM{com}"),
                                       "long_hold": Panel(1, talk)}
    for ring, alt in zip(KNOB, (True, False, True, False), strict=True):
        out[f"Button_XPDR^_{ring}"] = {"turn": transponder_mode(family, alt, table)}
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
    out: dict[str, dict[str, object]] = {f"Button_AP_{ring}": {"turn": Panel(1, button)} for ring, button in
           zip(KNOB, ("ALT_1000_UP", "ALT_1000_DN", "ALT_100_UP", "ALT_100_DN"), strict=True)}
    up, down = autopilot.rings or (Panel(1, "UP"), Panel(1, "DN"))
    for ring, step in (("OI", Times(up, AP_COARSE)), ("OD", Times(down, AP_COARSE)), ("II", up), ("ID", down)):
        out[f"Button_AP_{ring}"]["held"] = step
    out["Button_AP_CRSR"] = {"key": window_toggle(autopilot_key), "hold": Panel(1, "VNV")}
    out["Button_AP_TOG"] = {"tap": None, "hold": None}
    for name in AP_ROW:
        out[f"Button_AP_{name}"] = amber(1, name)
    out["Button_AP_HDG"]["hold"] = Panel(1, "HDG_SYNC")
    if autopilot.vs_key:
        out["Button_AP_VS"]["key"] = autopilot.vs_key
    if hold := autopilot.vs_hold:
        out["Button_AP_VS"]["hold"] = Panel(1, hold)
    return out


def _fms(family, table, autopilot):
    """The uses of FMS1 and FMS2: the unit's keys and knob, with ⇆ held its map's range, or the outer ring the volume
    where the navigator turns it on the map's tilt (volume_knob()); ⇆ tapped the unit's HOME; TDS's GTN's MENU and ENT
    (tds_gtn(), TDS_PUSH); VNAV the panel's VNV where Autopilot.vnav"""
    out = {}
    for name, unit in zip(FMS_MODES, fms_units(family), strict=True):
        shift = unit_map(unit)                     # a unit's map: unit 2's is on device 1 with SHIFT (model.place)
        held = {**MAP, **(dict(zip(KNOB[:2], VOLUME, strict=True)) if volume_knob(family, unit) else {})}
        for ring, button in FMS_KNOB.items():
            out[f"Button_{name}_{ring}"] = {"turn": Panel(unit, button), "held": Panel(1, shift + held[ring])}
        for ifr1_key, button in FMS.items():
            out[f"Button_{name}_{ifr1_key}"] = amber(unit, button)
        if gtn := tds_gtn(family, unit):
            out[f"Button_{name}_MENU"]["key"] = Own(f"{gtn} HOME (held 2 s: the map)", table[unit]["HOME"])
            code = table[1].get(shift + TDS_PUSH)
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
    out: dict[str, dict[str, object]] = {f"Button_XPDR_{ring}": {"turn": own} for ring, own in (
        ("OI", squawk_select(1)), ("OD", squawk_select(-1)),
        ("II", squawk_digit(table, "UP")), ("ID", squawk_digit(table, "DN")))}
    for ring, button in zip(KNOB, ("PANEL_LT_UP", "PANEL_LT_DN", "FLOOD_LT_UP", "FLOOD_LT_DN"), strict=True):
        out[f"Button_XPDR_{ring}"]["held"] = Panel(1, button)
    out["Button_XPDR_TOG"] = {"tap": Panel(1, "VFR"), "hold": None}
    return out


def uses(key, table):
    """{IFR-1 button: {use: source}} for the profile of this key. A use is "turn" (a detent), "held" (a detent with ⇆
    held), "key" (a key's press, or its tap where it has a hold), "hold" (a key held HOLD_MS, sent while still down; for
    ⇆ of COM1 and COM2 sent when let go after HOLD_MS), "long_hold" (⇆ of COM1 and COM2 held TALK_MS, sent at once, its
    release then sending nothing), "tap" (⇆ as a modifier, let go at once), "bezel" (a key of TDS's GTN, {"press":
    key-down, "release": key-up}, held as long as the key is, beside its tap and hold, if any: entry()); a source is a
    Panel button, an Own code, a Plus of both, a Panel button or an Own Times over, or None for nothing. The modes of
    TABLE (_table_modes()), AP and the bottom row (_ap()), FMS1 and FMS2 (_fms()) and XPDR (_xpdr()), the buttons that
    let go of the held keys (build()), the profile's own uses (settings.extra()) over them, and the keys on the right in
    every other mode (like()). table: the profile's DEVICE tables (families.tables())."""
    family = FAMILIES[key]
    autopilot = part(family, "autopilot")
    if autopilot not in AUTOPILOTS:
        raise ValueError(f"{key}: no Autopilot for {autopilot!r} in AUTOPILOTS (mobiflight/ifr1/autopilots.py)")
    out = {**_table_modes(key, table, AUTOPILOTS[autopilot]), **_ap(autopilot),
           **_fms(family, table, AUTOPILOTS[autopilot]), **_xpdr(table),
           **{button: {"key": None} for button in SHIFT_BUTTONS}}    # clear(), by build()
    for (button, use), source in settings.extra(key).items():
        out[button][use] = source
    # the keys on the right in every other mode: the FMS key's uses, the profile's own too (like())
    for button in BUTTONS:
        if fms := like(button):
            out[button] = dict(out[fms])
    if set(out) != set(BUTTONS):
        raise ValueError(f"{key}: uses of no IFR-1 button, or none for one: {sorted(set(out) ^ set(BUTTONS))}")
    for button, used in out.items():
        check_uses(button, used)
    return {button: out[button] for button in BUTTONS}


# the uses each kind of button takes (uses()): a ring turns, and with ⇆ held only where ⇆ is a modifier; a modifier
# has a tap and no hold (a None to say so); the buttons that let go of the held keys a key alone (build()); any other
# key a press or tap, its holds and a GTN key held down with it
RING_USES, MODIFIER_USES, KEY_USES = {"turn", "held"}, {"tap", "hold"}, {"key", "hold", "long_hold", "bezel"}


def check_uses(button, used):
    """ValueError for a use the button cannot send (a hold on a ring, a turn on a key, a misspelt use), which would
    otherwise be dropped without a word"""
    if is_modifier(button):
        allowed = MODIFIER_USES
    elif is_ring(button):
        allowed = RING_USES if mode(button) in MODIFIED else {"turn"}
    else:
        allowed = {"key"} if button in SHIFT_BUTTONS else KEY_USES
    if stray := sorted(set(used) - allowed):
        raise ValueError(f"{button} takes no {', '.join(stray)}: only {', '.join(sorted(allowed))}")
    if is_modifier(button) and used.get("hold") is not None:
        raise ValueError(f"{button}: a modifier has no hold, as a detent that comes with its press would send it")
