# Development

## Building

Python 3.10 or newer, with no other package: from the repository's folder,

```sh
python3 -m mobiflight --ifr1 g1000 [--vfr 1200] [--serial JS-GUID] [-o OUT.mfproj] [--stamp TEXT]
python3 -m mobiflight --cards avionics-panel-ifr1-cards.zip [--vfr CODE] [--tag TAG] [--stamp TEXT]
python3 -m mobiflight --list
```

(`py` in place of `python3` on Windows). `--list` lists the profiles; a project's name ends in the commit of
the files in a release's source code (`mobiflight/version.py`, which `git archive` fills in), or in what
`--stamp` gives. `-o` takes a file ending in `.mfproj` and `--cards` one ending in `.zip`, neither `-`;
options are spelled out in full, and a file that cannot be written ends the run with exit status 1. The tests
run with `python3 -m pytest` and the Python lint with `ruff check .` (`.github/requirements-test.txt`); a
warning fails the test that gives it (`pytest.ini`). The cards' print test needs Playwright for Python with
Chromium (`.github/requirements-print.txt`), and is skipped without it; CI prints in the fonts kept in
`.github/fonts` (`.github/fonts.conf`), so a new runner image cannot change how the cards set. The lint
workflow also runs `markdownlint-cli2`, `typos . .github`, `actionlint` and `zizmor .`
(`.github/requirements-lint.txt`, `.github/markdownlint`, actionlint's release by its hash in `lint.yml`).

## Checks

The `build` workflow (`.github/workflows/build.yml`) runs the tests on Linux on every Python from 3.10, the
floor, to the newest, with ruff and the print test on the newest; and on Windows, where users run the
generator, on 3.10 and the newest, on the same commit as on Linux (a pull request's merge commit). The Windows
job then builds every profile and the cards zip again from the commit the downloads are built from (a pull
request's head): each project must be the one built on Linux to the byte, and the zip must hold the same files.
The `panel` job checks the copies of the panel's files (next section). `ci-ok` passes once all of them have.

A ruleset on main requires `ci-ok` and the lint workflow's `all tools`, so a pull request merges only once the
build's checks and the lint pass; a new Python version or job needs no change of the ruleset. The latest build
and Pages are updated by a push to main, which only such a merge makes, once that push's own run passes
`ci-ok` (the lint workflow runs on that push too, but gates nothing there).

## Dependencies

Each `.github/requirements-*.txt` pins the tools of its `requirements-*.in` and their dependencies with hashes,
and CI installs wheels only (`--only-binary :all:`), so no package is built with tools fetched unpinned. To
change one, edit the `.in` file and compile it again with the `uv pip compile` command at the top of the `.txt`
(in `.github`). Dependabot (`.github/dependabot.yml`) proposes monthly updates of the actions, these tools (its
`uv` ecosystem, which runs that same command) and `markdownlint-cli2`, one pull request per tool, so a tool that
cannot be updated holds back only its own. When one of its pull requests fails:

- **A hash or a pin is wrong** (pip refuses to install with `--require-hashes`): check out its branch, run the
  `uv pip compile` command of each `requirements-*.txt` it changed again (add `--upgrade-package NAME` for the
  package it moves), commit with `-s` and push to the branch; or close it and make the update by hand.
- **The new version drops Python 3.10** (requirements-test.txt is compiled for the floor, so the compile fails
  or the 3.10 job does): keep the last version that runs on 3.10 with an `ignore` for the newer ones in
  `dependabot.yml`, until the floor moves.
- **The new version has no wheel** for a runner's platform or Python: wait for one, or ignore that version.

Moved by hand, as Dependabot does not follow them: the workflows' Python versions, actionlint's release (its
version and sha256 in `lint.yml`, the sha256 from the release's checksums file) and the fonts in `.github/fonts`.

## Keeping in step with the panel

The IFR-1's profiles are translations of the panel's: each IFR-1 control names the panel button whose codes it
sends (`mobiflight/ifr1.py`). So these files are copies of the [Avionics Panel][panel]'s, at the same paths
there, with what the IFR-1 has no use for (the panel's joysticks, its projects and parts, its own card and cheat
sheet) left out:

- `mobiflight/families/`, the profiles' tables and the parts they are joined from;
- `mobiflight/buttonmap.py`, the panel's `firmware/buttonmap.py`, by whose button names the tables go;
- `mobiflight/profile.py`, `card.py`, `sheet.py` and `sheet_text.py`, the parts of the panel's project, card and
  cheat sheet the IFR-1's take (`sheet.controls()` is the IFR-1's own, from `BM.MATRIX`, not a copy);
- `tests/rpn.py`, `tests/key_events.txt`, `tests/inputs.txt` and the tests of the tables in
  `tests/test_mobiflight.py`.

`tests/panel.txt` pins the panel's commit the copies follow and gives each copy its rule against the panel's
file there (`tests/panel_sync.py`):

- `same`: the panel's file to the byte, by its sha256 (most of `mobiflight/families/`, `buttonmap.py`). This
  check needs no panel, so a change made here alone fails the tests: make it in the panel too.
- `subset`: every top-level definition is the panel's, docstrings and imports aside, but the ones `allow`
  names: the IFR-1's own (its defaults, `sheet.controls()`, the tests of its profiles) and the ones it
  changes. What only the panel has is left out.
- `lines`: the panel's list (`tests/key_events.txt`, `tests/inputs.txt`), comments aside, with the `extra`
  lines only the IFR-1's own functions use (its go-around, marker sound and pitot heat keys, the AP lights'
  states, the Bonanza's and DA40's cockpit keys, the Bonanza's VNV) and without the `panel-only` ones only the
  panel's parts use (the second GTN 750's events of its parts zip).

To copy a change of the panel: take the panel's lists and tables over, keep the IFR-1's extras (the `extra`
lines, and in the tests `unit()` and `SOURCES`, which name the IFR-1's own events and variables too), drop what
only the panel's parts use, then move the pin to the panel's commit:

```sh
AVIONICS_PANEL=../avionics-panel python3 tests/panel_sync.py --pin REV
AVIONICS_PANEL=../avionics-panel python3 -m pytest tests/test_panel_sync.py
```

The first writes `tests/panel.txt` again for REV: each `same` hash, `allow` list and `extra` and `panel-only`
lines as they now are, and names each `same` copy that is not the panel's file; review its diff, as it takes
every difference for intended; it keeps only the comments above the pin line. The second checks every rule
against the panel (only the hashes without `AVIONICS_PANEL` or where its checkout lacks the pin).

A change made here first, to a copy, goes the other way round: the `same` hashes (and, against the pinned
panel, the `subset` and `lines` rules) fail until the panel has it. Port the change to the panel in a pull
request there; once that is merged, move the pin here to the panel's main with the commands above, in the pull
request that made the change or right after it. The build
workflow's `panel` job checks every rule against a checkout of the panel at the pin, and the `panel` workflow
fails weekly, listing them, while the panel's main has changed a copied file since the pin
(`tests/panel_sync.py --changed REV` lists them locally). A change to a profile's tables goes into both
repositories; the IFR-1's tests check that every IFR-1 control still sends its panel source's code, and that
every event and variable is in those two lists.

## Releases

The `build` workflow makes every file to download, so a release needs no build of your own:

- Every push to main whose checks pass replaces the files of the release [Latest build][rolling] (the tag
  `rolling`, moved to that commit, whose date and short hash end the release's title) and publishes the cards
  and cheat sheets on [GitHub Pages][pages]. The README's download links point there. Only a commit at or
  ahead of the tag replaces them, so a newer build is never replaced by an older one, and a commit that passes
  after a newer one failed still updates them. Each file goes up under a name of its own first and is renamed
  once all are up, so a failed upload leaves the files as they were; a re-run repairs a failed update. The
  run's files are kept 90 days; after that a re-run fails to find them, and a manual run of the workflow on
  main (Actions, build, Run workflow) builds and publishes main's tip again.
- For a fixed version, push a tag such as `v1.0.0` on a commit of main (`git tag v1.0.0 && git push origin
  v1.0.0`). Once every check passes and the commit is on main, the workflow makes a draft release for the tag,
  uploads the files, the projects named with that commit and the cards zip's index linking that release's
  projects and docs, and only then publishes it, with GitHub's notes of the changes since the previous version
  (the first version gets a line of its own); notes written beforehand in a draft release for that tag
  (Releases, Draft a new release, Save draft) are kept. A tag with a hyphen, as `v1.1.0-rc.1`, makes a
  pre-release. A failed run leaves a draft at most: re-run it, or run the workflow by hand on the tag. Do not
  publish a release by hand: it would be public without its files until the workflow adds them. Do not move a
  published version's tag either: the workflow then fails, as the release's files are another commit's. From
  the first version on, GitHub's latest release is the highest version (a fix of an older line, `v1.0.1` after
  `v1.1.0`, does not take it), and Latest build stays a release of its own.

Each project's name ends in the date and short hash of the commit it was built from, so MobiFlight shows which
build is open. Each release also has `SHA256SUMS`, the hashes of its files, and every file has a provenance
attestation, made in the same workflow run as the files, for main and `v*` tags only:

```sh
gh attestation verify avionics-panel-ifr1-g1000.mfproj -R saschagrunert/ifr1-mobiflight \
  --source-ref refs/heads/main        # a file of Latest build; refs/tags/v1.0.0 for one of v1.0.0
```

shows that the file was built by this repository's workflow from that ref, and from which commit.

Once per repository, in Settings: Pages, Source: GitHub Actions; immutable releases off (Releases), as the
workflow replaces the files of Latest build; and a ruleset on main (Rules, Rulesets) that requires a pull
request and the status checks `ci-ok` and `all tools` (both from GitHub Actions), as Checks says. A fork
builds and tests, but updates no Latest build and no Pages, and makes no release.

[panel]: https://github.com/saschagrunert/avionics-panel
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[pages]: https://saschagrunert.de/ifr1-mobiflight/
