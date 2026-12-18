"""The MobiFlight project (.mfproj) format the IFR-1's profiles are written in (ifr1/): its parts and its layout.

The format is MobiFlight's JSON project, schema "_version" 0.11, as MobiFlight 11.3.1.4 and newer read and write it
(src/MobiFlightConnector/ in its repository: Base/Project.cs, Base/ConfigFile.cs, Base/ConfigItem.cs,
Base/Controller.cs, MobiFlight/InputConfigItem.cs, MobiFlight/InputConfig/ButtonInputConfig.cs and
MSFS2020CustomInputAction.cs), in the order of its keys and the layout it saves a project in (dumps()), so a project
MobiFlight saves again differs only where it was changed. 0.11's migrations only touch output items: they move the
address of an LED module (V0_11_LedModuleAddressMigration) and, in 11.4.2 (not yet 11.4.0), drop an output's DeviceType
and DeviceName (V0_11_OutputConfigItemDeviceMigration), neither of which these projects have, so a MobiFlight of schema
0.10 (11.2 to 11.3.1.3) reads them as they are, noting only in its log that the project is newer, and saves
them as 0.10. Each button takes one InputConfigItem or, for a long mode change, several (ifr1.pieces()),
with actions MSFS2020CustomInputAction {Command, PresetId}, which MobiFlight 11 uses for MSFS 2020 and 2024. With an
empty PresetId, MobiFlight runs the Command as custom code. With onLongRelease empty it runs onRelease
however long the button was held (ButtonInputConfig, ResolveDispatchedEvent from 11.3, alike in 11.2), which a key held
on purpose relies on; with onLongRelease it runs that one instead for a button held longer than LongReleaseDelay, so a
key tells a tap from a hold.
"""
import json
import re
import uuid

SCHEMA = "0.11"
# the item GUIDs depend on the profile and the button only (ifr1.project()), so a project differs from another of
# the same profile in its stamp alone
ITEMS = uuid.uuid5(uuid.NAMESPACE_URL, "avionics-panel/mobiflight")
EVENTS = {"press": "onPress", "release": "onRelease", "long": "onLongRelease", "hold": "onHold"}
LONG_MS = 350                    # a button held longer than this is a hold: onLongRelease, not onRelease
HOLD_MS = 350                    # MobiFlight's default for onHold (ifr1.HOLD_MS is the IFR-1's own)
# a joystick's serial as MobiFlight names it: JS- and its DirectInput instance GUID
SERIAL = re.compile(r"JS-[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
# what a code sets: (>K:EVENT), (>K:2:EVENT), (>A:VARIABLE, unit) and so on
WRITES = re.compile(r"\(>[ABHKL]:(?:2:)?([^),]+)[^)]*\)")


def actions(entry):
    """A table entry -> {"onPress": code, "onRelease": code, "onLongRelease": code, "onHold": code}, without the events
    that send nothing. An entry is a code (sent on press) or a dict with "press", "release", "long" (sent on a release
    after a hold, when "release" goes after a tap only) and/or "hold" (sent once when held HoldDelay, still down:
    button_config())."""
    if isinstance(entry, str):
        entry = {"press": entry}
    if not entry or set(entry) - set(EVENTS):
        raise ValueError(f"not a table entry: {entry!r}")
    return {EVENTS[event]: code for event, code in entry.items()}


def written(code):
    """The names of the events and variables a code sets (WRITES), each once, in their order"""
    return tuple(dict.fromkeys(WRITES.findall(code)))


def lowered(text):
    """A serial with its GUID in lower case, as .NET prints it"""
    return text[:3] + text[3:].lower()


def serial(text):
    """ "JS-<guid>", checked, with the GUID in lower case as .NET prints it (and JS- in upper case, given either way)"""
    out = lowered(text[:3].upper() + text[3:])
    if not SERIAL.fullmatch(out):
        raise ValueError(f"not a joystick serial (JS- and the DirectInput instance GUID): {text!r}")
    return out


def button_config(acts, long_delay=LONG_MS, hold_delay=HOLD_MS):
    """An item's "button": its actions ({"onPress": code, ...}, actions()) as custom code, in MobiFlight's order and
    without the events that send nothing, as it leaves out a null, and the delays (long_delay: of onLongRelease,
    hold_delay: of onHold)"""
    config: dict[str, object] = {event: {"Command": acts[event], "PresetId": "", "Type": "MSFS2020CustomInputAction"}
              for event in ("onPress", "onRelease", "onLongRelease", "onHold") if event in acts}
    config.update(LongReleaseDelay=long_delay, HoldDelay=hold_delay, RepeatDelay=0)
    return config


def project(name, label, items, aircraft=()):
    """A project of these items in one embedded config file named label, for these aircraft ({"Name", "Vendor"} as
    HubHop names the aircraft its presets are for; none: any), as MobiFlight saves it. MobiFlight 11.3 and 11.4 only
    limit the presets their wizard offers to them (PresetPanel.tsx: "Presets will be limited to the selected
    aircraft"); the items' custom code takes no preset."""
    return {
        "Name": name,
        "ConfigFiles": [{"Label": label, "ReferenceOnly": False, "EmbedContent": True, "ConfigItems": items}],
        "Sim": "msfs",
        "Aircraft": [dict(one) for one in aircraft],
        "Features": {"FSUIPC": False, "ProSim": False},
        "_version": SCHEMA,
    }


# the characters Newtonsoft escapes beyond JSON's own (its JavaScriptUtils, StringEscapeHandling.Default), which
# json.dumps() keeps as they are; none of them in a string's JSON text is a line break
NEWTONSOFT_ESCAPES = {"\u0085": "\\u0085", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def dumps(project):
    """A project as MobiFlight writes it (Newtonsoft's Formatting.Indented on Windows): two spaces, CRLF, any other
    character as it is but those Newtonsoft escapes (NEWTONSOFT_ESCAPES), no newline at the end. A file of it is
    written without translating newlines (replacing())."""
    text = json.dumps(project, indent=2, ensure_ascii=False).replace("\n", "\r\n")
    return text.translate(str.maketrans(NEWTONSOFT_ESCAPES))
