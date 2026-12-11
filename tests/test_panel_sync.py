"""The copies of the Avionics Panel's files against tests/panel.txt (tests/panel_sync.py): each byte-identical one
still is the panel's file at the pin, here without the panel, so a change here that the panel lacks fails; and,
where AVIONICS_PANEL names a checkout of the panel that has the pin (the build workflow checks one out), every
copy keeps its rule against the panel's file there. A checkout without the pin skips that part, unless
REQUIRE_PANEL is set, as in the build workflow."""
import os

import pytest

from tests import panel_sync as sync

PIN, COPIES, _ = sync.read()
PANEL = os.environ.get("AVIONICS_PANEL")


def test_the_pin_is_a_full_commit_hash():
    assert len(PIN) == 40 and set(PIN) <= set("0123456789abcdef"), PIN


def test_every_profile_table_is_a_listed_copy():
    # a new file of the profiles' tables comes from the panel too
    listed = {c.path for c in COPIES}
    folder = os.path.join(sync.ROOT, "mobiflight", "families")
    tables = {f"mobiflight/families/{f}" for f in os.listdir(folder) if f.endswith(".py")}
    assert tables <= listed, sorted(tables - listed)
    assert len(listed) == len(COPIES), "a file is listed twice"


@pytest.mark.parametrize("copy", [c for c in COPIES if c.mode == "same"], ids=lambda c: c.path)
def test_a_same_copy_is_the_panels_file(copy):
    # changed here: carry the change to the panel, then pin the panel's commit that has it (docs/development.md)
    assert sync.sha256(sync.local(copy.path)) == copy.sha256, copy.path


@pytest.fixture(scope="module")
def panel():
    """the panel's checkout that AVIONICS_PANEL names, which has the pin"""
    why = (None if PANEL and sync.has_commit(PANEL, PIN) else
           f"AVIONICS_PANEL ({PANEL}) has no commit {PIN[:12]}" if PANEL else
           "AVIONICS_PANEL names no checkout of the panel")
    if why and os.environ.get("REQUIRE_PANEL"):
        pytest.fail(f"{why}, and REQUIRE_PANEL is set")
    if why:
        pytest.skip(why)
    return PANEL


@pytest.mark.parametrize("copy", COPIES, ids=lambda c: c.path)
def test_a_copy_keeps_its_rule_against_the_panel(panel, copy):
    theirs = sync.panel_file(panel, PIN, copy.panel)
    assert sync.problems(copy, sync.local(copy.path), theirs) == [], copy.path
