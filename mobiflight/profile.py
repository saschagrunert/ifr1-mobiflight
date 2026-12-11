"""The MobiFlight project (.mfproj) parts the IFR-1's profiles are made of (ifr1.py), as in the panel's profile.py.

The format is MobiFlight's JSON project, schema "_version" 0.10 (MobiFlight 11.2 and newer; 11.1 reads 0.9 and loads a
newer project unmigrated), as MobiFlight 11.3.1 reads and writes it (src/MobiFlightConnector/ in its repository:
Base/Project.cs, Base/ConfigFile.cs, Base/ConfigItem.cs, Base/Controller.cs, MobiFlight/InputConfigItem.cs,
MobiFlight/InputConfig/ButtonInputConfig.cs and MSFS2020CustomInputAction.cs). Every button is one InputConfigItem,
its actions MSFS2020CustomInputAction {Command}, which MobiFlight 11 uses for MSFS 2020 and 2024. Without a PresetId,
MobiFlight runs the Command as it is and shows it as custom code. With onLongRelease empty it runs onRelease however
long the button was held (ButtonInputConfig, ResolveDispatchedEvent from 11.3, alike in 11.2), which a key held on
purpose relies on; with onLongRelease it runs that one instead for a button held longer than LongReleaseDelay, so a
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
import tempfile
import uuid

from mobiflight.families import parts

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "0.10"
NAME = "Avionics Panel"          # the panel's name, which the IFR-1's projects are named after (ifr1.project())
# the item GUIDs depend on the profile and the button only (ifr1.project()), so a project differs from another of
# the same profile in its stamp alone
ITEMS = uuid.uuid5(uuid.NAMESPACE_URL, "avionics-panel/mobiflight")
EVENTS = {"press": "onPress", "release": "onRelease", "long": "onLongRelease", "hold": "onHold"}
LONG_MS = 350                    # a button held longer than this is a hold: onLongRelease, not onRelease
DEFAULT_HOLD_MS = 350            # MobiFlight's default for onHold (ifr1.HOLD_MS is the IFR-1's own)
# what a code sets: (>K:EVENT), (>K:2:EVENT), (>A:VARIABLE, unit) and so on
WRITES = re.compile(r"\(>[ABHKL]:(?:2:)?([^),]+)[^)]*\)")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BM = _load("_mobiflight_buttonmap", os.path.join(HERE, "buttonmap.py"))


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
UNNAMED = (parts.VNV_ACTIVE, parts.VNV_RATE, parts.VNV_NEXT, parts.VNV_SETTLED)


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


def button_config(acts, long_delay=LONG_MS, hold_delay=DEFAULT_HOLD_MS):
    """An item's "button": its actions ({"onPress": code, ...}, actions()) as custom code, the others null, and the
    delays (long_delay: of onLongRelease, hold_delay: of onHold)"""
    config = dict.fromkeys(("onPress", "onRelease", "onLongRelease", "onHold"))
    config.update({event: {"Type": "MSFS2020CustomInputAction", "Command": code} for event, code in acts.items()})
    config.update(LongReleaseDelay=long_delay, HoldDelay=hold_delay, RepeatDelay=0)
    return config


def project(name, label, items):
    """A project of these items in one embedded config file named label, as MobiFlight saves it"""
    return {
        "Name": name,
        "Sim": "msfs",
        "Features": {"FSUIPC": False, "ProSim": False},
        "Aircraft": [],
        "ConfigFiles": [{"Label": label, "FileName": None, "ReferenceOnly": False, "EmbedContent": True,
                         "ConfigItems": items}],
        "_version": SCHEMA,
    }


def dumps(project):
    return json.dumps(project, indent=2, ensure_ascii=False) + "\n"


@contextlib.contextmanager
def replacing(path, binary=False):
    """A file to write path through: a new file in its folder, which takes path's place once the block ends without
    an error and is removed after any other end, so nothing half written stays and a file already there is left as
    it was. A file there that may not be written is refused before, as opening it would be. A symbolic link is
    followed, so the file it points to is replaced, and a file there keeps its mode. (The new file needs the right
    to make files in the folder, which writing over a file there alone did not.) An error in making the new file or
    in putting it in path's place names path as given, not the new file, which the user never asked for."""
    asked, path = path, os.path.realpath(path)
    if os.path.exists(path) and not os.access(path, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), asked)
    try:
        fd, new = tempfile.mkstemp(dir=os.path.dirname(path), prefix=f".{os.path.basename(path)}.")
    except OSError as e:                             # as a folder that is not there
        raise OSError(e.errno, e.strerror, asked) from e
    try:
        with os.fdopen(fd, "wb") if binary else os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            yield f
        if os.path.exists(path):
            shutil.copymode(path, new)
        else:                                        # as open() makes it, not mkstemp()'s rw-------
            mask = os.umask(0o22)
            os.umask(mask)
            os.chmod(new, 0o666 & ~mask)
        try:
            os.replace(new, path)
        except OSError as e:                         # as a folder of that name
            raise OSError(e.errno, e.strerror, asked) from e
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(new)
        raise
