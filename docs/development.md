# Development

## Building

Python 3.11 or newer, with no other package: from the repository's folder,

```sh
python3 -m mobiflight --ifr1 g1000 [--vfr 1200] [--serial JS-GUID] [-o OUT.mfproj] [--stamp TEXT]
python3 -m mobiflight --cards avionics-panel-ifr1-cards.zip [--vfr CODE] [--tag TAG] [--stamp TEXT]
python3 -m mobiflight --all DIR [--tag TAG] [--stamp TEXT]
python3 -m mobiflight --list
```

(`py` in place of `python3` on Windows). `--all` writes every file of a release into a folder that exists, as
CI does: every profile's project, the cards zip and `profiles.tsv`. `--list` lists the profiles; a project's
name ends in the commit of the files in a release's source code (`mobiflight/version.py`, which `git archive`
fills in), or in what `--stamp` gives. `-o` takes a file ending in `.mfproj` and `--cards` one ending in
`.zip`, neither `-`; options are spelled out in full, and a file that cannot be written ends the run with exit
status 1.

## Development setup

The tests and lints need packages the generator does not. Install them in a virtual environment, from the
repository's folder (`py` in place of `python3` and `.venv\Scripts\activate` on Windows):

```sh
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install --require-hashes --only-binary :all: -r tools/requirements-test.txt
python3 -m pip install --require-hashes --only-binary :all: -r tools/requirements-lint.txt
python3 -m pytest
ruff check .
```

A warning fails the test that gives it (`pyproject.toml`, which also sets ruff, pyright and coverage). The
cards' print test needs Playwright for Python with Chromium (`tools/requirements-print.txt`), and is skipped
without it; `REQUIRE_BROWSER=1` makes it fail instead. CI prints in the fonts kept in `.github/fonts`
(`.github/fonts.conf`), so a new runner image cannot change how the cards set; set `FONTCONFIG_FILE` to match
it:

```sh
python3 -m pip install --require-hashes --only-binary :all: -r tools/requirements-print.txt
python3 -m playwright install chromium
FONTCONFIG_FILE="$PWD/.github/fonts.conf" REQUIRE_BROWSER=1 python3 -m pytest
```

The type checker is pyright, kept with its lock file in `tools/pyright`; run it with the test and print
requirements installed, so it resolves what the tests import:

```sh
(cd tools/pyright && npm ci --ignore-scripts)
tools/pyright/node_modules/.bin/pyright
```

CI also measures the tests' coverage, with `python -m coverage run -m pytest` and then
`python -m coverage report`. The lint workflow also runs `markdownlint-cli2`, `typos . .github`, `actionlint`,
`shellcheck .github/scripts/*.sh` and `zizmor .` (`tools/requirements-lint.txt`, `tools/markdownlint`,
actionlint's release by its hash in `lint.yml`, the runner's shellcheck).

## Checks

The `build` workflow (`.github/workflows/build.yml`) runs the tests on Linux on every Python from 3.11, the
floor, to the newest, with coverage and the print test on the newest; and on Windows, where users run the
generator, on 3.11 and the newest, on the same commit as on Linux (a pull request's merge commit). The Windows
job then builds every profile and the cards zip again from the commit the downloads are built from (a pull
request's head): each project must be the one built on Linux to the byte, and the zip must hold the same files.
`ci-ok` passes once all of them have.

A ruleset on main requires `ci-ok` and the lint workflow's `all tools`, so a pull request merges only once the
build's checks and the lint pass; a new Python version or job needs no change of the ruleset. The latest build
and Pages are updated by a push to main, which only such a merge makes, once that push's own run passes
`ci-ok` (the lint workflow runs on that push too, but gates nothing there).

## Dependencies

Each `tools/requirements-*.txt` pins the tools of its `requirements-*.in` and their dependencies with hashes,
and CI installs wheels only (`--only-binary :all:`), so no package is built with tools fetched unpinned. To
change one, edit the `.in` file and compile it again with the `uv pip compile` command at the top of the
`.txt` (in `tools`). Dependabot (`.github/dependabot.yml`) proposes monthly updates of the actions, these
tools (its `uv` ecosystem, which runs that same command), `markdownlint-cli2` (`tools/markdownlint`) and
pyright (`tools/pyright`), one pull request per tool, so a tool that cannot be updated holds back only its
own. The tools' files are not in `.github`, as GitHub refused the `uv` entry's pull requests for files there.
When one of its pull requests fails:

- **A hash or a pin is wrong** (pip refuses to install with `--require-hashes`): check out its branch, run the
  `uv pip compile` command of each `requirements-*.txt` it changed again (add `--upgrade-package NAME` for the
  package it moves), commit with `-s` and push to the branch; or close it and make the update by hand.
- **The new version drops Python 3.11** (requirements-test.txt is compiled for the floor, so the compile fails
  or the 3.11 job does): keep the last version that runs on 3.11 with an `ignore` for the newer ones in
  `dependabot.yml`, until the floor moves.
- **The new version has no wheel** for a runner's platform or Python: wait for one, or ignore that version.

Moved by hand, as Dependabot does not follow them: the workflows' Python versions, actionlint's release (its
version and sha256 in `lint.yml`, the sha256 from the release's checksums file) and the fonts in `.github/fonts`.

`tools/markdownlint/package.json` overrides the version of katex, as markdownlint-cli2 brings
micromark-extension-math, whose newest version (3.1.0) still asks for katex 0.16, which has a known
vulnerability (GHSA-238p-pmpm-9mq7, fixed in 0.18.2). Drop the override once micromark-extension-math takes
katex 0.18.

## Code layout

Each module's docstring says what it holds; `mobiflight/__init__.py`, `mobiflight/ifr1/__init__.py` and
`mobiflight/pages/__init__.py` list their modules.

- `mobiflight/families/`: the panel's tables. `model.py` has the parts and profiles (`Part`, `Family`,
  `compose()`), `rpn.py` the calculator code's statements, `shared.py` and `vnv.py` what several families share,
  and a module per family or aircraft; `FAMILIES` in `__init__.py` names every profile.
- `mobiflight/ifr1/`: the IFR-1's profiles from those tables. `hardware.py` is the device, `sources.py` what a
  button sends by its source, `panel_map.py` which panel button each IFR-1 control sends, `layout.py` every
  button's uses, `codegen.py` the code they send, `profile.py` `build()` and `export.py` the MobiFlight
  project. `autopilots.py` and `lights.py` hold the rules per autopilot and the AP lights; `settings.py` and
  `extras.py` what an aircraft of its own adds (`Aircraft`).
- `mobiflight/pages/`: the cards, cheat sheets and their index. `grid.py` says what each control sends,
  `render.py` makes a page of a card or a cheat sheet, `drawing.py` the cheat sheet's drawing, `home.py` the
  index; `wording.py` holds each profile's words (`Words`), `panel.py` the panel's controls and `common.py` what
  every page shares.
- `mobiflight/mfproj.py` writes MobiFlight's format, `mobiflight/files.py` every file, whole or not at all, and
  `mobiflight/__main__.py` is the command line. `mobiflight/buttonmap.py` names the panel's buttons, and
  `mobiflight/version.py` holds the commit `git archive` fills in.
- `tests/`: `rpn.py` runs the calculator code as the simulator does, `common.py` holds what several test modules
  share and `conftest.py` the fixtures every test takes. `test_mobiflight.py` tests the tables, `test_ifr1.py`
  the IFR-1's profiles, `test_holds.py` their holds and changes of mode, `test_vnv.py` VNV, `test_bonanza.py`
  the Bonanza's own uses, `test_project.py` the projects, files and command line, `test_card.py` and
  `test_sheet.py` the pages, `test_words.py` their words beside what each control sends, `test_docs.py` the
  docs, `test_ci.py` the workflows' files and scripts, on `gh.py` in place of GitHub, and `test_rpn.py` the
  test simulator itself.

A new profile is a line in `FAMILIES`, its key in lower-case letters, digits and hyphens, and its words in
`WORDS` (`mobiflight/pages/wording.py`); an aircraft of its own may add an `Aircraft` in
`mobiflight/ifr1/settings.py`, and a new autopilot part needs an `Autopilot` in
`mobiflight/ifr1/autopilots.py`. The profile also needs its rows in the README's Downloads and in
`docs/controls.md`'s table of holds, its entries in `PREFIXES` and `SETS` (`tests/test_mobiflight.py`), and
`tests/words.txt` written anew (below). The tests fail until each is there: `test_the_tables_name_what_there_is`
for the words, the build itself for an autopilot, which it names.

`tests/words.txt` lists what each control sends and its words, as last reviewed. A change to either fails
`test_words.py`, which prints the rows that differ: read them, then write the list anew from the repository's
folder with `python3 -m tests.test_words`.

## The panel's tables

The profiles began as translations of the [Avionics Panel][panel]'s, and are still built that way: each IFR-1
control names the panel button whose codes it sends (`mobiflight/ifr1/panel_map.py`), from the tables in
`mobiflight/families/`, by the button names of `mobiflight/buttonmap.py` (the panel's
`firmware/buttonmap.py`). Those files, along with what became `mobiflight/mfproj.py`, `mobiflight/files.py`,
`mobiflight/pages/common.py`, `panel.py` and `wording.py`, `tests/rpn.py`, `tests/key_events.txt`,
`tests/inputs.txt` and the tables' tests in `tests/test_mobiflight.py` and `tests/test_vnv.py`, came from the
panel, last as of its commit [47f9158][split] (2026-12-14). Since then they are this repository's own: a
change goes here alone, and the panel's are not carried over. The IFR-1's tests check that every IFR-1 control
still sends its panel source's code, and that every event and variable is in `tests/key_events.txt` and
`tests/inputs.txt`.

## Releases

The `build` workflow makes every file to download, so a release needs no build of your own:

- **Latest build**: every push to main whose checks pass replaces the files of the release [Latest
  build][rolling] (the tag `rolling`, moved to that commit, whose date and short hash end the release's title)
  and publishes the cards and cheat sheets on [GitHub Pages][pages]. The README's download links point there.
  Only a commit at or ahead of the tag replaces them, so a newer build is never replaced by an older one, and
  a commit that passes after a newer one failed still updates them. The workflow verifies the hashes of all
  staged files before replacing any download. It keeps the old files under temporary names until every rename
  succeeds. A failed rename triggers an attempt to restore the previous set. Re-run an interrupted update to
  finish it, which GitHub allows for 30 days. After that, a manual run of the workflow on main (Actions, build,
  Run workflow) builds and publishes main's tip again.
- **Cut a version**: push a tag such as `v1.0.0` on a commit of main (`git tag v1.0.0 && git push origin
  v1.0.0`), `v` followed by numbers separated by dots; a tag with a hyphen, as `v1.1.0-rc.1`, makes a
  pre-release. Once every check passes and the commit is on main, the workflow makes a draft release for the
  tag, uploads the files (the projects named with that commit, and the cards zip, whose index links that
  release's projects and docs) and only then publishes it, with GitHub's notes of the changes since the
  previous version (the first version gets a list of its files). Notes written beforehand in a draft release
  for that tag (Releases, Draft a new release, Save draft) are kept. From the first version on, GitHub's
  latest release is the highest version (a fix of an older line, `v1.0.1` after `v1.1.0`, does not take it),
  and Latest build stays a release of its own.
- **If a run fails**: a run for a tag leaves a draft at most. Re-run it, or run the workflow by hand on the
  tag. A repair keeps existing files and checks the final bytes against the published `SHA256SUMS`, or the
  build's attested copy if that is missing; a mismatch stops the repair before any upload. Where the commit
  itself is at fault (its checks fail for a reason of its own, or it is not on main), no re-run helps, and the
  ruleset on `v*` tags forbids moving or deleting a pushed one: fix main and tag the next version, or lift the
  ruleset for the moment. Trying a pre-release's tag first (`v1.0.0-rc.1`) keeps the version's own free.
- **Rules**: do not publish a release by hand, as it would be public without its files until the workflow adds
  them. Do not move a published version's tag either: before each write the workflow checks that the tag still
  points to the commit it built.

The name of each project and of its tab ends in the date and short hash of the commit it was built from, so
MobiFlight shows which build is open. Each release also has `SHA256SUMS`, the hashes of its files, and every
file has a provenance attestation, made in the same workflow run as the files, for main and `v*` tags only:

```sh
gh attestation verify avionics-panel-ifr1-g1000.mfproj -R saschagrunert/ifr1-mobiflight \
  --source-ref refs/heads/main        # a file of Latest build; refs/tags/v1.0.0 for one of v1.0.0
```

shows that the file was built by this repository's workflow from that ref, and from which commit.

Once per repository, in Settings: Pages, Source: GitHub Actions; immutable releases off (Releases), as the
workflow replaces the files of Latest build; a ruleset on main (Rules, Rulesets) that requires a pull request
and the status checks `ci-ok` and `all tools` (both from GitHub Actions), as [Checks](#checks) says; and a
ruleset on the tags `v*` that forbids updating, deleting and force-pushing them.
A fork builds and tests, but updates no Latest build and no Pages, and makes no release.

[panel]: https://github.com/saschagrunert/avionics-panel
[split]: https://github.com/saschagrunert/avionics-panel/commit/47f9158a087e267ea198cfc0b2ca5aa7412cdcf1
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[pages]: https://saschagrunert.de/ifr1-mobiflight/
