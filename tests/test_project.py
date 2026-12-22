"""The MobiFlight projects (mobiflight/mfproj.py, mobiflight/ifr1/export.py) and the command line
(mobiflight/__main__.py): a project's structure and order as MobiFlight saves it, codes that fit its message,
the serial and the stamp, and the files the commands write (mobiflight/files.py): each in its place only once
written, through a link, never over a folder or a different file."""
import dataclasses
import errno
import importlib
import json
import os
import re
import subprocess
import sys
import uuid
import zipfile

import pytest

from mobiflight import __main__ as cli
from mobiflight import files, ifr1, mfproj
from mobiflight.families import FAMILIES, shared
from mobiflight.ifr1 import autopilots, export, hardware
from tests.common import FAMILY, PROFILES, ROOT


@FAMILY
def test_the_project_has_the_structure_mobiflight_reads(key):
    project = ifr1.project(PROFILES[key], "2026-11-17, abc1234")
    assert project["_version"] == mfproj.SCHEMA
    assert project["Name"] == f"Avionics Panel for the IFR-1: {FAMILIES[key].NAME} (2026-11-17, abc1234)"
    (config,) = project["ConfigFiles"]
    assert config["Label"] == project["Name"]            # the tab's, all MobiFlight keeps of it in another project
    items = config["ConfigItems"]
    inputs = [i for i in items if i["Type"] == "InputConfigItem"]
    outputs = [i for i in items if i["Type"] == "OutputConfigItem"]
    assert len(items) == len(inputs) + len(outputs) and len({i["GUID"] for i in items}) == len(items)
    controller = {"Name": "IFR1", "Serial": "JS-096db160-8ba2-11ed-8002-444553540000"}   # Octavi's registry fix
    assert all(i["Controller"] == controller and i["Active"] is True for i in items)
    # A button's items in a row, including the two COM thresholds and any pieces of the shift codes.
    assert list(dict.fromkeys(i["Device"]["Name"] for i in inputs)) == [b for b in hardware.BUTTONS
                                                                       if b in PROFILES[key].DEVICE]
    for name in ("Button_SHIFT_SW", "Button_UNSHIFT_SW"):
        sent = [i["button"]["onPress"]["Command"] for i in inputs if i["Device"]["Name"] == name]
        assert " ".join(sent) == PROFILES[key].DEVICE[name]
    for item in inputs:
        name, button = item["Device"]["Name"], item["button"]
        entry = PROFILES[key].DEVICE[name]
        assert item["Device"]["Type"] == "Button"
        if name in PROFILES[key].HOLD_DELAYS and "onPress" not in button:
            assert button == mfproj.button_config({"onLongRelease": entry["hold"]},
                                                   long_delay=ifr1.TALK_MS - 1, hold_delay=ifr1.TALK_MS)
            continue
        assert button["LongReleaseDelay"] == ifr1.HOLD_MS - int("onLongRelease" in button)
        assert ("onHold" in button) == (isinstance(entry, dict) and "hold" in entry), name
        # the longer hold of ⇆ in COM1 and COM2 after TALK_MS, every other after HOLD_MS
        assert button["HoldDelay"] == (ifr1.TALK_MS if name in ("Button_COM1_TOG", "Button_COM2_TOG") else
                                       ifr1.HOLD_MS), name
        if not name.endswith("SHIFT_SW"):
            assert mfproj.actions(entry) == {e: a["Command"] for e, a in button.items()
                                              if isinstance(a, dict)}, name
        named = item["Name"].split(": ", 1)[1].split(", ")
        shown = (hardware.SQUAWK_DIGIT, autopilots.AP_WINDOW)
        assert all(named) and not any(n.startswith(hardware.STATE) for n in named if n not in shown), name
        if name in ("Button_XPDR_OI", "Button_XPDR_OD"):                  # what it sets: the digit selected
            assert hardware.SQUAWK_DIGIT in named, name
        if item["Device"]["Name"].rsplit("_", 1)[1] in hardware.KNOB:     # a knob sends presses alone
            assert "onRelease" not in item["button"] and "onLongRelease" not in item["button"]
    # the labels of octavi.joystick.json's outputs, which MobiFlight finds a light by
    assert [o["Device"]["Pin"] for o in outputs] == ["AP Master", "AP HDG", "AP NAV", "AP APR", "AP ALT", "AP VS"]
    for out in outputs:
        assert out["Source"]["SimConnectValue"]["VarType"] == 2 and "DeviceType" not in out
        assert out["Device"]["Type"] == "Output" and out["Device"]["Name"] == out["Device"]["Pin"]
    assert json.loads(mfproj.dumps(project)) == project


def test_the_project_is_as_mobiflight_saves_it():
    # its keys in MobiFlight's order (Project.cs, PersistedProject; the items' JSON properties as Newtonsoft writes
    # them), the events that send nothing left out as MobiFlight leaves a null, and its layout: two spaces, CRLF, no
    # newline at the end, no BOM, any character as it is
    p = PROFILES["black-square-bonanza"]
    project = ifr1.project(p, "s")
    assert list(project) == ["Name", "ConfigFiles", "Sim", "Aircraft", "Features", "_version"]
    assert project["_version"] == "0.11" and project["Sim"] == "msfs"
    assert project["Features"] == {"FSUIPC": False, "ProSim": False}
    assert project["Aircraft"] == [{"Name": "Bonanza A36 Pro", "Vendor": "Black Square"}]
    assert ifr1.project(PROFILES["g1000"])["Aircraft"] == []
    (config,) = project["ConfigFiles"]
    assert config == {"Label": "Avionics Panel for the IFR-1: Black Square Bonanza (s)", "ReferenceOnly": False,
                      "EmbedContent": True, "ConfigItems": config["ConfigItems"]}
    assert list(config) == ["Label", "ReferenceOnly", "EmbedContent", "ConfigItems"]
    controller = {"Name": "IFR1", "Serial": ifr1.SERIAL}
    (vnv,) = [i for i in config["ConfigItems"] if i["Device"]["Name"] == "Button_AP_CRSR"]
    acts = mfproj.actions(p.DEVICE["Button_AP_CRSR"])
    action = {"PresetId": "", "Type": "MSFS2020CustomInputAction"}
    assert vnv == {
        "button": {**{event: {"Command": code, **action} for event, code in acts.items()},
                   "LongReleaseDelay": ifr1.HOLD_MS - 1, "HoldDelay": ifr1.HOLD_MS, "RepeatDelay": 0},
        "Device": {"Type": "Button", "Name": "Button_AP_CRSR"},
        "GUID": str(uuid.uuid5(mfproj.ITEMS, "ifr1/black-square-bonanza/Button_AP_CRSR")),
        "Active": True, "Name": vnv["Name"], "Type": "InputConfigItem", "Controller": controller}
    assert list(vnv) == ["button", "Device", "GUID", "Active", "Name", "Type", "Controller"]
    assert list(vnv["button"]) == ["onPress", "onRelease", "onLongRelease", "onHold",
                                    "LongReleaseDelay", "HoldDelay", "RepeatDelay"]
    assert all(list(a) == ["Command", "PresetId", "Type"] for a in vnv["button"].values() if isinstance(a, dict))
    light = config["ConfigItems"][-1]
    assert light == {
        "Source": {"SimConnectValue": {"UUID": "", "Value": p.LEDS["AP VS"], "VarType": 2}, "Type": "SimConnectSource"},
        "TestValue": {"type": 1, "Float64": 1.0},
        "Device": {"Name": "AP VS", "Pin": "AP VS", "Brightness": 255, "PwmMode": False, "Type": "Output"},
        "GUID": str(uuid.uuid5(mfproj.ITEMS, "ifr1/black-square-bonanza/AP VS")),
        "Active": True, "Name": light["Name"], "Type": "OutputConfigItem", "Controller": controller}
    assert list(light) == ["Source", "TestValue", "Device", "GUID", "Active", "Name", "Type", "Controller"]
    assert list(light["Source"]) == ["SimConnectValue", "Type"]
    text = mfproj.dumps(project)
    assert text.startswith('{\r\n  "Name": "Avionics Panel for the IFR-1: Black Square Bonanza (s)",\r\n')
    assert text.endswith("\r\n}") and "\n" not in text.replace("\r\n", "") and "⇆" in text
    assert json.loads(text) == project
    assert "×" in mfproj.dumps({"x": "×"}) and "\\u" not in mfproj.dumps({"x": "×"})       # as it is, not \u00d7


def test_a_project_names_the_serial_it_is_given():
    project = ifr1.project(PROFILES["g1000"], serial="JS-62031ff0-e44e-11f1-8001-444553540000")
    assert {i["Controller"]["Serial"] for i in project["ConfigFiles"][0]["ConfigItems"]} == {
        "JS-62031ff0-e44e-11f1-8001-444553540000"}
    for given in ("JS-62031FF0-E44E-11F1-8001-444553540000", "js-62031ff0-e44e-11f1-8001-444553540000"):
        assert mfproj.serial(given) == "JS-62031ff0-e44e-11f1-8001-444553540000"
    for bad in ("62031ff0-e44e-11f1-8001-444553540000", "JS-62031ff0", "JS-62031ff0-e44e-11f1-8001-44455354000g"):
        with pytest.raises(ValueError, match="not a joystick serial"):
            mfproj.serial(bad)


# the keys of each object of a project by its place and type, as MobiFlight 11.3.1.4 and newer write them
SHAPES = {
    ("", None): ["Name", "ConfigFiles", "Sim", "Aircraft", "Features", "_version"],
    ("/Features", None): ["FSUIPC", "ProSim"],
    ("/Aircraft[]", None): ["Name", "Vendor"],
    ("/ConfigFiles[]", None): ["Label", "ReferenceOnly", "EmbedContent", "ConfigItems"],
    ("/ConfigFiles[]/ConfigItems[]", "InputConfigItem"): ["button", "Device", "GUID", "Active", "Name", "Type",
                                                          "Controller"],
    ("/ConfigFiles[]/ConfigItems[]", "OutputConfigItem"): ["Source", "TestValue", "Device", "GUID", "Active", "Name",
                                                           "Type", "Controller"],
    ("/ConfigFiles[]/ConfigItems[]/button", None): ["onPress", "onRelease", "onLongRelease", "onHold",
                                                    "LongReleaseDelay", "HoldDelay", "RepeatDelay"],
    ("/ConfigFiles[]/ConfigItems[]/button/*", "MSFS2020CustomInputAction"): ["Command", "PresetId", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Device", "Button"): ["Type", "Name"],
    ("/ConfigFiles[]/ConfigItems[]/Device", "Output"): ["Name", "Pin", "Brightness", "PwmMode", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Controller", None): ["Name", "Serial"],
    ("/ConfigFiles[]/ConfigItems[]/Source", "SimConnectSource"): ["SimConnectValue", "Type"],
    ("/ConfigFiles[]/ConfigItems[]/Source/SimConnectValue", None): ["UUID", "Value", "VarType"],
    ("/ConfigFiles[]/ConfigItems[]/TestValue", None): ["type", "Float64"],
}


def shapes(value, path=""):
    """(place, type, keys) of each object in a project, its lists' items at place[] and a button's events at
    button/*"""
    if isinstance(value, dict):
        yield path, value.get("Type"), list(value)
        for key, item in value.items():
            yield from shapes(item, f"{path}/{'*' if path.endswith('/button') and key.startswith('on') else key}")
    elif isinstance(value, list):
        for item in value:
            yield from shapes(item, f"{path}[]")


@FAMILY
def test_every_object_of_every_project_has_mobiflights_keys_in_its_order(key):
    # every item, not only one of a kind: its keys those of its place and type, in MobiFlight's order, a button's
    # events those that send something
    for path, kind, keys in shapes(ifr1.project(PROFILES[key], "s")):
        kind = kind if (path, kind) in SHAPES else None
        expected = SHAPES[path, kind]
        assert keys == [k for k in expected if k in keys], (path, kind, keys)
        assert set(keys) - {"onPress", "onRelease", "onLongRelease", "onHold"} == set(expected) - {
            "onPress", "onRelease", "onLongRelease", "onHold"}, (path, kind, keys)


def test_a_project_escapes_the_characters_newtonsoft_does():
    # U+0085, U+2028 and U+2029 as \u escapes, as MobiFlight writes them, any other character as it is
    text = mfproj.dumps({"Name": "a\u0085b\u2028c\u2029d ⇆ ×"})
    assert text == '{\r\n  "Name": "a\\u0085b\\u2028c\\u2029d ⇆ ×"\r\n}'
    assert json.loads(text) == {"Name": "a\u0085b\u2028c\u2029d ⇆ ×"}


def test_a_long_let_go_goes_out_in_items_that_each_fit_the_message():
    # clear() of more held keys than one message holds: as many items on the button as it needs, each a whole number
    # of statements, in order, and a GUID and a name of its own
    p = PROFILES["black-square-bonanza"]
    code = " ".join([p.DEVICE["Button_UNSHIFT_SW"]] * 4)
    p = dataclasses.replace(p, DEVICE={**p.DEVICE, "Button_UNSHIFT_SW": code})
    split = ifr1.pieces(code)
    assert len(split) > 2 and " ".join(split) == code and all(len(c.encode()) < export.MESSAGE for c in split)
    items = [i for i in ifr1.project(p)["ConfigFiles"][0]["ConfigItems"]
             if i["Device"]["Name"] == "Button_UNSHIFT_SW"]
    assert [i["button"]["onPress"]["Command"] for i in items] == split
    assert len({i["GUID"] for i in items}) == len(items)
    assert items[-1]["Name"].endswith(f"({len(split)} of {len(split)})")
    # split between statements only, never at a write within a block, wherever a piece runs out of room
    for size in range(1, 60):
        block = f"(L:{'a' * size}, Bool) if{{ 1 (>K:A) 2 (>K:B) 3 (>K:C) }} 0 (>L:{'a' * size})"
        split = ifr1.pieces(" ".join([block] * 30))
        assert len(split) > 1 and not any(piece.replace(block, "").strip() for piece in split), size


@pytest.mark.parametrize("code", ["(L:x, Bool) if{ 0 (>L:x) }", "", "0 (>L:x) 1", "0 (>L:x)  0 (>L:y)"])
def test_a_let_go_that_is_not_whole_statements_is_refused(code):
    with pytest.raises(ValueError, match="not statements that each end in a write"):
        ifr1.pieces(code)


def test_oversized_commands_fail_before_writing_a_project():
    p = PROFILES["g1000"]
    code = "é" * (export.MESSAGE // 2)
    with pytest.raises(ValueError, match="Button_AP_AP onRelease: 1000 bytes"):
        ifr1.project(dataclasses.replace(p, DEVICE={**p.DEVICE, "Button_AP_AP": {"release": code}}))
    with pytest.raises(ValueError, match="AP VS: 1000 bytes"):
        ifr1.project(dataclasses.replace(p, LEDS={**p.LEDS, "AP VS": code}))
    with pytest.raises(ValueError, match="mode change statement"):
        ifr1.pieces(f"0 (>L:a) 0 (>L:{code})")


def test_a_profile_too_long_for_the_message_is_not_built(monkeypatch):
    # so its cards and cheat sheet, which are made without its project, are not written either
    monkeypatch.setattr(export, "MESSAGE", 900)
    with pytest.raises(ValueError, match="must be shorter than 900 bytes"):
        ifr1.build("carenado-c182t")


@pytest.mark.parametrize(("size", "fits"), [(998, True), (999, True), (1000, False), (1001, False)])
def test_a_code_fits_the_message_below_1000_bytes(size, fits):
    # MobiFlight's message takes a code shorter than MESSAGE bytes: one of 999 fits, one of 1000 is refused, as a
    # statement of a mode change; two statements join in one piece while they fit
    code = f"{'1' * (size - 7)} (>L:x)"
    assert len(code) == size
    if fits:
        assert ifr1.pieces(code) == [code]
        export.check_sizes({"Button_AP_AP": code}, {"AP VS": code})
    else:
        with pytest.raises(ValueError, match=f"{size} bytes"):
            ifr1.pieces(code)
        with pytest.raises(ValueError, match=f"Button_AP_AP onPress: {size} bytes"):
            export.check_sizes({"Button_AP_AP": code}, {})
        with pytest.raises(ValueError, match=f"AP VS: {size} bytes"):
            export.check_sizes({}, {"AP VS": code})
    first, second = (f"{'1' * (n - 7)} (>L:{name})" for n, name in (((size - 1) // 2, "a"), (size // 2, "b")))
    together = f"{first} {second}"                                   # two statements of the size, with the space
    assert len(together) == size
    assert ifr1.pieces(together) == ([together] if fits else [first, second])


def test_the_command_line_works_without_docstrings():
    result = subprocess.run([sys.executable, "-B", "-OO", "-m", "mobiflight", "--list"], cwd=ROOT,
                            check=True, capture_output=True, text=True)
    assert result.stdout.strip() == cli.listing()


def test_the_command_line_writes_an_ifr1_project(tmp_path, capsys):
    out = tmp_path / "x.mfproj"
    cli.main(["--ifr1", "carenado-c182t", "--vfr", "1200", "-o", str(out), "--stamp", "s"])
    project = json.loads(out.read_text(encoding="utf-8"))
    assert project["Name"] == "Avionics Panel for the IFR-1: Carenado C182T (s)"
    assert "if{ 1200 sp0 " in out.read_text(encoding="utf-8")
    err = capsys.readouterr().err
    assert "140 buttons mapped" in err and "unmapped XPDR" not in err
    # a profile that leaves buttons unmapped lists them by reason, every one once (the G3X: its FMS keys and HOME)
    cli.main(["--ifr1", "g3x", "-o", str(out)])
    err = capsys.readouterr().err
    p = PROFILES["g3x"]
    assert f"{len(p.DEVICE)} buttons mapped" in err
    listed = re.findall(r"^  unmapped (.+?): (.+)$", err, re.M)
    assert sorted(b for names, _ in listed for b in names.split(", ")) == sorted(
        b.removeprefix("Button_") for b in p.UNMAPPED)
    assert {r for _, r in listed} == set(p.UNMAPPED.values())


def test_the_command_line_writes_the_serial_it_is_given(tmp_path, capsys):
    out = tmp_path / "x.mfproj"
    cli.main(["--ifr1", "g1000", "-o", str(out), "--serial", "JS-62031FF0-E44E-11F1-8001-444553540000"])
    raw = out.read_bytes()
    assert raw.count(b'"Serial": "JS-62031ff0-e44e-11f1-8001-444553540000"') == len(
        ifr1.project(PROFILES["g1000"])["ConfigFiles"][0]["ConfigItems"])
    assert b"\r\n" in raw and not raw.endswith(b"\n") and not raw.startswith(b"\xef\xbb\xbf")
    assert "IFR-1 (IFR1, JS-62031ff0-e44e-11f1-8001-444553540000): " in capsys.readouterr().err


def test_the_command_line_stamps_with_the_commit_of_version_py(tmp_path, monkeypatch):
    # a release's files (git archive) name their commit in mobiflight/version.py; a git checkout keeps the
    # placeholder, and a project made there has no stamp unless --stamp gives one
    path = tmp_path / "version.py"
    path.write_text('VERSION = "$Format:%cs, %h$"\n', encoding="utf-8")
    assert files.version(path) is None and files.version(tmp_path / "missing.py") is None
    path.write_text('VERSION = "2026-11-14, 5d1c305"\n', encoding="utf-8")
    assert files.version(path) == "2026-11-14, 5d1c305"
    monkeypatch.setattr(files, "VERSION", files.version(path))
    out = tmp_path / "out.mfproj"
    cli.main(["--ifr1", "g1000", "-o", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["Name"].endswith(" (2026-11-14, 5d1c305)")
    cli.main(["--ifr1", "g1000", "--stamp", "test", "-o", str(out)])
    assert json.loads(out.read_text(encoding="utf-8"))["Name"] == "Avionics Panel for the IFR-1: G1000 NXi (test)"
    assert files.version() is None or re.fullmatch(r"\d{4}-\d\d-\d\d, [0-9a-f]{7,40}", files.version())


def test_a_project_is_named_as_its_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli.main(["--ifr1", "g1000"])
    assert os.listdir(tmp_path) == [ifr1.filename("g1000")] == ["avionics-panel-ifr1-g1000.mfproj"]


def test_the_command_line_lists_the_profiles(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["--list"])
    assert capsys.readouterr().out.splitlines() == [f"{key}\t{FAMILIES[key].NAME}" for key in sorted(FAMILIES)]
    assert not os.listdir(tmp_path)
    for other, error in ((["--ifr1", "g1000"], "argument --ifr1: not allowed with argument --list"),
                         (["-o", "x.mfproj"], "--list lists the profiles: it takes no other option"),
                         (["--stamp", "x"], "--list lists the profiles: it takes no other option"),
                         (["--vfr", "1200"], "--list lists the profiles: it takes no other option"),
                         (["--serial", "JS-62031ff0-e44e-11f1-8001-444553540000"], "it takes no other option")):
        with pytest.raises(SystemExit):
            cli.main(["--list", *other])
        assert error in capsys.readouterr().err, other


def test_python_runs_the_command_line():
    # python -m mobiflight, as the README has it, from the repository's folder
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    done = subprocess.run([sys.executable, "-m", "mobiflight", "--list"], cwd=root, capture_output=True,
                          encoding="utf-8", check=True)
    assert done.stdout.splitlines() == [f"{key}\t{FAMILIES[key].NAME}" for key in sorted(FAMILIES)]
    assert done.stderr == ""


def test_all_writes_every_project_the_cards_and_their_list(tmp_path, capsys):
    # what a release attaches, in one folder: as --ifr1 and --cards make each, and profiles.tsv to name them
    cli.main(["--all", str(tmp_path), "--stamp", "T", "--tag", "v1"])
    names = sorted(os.listdir(tmp_path))
    assert names == sorted([*(ifr1.filename(key) for key in FAMILIES), cli.CARDS, cli.PROFILES_TSV])
    for key in FAMILIES:
        cli.main(["--ifr1", key, "-o", str(tmp_path / "one.mfproj"), "--stamp", "T"])
        assert (tmp_path / "one.mfproj").read_bytes() == (tmp_path / ifr1.filename(key)).read_bytes()
    lines = (tmp_path / cli.PROFILES_TSV).read_text(encoding="utf-8").splitlines()
    assert lines == [f"{key}\t{FAMILIES[key].NAME}" for key in sorted(FAMILIES)]
    capsys.readouterr()


def test_an_emergency_code_is_no_vfr_code(tmp_path, capsys):
    for code in ("7500", "7600", "7700"):              # hijack, radio failure and emergency
        for args in (["--ifr1", "g1000", "-o", str(tmp_path / "x.mfproj")], ["--cards", str(tmp_path / "x.zip")]):
            with pytest.raises(SystemExit) as stop:
                cli.main([*args, "--vfr", code])
            assert stop.value.code == 2 and "emergency code" in capsys.readouterr().err
        assert not os.listdir(tmp_path)
        with pytest.raises(ValueError, match="emergency code"):
            shared.vfr(code)


def test_an_older_python_is_told_what_it_needs(monkeypatch):
    # before any module whose syntax it cannot read
    import mobiflight
    monkeypatch.setattr(sys, "version_info", (3, 10, 14))
    with pytest.raises(SystemExit, match=r"mobiflight needs Python 3\.11 or newer"):
        importlib.reload(mobiflight)
    monkeypatch.undo()
    importlib.reload(mobiflight)


@pytest.mark.parametrize(("args", "error"), [
    (["--ifr1", "g3000"], "argument --ifr1: invalid choice: 'g3000'"),
    (["--ifr1", "g1000", "-o", os.path.join("missing-folder", "out.mfproj")],   # as asked, not the temporary file
     f"No such file or directory: {os.path.join('missing-folder', 'out.mfproj')}"),
    (["--ifr1", "g1000", "-o", ""], "--output names no file"),
    (["--cards", ""], "--cards names no file"),
    (["--ifr1", "g1000", "--tag", ""], "--tag is for --cards and --all alone"),
    (["--ifr1", "g1000", "--vfr", "7008"], "not a squawk code"),
    (["--ifr1", "g1000", "--vfr"], "argument --vfr: expected one argument"),
    (["--ifr1", "g1000", "--tag", "v1"], "--tag is for --cards and --all alone"),
    (["--cards", "x.zip", "--vfr", "7008"], "not a squawk code"),
    (["--cards", "x.zip", "-o", "y.mfproj"], "--cards takes no other option"),
    (["--ifr1", "g1000", "--cards", "x.zip"], "argument --cards: not allowed with argument --ifr1"),
    (["--cards", "x.zip", "--list"], "argument --list: not allowed with argument --cards"),
    (["--cards", os.path.join("missing", "x.zip")], f"No such file or directory: {os.path.join('missing', 'x.zip')}"),
    ([], "one of the arguments --ifr1 --cards --all --list is required"),
    (["--ifr1", "g1000", "-o", "-"], "--output writes a file, not to standard output: name one"),
    (["--cards", "-"], "--cards writes a file, not to standard output: name one"),
    (["--all", "-"], "--all writes into a folder, not to standard output: name one"),
    (["--cards", "x.zip", "--tag", ""], "--tag names no release"),
    (["--ifr1", "g1000", "-o", "x.json"], "--output names a .mfproj file: x.json"),
    (["--ifr1", "g1000", "-o", "x"], "--output names a .mfproj file: x"),
    (["--cards", "x.html"], "--cards names a .zip file: x.html"),
    (["--ifr1", "g1000", "--stamp", "a\nb"], "--stamp has a character that does not print, as a newline"),
    (["--ifr1", "g1000", "--stamp", "a\udcff"], "--stamp is no text"),           # a byte no encoding reads
    (["--ifr1", "g1000", "--serial", "62031ff0"],
     "--serial: not a joystick serial (JS- and the DirectInput instance GUID)"),
    (["--cards", "x.zip", "--serial", "JS-62031ff0-e44e-11f1-8001-444553540000"], "--cards takes no other option"),
    (["--all", ".", "--vfr", "1200"], "--all takes no other option but --stamp and --tag"),
    (["--all", "missing"], f"No such file or directory: {os.path.join('missing', 'avionics-panel-ifr1-')}"),
    (["--list", "--ifr", "g1000"], "unrecognized arguments: --ifr g1000"),        # no abbreviation
    (["--ifr1", "g1000", "-o", ".mfproj"], "--output names no file, only its extension: .mfproj"),
    (["--ifr1", "g1000", "-o", os.path.join("x", ".MFPROJ")], "--output names no file, only its extension"),
    (["--cards", ".zip"], "--cards names no file, only its extension: .zip"),
    (["--cards", "x.zip", "--tag", "v\udcff"], "--tag is no text"),
    (["--cards", "x.zip", "--tag", "a\nb"], "--tag has a character that does not print, as a newline"),
    (["--cards", "x.zip", "--tag", "v 1"], "--tag names a git tag, which has no space: 'v 1'"),
])
def test_command_line_errors(tmp_path, monkeypatch, capsys, args, error):
    # each for its own reason, as "mobiflight: error: ...", and no file written; the usage only where an option was
    # wrong, not a file that could not be written (exit status 1, not 2)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exit_:
        cli.main(args)
    err = capsys.readouterr().err
    assert f"mobiflight: error: {error}" in err
    written = "No such file or directory" in error
    assert ("usage:" in err) != written and exit_.value.code == (1 if written else 2), err
    assert not os.listdir(tmp_path)


def test_an_output_takes_its_place_only_once_written(tmp_path):
    # through a new file in the same folder: the old one stays until the new one is whole, and the new one has the
    # mode open() would give it, or the old one's
    out = tmp_path / "x.mfproj"
    out.write_text("old", encoding="utf-8")
    def half_written():
        with files.replacing(str(out)) as f:
            f.write("half")
            raise RuntimeError
    with pytest.raises(RuntimeError):
        half_written()
    assert os.listdir(tmp_path) == ["x.mfproj"] and out.read_text(encoding="utf-8") == "old"
    with files.replacing(str(out)) as f:
        f.write("new")
    mask = os.umask(0)
    os.umask(mask)
    assert os.listdir(tmp_path) == ["x.mfproj"] and out.read_text(encoding="utf-8") == "new"
    if os.name != "nt":
        assert out.stat().st_mode & 0o777 == 0o666 & ~mask
        out.chmod(0o640)
        with files.replacing(str(out)) as f:
            f.write("kept")
        assert out.stat().st_mode & 0o777 == 0o640


@pytest.mark.skipif(os.name == "nt", reason="no umask on Windows")
def test_a_new_output_takes_the_mode_of_the_umask(tmp_path):
    # as open() would make it, whatever the umask; the new file in the folder until then is a hidden .mobiflight-*.tmp
    mask = os.umask(0o027)
    try:
        with files.replacing(str(tmp_path / "x.mfproj")) as f:
            (new,) = os.listdir(tmp_path)
            assert new.startswith(".mobiflight-") and new.endswith(".tmp")
            f.write("x\r\n")
    finally:
        os.umask(mask)
    assert (tmp_path / "x.mfproj").stat().st_mode & 0o777 == 0o640
    assert (tmp_path / "x.mfproj").read_bytes() == b"x\r\n"                 # its newlines as written


def test_the_zips_entries_are_made_on_unix_with_one_mode_and_time():
    # so unzip reads their mode (rw-r--r--) on any system, and their names, times and modes are the same anywhere
    info = cli.entry("x.html")
    assert (info.create_system, info.external_attr >> 16, info.date_time, info.compress_type) == (
        3, 0o644, cli.STAMP, zipfile.ZIP_DEFLATED)


def test_a_file_open_elsewhere_on_windows_is_replaced_once_let_go(monkeypatch):
    # Windows refuses to replace a file another program has open; replacing() tries again RETRIES times, elsewhere not
    tried, refusals = [], [2]

    def replace(new, path):
        tried.append((new, path))
        if len(tried) <= refusals[0]:
            raise PermissionError(13, "in use", path)
    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(files.time, "sleep", lambda seconds: None)
    for name, refused, raised, tries in (("nt", 2, False, 3), ("nt", 99, True, files.RETRIES),
                                         ("posix", 2, True, 1)):
        tried.clear()
        refusals[0] = refused
        monkeypatch.setattr(os, "name", name)
        if raised:
            with pytest.raises(PermissionError, match="in use"):
                files._replace("new", "x.mfproj")
        else:
            files._replace("new", "x.mfproj")
        assert tried == [("new", "x.mfproj")] * tries, (name, refused)


def test_a_missing_output_folder_keeps_the_errno_message_on_windows(monkeypatch, tmp_path):
    # Windows stat() reports WinError 3 where creating the temporary file used to report ENOENT.
    def missing(path):
        raise FileNotFoundError(errno.ENOENT, "The system cannot find the path specified", path)

    monkeypatch.setattr(files, "_destination", missing)
    path = str(tmp_path / "missing" / "out.mfproj")
    with pytest.raises(FileNotFoundError) as error, files.replacing(path):
        pytest.fail("opened a file in a missing directory")
    assert error.value.strerror == os.strerror(errno.ENOENT)
    assert error.value.filename == path


def test_a_write_error_names_the_file_asked_for(tmp_path, monkeypatch):
    # not the new file replacing() writes first, which the user never named: in a folder that is not there, or
    # where a folder of that name is there
    monkeypatch.chdir(tmp_path)
    (tmp_path / "out.mfproj").mkdir()
    for path in (os.path.join("missing", "x.mfproj"), "out.mfproj"):
        with pytest.raises(OSError, match=r"x\.mfproj|out\.mfproj") as error, files.replacing(path) as f:
            f.write("x")
        assert error.value.filename == path and error.value.filename2 is None, path
    assert os.listdir(tmp_path) == ["out.mfproj"]


def test_a_folder_that_refuses_the_new_file_is_an_error_at_once(tmp_path, monkeypatch):
    # after one try on Windows too, where tempfile.mkstemp() tries name after name
    tried, path = [], str(tmp_path / "x.mfproj")

    def refused(new, *args, **kwargs):
        tried.append(new)
        assert len(tried) == 1
        raise PermissionError(errno.EACCES, "refused", new)
    with monkeypatch.context() as windows:
        windows.setattr(files, "_destination", os.path.abspath)
        windows.setattr(os, "name", "nt")
        windows.setattr(os, "open", refused)
        with pytest.raises(PermissionError, match="refused") as error, files.replacing(path):
            pytest.fail("made a file in a folder that refuses it")
    assert error.value.filename == path and len(tried) == 1


def test_a_file_that_cannot_be_replaced_ends_the_run_with_its_name(tmp_path, monkeypatch, capsys):
    # the old file stays, and the new one is gone
    out = tmp_path / "x.mfproj"
    out.write_text("old", encoding="utf-8")

    def refused(new, path):
        raise PermissionError(errno.EACCES, "in use", new)
    monkeypatch.setattr(os, "replace", refused)
    monkeypatch.setattr(files.time, "sleep", lambda seconds: None)
    with pytest.raises(SystemExit) as exit_:
        cli.main(["--ifr1", "g1000", "-o", str(out)])
    assert exit_.value.code == 1 and capsys.readouterr().err == f"mobiflight: error: in use: {out}\n"
    assert os.listdir(tmp_path) == ["x.mfproj"] and out.read_text(encoding="utf-8") == "old"


def test_a_file_system_that_refuses_a_mode_still_takes_the_file(tmp_path, monkeypatch):
    def refused(path, mode, **kwargs):
        raise PermissionError(errno.EPERM, os.strerror(errno.EPERM), path)
    monkeypatch.setattr(os, "chmod", refused)
    for text in ("new", "in place of the one there"):
        with files.replacing(str(tmp_path / "x.mfproj")) as f:
            f.write(text)
        assert (tmp_path / "x.mfproj").read_text(encoding="utf-8") == text
    assert os.listdir(tmp_path) == ["x.mfproj"]


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need rights on Windows")
def test_an_output_through_a_link_replaces_the_file_it_points_to(tmp_path):
    # as a project linked into MobiFlight's folder: the link stays and MobiFlight reads the new project
    (tmp_path / "mobiflight").mkdir()
    real, link = tmp_path / "mobiflight" / "g1000.mfproj", tmp_path / "g1000.mfproj"
    real.write_text("old", encoding="utf-8")
    link.symlink_to(real)
    with files.replacing(str(link)) as f:
        f.write("new")
    assert link.is_symlink() and real.read_text(encoding="utf-8") == "new"
    assert sorted(os.listdir(tmp_path / "mobiflight")) == ["g1000.mfproj"]


def test_an_invalid_output_path_cannot_replace_a_different_file(tmp_path):
    out = tmp_path / "out.mfproj"
    out.write_bytes(b"old")
    for path in (tmp_path / "missing" / ".." / out.name, out / ".." / out.name):
        with pytest.raises(OSError, match=r"out\.mfproj"), files.replacing(str(path)) as f:
            f.write("new")
        assert out.read_bytes() == b"old"


def test_an_output_path_may_go_up_from_a_folder_and_not_be_one(tmp_path, monkeypatch):
    # a ".." after a folder is the folder's parent, as everywhere; the command line's "-o ." names a folder, not a file
    (tmp_path / "sub").mkdir()
    with files.replacing(str(tmp_path / "sub" / ".." / "out.mfproj")) as f:
        f.write("new")
    assert (tmp_path / "out.mfproj").read_text(encoding="utf-8") == "new"
    monkeypatch.chdir(tmp_path)
    for path in (".", "..", "sub/", str(tmp_path / "sub" / "..")):
        with pytest.raises(IsADirectoryError), files.replacing(path) as f:
            f.write("new")
    assert sorted(os.listdir(tmp_path)) == ["out.mfproj", "sub"] and not os.listdir(tmp_path / "sub")


@pytest.mark.skipif(os.name == "nt", reason="symbolic links need rights on Windows")
def test_output_links_may_target_a_new_file_but_not_a_loop(tmp_path):
    link = tmp_path / "link"
    link.symlink_to("new")
    with files.replacing(str(link)) as f:
        f.write("new")
    assert link.is_symlink() and (tmp_path / "new").read_bytes() == b"new"
    loop = tmp_path / "loop"
    loop.symlink_to(loop)
    with pytest.raises(OSError, match="loop"), files.replacing(str(loop)) as f:
        f.write("oops")
    assert loop.is_symlink()


@pytest.mark.skipif(os.name == "nt", reason="no FIFO on Windows")
def test_an_output_cannot_replace_a_fifo(tmp_path):
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    with pytest.raises(OSError, match="pipe"), files.replacing(str(pipe)) as f:
        f.write("oops")
    assert pipe.is_fifo()


def test_a_folder_that_cannot_be_synced_still_takes_the_file(tmp_path, monkeypatch):
    # the folder's sync comes after the file is in place: a folder that cannot be opened (write-only) or synced
    # leaves the file written and the run a success, as a write without the sync would
    real_open = os.open

    def refused(path, flags, *args, **kwargs):
        if os.path.isdir(path):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", refused)
    with files.replacing(str(tmp_path / "out.mfproj")) as f:
        f.write("new")
    assert (tmp_path / "out.mfproj").read_text(encoding="utf-8") == "new"
    assert os.listdir(tmp_path) == ["out.mfproj"]
