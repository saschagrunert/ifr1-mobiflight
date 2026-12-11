"""py -m mobiflight --ifr1 g1000 [--vfr 1200]   (python3 -m mobiflight ... on Linux and macOS)
py -m mobiflight --cards ifr1-cards.zip [--vfr 1200]
py -m mobiflight --list

Writes the MobiFlight project of a profile for the Octavi IFR-1 (ifr1.py), which MobiFlight binds to the one IFR-1
connected; or a zip with the quick-reference card and cheat sheet of each profile (ifr1_card.py) and their index
(cards.py). The project's name ends in the commit of the files, in a release's files (profile.VERSION), or in what
--stamp gives; --serial names one IFR-1's own serial in place of the one MobiFlight binds to any. --list lists the
profiles."""
import argparse
import os
import sys
import zipfile

from mobiflight import cards, ifr1, profile
from mobiflight.families import FAMILIES, parts

STAMP = (2024, 1, 1, 0, 0, 0)    # the zip's entries' time, so the same profiles make the same zip


def entry(name):
    """A zip entry of this name, with the time, mode (rw-r--r--, not the 600 of no mode) and compression of every zip
    the generator writes, made on Unix whatever the system, so unzip reads the mode; its entries' names, times and
    modes are the same anywhere, the compressed bytes those of the zlib Python was built with"""
    info = zipfile.ZipInfo(name, STAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


replacing = profile.replacing         # the CLI's every file goes through it


def unmapped(reasons):
    """reason -> the buttons that send nothing for it, in their order, of {button: reason}"""
    out = {}
    for button, reason in reasons.items():
        out.setdefault(reason, []).append(button)
    return out


def listing():
    """The profiles, on the line of the option that takes them"""
    return f"--ifr1: {' '.join(sorted(FAMILIES))}"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mobiflight", description=__doc__.split("\n\n")[1], allow_abbrev=False)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--ifr1", choices=sorted(FAMILIES), help="write the project of a profile for the Octavi IFR-1")
    what.add_argument("--cards", metavar="OUT.zip",
                      help="a zip with the quick-reference card and the cheat sheet of every profile")
    what.add_argument("--list", action="store_true", help="list the profiles, and write nothing")
    parser.add_argument("--vfr", metavar="CODE",
                        help=f"the squawk a tap of the swap key sets in XPDR and MODE (default: {parts.VFR} as in "
                             "EASA's airspace; 1200 in the US), and with --cards the one the cheat sheets name")
    parser.add_argument("-o", "--output", metavar="OUT.mfproj", help=f"default: {ifr1.filename('PROFILE')}")
    parser.add_argument("--stamp", metavar="TEXT", default=profile.VERSION,
                        help="the text in brackets after the project's, the card's or the sheet's name, as the date "
                             f"and short hash of the commit (default: {profile.VERSION or 'none'}, from "
                             "mobiflight/version.py)")
    parser.add_argument("--serial", metavar="JS-GUID",
                        help="with --ifr1: the IFR-1's serial as MobiFlight shows it (default: "
                             f"{ifr1.SERIAL}, which MobiFlight binds to the one IFR-1 connected)")
    parser.add_argument("--tag", metavar="TAG",
                        help="with --cards: the release whose projects and docs the index links (default: the latest "
                             "build's and main's)")
    args = parser.parse_args(argv)
    def others(*own):                   # an option given (not its default) but these
        return any(value != parser.get_default(name) for name, value in vars(args).items() if name not in own)

    if args.list:
        if others("list"):
            parser.error("--list lists the profiles: it takes no other option")
        print(listing())
        return
    if args.cards is not None and others("cards", "stamp", "tag", "vfr"):
        parser.error("--cards takes no other option but --stamp, --tag and --vfr")
    if args.tag is not None and args.cards is None:
        parser.error("--tag is for --cards alone")
    for option, value in (("--cards", args.cards), ("--output", args.output)):
        if value == "":
            parser.error(f"{option} names no file")
        if value == "-":
            parser.error(f"{option} writes a file, not to standard output: name one")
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
    serial = ifr1.SERIAL
    if args.serial is not None:
        try:
            serial = profile.serial(args.serial)
        except ValueError as e:
            parser.error(f"--serial: {e}")
    target = args.cards or args.output or ifr1.filename(args.ifr1)
    try:
        if args.cards:
            from mobiflight import ifr1_card
            if args.vfr is not None:
                try:
                    parts.vfr(args.vfr)                     # the VFR code, checked once
                except ValueError as e:
                    parser.error(str(e))
            with replacing(args.cards, binary=True) as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
                for key in sorted(FAMILIES):
                    one_card, one_sheet = cards.files(key)
                    one = ifr1.build(key, args.vfr)
                    z.writestr(entry(one_card), ifr1_card.page(one, args.stamp))
                    z.writestr(entry(one_sheet), ifr1_card.page(one, args.stamp, words=True))
                z.writestr(entry("index.html"), cards.index(dict(sorted(FAMILIES.items())), args.stamp, args.tag,
                                                             args.vfr))
            print(f"wrote {args.cards}: {len(FAMILIES)} cards and cheat sheets, and their index", file=sys.stderr)
            return
        try:
            profile.tables(FAMILIES[args.ifr1], args.vfr)      # the VFR code, checked alone
        except ValueError as e:         # any other ValueError is a bug, with its traceback
            parser.error(str(e))
        one = ifr1.build(args.ifr1, args.vfr)
        with replacing(target) as f:
            f.write(profile.dumps(ifr1.project(one, args.stamp, serial)))
    except OSError as e:                # named by the file asked for, not the temporary one replacing() writes
        parser.exit(1, f"{parser.prog}: error: {e.strerror or e}: {target}\n")     # no usage: no option was wrong
    print(f"IFR-1 ({ifr1.NAME}, {serial}): {len(one.DEVICE)} buttons mapped", file=sys.stderr)
    for reason, buttons in unmapped({b.removeprefix("Button_"): r for b, r in one.UNMAPPED.items()}).items():
        print(f"  unmapped {', '.join(buttons)}: {reason}", file=sys.stderr)
    print(f"wrote {target}", file=sys.stderr)


if __name__ == "__main__":
    main()
