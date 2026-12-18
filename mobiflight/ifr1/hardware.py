"""The Octavi IFR-1 as MobiFlight 11.3.1.5 names it: its modes, buttons and lights (BUTTONS, LIGHTS), the
buttons' modes and kinds (mode(), like(), is_ring(), is_modifier()), its delays, and the names of the L: variables the
IFR-1's profiles keep their state in (STATE).
"""
import re

# ---------------- the device, as MobiFlight 11.3.1.5 names it ----------------
NAME = "IFR1"                    # its DirectInput instance name, which MobiFlight binds a project's controller by
# the serial Octavi's registry fix gives it (Octavi_GUID_fix.reg); MobiFlight 11's auto binder binds the project to
# the one IFR-1 connected whatever its own (ControllerAutoBinder.cs), so the fix is not needed
SERIAL = "JS-096db160-8ba2-11ed-8002-444553540000"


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


# the prefix of the IFR-1's own L: variables, short as Button_UNSHIFT_SW names one per key with a hold (clear()) and
# a code has MobiFlight's message of 1024 bytes (MESSAGE)
STATE = "AvPanelIFR1_"


def state_var(name, turned=False):
    return f"{STATE}{name}{'_Turned' if turned else ''}"


MODIFIED = (*FMS_MODES, "AP", "XPDR")          # the modes whose ⇆ is a modifier of their knob


# the squawk one digit at a time, as the panel enters it (the panel's docs/using/controls.md): the outer ring
# selects the digit, stopping at 1 and 4 so a turn far counter-clockwise always finds digit 1, and the inner ring
# steps the digit selected with the panel's SQK_Dn_UP and _DN, the simulator's XPNDR_1000_INC and the like, which
# read nothing of the code. The digit selected lives in L:AvPanelIFR1_SquawkDigit, 0 to 3 for digits 1 to 4; a
# change of mode sets it back to 0 (clear()), so every entry starts at digit 1, as the panel's does.
SQUAWK_DIGIT = f"{STATE}SquawkDigit"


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


def is_modifier(button):
    """Whether a button is ⇆ of a mode whose knob it modifies (MODIFIED)"""
    return button.endswith("_TOG") and mode(button) in MODIFIED


def is_ring(button):
    """Whether a button is a detent of a ring"""
    return button.rsplit("_", 1)[1] in KNOB


def other_fms(button):
    """The button in the same place of the other FMS mode, for a button of FMS1 or FMS2 or a key on the right that
    has an FMS key's uses ("Button_FMS1_CRSR" -> "Button_FMS2_CRSR", "Button_COM2_DCT" -> "Button_FMS1_DCT"), None for
    any other button"""
    fms = like(button) or button
    name = mode(fms)
    if name not in FMS_MODES:
        return None
    return fms.replace(f"_{name}_", f"_{FMS_MODES[1 - FMS_MODES.index(name)]}_", 1)
