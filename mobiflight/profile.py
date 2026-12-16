"""The MobiFlight project (.mfproj) parts the IFR-1's profiles are made of (ifr1.py), as in the panel's profile.py.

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

The profiles' tables (families/) name the panel's buttons (buttonmap.py, the panel's firmware/buttonmap.py), which
the IFR-1's buttons send the codes of (tables()).

A stamp in the project's name, as "Avionics Panel for the IFR-1: G1000 NXi (2026-11-14, 5d1c305)", says which commit
made it: the one version.py names in a release's files (VERSION), or any other text. The item GUIDs leave it out.
"""
import contextlib
import errno
import importlib.util
import json
import os
import re
import shutil
import stat
import tempfile
import time
import uuid
from pathlib import Path

from mobiflight import buttonmap
from mobiflight.families import parts

BM = buttonmap
HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "0.11"
NAME = "Avionics Panel"          # the panel's name, which the IFR-1's projects are named after (ifr1.project())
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


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VERSION_PY = os.path.join(HERE, "version.py")


def version(path=VERSION_PY):
    """The commit of these files as version.py names it ("2026-11-14, 5d1c305"), which git archive (a release's
    source code) fills in; None in a git checkout, which keeps the placeholder"""
    text = str(getattr(_load("_mobiflight_version", path), "VERSION", "$")) if os.path.isfile(path) else "$"
    return None if text.startswith("$") else text


VERSION = version()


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


# what VNV keeps for its recalculation (parts.follow()): bookkeeping no pilot reads, left out of a code's name, as
# is when a setting was kept (parts.keep())
UNNAMED = (parts.VNV_ACTIVE, parts.VNV_RATE, parts.VNV_NEXT, parts.VNV_SETTLED, parts.VNV_DUE,
           parts.VNV_PROPOSED, parts.VNV_END, parts.VNV_TARGET)


def label(code):
    """What a code is named by in MobiFlight's list and on the cards: the events and variables it sets, each once
    (an item's codes joined: its press, release and long release), without the bookkeeping (UNNAMED, and when a
    setting was kept, parts.keep())"""
    return ", ".join(name for name in dict.fromkeys(WRITES.findall(code))
                     if name not in UNNAMED and not name.endswith(parts.KEPT_AT))


def tables(family, vfr=None):
    """A profile's or a part's DEVICE tables, {1: {button: entry}, 2: {button: entry}}, with the VFR key's squawk
    vfr in place of the one in the family's table (None: that one); ValueError for a code that is none, or for a
    family whose VFR key has no VFR toggle. The IFR-1's profiles take theirs from here (ifr1.py)."""
    out = {1: dict(family.DEVICE[1]), 2: family.DEVICE[2]}
    if vfr is not None:
        parts.vfr(vfr)                                        # a wrong code fails first
        toggle = parts.vfr_toggle(out[1].get("VFR"))
        if not toggle:
            raise ValueError(f"the VFR key of {family.NAME} has no VFR toggle")
        out[1]["VFR"] = parts.vfr(vfr, toggle["alt"])        # with the family's way to select ALT
    return out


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
    config = {event: {"Command": acts[event], "PresetId": "", "Type": "MSFS2020CustomInputAction"}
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


RETRIES = 5                      # times replacing() tries to replace a file on Windows, RETRY_S apart
RETRY_S = 0.1


def _replace(new, path):
    """os.replace(), tried again on Windows while the file there is open in another program"""
    for attempt in range(RETRIES):
        try:
            return os.replace(new, path)
        except PermissionError:
            if os.name != "nt" or attempt == RETRIES - 1:
                raise
            time.sleep(RETRY_S)


def _destination(path):
    """Resolve links without silently skipping missing directories or replacing a link loop.
    Only the final file may be missing, including the target of a dangling link."""
    # Windows normalizes ".." before looking up the preceding directory.
    for parent in Path(path).parents:
        if parent.name == ".." and not stat.S_ISDIR(parent.parent.stat().st_mode):
            raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), path)
    try:
        mode = os.stat(path).st_mode
    except FileNotFoundError:
        if os.path.islink(path):
            return _destination(os.path.join(os.path.dirname(path), os.readlink(path)))
        parent, name = os.path.split(path)
        if not name or name in (".", "..") or not os.path.isdir(parent or "."):
            raise
        return os.path.join(os.path.realpath(parent or ".", strict=True), name)
    if not stat.S_ISREG(mode):
        reason = errno.EISDIR if stat.S_ISDIR(mode) else errno.EINVAL
        raise OSError(reason, os.strerror(reason), path)
    return os.path.realpath(path, strict=True)


@contextlib.contextmanager
def replacing(path, binary=False):
    """A file to write path through: a new file in its folder, which takes path's place once the block ends without
    an error and is removed after any other end, so nothing half written stays and a file already there is left as
    it was. A file there that may not be written is refused before, as opening it would be. A symbolic link is
    followed, so the file it points to is replaced, and a file there keeps its mode. (The new file needs the right
    to make files in the folder, which writing over a file there alone did not.) The new file, ".mobiflight-*.tmp",
    is on the disk before it takes path's place, so a crash leaves the old file or the new one at path, and may leave
    the new file under its own name beside it, to be removed by hand. On Windows, where a
    file another program has open (MobiFlight, an editor, a virus scanner) may not be replaced for a moment, it tries
    again a few times. An error in making the new file or in putting it in path's place names path as given, not the
    new file, which the user never asked for. Text goes out as written, its newlines untranslated (dumps())."""
    asked = path
    try:
        path = _destination(asked)
        if os.path.exists(path) and not os.access(path, os.W_OK):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), asked)
        fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".mobiflight-", suffix=".tmp")
    except FileNotFoundError as e:
        # Windows stat() uses the native system message. Keep the same ENOENT text as mkstemp().
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), asked) from e
    except OSError as e:
        raise OSError(e.errno, e.strerror, asked) from e
    try:
        with os.fdopen(fd, "wb") if binary else os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            yield f
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(path):
            shutil.copymode(path, new)
        else:                                        # as open() makes it, not mkstemp()'s rw-------
            mask = os.umask(0o22)
            os.umask(mask)
            os.chmod(new, 0o666 & ~mask)
        try:
            _replace(new, path)
        except OSError as e:                         # as a folder of that name
            raise OSError(e.errno, e.strerror, asked) from e
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(new)
        raise
