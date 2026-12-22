"""The GitHub files agree with what they run: Dependabot's entries and the workflows name the tools' files where they
are (tools/), and not in .github, where GitHub refused the uv entry's pull requests; each Pages deploy looks for the
artifact of the attempt that packed it, and only a repository without Pages skips it; markdownlint-cli2 leaves out the
packages the development setup installs; the check of the hashes that the latest build's notes give passes with one
file downloaded; and rolling.sh and release.sh update the releases as they say, on tests/gh.py in place of GitHub. The
files are read as text, so no YAML parser is needed."""
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap

import pytest

from tests.common import ROOT

WORKFLOWS = sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))
SCRIPTS = os.path.join(ROOT, ".github", "scripts")
MANIFESTS = {"uv": "*.in", "npm": "package.json"}           # an ecosystem's file that names what it updates


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def test_dependabot_updates_every_tools_file_outside_github():
    entries = re.findall(r"- package-ecosystem: (\S+)\n\s+directory: /(\S*)", read(".github", "dependabot.yml"))
    named = {(ecosystem, folder) for ecosystem, folder in entries if ecosystem != "github-actions"}
    there = {(ecosystem, os.path.relpath(folder, ROOT).replace(os.sep, "/"))
             for ecosystem, manifest in MANIFESTS.items()
             for folder in (os.path.join(ROOT, "tools"), *glob.glob(os.path.join(ROOT, "tools", "*")))
             if glob.glob(os.path.join(folder, manifest))}
    assert there and named == there
    for manifest in MANIFESTS.values():
        # but for packages installed there by hand, which git ignores
        assert not [path for path in glob.glob(os.path.join(ROOT, ".github", "**", manifest), recursive=True)
                    if "node_modules" not in path.split(os.sep)]


def test_every_path_in_github_and_tools_that_is_named_is_there():
    texts = [read(".github", "dependabot.yml"), read("docs", "development.md"), *map(read, WORKFLOWS)]
    # up to what npm installs there; a * stands for any name
    named = {name.split("/node_modules")[0] for text in texts
             for name in re.findall(r"(?<![\w./-])(?:\.github|tools)/[\w./*-]*\w", text)}
    assert {"tools/requirements-test.txt", "tools/markdownlint/package-lock.json", "tools/pyright"} <= named
    assert not [name for name in named if not glob.glob(os.path.join(ROOT, name))]


@pytest.mark.parametrize("compiled", sorted(glob.glob(os.path.join(ROOT, "tools", "requirements-*.txt"))),
                         ids=os.path.basename)
def test_the_command_of_a_requirements_file_is_its_ins(compiled):
    # Dependabot runs the command at the top of the .txt; the .in's comment gives the same one
    [command] = re.findall(r"^#\s+(uv pip compile .*)$", read(compiled), re.M)
    name = os.path.basename(compiled).removesuffix(".txt")
    assert command.endswith(f" {name}.in -o {name}.txt")
    assert f"# {command}\n# (in tools)" in read("tools", f"{name}.in")


def test_each_pages_deploy_takes_the_artifact_of_the_attempt_that_packed_it():
    # deploy-pages fails when two attempts of a run have an artifact of the name it looks for: the name has the
    # attempt in it, and the deploy and its retry get it from the pack job, whose attempt a re-run of the deploy
    # alone keeps. The artifact is kept as long as the run's profiles.
    text = read(".github", "workflows", "build.yml")
    jobs = dict(re.findall(r"^  ([\w-]+):\n((?:(?:   .*| *#.*)?\n)+)", text.split("\njobs:\n")[1], re.M))
    pack, deploy = jobs["pages-pack"], jobs["pages-deploy"]
    [name] = re.findall(r"actions/upload-pages-artifact@.*\n\s+with:\n\s+name: (.+)\n", pack)
    assert "${{ github.run_attempt }}" in name
    assert re.findall(r"^    outputs:\n      artifact: (.+)$", pack, re.M) == [name]
    deploys = re.findall(r"actions/deploy-pages@.*\n(?:\s+with:\n\s+artifact_name: (.+)\n)?", deploy)
    assert deploys == ["${{ needs.pages-pack.outputs.artifact }}"] * 2
    kept = r"retention-days: (\d+)"
    assert re.findall(kept, pack) == re.findall(kept, jobs["profiles"]) == ["90"]


def test_markdownlint_leaves_out_the_packages_the_setup_installs():
    assert re.search(r"^gitignore: true$", read(".markdownlint-cli2.yaml"), re.M)
    assert {".venv/", "node_modules/"} <= set(read(".gitignore").splitlines())


def test_markdownlints_katex_is_past_its_vulnerability():
    # GHSA-238p-pmpm-9mq7, fixed in 0.18.2 (docs/development.md#dependencies)
    locked = json.loads(read("tools", "markdownlint", "package-lock.json"))["packages"]
    versions = [p["version"] for path, p in locked.items() if path.endswith("node_modules/katex")]
    assert all(tuple(map(int, version.split("."))) >= (0, 18, 2) for version in versions), versions


@pytest.mark.skipif(shutil.which("sha256sum") is None, reason="no sha256sum")
def test_the_notes_check_of_the_hashes_passes_with_one_file(tmp_path):
    # SHA256SUMS lists every file of the build; a user has the one of their aircraft
    [command] = re.findall(r"`(sha256sum [^`]*)`", read(".github", "rolling-notes.md"))
    sums = "".join(f"{hashlib.sha256(name.encode()).hexdigest()}  {name}\n" for name in ("one.mfproj", "two.mfproj"))
    (tmp_path / "SHA256SUMS").write_bytes(sums.encode())

    def check(content):
        (tmp_path / "one.mfproj").write_bytes(content)
        return subprocess.run(shlex.split(command), cwd=tmp_path, capture_output=True, text=True, timeout=60)
    good = check(b"one.mfproj")
    assert good.returncode == 0 and "one.mfproj: OK" in good.stdout, good.stdout + good.stderr
    assert check(b"other").returncode != 0


runs_scripts = pytest.mark.skipif(
    sys.platform != "linux" or None in map(shutil.which, ("bash", "jq", "sha256sum")),
    reason="the workflows' shell scripts run on Linux, with jq")
FILES = ["avionics-panel-ifr1-cards.zip", "avionics-panel-ifr1-g1000.mfproj", "SHA256SUMS"]


def published(*names, build="old", draft=False, prerelease=False):
    """A release in tests/gh.py's state, with these files of a build"""
    return {"draft": draft, "prerelease": prerelease, "assets": [
        {"id": i, "name": name, "digest": digest(name, build)} for i, name in enumerate(names, 1)]}


def digest(name, build):
    return f"sha256:{hashlib.sha256(f'{build} {name}'.encode()).hexdigest()}"


def holds(state, tag):
    """{file: digest} of a release"""
    return {a["name"]: a["digest"] for a in state["releases"][tag]["assets"]}


def run_script(folder, command, state, **env):
    """Runs a script in a new folder with the files of the build "new" on tests/gh.py: the ended process, the state
    after it and what it wrote to GITHUB_OUTPUT"""
    work = folder / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    for name in FILES:
        (work / name).write_text(f"new {name}", encoding="utf-8")
    (work / "profiles.tsv").write_text("g1000\tG1000 NXi\n", encoding="utf-8")
    (work / "version.txt").write_text("2026-12-14, 47f9158\n", encoding="utf-8")
    gh, kept, output = folder / "gh", folder / "state.json", folder / "output"
    fake = shlex.join([sys.executable, "-S", os.path.join(ROOT, "tests", "gh.py")])
    gh.write_text(f'#!/bin/sh\nexec {fake} "$@"\n', encoding="utf-8")
    gh.chmod(0o755)
    kept.write_text(json.dumps(state), encoding="utf-8")
    output.write_text("", encoding="utf-8")
    [stable] = re.findall(r"^  STABLE_TAG: '(.*)'$", read(".github", "workflows", "build.yml"), re.M)
    done = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=60, env={
        **os.environ, "PATH": f"{folder}{os.pathsep}{os.environ['PATH']}", "GH_STATE": str(kept), "GH_REPO": "o/r",
        "GITHUB_REPOSITORY": "o/r", "GITHUB_SHA": "new", "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_OUTPUT": str(output), "STABLE_TAG": stable, **env})
    return done, json.loads(kept.read_text(encoding="utf-8")), output.read_text(encoding="utf-8")


def update(folder, **state):
    """rolling.sh, over a Latest build with the files of the build "old", as run_script() gives it"""
    before = {"rolling": "old", "status": "ahead", "releases": {"rolling": published(*FILES, GONE, "by-hand.txt")}}
    return run_script(folder, [os.path.join(SCRIPTS, "rolling.sh")], before | state)


GONE = "avionics-panel-ifr1-gone.mfproj"                   # of a profile that is no more
OLD = {name: digest(name, "old") for name in (*FILES, GONE, "by-hand.txt")}


@runs_scripts
def test_the_latest_builds_update_replaces_its_files_and_moves_the_tag(tmp_path):
    # the build's files alone: one of a profile that is gone goes, one added by hand stays
    done, state, output = update(tmp_path)
    assert done.returncode == 0, done.stderr
    assert holds(state, "rolling") == {name: digest(name, "new") for name in FILES} | {
        "by-hand.txt": digest("by-hand.txt", "old")}
    assert state["rolling"] == "new" and output == "updated=true\n"
    [edit] = state["calls"]
    assert edit[edit.index("--title") + 1] == "Latest build (2026-12-14, 47f9158)" and "--latest=true" in edit


@runs_scripts
def test_an_older_commit_leaves_the_latest_build_as_it_is(tmp_path):
    done, state, output = update(tmp_path, status="behind")
    assert done.returncode == 0 and holds(state, "rolling") == OLD and state["rolling"] == "old" and not output


@runs_scripts
def test_a_damaged_upload_replaces_no_file_of_the_latest_build(tmp_path):
    done, state, output = update(tmp_path, damaged=f"next.{FILES[1]}")
    assert done.returncode == 1 and f"::error::next.{FILES[1]} missing or digest mismatch" in done.stdout
    assert holds(state, "rolling").items() >= OLD.items() and state["rolling"] == "old" and not output


@runs_scripts
@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize("rename", range(1, 2 * len(FILES) + 1))
def test_a_failed_rename_restores_the_latest_build(tmp_path, rename, when):
    # each file's two renames, answered with an error before or after GitHub applied it
    done, state, output = update(tmp_path, fails=(rename, when))
    assert done.returncode != 0 and state["renames"] >= rename and "Could not" not in done.stdout, done.stdout
    live = {name: digest for name, digest in holds(state, "rolling").items() if not name.startswith("next.")}
    assert live == OLD and state["rolling"] == "old" and not output


@runs_scripts
@pytest.mark.parametrize(("there", "tag", "since", "kind"), [
    ([], "v1.0.0", None, ["--prerelease=false", "--latest"]),
    (["v1.9.0"], "v1.10.0", "v1.9.0", ["--prerelease=false", "--latest"]),
    (["v1.0.0"], "v1.1.0-rc.1", "v1.0.0", ["--prerelease", "--latest=false"]),
    (["v1.0.0", "v1.1.0"], "v1.0.1", "v1.0.0", ["--prerelease=false", "--latest=false"]),      # an older line
])
def test_a_versions_release_has_its_files_its_notes_and_its_place(tmp_path, there, tag, since, kind):
    # a draft until it has every file; the notes since the version below, and the first version's name its own files,
    # not the README, whose links are Latest build's
    releases = {name: published(*FILES) for name in ("rolling", *there)}
    done, state, _ = run_script(tmp_path, [os.path.join(SCRIPTS, "release.sh")],
                                {"sha": "new", "status": "identical", "releases": releases}, TAG=tag)
    assert done.returncode == 0, done.stdout + done.stderr
    assert holds(state, tag) == {name: digest(name, "new") for name in FILES}
    create, edit = state["calls"]
    assert create[:5] == ["create", tag, "--draft", "--verify-tag", "--title"]
    assert edit == ["edit", tag, "--draft=false", *kind]
    if since:
        assert create[6:] == ["--generate-notes", "--notes-start-tag", since]
    else:
        [option, notes] = create[6:]
        assert option == "--notes" and "README" not in notes
        assert notes.endswith("in `avionics-panel-ifr1-cards.zip`:\n\n- G1000 NXi: `avionics-panel-ifr1-g1000.mfproj`")


@runs_scripts
@pytest.mark.parametrize(("pages", "status", "says", "current"), [
    (None, 0, "", True),
    ("gh: Not Found (HTTP 404)", 0, "::warning::GitHub Pages is off", False),
    ("gh: Server Error (HTTP 502)", 1, "::error::gh: Server Error (HTTP 502)", False),
])
def test_only_a_repository_without_pages_skips_the_deploy(tmp_path, pages, status, says, current):
    # any other error of GitHub's fails the job, so the old pages do not stay under a green run
    [step] = re.findall(r"^      - id: tip\n(?:        .*\n)*?        run: \|\n((?:          .*\n)+)",
                        read(".github", "workflows", "build.yml"), re.M)
    done, _, output = run_script(tmp_path, ["bash", "-e", "-c", textwrap.dedent(step)],
                                 {"sha": "new", "releases": {}, "pages": pages})
    assert done.returncode == status and done.stdout.startswith(says) and bool(done.stdout) == bool(says)
    assert output == ("current=true\n" if current else "")
