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
`ci-ok` passes once all of them have.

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

## The panel's tables

The profiles began as translations of the [Avionics Panel][panel]'s, and are still built that way: each IFR-1
control names the panel button whose codes it sends (`mobiflight/ifr1.py`), from the tables in
`mobiflight/families/`, by the button names of `mobiflight/buttonmap.py` (the panel's `firmware/buttonmap.py`).
Those files, along with `mobiflight/profile.py`, `card.py`, `sheet.py` and `sheet_text.py`, `tests/rpn.py`,
`tests/key_events.txt`, `tests/inputs.txt` and the tables' tests in `tests/test_mobiflight.py`, came from the
panel, last as of its commit [47f9158][split] (2026-12-14). Since then they are this repository's own: a change
goes here alone, and the panel's are not carried over. The IFR-1's tests check that every IFR-1 control still
sends its panel source's code, and that every event and variable is in `tests/key_events.txt` and
`tests/inputs.txt`.

## Releases

The `build` workflow makes every file to download, so a release needs no build of your own:

- Every push to main whose checks pass replaces the files of the release [Latest build][rolling] (the tag
  `rolling`, moved to that commit, whose date and short hash end the release's title) and publishes the cards
  and cheat sheets on [GitHub Pages][pages]. The README's download links point there. Only a commit at or
  ahead of the tag replaces them, so a newer build is never replaced by an older one, and a commit that passes
  after a newer one failed still updates them. The workflow verifies the hashes of all staged files before
  replacing any download. It keeps the old files under temporary names until every rename succeeds. A
  failed rename triggers an attempt to restore the previous set. Re-run an interrupted update to finish it.
  The run's files are kept 90 days. After that, a manual run of the workflow on
  main (Actions, build, Run workflow) builds and publishes main's tip again.
- For a fixed version, push a tag such as `v1.0.0` on a commit of main (`git tag v1.0.0 && git push origin
  v1.0.0`). Use `v` followed by numbers separated by dots, optionally with a pre-release suffix as below.
  Once every check passes and the commit is on main, the workflow makes a draft release for the tag,
  uploads the files, the projects named with that commit and the cards zip's index linking that release's
  projects and docs, and only then publishes it, with GitHub's notes of the changes since the previous version
  (the first version gets a line of its own); notes written beforehand in a draft release for that tag
  (Releases, Draft a new release, Save draft) are kept. A tag with a hyphen, as `v1.1.0-rc.1`, makes a
  pre-release. A failed run leaves a draft at most: re-run it, or run the workflow by hand on the tag. Do not
  publish a release by hand: it would be public without its files until the workflow adds them. Do not move a
  published version's tag either. Before each write the workflow checks that the tag still points to the
  commit it built. A repair keeps existing files and checks the final bytes against the published
  `SHA256SUMS`, or the build's attested copy if missing. A mismatch stops the repair before any upload. From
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
[split]: https://github.com/saschagrunert/avionics-panel/commit/47f9158a087e267ea198cfc0b2ca5aa7412cdcf1
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[pages]: https://saschagrunert.de/ifr1-mobiflight/
