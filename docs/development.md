# Development

## Building

Python 3.10 or newer, with no other package: from the repository's folder,

```sh
python3 -m mobiflight --ifr1 g1000 [--vfr 1200] [-o OUT.mfproj] [--stamp TEXT]
python3 -m mobiflight --cards avionics-panel-ifr1-cards.zip [--tag TAG] [--stamp TEXT]
python3 -m mobiflight --list
```

(`py` in place of `python3` on Windows). `--list` lists the profiles; a project's name ends in the commit of the
files in a release's source code (`mobiflight/version.py`, which `git archive` fills in), or in what `--stamp`
gives. The tests run with `python3 -m pytest` and the Python lint with `ruff check .`
(`.github/requirements-test.txt`); the cards' print test needs Playwright for Python with Chromium
(`.github/requirements-print.txt`), and is skipped without it. The lint workflow also runs `markdownlint-cli2`,
`typos . .github`, `actionlint` and `zizmor .` (`.github/requirements-lint.txt`, `.github/markdownlint`). Each
`requirements-*.txt` pins the tools of its `requirements-*.in` and their dependencies with hashes; to change one,
edit the `.in` file and compile it again with the `uv pip compile` command at its top.

## Keeping in step with the panel

The IFR-1's profiles are translations of the panel's: each IFR-1 control names the panel button whose codes it
sends (`mobiflight/ifr1.py`). So these files are copies of the [Avionics Panel][panel]'s, at the same paths
there, with what the IFR-1 has no use for (the panel's joysticks, its projects and parts, its own card and cheat
sheet) left out. `tests/key_events.txt` and `tests/inputs.txt` also hold the events and variables only the
IFR-1's own functions use (its AP lights, the Bonanza's go-around and cockpit keys): keep those when copying the
panel's lists over.

- `mobiflight/families/`, the profiles' tables and the parts they are joined from;
- `mobiflight/buttonmap.py`, the panel's `firmware/buttonmap.py`, by whose button names the tables go;
- `mobiflight/profile.py`, `card.py`, `sheet.py` and `sheet_text.py`, the parts of the panel's project, card and
  cheat sheet the IFR-1's take;
- `tests/rpn.py`, `tests/key_events.txt`, `tests/inputs.txt` and the tests of the tables in
  `tests/test_mobiflight.py`.

A change to a profile's tables goes into both repositories; the IFR-1's tests check that every IFR-1 control
still sends its panel source's code, and that every event and variable is in those two lists.

## Releases

The `build` workflow (`.github/workflows/build.yml`) makes every file to download, so a release needs no
build of your own:

- Every push to main that passes its checks replaces the files of the release [Latest build][rolling] (the tag
  `rolling`, moved to that commit, whose date and short hash end the release's title) and publishes the cards
  and cheat sheets on [GitHub Pages][pages]. The README's download links point there.
- For a fixed version, publish a release on GitHub (Releases, Draft a new release) with a new tag, as
  `v1.0.0`, on main. The workflow attaches the same files to it, the projects named with that commit and the
  cards zip's index linking that release's projects and docs. From then on GitHub's latest release is the
  newest version, and Latest build stays a release of its own.

Each project's name ends in the date and short hash of the commit it was built from, so MobiFlight shows which
build is open.

Once per repository, in Settings: Pages, Source: GitHub Actions; and immutable releases off (Releases), as the
workflow replaces the files of Latest build. A fork builds and tests, but updates no Latest build and no Pages.

[panel]: https://github.com/saschagrunert/avionics-panel
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[pages]: https://saschagrunert.de/ifr1-mobiflight/
