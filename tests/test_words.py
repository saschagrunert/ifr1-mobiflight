"""The cheat sheet's words (mobiflight/pages/wording.py, grid.words_of()) beside what the controls send: the unit the
words name is the one the code works, and what each control sends with its words is as last reviewed in words.txt.

After a change of a code or of its words, read the rows the test names, then write the file anew, from the
repository's folder:

    python3 -m tests.test_words
"""
import itertools
import os
import re
from collections import Counter

from mobiflight import families, ifr1, pages
from mobiflight.ifr1 import hardware
from tests.common import PROFILES, ROOT
from tests.rpn import NUMBER, TOKEN, sets

REVIEWED = os.path.join(ROOT, "tests", "words.txt")
HEADER = """\
# What each control of the IFR-1 sends in each profile, and its words on the cheat sheet, as last reviewed; written by
# python3 -m tests.test_words (tests/test_words.py). A row: the control and its use (mobiflight/ifr1/layout.py, uses()),
# the profiles, the events and variables it sets, each with the number before it and how often it stands in the code,
# and the words. The keys on the right in the modes other than FMS1 and FMS2 repeat those and are left out.
"""
# the units the words name, in groups of the same kind, each with what a code that works it sets (sent()): TDS's GTN
# is told by the number before its event (its manual: 0 and 16 the GTN 750 as unit 1 and 2, 8 and 24 the GTN 650, 2
# and 4 more as a key goes down and up)
UNITS = (
    {"PFD": r"H:AS1000_PFD_.+", "MFD": r"H:AS1000_MFD_.+"},
    {"COM 1": r"(\d+ )?K:COM1?_.+", "COM 2": r"(\d+ )?K:COM2_.+"},
    {"NAV 1": r"(\d+ )?K:(RADIO_)?(NAV|VOR)1_.+|1 K:AP_NAV_SELECT_SET",
     "NAV 2": r"(\d+ )?K:(RADIO_)?(NAV|VOR)2_.+|2 K:AP_NAV_SELECT_SET"},
    {"GTN 750": r"H:GTN750_.+|(0|2|4|16|18|20) K:GPS_.+", "GTN 650": r"H:GTN650_.+|(8|10|12|24|26|28) K:GPS_.+"},
    {"GNS 530": r"H:AS530_.+", "GNS 430": r"H:AS430_.+"},
)


def sent(entry):
    """What an entry sets, as "100 K:AP_ALT_VAR_INC" with the number before it, if any: {it: how often}, without the
    bookkeeping no pilot reads (families.label())"""
    tokens = TOKEN.findall(ifr1.tapped(entry))
    return Counter(f"{before} {sets(token)}" if NUMBER.fullmatch(before) else sets(token)
                   for before, token in itertools.pairwise(["", *tokens]) if sets(token) and families.label(token))


def controls(key):
    """(button, use, what it sends, its words) of every use that sends something in a profile"""
    grid = pages.grid.Grid(PROFILES[key], words=True)
    for button, used in PROFILES[key].USES.items():
        if button in hardware.SHIFT_BUTTONS or ifr1.like(button):
            continue
        for use, u in used.items():
            if u.entry is not None:
                yield button, use, sent(u.entry), grid.text(u, at_once=True).replace(pages.grid.NBSP, " ")


def rows():
    """The rows of words.txt: the controls in the device's order, the profiles that send and say the same in one"""
    found = {}
    for key in sorted(PROFILES):
        for button, use, codes, words in controls(key):
            codes = ", ".join(code if n == 1 else f"{code} ×{n}" for code, n in codes.items())
            found.setdefault((button, use), {}).setdefault((codes, words), []).append(key)
    return [" | ".join((f"{button.removeprefix('Button_')} {use}",
                        "all" if len(keys) == len(PROFILES) else " ".join(keys), codes, words))
            for button, use in sorted(found, key=lambda at: hardware.BUTTONS.index(at[0]))
            for (codes, words), keys in found[button, use].items()]


def test_what_each_control_sends_and_its_words_are_as_reviewed():
    # a changed code fails until its words are read again, and changed words until they are read beside the code
    with open(REVIEWED, encoding="utf-8") as f:
        reviewed = f.read()
    now = rows()
    was = reviewed.removeprefix(HEADER).splitlines()
    changed = [f"- {row}" for row in was if row not in now] + [f"+ {row}" for row in now if row not in was]
    assert not changed, "\n".join(["read these rows, then run python3 -m tests.test_words:", *changed])
    assert reviewed == HEADER + "".join(f"{row}\n" for row in now), "run python3 -m tests.test_words"


def test_the_words_name_the_unit_the_code_works():
    # wherever words name a unit of a group (PFD or MFD, COM 1 or COM 2, ...) and the code tells which it works, they
    # are the same; FMS1's and FMS2's titles likewise, beside what the outer ring sends
    checked = set()
    for key in PROFILES:
        grid = pages.grid.Grid(PROFILES[key], words=True)
        said = list(controls(key))
        said += [(button, "title", codes, grid.title(ifr1.mode(button))) for button, use, codes, _ in said
                 if button in ("Button_FMS1_OI", "Button_FMS2_OI") and use == "turn"]
        for (button, use, codes, words), group in itertools.product(said, UNITS):
            named = {unit for unit in group if re.search(rf"\b{unit}(?!\d)", words)}
            works = {unit for unit, code in group.items() if any(re.fullmatch(code, c) for c in codes)}
            if named and works:
                assert named == works, (key, button, use, words, sorted(codes))
                checked |= named
    assert checked == {unit for group in UNITS for unit in group}


if __name__ == "__main__":
    text = HEADER + "".join(f"{row}\n" for row in rows())      # before the file is opened, as this may fail
    with open(REVIEWED, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
