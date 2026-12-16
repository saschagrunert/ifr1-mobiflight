"""The grid of an IFR-1 profile's controls, which its quick-reference card and cheat sheet print (ifr1_card.py,
ifr1_sheet.py): what each ring, push and key sends, as MobiFlight lists the item (profile.label()) or in a few words
(the panel's cheat sheet words, sheet_text.SHEETS, for the panel button it sends, words of its own for the rings the
IFR-1 turns otherwise than the panel, words_of(), and an Own code's name for code no panel button sends), "nothing"
and the number of its reason for a control that sends nothing; and the rules of ⇆ and of a held key both pages state.
"""
import html
import re

from mobiflight import card, ifr1, profile, sheet
from mobiflight.families import FAMILIES, parts
from mobiflight.sheet_text import SHEETS

NBSP = "\u00a0"
_UNIT = re.compile(r"(\d) (s|ft|kt|%)(?!\w)")


def listed(names):
    """Names in words, as a, b and c (one name alone)"""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" and {names[-1]}"


def unbroken(text):
    """Text with a no-break space between a number and its unit (5 s), so that no line breaks between them"""
    return _UNIT.sub(rf"\1{NBSP}\2", text)


def seconds(ms):
    """A delay in words, as 0.7 s, unbroken"""
    return f"{ms / 1000:g}{NBSP}s"


def hold_rules():
    """⇆ and a key with a hold, as both pages say it, from ifr1's modes and delays"""
    hold, talk = seconds(ifr1.HOLD_MS), seconds(ifr1.TALK_MS)
    return (f"⇆ in {listed(ifr1.MODIFIED)}, held while turning a ring (press ⇆ first, then turn): the ring does what "
            "follows \"⇆ held\", and ⇆ sends nothing; otherwise ⇆ sends its tap when let go, however long it was "
            f"held (in {listed(ifr1.QUICK)} only within {hold}). A key with a hold sends its tap when let go, and its "
            f"hold at once when held {hold}; ⇆ in COM1 and COM2 its hold when let go after {hold}, and its {talk} "
            "hold at once.")


# the device's legends: the blue one over each mode key with a shift, its shifted mode; the keys on the right as the
# guide names them (the device prints -D→); the bottom row's keys as (white legend, the key in the other modes; blue
# legend over it, the key in FMS1 and FMS2)
SHIFTS = {"COM1": "HDG", "COM2": "BARO", "NAV1": "CRS1", "NAV2": "CRS2", "XPDR": "MODE"}
TITLES = {"DCT": "D→"}
BOTTOM = tuple(zip(ifr1.AP_ROW, ifr1.FMS_KEYS[len(ifr1.RIGHT_KEYS):], strict=True))
# the modes as rows: (MobiFlight's name, title), the shifted ones by the legend over their mode key
MODES = (*((mode, mode) for mode in ifr1.MODES),
         *((f"{mode}^", f"{SHIFTS[mode]} ({mode} shifted)") for mode in ifr1.SHIFTED))
# the keys as rows: (title, FMS1's and FMS2's key, the bottom row's key in the other modes, None for a key on the right,
# which does there what it does in FMS1 or FMS2: like_text())
KEYS = (*((TITLES.get(key, key), key, None) for key in ifr1.RIGHT_KEYS),
        *((f"{white} / {blue}", blue, white) for white, blue in BOTTOM))
# the units of the navigators of both units, and of the Bonanza's tablet selections, by name (the navigators of one
# unit by their part's NAME)
UNIT_NAMES = {"navigator-g1000": {1: "MFD", 2: "PFD"}, "navigator-g3x": {1: "PFD", 2: "MFD"},
              "navigator-black-square-bonanza-unit1": {1: "primary: GNS 530, GTN 750 or KLN 90B"},
              "navigator-black-square-bonanza-unit2": {2: "secondary: GNS 430 or GTN 650"}}
# the panel's words for a key of both units that name unit 1's navigators, for unit 2 (FMS2 or FMS1)
UNIT2_WORDS = {"black-square-bonanza": {"CDI": "GNS 430 CDI: GPS or VLOC", "MENU": "MENU"}}
# the course of the IFR-1's CRS1, by the cockpit part
COURSE = {"g1000": "course of the CDI (PFD CRS knob)", "g3x": "course of the CDI", "bendix-king": "NAV 1 course"}
# the panel's words name its unit 1, which the IFR-1's boxes say by FMS1 and FMS2
_PANEL_UNIT = re.compile(r" \(unit \d\)|, unit \d(?=\))")
# an Own's name that says too little in a box of its own, by the profile: the EDM 800's holds (ifr1.bonanza_extra())
OWN_WORDS = {("black-square-bonanza", "long press"): "EDM 800 long press"}


def like_text():
    """Where the keys on the right do what in the modes other than FMS1 and FMS2 (ifr1.like()), in words"""
    unit2 = [title.split()[0] for mode, title in MODES if ifr1.like(f"Button_{mode}_DCT") == "Button_FMS2_DCT"]
    return f"as in FMS1, but in {listed(unit2)} as in FMS2"


def unit_name(family, unit):
    """What a unit of the profile is ("PFD", "GNS 430")"""
    for part in family.PARTS:
        if part in UNIT_NAMES and unit in UNIT_NAMES[part]:
            return UNIT_NAMES[part][unit]
    return next(p.NAME for p in family.PIECES if p.KIND == "navigator" and (unit,) == p.UNITS)


def _radio(device, kind):
    return {f"{kind}_MHZ_UP": f"{kind} {device} MHz", f"{kind}_KHZ_UP": f"{kind} {device} kHz",
            f"{kind}_SWAP": f"{kind} {device} flip-flop"}


def words_of(key):
    """{(device, panel button): words} for the IFR-1's rows of this profile: the panel's cheat sheet words of the
    control the button belongs to (sheet.CONTROLS), the rings the IFR-1 turns otherwise than the panel by its own
    words; a ring's own words under its _UP name stand for its _DN too"""
    texts = SHEETS[key]
    family = FAMILIES[key]
    course = COURSE[ifr1.part(family, "cockpit")]
    out = {}
    for control, buttons in sheet.CONTROLS.items():
        for button in buttons:
            out[1, button] = out[2, button] = texts.get(control)
    for button, text in UNIT2_WORDS.get(key, {}).items():
        out[2, button] = text
    for device in (1, 2):               # the panel's amber legend names its key, which the IFR-1's "hold:" says
        if out.get((device, "MAP")):
            out[device, "MAP"] = out[device, "MAP"].removeprefix("CLR held: ")
    out = {at: text and unbroken(_PANEL_UNIT.sub("", text)) for at, text in out.items()}
    if out.get((1, "VNV")) and "VNAV" not in out[1, "VNV"]:     # the panel's key is labelled VNV; the IFR-1 has none
        out[1, "VNV"] = f"VNV, {out[1, 'VNV']}"
    # the panel says the zoom's way once, for both units' RANGE knobs in one box; the IFR-1 has a box for each
    for device in (1, 2):
        way = re.search(r" \(clockwise[^)]*\)$", out.get((device, "RANGE_CW")) or "")
        for button in ("S_RANGE_CW", "S_RANGE_CCW"):
            if way and out.get((device, button)) and "clockwise" not in out[device, button]:
                out[device, button] += way.group(0)
    own = {
        **{(d, b): w for d in (1, 2) for kind in ("COM", "NAV") for b, w in _radio(d, kind).items()},
        (1, "HDG_1_UP"): "heading bug 1°",        # HDG_10 goes as ten of HDG_1 (ifr1.TENFOLD)
        (1, "CRS_10_UP"): f"{course} 10°", (1, "CRS_1_UP"): f"{course} 1°",
        (1, "ALT_100_UP"): f"selected altitude 100{NBSP}ft", (1, "ALT_1000_UP"): f"selected altitude 1000{NBSP}ft",
        (1, "PANEL_LT_UP"): texts["PANEL"], (1, "FLOOD_LT_UP"): texts["FLOOD"],
    }
    for (device, button), text in own.items():
        out[device, button] = text
        if button.endswith("_UP"):                           # the other way, in the same words
            out[device, button.removesuffix("_UP") + "_DN"] = text
    return out


def vfr_code(ifr1_profile):
    """The squawk the profile's VFR toggle sets, as four digits (parts.vfr(), whose code starts with it); None for a
    profile without one"""
    return next((f"{int(u.entry.split()[0]):04d}" for used in ifr1_profile.USES.values() for u in used.values()
                 if u.source == ifr1.Panel(1, "VFR") and parts.vfr_toggle(u.entry)), None)


class Grid(card.Reasons):
    """The grid of a profile's IFR-1 controls; knob(), key() and push() give a cell's text as HTML from the Uses of
    its buttons (a ring's one per way: ↻ then ↺), the reasons of what sends nothing numbered as they come"""

    def __init__(self, ifr1_profile, words=False):
        super().__init__()
        self.p = ifr1_profile
        self.words = words_of(ifr1_profile.KEY) if words else None
        code = vfr_code(ifr1_profile)
        if self.words and code not in (None, parts.VFR):         # the panel's words say the default code
            self.words = {at: text and text.replace(f"squawk {parts.VFR}", f"squawk {code}")
                          for at, text in self.words.items()}

    def own(self, source):
        """An Own's words"""
        return unbroken(OWN_WORDS.get((self.p.KEY, source.name), source.name))

    def say(self, use, at_once=False):
        """What one Use sends, as HTML: its words or its label, or nothing with its reason; at_once: as the IFR-1
        sends it on one event (ifr1.tapped()), a key's press and release together"""
        if use.entry is None:
            return self.nothing(use.reason) if use.reason else None
        repeats = isinstance(use.source, ifr1.Times)                       # a step sent so many times at once
        times = f"{NBSP}×{use.source.count}" if repeats else ""
        if self.words is not None:
            if isinstance(use.source, ifr1.Own):
                return html.escape(self.own(use.source))
            if isinstance(use.source, ifr1.Plus):                 # the panel's words, then the IFR-1's own
                device, button = use.source.panel
                sent = button in FAMILIES[self.p.KEY].DEVICE[device]  # the panel's words only where it sends
                panel = self.words[device, button] if sent else None
                return html.escape("; ".join(filter(None, (panel, self.own(use.source.own)))))
            source = use.source.panel if repeats else use.source
            if isinstance(source, ifr1.Own):                 # the IFR-1's own, so many times (the autopilot's rings)
                return html.escape(self.own(source) + times)
            text = self.words[source.device, source.button]
            assert text, (self.p.KEY, source)          # a mapped control has words (tests/test_ifr1.py)
            return html.escape(text + times)
        if at_once:
            return html.escape(profile.label(ifr1.tapped(use.entry)) + times)
        return html.escape(card.describe(use.entry) + times)

    def ways(self, used, use, mapped=False):
        """The texts of one use of a pair of buttons (↻, ↺) joined, one text where both say the same; None where
        neither has the use (mapped: neither sends anything for it)"""
        texts = [self.say(u[use], at_once=True) if use in u and (u[use].entry or not mapped) else None for u in used]
        if not any(texts):
            return None
        if len(set(texts)) == 1:
            return texts[0]
        return " / ".join(t or "nothing" for t in texts)

    def knob(self, buttons):
        """A ring's cell: its turn, and with ⇆ held what it sends instead"""
        used = [self.p.USES[b] for b in buttons]
        if all(b in self.p.UNMAPPED for b in buttons) and len({self.p.UNMAPPED[b] for b in buttons}) == 1:
            return self.nothing(self.p.UNMAPPED[buttons[0]])
        parts = [self.ways(used, "turn") or "nothing"]
        if (held := self.ways(used, "held", mapped=ifr1.mode(buttons[0]) != "XPDR")) is not None:
            parts.append(f"<i>⇆ held:</i> {held}")
            if ifr1.mode(buttons[0]) in ifr1.SWAPPED and buttons[0].endswith("_OI"):   # said once
                autopilot = self.p.AUTOPILOT
                parts.append(f"<i>{html.escape(unbroken(ifr1.window_text(autopilot)))}</i>")
        return "; ".join(parts)

    def key(self, button):
        """A key's cell: its press, or its tap and its hold"""
        if button in self.p.UNMAPPED:
            return self.nothing(self.p.UNMAPPED[button])
        used = self.p.USES[button]
        if "tap" in used:                                    # ⇆ as a modifier: a tap alone (its VS hold)
            tap = self.say(used["tap"], at_once=True)
            return f"<i>tap:</i> {tap}" if tap else '<span class="off">only held while turning a ring</span>'
        key, hold, longer = used.get("key"), used.get("hold"), used.get("long_hold")

        def sends(u):                                        # a hold that does more than the tap
            return u is not None and u.entry is not None and (key is None or u.entry != key.entry)
        if longer is not None and not sends(hold):           # the longer hold in its place (ifr1.holds())
            hold, longer = longer, None
        bezel = used.get("bezel")
        if bezel is not None and bezel.entry is None:
            bezel = None
        if not sends(hold) and bezel is None:
            return self.say(key)
        tap = self.say(key, at_once=True) if key is not None and key.entry is not None else None
        parts = [f"<i>tap:</i> {tap}" if tap else None,
                 f"<i>hold:</i> {self.say(hold, at_once=True)}" if sends(hold) else None]
        if sends(longer):
            parts.append(f"<i>hold {seconds(ifr1.TALK_MS)}:</i> {self.say(longer, at_once=True)}")
        if bezel is not None:                                # a GTN key as long as the key is held
            parts.append(f"<i>as long as held:</i> {self.say(bezel, at_once=True)}")
        return "; ".join(p for p in parts if p)

    def push(self, mode):
        """The knob push: CRSR, or MobiFlight's shift in a mode that has one"""
        if mode.rstrip("^") in ifr1.SHIFTED:
            return "shift: back to " + mode.rstrip("^") if mode.endswith("^") else "shift: " + dict(MODES)[mode + "^"]
        return self.key(f"Button_{mode}_CRSR")

    def title(self, mode):
        """A mode's title: its name, FMS1's and FMS2's with their unit, a shifted mode's by its legend"""
        if mode in ("FMS1", "FMS2"):
            return f"{mode}: {unit_name(FAMILIES[self.p.KEY], self.p.UNITS[int(mode[-1]) - 1])}"
        return dict(MODES)[mode]

    def rings(self, mode):
        """A mode's outer and inner ring's cells"""
        return (self.knob([f"Button_{mode}_OI", f"Button_{mode}_OD"]),
                self.knob([f"Button_{mode}_II", f"Button_{mode}_ID"]))

    @staticmethod
    def cell(label, text, span=1):
        """Keep a visible column label when each row stacks on a narrow screen."""
        rows = f' rowspan="{span}"' if span > 1 else ""
        return f'<td{rows} data-label="{label}"><span>{text}</span></td>'

    def modes(self):
        """The modes' rows, as HTML"""
        rows = []
        for mode, _ in MODES:
            cells = [*self.rings(mode), self.push(mode), self.key(f"Button_{mode}_TOG")]
            labels = (f"Outer {card.TURN}", f"Inner {card.TURN}", "Knob push", "⇆")
            values = "".join(self.cell(k, v) for k, v in zip(labels, cells, strict=True))
            rows.append(f"<tr><th>{html.escape(self.title(mode))}</th>{values}</tr>")
        return "\n".join(rows)

    def keys(self):
        """The keys' rows, as HTML: in FMS1, in FMS2, and in every other mode, the keys on the right there in one cell
        down their rows (like_text())"""
        rows, right = [], [i for i, (*_, other) in enumerate(KEYS) if other is None]
        assert right == list(range(right[0], right[0] + len(right)))        # rows together, for one cell down them
        for i, (title, fms, other) in enumerate(KEYS):
            cells = [self.cell(mode, self.key(f"Button_{mode}_{fms}")) for mode in ifr1.FMS_MODES]
            if other:
                cells.append(self.cell("Other modes", self.key(f"Button_AP_{other}")))
            elif i == right[0]:
                cells.append(self.cell("Other modes (all four keys)", html.escape(like_text()), len(right)))
            rows.append(f"<tr><th>{html.escape(title)}</th>" + "".join(cells) + "</tr>")
        return "\n".join(rows)
