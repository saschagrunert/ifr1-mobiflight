"""An IFR-1 profile as a MobiFlight project (project()): its items, each named by what it sets (item_label()), split
where a code would not fit MobiFlight's message (pieces(), MESSAGE), and its lights.
"""
import uuid

from mobiflight import families, mfproj
from mobiflight.ifr1 import settings
from mobiflight.ifr1.autopilots import AP_WINDOW
from mobiflight.ifr1.hardware import BUTTONS, HOLD_MS, LIGHTS, NAME, SERIAL, SHIFT_BUTTONS, SQUAWK_DIGIT, STATE
from mobiflight.ifr1.lights import light_name
from mobiflight.ifr1.sources import TOKEN

PANEL = "Avionics Panel"         # the panel's name, which the IFR-1's projects are named after (project())


def filename(key):
    """An IFR-1 project's file name, by its panel profile's key"""
    return f"avionics-panel-ifr1-{key}.mfproj"


# the panel's own L: variables, shared with it: values kept to return to (the squawk, the altimeter settings, the
# G1000's engine menu), which say nothing in an item's name
PANEL_STATE = "AvionicsPanel_"


def item_label(ifr1_profile, button, acts):
    """What an item is named by in MobiFlight's list: as the panel's (families.label()), without the IFR-1's own flags,
    which every key with a hold and every modifier sets, and the values the panel's codes keep (PANEL_STATE), but with
    the squawk digit the XPDR outer ring selects and the AP knob's push (what those set); the buttons that let go of
    the flags by what they do. acts: the item's own actions, as an item of several sends its part alone."""
    if button.endswith("SHIFT_SW"):
        return ifr1_profile.USES[button]["key"].source.name
    return ", ".join(name for name in families.label(" ".join(acts.values())).split(", ")
                     if not name.startswith((STATE, PANEL_STATE)) or name == SQUAWK_DIGIT or
                     (button == "Button_AP_CRSR" and name == AP_WINDOW)) or "modifier of the rings"


# a code MobiFlight takes is shorter: its WASM module's message of 1024 bytes holds "MF.SimVars.Set." and the code,
# with room to spare (tests/rpn.py's well_formed())
MESSAGE = 1000


def _check_size(code, where):
    size = len(code.encode())
    if size >= MESSAGE:
        raise ValueError(f"{where}: {size} bytes, MobiFlight code must be shorter than {MESSAGE} bytes")


def check_sizes(device, lights):
    """ValueError for a code too long for MobiFlight's message, so the cards of a profile whose project cannot be
    written are not written either: every button's codes (Button_SHIFT_SW's and Button_UNSHIFT_SW's in their pieces)
    and every light's"""
    for button, entry_ in device.items():
        if button in SHIFT_BUTTONS:
            pieces(entry_)
            continue
        for event, code in mfproj.actions(entry_).items():
            _check_size(code, f"{button} {event}")
    for light, read in lights.items():
        _check_size(read, light)


def pieces(code):
    """A code of Button_SHIFT_SW or Button_UNSHIFT_SW (clear(): statements that each end in a write outside a block
    and leave the stack as they found it) in pieces that each fit MobiFlight's message (MESSAGE), for an item each:
    MobiFlight runs every item of a button (InputEventExecutor.GetMatchingInputConfigs), so the profile's held keys
    never run out of room"""
    statements, current, depth = [], [], 0
    for token in TOKEN.findall(code):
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
    """The project of an IFR-1 profile (ifr1.build()) as a dict: an InputConfigItem for each of its buttons, by the name
    MobiFlight gives it (Device {"Type": "Button", "Name": "Button_COM1_OI"}), and an OutputConfigItem for each AP
    light, its read as custom code (SimConnectValue VarType 2, CODE) to the light by its label (Device {"Type":
    "Output", "Pin": "AP HDG"}), as MobiFlight 11.3.1 writes a joystick's light (OutputConfigItem.cs,
    OutputConfig/Output.cs; its own IFR-1 sample, Samples/Test Autoshift.mfproj, without the DeviceType and DeviceName
    the sample also has, which MobiFlight no longer reads), its keys in the order MobiFlight writes them. Every item
    names the IFR-1 as its controller, which MobiFlight 11 binds to the one connected: SERIAL, or serial (one IFR-1's
    own, so MobiFlight need not bind it, mfproj.serial()). stamp: the text in brackets after the project's name and its
    tab's, as the commit of the files (files.VERSION): a project added to another keeps its tab's alone. Button_SHIFT_SW
    and Button_UNSHIFT_SW take as many items as their code needs (pieces()). COM ⇆ has two release thresholds
    (_bindings()). The project is for the aircraft of settings.Aircraft.HUBHOP, any for another profile."""
    controller = {"Name": NAME, "Serial": serial}
    title = f"{PANEL} for the IFR-1: {ifr1_profile.NAME}{f' ({stamp})' if stamp else ''}"
    items = []
    for button in BUTTONS:
        if button not in ifr1_profile.DEVICE:
            continue
        acts = mfproj.actions(ifr1_profile.DEVICE[button])
        hold_ms = ifr1_profile.HOLD_DELAYS.get(button, HOLD_MS)
        split = _bindings(button, acts, hold_ms)
        for i, (piece, long_ms, suffix) in enumerate(split):
            for event, code in piece.items():
                _check_size(code, f"{button} {event}")
            label = item_label(ifr1_profile, button, piece)
            of = f" ({i + 1} of {len(split)})" if len(split) > 1 else ""
            items.append({
                "button": mfproj.button_config(piece, long_delay=long_ms, hold_delay=hold_ms),
                "Device": {"Type": "Button", "Name": button},
                "GUID": str(uuid.uuid5(mfproj.ITEMS, f"ifr1/{ifr1_profile.KEY}/{button}{suffix}")),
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
            "GUID": str(uuid.uuid5(mfproj.ITEMS, f"ifr1/{ifr1_profile.KEY}/{light}")),
            "Active": True,
            "Name": light_name(ifr1_profile, light),
            "Type": "OutputConfigItem",
            "Controller": controller,
        })
    return mfproj.project(title, title, items, settings.of(ifr1_profile.KEY).HUBHOP)
