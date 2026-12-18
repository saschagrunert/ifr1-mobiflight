"""The command line; python3 -m mobiflight --help says what it takes (py -m mobiflight on Windows):

--ifr1 PROFILE [-o OUT.mfproj] [--vfr CODE] [--serial JS-GUID] [--stamp TEXT]: one profile's project
--cards OUT.zip [--vfr CODE] [--tag TAG] [--stamp TEXT]: the cards and cheat sheets of every profile, and their index
--all DIR [--tag TAG] [--stamp TEXT]: every profile's project, the cards zip and profiles.tsv, as a release has them
--list: the profiles, one "key<TAB>name" a line
"""
import argparse
import os
import sys
import zipfile

from mobiflight import families, files, ifr1, mfproj
from mobiflight.families import FAMILIES, shared
from mobiflight.pages import home, render

DESCRIPTION = """Write a MobiFlight project for the Octavi IFR-1, a zip with the quick-reference cards,
cheat sheets and their index, or every file of a release. A release includes the commit in the project name. Use
--stamp to set it yourself and --serial to bind the project to one IFR-1. Use --list to list the profiles."""

STAMP = (2024, 1, 1, 0, 0, 0)    # the zip's entries' time, so the same profiles make the same zip
CARDS = "avionics-panel-ifr1-cards.zip"      # the cards zip of a release (--all)
PROFILES_TSV = "profiles.tsv"                # every profile's key and name, a line each (--all)


def entry(name):
    """A zip entry of this name, with the time, mode (rw-r--r--, not the 600 of no mode) and compression of every zip
    the generator writes, made on Unix whatever the system, so unzip reads the mode; its entries' names, times and
    modes are the same anywhere, the compressed bytes those of the zlib Python was built with"""
    info = zipfile.ZipInfo(name, STAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def unmapped(reasons):
    """reason -> the buttons that send nothing for it, in their order, of {button: reason}"""
    out = {}
    for button, reason in reasons.items():
        out.setdefault(reason, []).append(button)
    return out


def listing():
    """The profiles, a line each: its key (as --ifr1 takes it), a tab and its name"""
    return "\n".join(f"{key}\t{FAMILIES[key].NAME}" for key in sorted(FAMILIES))


def parser():
    out = argparse.ArgumentParser(prog="mobiflight", description=DESCRIPTION, allow_abbrev=False)
    what = out.add_mutually_exclusive_group(required=True)
    what.add_argument("--ifr1", choices=sorted(FAMILIES), help="write the project of a profile for the Octavi IFR-1")
    what.add_argument("--cards", metavar="OUT.zip",
                      help="a zip with the quick-reference card and the cheat sheet of every profile")
    what.add_argument("--all", metavar="DIR",
                      help=f"every profile's project, {CARDS} and {PROFILES_TSV} (each profile's key and name), "
                           "written into DIR, as a release has them")
    what.add_argument("--list", action="store_true", help="list the profiles, and write nothing")
    out.add_argument("--vfr", metavar="CODE",
                     help=f"the squawk a tap of the swap key sets in XPDR and MODE (default: {shared.VFR} as in "
                          "EASA's airspace; 1200 in the US), and with --cards the one the cheat sheets name")
    out.add_argument("-o", "--output", metavar="OUT.mfproj", help=f"default: {ifr1.filename('PROFILE')}")
    out.add_argument("--stamp", metavar="TEXT", default=files.VERSION,
                     help="the text in brackets after the project's, the card's or the sheet's name, as the date "
                          f"and short hash of the commit (default: {files.VERSION or 'none'}, from "
                          "mobiflight/version.py; an empty one for none)")
    out.add_argument("--serial", metavar="JS-GUID",
                     help="with --ifr1: the IFR-1's serial as MobiFlight shows it (default: "
                          f"{ifr1.SERIAL}, which MobiFlight binds to the one IFR-1 connected)")
    out.add_argument("--tag", metavar="TAG",
                     help="with --cards and --all: the release whose projects and docs the index links (default: "
                          "the latest build's and main's)")
    return out


def check(parser, args):
    """parser.error() for options that do not go together or a value that is none: the serial checked and as
    MobiFlight writes it"""
    def others(*own):                   # an option given (not its default) but these
        return any(value != parser.get_default(name) for name, value in vars(args).items() if name not in own)

    if args.list and others("list"):
        parser.error("--list lists the profiles: it takes no other option")
    if args.cards is not None and others("cards", "stamp", "tag", "vfr"):
        parser.error("--cards takes no other option but --stamp, --tag and --vfr")
    if args.all is not None and others("all", "stamp", "tag"):
        parser.error("--all takes no other option but --stamp and --tag")
    if args.tag is not None and args.cards is None and args.all is None:
        parser.error("--tag is for --cards and --all alone")
    for option, value in (("--cards", args.cards), ("--output", args.output), ("--all", args.all)):
        if value == "":
            parser.error(f"{option} names no {'folder' if option == '--all' else 'file'}")
        if value == "-":
            where = "into a folder" if option == "--all" else "a file"
            parser.error(f"{option} writes {where}, not to standard output: name one")
    if args.tag == "":
        parser.error("--tag names no release")
    for option, value, suffix in (("--cards", args.cards, ".zip"), ("--output", args.output, ".mfproj")):
        if value and not value.lower().endswith(suffix):
            parser.error(f"{option} names a {suffix} file: {value}")
        if value and os.path.basename(value)[:-len(suffix)] == "":
            parser.error(f"{option} names no file, only its extension: {value}")
    for option, value in (("--stamp", args.stamp), ("--tag", args.tag)):
        if value is None:
            continue
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:      # a byte of the command line no encoding reads
            parser.error(f"{option} is no text")
        if not value.isprintable():
            parser.error(f"{option} has a character that does not print, as a newline")
    if args.tag is not None and any(c.isspace() for c in args.tag):
        parser.error(f"--tag names a git tag, which has no space: {args.tag!r}")
    if args.serial is None:
        return ifr1.SERIAL
    try:
        return mfproj.serial(args.serial)
    except ValueError as e:
        parser.error(f"--serial: {e}")


def write_cards(path, built, stamp, tag, vfr):
    """The cards zip of the built profiles ({key: ifr1.build()}, by their keys)"""
    with files.replacing(path, binary=True) as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for key, one in built.items():
            one_card, one_sheet = render.files(key)
            z.writestr(entry(one_card), render.page(one, stamp))
            z.writestr(entry(one_sheet), render.page(one, stamp, words=True))
        z.writestr(entry("index.html"), home.index({key: FAMILIES[key] for key in built}, stamp, tag, vfr))


def write_project(path, one, stamp, serial):
    with files.replacing(path) as f:
        f.write(mfproj.dumps(ifr1.project(one, stamp, serial)))


def write_all(folder, stamp, tag):
    """Every file of a release in folder: each profile's project, the cards zip and profiles.tsv"""
    built = {key: ifr1.build(key) for key in sorted(FAMILIES)}
    for key, one in built.items():
        write_project(os.path.join(folder, ifr1.filename(key)), one, stamp, ifr1.SERIAL)
    write_cards(os.path.join(folder, CARDS), built, stamp, tag, None)
    with files.replacing(os.path.join(folder, PROFILES_TSV)) as f:
        f.write(listing() + "\n")


def built(parse: argparse.ArgumentParser, keys, vfr):
    """{key: ifr1.build()} of these profiles; a VFR code that is none ends the run as a usage error (any other
    ValueError is a bug, with its traceback)"""
    try:
        return {key: ifr1.build(key, vfr) for key in keys}
    except families.VfrError as e:
        parse.error(str(e))


def writing(parse: argparse.ArgumentParser, target, write, *args):
    """write(*args), and an OSError the end of the run, named by the file it failed on (for --all one in the folder,
    target), else by target, never by the temporary file replacing() writes; no usage, as none was wrong. With --all
    the files written before the failure stay, each whole."""
    try:
        write(*args)
    except OSError as e:
        parse.exit(1, f"{parse.prog}: error: {e.strerror or e}: {e.filename or target}\n")


def report(one, serial, target):
    """What a project maps and why the rest sends nothing, on standard error"""
    print(f"IFR-1 ({ifr1.NAME}, {serial}): {len(one.DEVICE)} buttons mapped", file=sys.stderr)
    for reason, buttons in unmapped({b.removeprefix("Button_"): r for b, r in one.UNMAPPED.items()}).items():
        print(f"  unmapped {', '.join(buttons)}: {reason}", file=sys.stderr)
    print(f"wrote {target}", file=sys.stderr)


def main(argv=None):
    parse = parser()
    args = parse.parse_args(argv)
    serial = check(parse, args)
    if args.list:
        print(listing())
    elif args.all is not None:
        writing(parse, args.all, write_all, args.all, args.stamp, args.tag)
        print(f"wrote {len(FAMILIES)} projects, {CARDS} and {PROFILES_TSV} to {args.all}", file=sys.stderr)
    elif args.cards is not None:
        every = built(parse, sorted(FAMILIES), args.vfr)
        writing(parse, args.cards, write_cards, args.cards, every, args.stamp, args.tag, args.vfr)
        print(f"wrote {args.cards}: {len(FAMILIES)} cards and cheat sheets, and their index", file=sys.stderr)
    else:
        one = built(parse, [args.ifr1], args.vfr)[args.ifr1]
        target = args.output or ifr1.filename(args.ifr1)
        writing(parse, target, write_project, target, one, args.stamp, serial)
        report(one, serial, target)

if __name__ == "__main__":
    main()
