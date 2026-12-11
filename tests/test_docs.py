"""README.md, docs/ and the issue templates: every relative link, and every link of a template to the repository's
docs, reaches a file of the repository, and its anchor, if any, a heading of that file (GitHub's anchors); every
reference link has its definition; the numbers and versions the docs give are the code's, each command the docs
give runs, and the holds and the VFR code's items they name are the profiles'. The lint workflow checks the rest."""
import glob
import json
import os
import re
import shlex

import pytest

from conftest import ROOT
from mobiflight import __main__ as cli
from mobiflight import cards, ifr1
from mobiflight.families import FAMILIES, parts

# the pages by their paths from the repository's folder with "/", as the docs link them, on Windows too
PAGES = sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
               for p in [os.path.join(ROOT, "README.md"), *glob.glob(os.path.join(ROOT, "docs", "*.md"))])
TEMPLATES = sorted(os.path.relpath(p, ROOT).replace(os.sep, "/")
                   for p in glob.glob(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "*.yml")))
LINK = re.compile(r"\]\(([^)\s]+)\)")            # [text](target)
REFERENCE = re.compile(r"\]\[([^\]]+)\]")         # [text][label]
DEFINITION = re.compile(r"^\[([^\]]+)\]: (\S+)$", re.M)


def raw(page):
    with open(os.path.join(ROOT, page), encoding="utf-8") as f:
        return f.read()


def text(page):
    return re.sub(r"```.*?```", "", raw(page), flags=re.S)       # code blocks hold no links


def anchors(page):
    """GitHub's anchors of a page's headings: lower case, without punctuation, spaces as hyphens"""
    return {re.sub(r"[^\w\- ]", "", line.lstrip("#").strip().lower()).replace(" ", "-")
            for line in text(page).splitlines() if line.startswith("#")}


def test_there_are_pages():
    assert "README.md" in PAGES and len(PAGES) > 1


@pytest.mark.parametrize("page", PAGES)
def test_every_relative_link_reaches_its_file_and_heading(page):
    content = text(page)
    targets = LINK.findall(content) + [t for _, t in DEFINITION.findall(content)]
    for target in targets:
        if re.match(r"[a-z]+:", target):                                 # a web link: not checked here
            continue
        path, _, anchor = target.partition("#")
        linked = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
        assert os.path.exists(os.path.join(ROOT, linked)), (page, target)
        if anchor:
            assert anchor in anchors(linked), (page, target)


@pytest.mark.parametrize("page", PAGES)
def test_every_reference_link_has_its_definition(page):
    content = text(page)
    defined = {label.lower() for label, _ in DEFINITION.findall(content)}
    for label in REFERENCE.findall(content):
        assert label.lower() in defined, (page, label)


@pytest.mark.parametrize("template", TEMPLATES)
def test_every_link_of_a_template_to_the_docs_reaches_its_file_and_heading(template):
    links = re.findall(rf"{re.escape(cards.REPO)}/blob/main/([^\s#)]+)(?:#([\w-]+))?", raw(template))
    for path, anchor in links:
        assert os.path.exists(os.path.join(ROOT, path)), (template, path)
        if anchor:
            assert anchor in anchors(path), (template, path, anchor)


def test_a_template_links_the_docs():
    assert any(f"{cards.REPO}/blob/main/docs/" in raw(template) for template in TEMPLATES)


# the delays and periods the docs give, in seconds, by the code that has them, and a page that must give each: the
# hold (and the first hold of COM1's and COM2's ⇆), the talk hold of COM1's and COM2's ⇆ (the 2 s of a GTN's HOME
# held, which TDS's GTN times itself, too), the AP rings' window and VNV's recalculation
SECONDS = {ifr1.HOLD_MS / 1000: "docs/controls.md", ifr1.TALK_MS / 1000: "docs/controls.md",
           ifr1.WINDOW_S: "docs/controls.md", parts.VNV_INTERVAL: "docs/vnv-bonanza.md"}
# the pages that name the MobiFlight version the profiles need
MOBIFLIGHT = ("README.md", "docs/setup.md", "docs/controls.md", "docs/checks.md", ".github/ISSUE_TEMPLATE/device.yml")


@pytest.mark.parametrize("page", PAGES + TEMPLATES)
def test_the_docs_give_the_codes_delays(page):
    said = {float(n) for n in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?) s\b", raw(page))}
    assert said <= set(SECONDS), (page, sorted(said - set(SECONDS)))
    for seconds, where in SECONDS.items():
        if page == where:
            assert f"{seconds:g} s" in raw(page), (page, seconds)


def test_the_docs_name_one_version_of_mobiflight():
    versions = {page: set(re.findall(r"MobiFlight (11(?:\.\d+){3})", raw(page))) for page in MOBIFLIGHT}
    assert all(versions.values()), versions                        # each names it
    assert len(set.union(*versions.values())) == 1, versions


# a placeholder of the docs' command lines, and a value of it the command takes
PLACEHOLDERS = {"CODE": "1200", "JS-GUID": "JS-00000000-0000-0000-0000-000000000000"}


def commands():
    """(page, arguments) of each command line the docs give, an option in brackets as given, a placeholder as
    PLACEHOLDERS has it"""
    return [(page, [PLACEHOLDERS.get(arg, arg) for arg in shlex.split(line.replace("[", "").replace("]", ""))])
            for page in PAGES for line in re.findall(r"(?:python3|py) -m mobiflight([^`\n]*)", raw(page))]


def test_the_docs_give_commands():
    assert {page for page, _ in commands()} >= {"docs/setup.md", "docs/development.md"}


@pytest.mark.parametrize(("page", "args"), commands())
def test_every_command_the_docs_give_runs(page, args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                       # what it writes, there
    cli.main(args)


def holds_table():
    """{profile: ([bottom row's keys held outside FMS1 and FMS2], [FMS1's], [FMS2's])}, as docs/controls.md lists
    them"""
    table = re.search(r"^\| Profile \| Bottom row held.*\n\| ---.*\n((?:\|.*\n)+)", raw("docs/controls.md"), re.M)
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table[1].splitlines()]
    return {name: tuple([] if keys == "none" else keys.split(", ") for keys in held) for name, *held in rows}


def test_the_controls_name_every_profiles_holds():
    # a key's hold: sent on a hold of its own, which sends otherwise than its tap (as the cheat sheet has it,
    # ifr1_grid.Grid.key())
    def held(one, button):
        used = one.USES.get(button, {})
        hold, key = used.get("hold"), used.get("key")
        return hold is not None and hold.entry is not None and (key is None or hold.entry != key.entry)
    table = holds_table()
    assert set(table) == {family.NAME for family in FAMILIES.values()}
    for key, family in FAMILIES.items():
        one = ifr1.build(key)
        assert table[family.NAME] == ([w for w in ifr1.AP_ROW if held(one, f"Button_AP_{w}")],
                                      *([k for k in ifr1.FMS_KEYS if held(one, f"Button_{fms}_{k}")]
                                        for fms in ("FMS1", "FMS2"))), key


@pytest.mark.parametrize("key", sorted(FAMILIES))
def test_the_vfr_codes_items_are_the_ones_setup_names(key):
    # docs/setup.md: the code stands once in each of these items, in its On Release action
    named = re.findall(r"`(XPDR\^?_TOG: XPNDR_SET), …`", raw("docs/setup.md"))
    assert named == ["XPDR_TOG: XPNDR_SET", "XPDR^_TOG: XPNDR_SET"]
    items = ifr1.project(ifr1.build(key))["ConfigFiles"][0]["ConfigItems"]
    for name in named:
        [item] = [i for i in items if i["Name"].startswith(f"{name}, ")]
        assert json.dumps(item).count(parts.VFR) == 1 and parts.VFR in json.dumps(item["button"]["onRelease"])
