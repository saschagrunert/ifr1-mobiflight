"""python compare.py LINUX HERE: the files built in HERE (on Windows, build.yml) must be the ones the profiles job
built on Linux, in LINUX: the same projects, each to the byte, and a cards zip with the same files (Windows' Python
may compress them otherwise). Exits with a message where they are not."""
import pathlib
import sys
import zipfile

CARDS = "avionics-panel-ifr1-cards.zip"


def projects(folder: pathlib.Path) -> list[str]:
    return sorted(p.name for p in folder.glob("avionics-panel-ifr1-*.mfproj"))


def main(linux: pathlib.Path, here: pathlib.Path) -> None:
    names, built = projects(linux), projects(here)
    if not names or names != built:
        raise SystemExit(f"not the profiles built on Linux: {built} for {names}")
    differ = [n for n in names if (linux / n).read_bytes() != (here / n).read_bytes()]
    with zipfile.ZipFile(linux / CARDS) as a, zipfile.ZipFile(here / CARDS) as b:
        if a.namelist() != b.namelist():
            raise SystemExit(f"not the cards zip's files: {b.namelist()} for {a.namelist()}")
        differ += [n for n in a.namelist() if a.read(n) != b.read(n)]
        files = len(a.namelist())
    if differ:
        raise SystemExit(f"not as built on Linux: {differ}")
    print(f"{len(names)} projects and {files} files of the cards zip as on Linux")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
