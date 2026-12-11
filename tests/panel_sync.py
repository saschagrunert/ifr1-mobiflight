"""The rules of tests/panel.txt, by which the copies here follow the Avionics Panel's files at one commit (the pin):
reads the file, compares a copy with the panel's file (tests/test_panel_sync.py checks them), and, run as a
script, writes the file again for a new pin or lists the copied files the panel changed since the pin
(docs/development.md#keeping-in-step-with-the-panel). Standard library only, so it runs without pytest:

    AVIONICS_PANEL=../avionics-panel python3 tests/panel_sync.py --pin REV       # write panel.txt for REV
    AVIONICS_PANEL=../avionics-panel python3 tests/panel_sync.py --changed REV   # what REV changed since the pin

--pin keeps the comments above the pin line and writes the rules without comments. Exit status: 0, done (or
nothing changed); 1, --changed found changed files; 2, an error (no panel checkout, a commit it lacks, a bad
panel.txt).
"""
import argparse
import ast
import hashlib
import os
import subprocess
import sys
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL_TXT = os.path.join(ROOT, "tests", "panel.txt")
MODES = ("same", "subset", "lines")
OPTIONS = {"same": (), "subset": ("allow",), "lines": ("extra", "panel-only")}


@dataclass
class Entry:
    """One copied file: its path here and in the panel, its rule, and the rule's hash or lists"""
    mode: str
    path: str
    panel: str
    sha256: str = ""
    options: dict = field(default_factory=dict)

    def lines(self):
        """the entry as panel.txt gives it"""
        head = [self.mode, self.path, *([self.panel] if self.panel != self.path else []),
                *([self.sha256] if self.mode == "same" else [])]
        return [" ".join(head), *(f"  {key} {value}" for key in OPTIONS[self.mode]
                                  for value in self.options.get(key, []))]


def read(path=PANEL_TXT):
    """(the pin, [Entry]) of panel.txt, and its comment lines before the pin"""
    pin, entries, header = None, [], []
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            where = f"{path}:{number}"
            if not line.strip() or line.lstrip().startswith("#"):
                if pin is None:
                    header.append(line.rstrip("\n"))
                continue
            if line[0].isspace():
                key, _, value = line.strip().partition(" ")
                if not entries or key not in OPTIONS[entries[-1].mode] or not value.strip():
                    raise ValueError(f"{where}: no {key} for the entry above")
                entries[-1].options.setdefault(key, []).append(value.strip())
                continue
            words = line.split()
            if words[0] == "pin" and len(words) == 2 and pin is None:
                pin = words[1]
            elif words[0] == "same" and len(words) in (3, 4):
                entries.append(Entry("same", words[1], words[2] if len(words) == 4 else words[1], words[-1]))
            elif words[0] in MODES and words[0] != "same" and len(words) in (2, 3):
                entries.append(Entry(words[0], words[1], words[-1]))
            else:
                raise ValueError(f"{where}: not a rule: {line.strip()}")
    if pin is None:
        raise ValueError(f"{path}: no pin")
    return pin, entries, header


def write(pin, entries, header, path=PANEL_TXT):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join([*header, f"pin {pin}", *(line for e in entries for line in e.lines())]) + "\n")


def sha256(data):
    """the hash of a file's bytes with git's line ends (a Windows checkout's CRLF made LF)"""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def local(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return f.read()


def has_commit(panel, rev):
    """whether the panel's checkout has the commit rev"""
    return subprocess.run(["git", "-C", panel, "cat-file", "-e", f"{rev}^{{commit}}"],
                          capture_output=True, check=False).returncode == 0


def panel_file(panel, rev, path):
    """a file of the panel's checkout at a commit"""
    return subprocess.run(["git", "-C", panel, "show", f"{rev}:{path}"], capture_output=True, check=True).stdout


# ---------------- subset: the top-level definitions ----------------
def _docstring(node):
    return (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str))


def _name(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return node.name
    if isinstance(node, ast.Assign):
        return ", ".join(ast.unparse(t) for t in node.targets)
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        return ast.unparse(node.target)
    return ast.unparse(node).splitlines()[0]


def definitions(source):
    """{name: [dump]} of a module's top-level statements, without docstrings (a function's or class's, nested ones
    too) and imports, which follow from what the definitions use"""
    out = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) or _docstring(node):
            continue
        for inner in ast.walk(node):
            body = getattr(inner, "body", None)
            if (isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body
                    and _docstring(body[0])):
                inner.body = body[1:] or [ast.Pass()]
        out.setdefault(_name(node), []).append(ast.dump(node))
    return out


def differing(here, panel):
    """the names of the definitions here that are not the panel's, in their order here"""
    mine, theirs = definitions(here), definitions(panel)
    return [name for name in mine if theirs.get(name) != mine[name]]


# ---------------- lines: the lists of events and variables ----------------
def listed(text):
    """a list's lines, without comments and blank lines"""
    return [s for s in (line.strip() for line in text.decode("utf-8").splitlines()) if s and not s.startswith("#")]


def unlike(here, panel):
    """(the lines only here, the lines only the panel's), each in its file's order"""
    mine, theirs = listed(here), listed(panel)
    return [s for s in mine if s not in set(theirs)], [s for s in theirs if s not in set(mine)]


def problems(entry, here, panel):
    """what keeps a copy (bytes here) from its rule against the panel's file (bytes): [] where it keeps it"""
    if entry.mode == "same":
        return [] if sha256(panel) == entry.sha256 else [f"the panel's file does not hash to {entry.sha256}"]
    if entry.mode == "subset":
        allow, diff = entry.options.get("allow", []), differing(here, panel)
        mine = definitions(here)
        return ([f"{n}: not the panel's (carry it over, or allow it)" for n in diff if n not in allow]
                + [f"{n}: allowed, but the panel's (drop it from allow)" for n in allow if n in mine and n not in diff]
                + [f"{n}: allowed, but not here" for n in allow if n not in mine])
    extra, panel_only = unlike(here, panel)
    out = []
    for key, found in (("extra", extra), ("panel-only", panel_only)):
        listed = entry.options.get(key, [])
        out += [f"{s}: {key}, not listed as such" for s in found if s not in listed]
        out += [f"{s}: listed as {key}, but it is not" for s in listed if s not in found]
    return out


# ---------------- the script ----------------
def repin(panel, rev):
    """panel.txt for the panel's commit rev: each copy's hash, allowed names and extra lines as they are there"""
    pin = subprocess.run(["git", "-C", panel, "rev-parse", "--verify", f"{rev}^{{commit}}"],
                         capture_output=True, check=True, text=True).stdout.strip()
    _, old, header = read()
    for entry in old:
        theirs, mine = panel_file(panel, pin, entry.panel), local(entry.path)
        if entry.mode == "same":
            entry.sha256 = sha256(theirs)
            if sha256(mine) != entry.sha256:
                print(f"{entry.path}: not the panel's file at {pin[:12]} (the test fails until they agree)")
        elif entry.mode == "subset":
            entry.options = {"allow": differing(mine, theirs)}
        else:
            extra, panel_only = unlike(mine, theirs)
            entry.options = {"extra": extra, "panel-only": panel_only}
    write(pin, old, header)
    print(f"{os.path.relpath(PANEL_TXT)}: pinned to {pin}; review its diff")


def changed(panel, rev):
    """the copied panel files rev changed since the pin"""
    pin, copies, _ = read()
    for commit in (pin, rev):
        if not has_commit(panel, commit):
            raise ValueError(f"{panel}: no commit {commit} (not a checkout of the panel, or one without it)")
    paths = sorted({e.panel for e in copies})
    out = subprocess.run(["git", "-C", panel, "diff", "--name-only", "--no-renames", pin, rev, "--", *paths],
                         capture_output=True, check=True, text=True).stdout.split()
    for path in out:
        print(f"{path}: changed in the panel since {pin[:12]}")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--pin", metavar="REV", help="write tests/panel.txt for the panel's commit REV")
    what.add_argument("--changed", metavar="REV", help="list the copied files REV changed since the pin; fail if any")
    args = parser.parse_args(argv)
    panel = os.environ.get("AVIONICS_PANEL")
    if not panel:
        parser.error("AVIONICS_PANEL names no checkout of the panel")
    try:
        if args.pin:
            repin(panel, args.pin)
            return 0
        return 1 if changed(panel, args.changed) else 0
    except subprocess.CalledProcessError as e:
        why = e.stderr.decode() if isinstance(e.stderr, bytes) else e.stderr or ""
        print(f"{' '.join(e.cmd)}: {why.strip() or e}", file=sys.stderr)
    except (OSError, ValueError) as e:
        print(e, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
