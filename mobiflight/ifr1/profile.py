"""An IFR-1 profile (Profile): every button's uses resolved and its code made (build()).
"""
from dataclasses import dataclass

from mobiflight import families
from mobiflight.families import FAMILIES
from mobiflight.families.model import Family
from mobiflight.ifr1.codegen import clear, entry, release_if, ring_lets_go, shared_key
from mobiflight.ifr1.export import check_sizes
from mobiflight.ifr1.hardware import BUTTONS, KNOB, MODIFIED, SHIFT_BUTTONS, like, mode, other_fms
from mobiflight.ifr1.layout import uses
from mobiflight.ifr1.lights import leds
from mobiflight.ifr1.panel_map import fms_units, part
from mobiflight.ifr1.sources import NO_USE, NOTHING_TO_DO, Use, resolve, taken


def inert(name, used_by):
    """Whether ⇆ of a modified mode (MODIFIED) has nothing to do: no tap, and no ring with a use while it is held (the
    G3X's FMS), so it sends nothing and its rings mark no turn for it"""
    return (name in MODIFIED and used_by[f"Button_{name}_TOG"]["tap"].entry is None and
            not any(used_by[f"Button_{name}_{ring}"].get("held", NO_USE).entry for ring in KNOB))


@dataclass(frozen=True)
class Profile:
    """An IFR-1 profile (build()): its KEY, NAME (the panel's), USES ({button: {use: Use}}), DEVICE ({button:
    entry}), UNMAPPED ({button: reason}, every other button, with the reason of its first use the profile leaves
    unmapped), LEDS ({light: read}), UNITS (FMS1's and FMS2's panel units), HOLD_DELAYS ({button: ms}, a hold's delay
    other than HOLD_MS), its FAMILY (FAMILIES[KEY]), the keys of its AUTOPILOT and COCKPIT parts (part()) and VFR,
    the squawk its VFR toggle sets (four digits, None without one: families.vfr_code())"""
    KEY: str
    NAME: str
    USES: dict
    DEVICE: dict
    UNMAPPED: dict
    LEDS: dict
    UNITS: tuple
    HOLD_DELAYS: dict
    FAMILY: Family
    AUTOPILOT: str
    COCKPIT: str
    VFR: str | None


def _sent(made, used_by):
    """The buttons' codes ({button: code}) and their reasons where they send nothing, the keys clear() lets go of, the
    holds' own delays and the key-ups no release in another mode reaches (clear()), of entry()'s Sent by button. A key
    of TDS's GTN let go in a mode of the other FMS key, after a change of mode with it down, sends its key-up there,
    as no button of its own gets the release (and the key's own, after the hold too)."""
    device, unmapped, clears, hold_delays, alone = {}, {}, [], {}, []
    for button, sent in made.items():
        if sent is None:
            if button not in SHIFT_BUTTONS:
                unmapped[button] = next((u.reason for u in used_by[button].values() if u.reason), NOTHING_TO_DO)
            continue
        device[button] = sent.code
        clears += sent.clears
        if sent.hold_ms is not None:
            hold_delays[button] = sent.hold_ms
        twin = made.get(other_fms(button))
        if sent.key_up and not like(button) and (not shared_key(button) or not (twin and twin.key_up)):
            # A knob push or a GTN paired with a different navigator has no guaranteed release in the new mode.
            alone.append(sent.key_up)
        if sent.key_up and twin and twin.key_up and twin.key_up.flag != sent.key_up.flag:
            up = release_if(*twin.key_up)
            device[button] = {event: f"{code} {up}" if event in ("release", "long") else code
                              for event, code in sent.code.items()}
    return device, unmapped, clears, hold_delays, alone


def _let_go(device, used_by, clears, alone):
    """The AP rings' detents with the knob's push let go (ring_lets_go()), and Button_SHIFT_SW and Button_UNSHIFT_SW
    (clear()) in device and used_by, of the modifiers the profile has"""
    if lets_go := ring_lets_go(clears):
        for ring in KNOB:
            if (ring_button := f"Button_AP_{ring}") in device:
                device[ring_button] = f"{device[ring_button]} {lets_go}"
    modifiers = tuple(m for m in MODIFIED if f"Button_{m}_TOG" in device)
    for button, let_go in zip(SHIFT_BUTTONS, (clear(clears, shifting=True, modifiers=modifiers),
                                              clear(clears, key_ups=alone, modifiers=modifiers)), strict=True):
        used_by[button] = {"key": Use(let_go, let_go.code, None)}
        device[button] = let_go.code


def build(key, vfr=None):
    """The IFR-1 profile (Profile) of a panel profile (FAMILIES[key]). vfr: the VFR code ⇆ in XPDR and MODE squawks
    (families.tables())."""
    family = FAMILIES[key]
    table = families.tables(family, vfr)
    autopilot = part(family, "autopilot")
    used_by = {button: {use: resolve(table, family, source) for use, source in sources.items()}
               for button, sources in uses(key, table).items()}
    inert_modes = {name for name in MODIFIED if inert(name, used_by)}
    taps: dict[str | None, bool] = {name: used_by[f"Button_{name}_TOG"]["tap"].entry is not None for name in MODIFIED}
    made = {button: entry(button, used, mode(button) in inert_modes, vnv_args=family.VNV_ARGS, autopilot=autopilot,
                          marks=taps.get(mode(button), True))
            for button, used in used_by.items()}
    device, unmapped, clears, hold_delays, alone = _sent(made, used_by)
    _let_go(device, used_by, clears, alone)
    device = {button: device[button] for button in BUTTONS if button in device}
    for button in device:               # a button that sends something is not free for a mapping of the user's own
        used_by[button] = {use: u._replace(reason=u.reason and taken(u.reason)) for use, u in used_by[button].items()}
    lights = leds(family, key)
    check_sizes(device, lights)
    return Profile(KEY=key, NAME=family.NAME, USES=used_by, DEVICE=device, UNMAPPED=unmapped, LEDS=lights,
                   UNITS=fms_units(family), HOLD_DELAYS=hold_delays, FAMILY=family,
                   AUTOPILOT=autopilot, COCKPIT=part(family, "cockpit"), VFR=families.vfr_code(table))
