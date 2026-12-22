"""The GitHub files agree with what they run: Dependabot's entries and the workflows name the tools' files where they
are (tools/), and not in .github, where GitHub refused the uv entry's pull requests; each Pages deploy looks for the
artifact of the attempt that packed it; markdownlint-cli2 leaves out the packages the development setup installs; and
the check of the hashes that the latest build's notes give passes with one file downloaded. The files are read as
text, so no YAML parser is needed."""
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess

import pytest

from tests.common import ROOT

WORKFLOWS = sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))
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
