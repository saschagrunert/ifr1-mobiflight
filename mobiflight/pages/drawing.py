"""The IFR-1's cheat sheet of a profile as a drawing (render.page(words=True)): the IFR-1 in the middle, to scale
from a photo of the device, and round it a box of plain words for each mode key, each key, the knob and ⇆, with a
leader line from the box to its control. The words are the cheat sheet's (Grid with words); this module
lays them out.

Where the boxes go: the knob, ⇆ and the left column of mode keys but COM1 (NAV1, FMS1, AP) on the left; COM1, COM2 and
NAV2 above; the four keys on the right (D→, MENU, CLR, ENT) with FMS2 and XPDR on the right; the six keys of the bottom
row below. Inside the device a line runs from its control to the edge in the gaps between the keys and round the knob
and the blue legends (ROUTES, in mm); outside it goes on straight to its box, the boxes of a side in the order their
lines leave the device, so no two lines cross. Sheet.boxes, Sheet.drawn and Sheet.leads keep what was drawn, for the
tests.
"""
import html
from html.parser import HTMLParser

from mobiflight import ifr1
from mobiflight.ifr1 import RIGHT_KEYS
from mobiflight.pages import common
from mobiflight.pages.grid import BOTTOM, NBSP, SHIFTS, TITLES, Grid, hold_rules, like_text, listed

# ---------------- the device, in mm from its top left corner (y down), measured on Octavi's top-down photo ----------
# (octavi.net/ifr-1) with its width taken as 110: the device is 112 x 74 mm, so the drawing is 2 % small throughout
BODY = (110.0, 73.2, 3.3)                         # width, height, corner radius
MODE_COLS = (54.75, 71.7)                         # the mode keys' columns, COM1's first
RIGHT_COL = 97.1                                  # D→, MENU, CLR, ENT
ROWS = (9.8, 21.7, 33.6, 45.5)                    # the rows of the mode keys and the keys on the right
KEY = (13.7, 7.1)                                 # a key's width and height
BOTTOM_COLS = (12.6, 29.5, 46.5, 63.4, 80.3, 97.2)
BOTTOM_ROW, BOTTOM_KEY = 62.2, (14.2, 5.6)
KNOB = (20.6, 17.5, 9.5, 7.3)                     # centre, outer ring's radius, inner ring's
SWAP = (21.1, 39.4, 13.5, 6.9)                    # ⇆: centre, width, height
LED = (63.3, 27.3, 1.7)
DIVIDER = (84.4, 6.6, 48.7)                       # the groove left of the keys on the right: x, from y, to y
GLOSS = ((0, 46.6), (37.5, 46.6), (45.5, 54.0), (110, 54.0))   # the glossy band's upper edge, left to right
MODE_GRID = (("COM1", "COM2"), ("NAV1", "NAV2"), ("FMS1", "FMS2"), ("AP", "XPDR"))
LEGENDS = {"DCT": "-D→"}                          # the keys on the right as the device prints them, but for their names


def _mode_key(mode):
    r = next(i for i, row in enumerate(MODE_GRID) if mode in row)
    return MODE_COLS[MODE_GRID[r].index(mode)], ROWS[r]


def _edges(cx, cy, w=KEY[0], h=KEY[1]):
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def routes():
    """{callout: (side, [(x, y) mm])}: each control's line inside the device, from its control to the device's edge,
    in the gaps between the keys, round the knob and ⇆ and clear of the blue legends"""
    w, h, _ = BODY
    out = {"KNOB": ("left", [(KNOB[0] - KNOB[2], KNOB[1]), (0, KNOB[1])]),
           "SWAP": ("left", [(SWAP[0] - SWAP[2] / 2, SWAP[1]), (0, SWAP[1])])}
    left = _edges(*_mode_key("NAV1"))[0]
    below_knob = (KNOB[1] + KNOB[2] + SWAP[1] - SWAP[3] / 2) / 2          # between the knob and ⇆
    out["NAV1"] = ("left", [(left, ROWS[1]), (left - 2.6, ROWS[1]), (left - 2.6, below_knob), (0, below_knob)])
    out["FMS1"] = ("left", [(left, ROWS[2]), (0, ROWS[2])])
    out["AP"] = ("left", [(left, ROWS[3]), (0, ROWS[3])])
    # above: up beside the blue legend, COM1's left of HDG, COM2's right of BARO, NAV2's right of its column
    out["COM1"] = ("top", [(left + 1.5, ROWS[0] - KEY[1] / 2), (left + 1.5, 0)])
    right = _edges(*_mode_key("COM2"))[2]
    out["COM2"] = ("top", [(right - 1.6, ROWS[0] - KEY[1] / 2), (right - 1.6, 0)])
    out["NAV2"] = ("top", [(right, ROWS[1]), (right + 2.9, ROWS[1]), (right + 2.9, 0)])
    # right: the keys straight out, FMS2 and XPDR down the gap left of the groove and out under CLR and ENT
    key_right = RIGHT_COL + KEY[0] / 2
    for key, y in zip(RIGHT_KEYS, ROWS, strict=True):
        out[key] = ("right", [(key_right, y), (w, y)])
    under_clr = (ROWS[2] + ROWS[3]) / 2
    out["FMS2"] = ("right", [(right, ROWS[2]), (right + 2.4, ROWS[2]), (right + 2.4, under_clr), (w, under_clr)])
    under_ent = (ROWS[3] + KEY[1] / 2 + GLOSS[-1][1]) / 2
    out["XPDR"] = ("right", [(right, ROWS[3]), (right + 3.9, ROWS[3]), (right + 3.9, under_ent), (w, under_ent)])
    # below: down from each key beside the white legend under it
    for (white, _), x in zip(BOTTOM, BOTTOM_COLS, strict=True):
        out[f"B_{white}"] = ("bottom", [(x - 5.6, BOTTOM_ROW + BOTTOM_KEY[1] / 2), (x - 5.6, h)])
    return out


ROUTES = routes()
# each side's boxes in the order their lines leave the device: down the left and right, along the top and bottom
SIDES = {side: sorted((c for c, (s, _) in ROUTES.items() if s == side), key=lambda c, a=axis: ROUTES[c][1][-1][a])
         for side, axis in (("left", 1), ("top", 0), ("right", 1), ("bottom", 0))}


# the drawing's line above the device, and the list's for a screen, where shifted names are blue alone
INTRO = ("Blue and underlined: the shifted mode (knob push) and, in FMS1 and FMS2, the bottom row's keys (the blue "
         "legends). A ring: clockwise / counter-clockwise where they differ.")
SCREEN_INTRO = INTRO.replace("Blue and underlined", "Blue")
NOTHING = " \"nothing\": the profile sends nothing for it, for the reason below."     # where a reason is below

# ---------------- the page, in SVG units (px), as wide as the page's body (render.SHEET_STYLE) ----------------
W = 1600
S = 5.2                              # px per mm on the device
FONT = "Arial, 'Liberation Sans', Helvetica, sans-serif"
# text on white 4.5:1 or more (WCAG, common.PALETTE); BLUE and MUTED apart in grey too, as printed in black and white
INK, MUTED, BLUE, AMBER = (common.PALETTE[name] for name in ("ink", "soft", "blue", "amber"))
LINE = "#357579"
LEGEND = "#9ccfff"                   # the device's blue legends, 4.5:1 or more on its glossy band and its body
TEXT_PX, TITLE_PX, LINE_H, PAD = 12.5, 13.5, 15, 6
BASELINE = 10                        # a box's first line's baseline under its padding
MARGIN, GAP, STUB = 16, 8, 14        # the page's margin, between boxes, a line's first piece outside the device
BAND = 26                            # between the device's lines' ends and the boxes above and below, and the side
                                     # boxes' bottom and the row below, where the bottom row's lines cross
CROSS = 20                           # the bottom row's lines cross the band this far over the row
SIDE_GAP = 24                        # between a side box and the device, beyond the lines' first pieces
ELBOW = 10                           # a line from a box above bends this far over its first piece
INSET = 12                           # a line meets its box this far from a corner, at least
TOP_BOX = 186                        # a box's width above the device
HEAD_Y, HEAD_PX = 18, 12             # the legend line's baseline and size
TITLE_BOTTOM = 30                    # the legend line ends here (the page's header has the title)
SLACK = 4                            # px a line keeps free in its box, for kerning and hinting width() leaves out
SUPER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
# the text of a run, by style (_Cell): its colour, and its weight or slant where not the line's; "tag" the words
# before a part of a cell ("tap:", "⇆ held:"), bold in the colour the page gives them
FILLS = {"title": INK, "blue": BLUE, "label": INK, "ink": INK, "tag": AMBER, "off": MUTED}
# a blue run underlined too: bold blue prints near the bold black labels in grey
ATTRS = {"label": ' font-weight="bold"', "blue": ' font-weight="bold" text-decoration="underline"',
         "tag": ' font-weight="bold"', "off": ' font-style="italic"'}
BOLD = ("title", "label", "blue", "tag")
# the box titles' tints, by the box: the knob's and ⇆'s amber, the bottom row's blue, the rest the page's tint
TINTS = {"KNOB": "amber-tint", "SWAP": "amber-tint", "B_": "blue-tint"}
# a character's rough advance in em (regular, bold), the wider of Arial's and DejaVu Sans's, by kind: the first
# group that has it, else a capital, a digit, beyond ASCII (as → and ⇆), or the rest (a small letter, mostly)
EMS = ((" \u00a0", 0.35, 0.35), ("ijl.,;:'|", 0.35, 0.4), ("frt()-/!", 0.43, 0.49), ("#&+<=>^~", 0.84, 0.88),
       ("mwMW%@", 1.0, 1.1))
CAPITAL, DIGIT, OTHER, REST = (0.79, 0.85), (0.64, 0.7), (1.0, 1.1), (0.635, 0.716)


def _em(ch, bold):
    """A character's rough advance in em (EMS)"""
    ems = next(((regular, heavy) for chars, regular, heavy in EMS if ch in chars), None) or (
        CAPITAL if ch.isupper() else DIGIT if ch.isdigit() else OTHER if not ch.isascii() else REST)
    return ems[bold]


def width(text, px, bold=False):
    """The rough width of a text at px in Arial or DejaVu Sans, whichever sets it wider (a browser without Arial and
    Liberation Sans takes DejaVu Sans, about a tenth wider), from the advances of both by kind of character"""
    return sum(_em(ch, bold) for ch in text) * px


def _clamp(value, lo, hi):
    return min(max(value, lo), hi)


VOID = ("br", "wbr", "img", "hr")                # tags without an end tag


class _Cell(HTMLParser):
    """A cell of grid.Grid (a little HTML) as runs of (text, style): "ink", "tag" (<i>), "off" (nothing, its
    reason's number a link)"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.runs, self.stack = [], ["ink"]

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        styles = {"span": "off", "sup": "sup", "i": "tag"}
        self.stack.append(styles.get(tag, self.stack[-1]))      # a link keeps the style round it

    def handle_endtag(self, tag):
        if tag not in VOID:
            self.stack.pop()

    def handle_data(self, data):
        style = self.stack[-1]
        if style == "sup":
            data, style = data.translate(SUPER), "off"
        self.runs.append((data, style))


def runs(cell):
    """A cell's runs of (text, style)"""
    parser = _Cell()
    parser.feed(cell)
    return parser.runs


def wrap(row_runs, room):
    """Runs in lines that fit room px wide, each line runs; a word keeps its style"""
    words = []
    for text, style in row_runs:
        parts = text.split(" ")
        for i, part in enumerate(parts):
            if i and words:
                words.append((" ", style))
            if part:
                words.append((part, style))
    lines, line, used = [], [], 0.0
    for word, style in words:
        w = width(word, TEXT_PX, style in BOLD)
        if word == " ":
            if line:
                line.append((word, style))
                used += w
            continue
        if line and used + w > room:
            while line and line[-1][0] == " ":
                space, its = line.pop()
                used -= width(space, TEXT_PX, its in BOLD)
            lines.append(line)
            line, used = [], 0.0
        line.append((word, style))
        used += w
    return [*lines, line] if line else lines


def boxes_of(ifr1_profile):
    """{callout: (title, [(label, cell HTML, label colour)])}, and the Grid that numbered the reasons: what each
    box says, from the cheat sheet's cells (Grid with words)"""
    grid = Grid(ifr1_profile, words=True)
    shifts = listed([f"{m} to {SHIFTS[m]}" for m in ifr1.SHIFTED])
    out: dict[str, tuple[str, list]] = {"KNOB": ("Knob", [
        ("", html.escape(f"Its rings and push do what each mode key's box says. The push shifts {shifts}, the blue "
                         "legends over their keys, and back"), INK)]),
        "SWAP": ("⇆", [("", f"What each mode key's box says. {html.escape(hold_rules())}", INK)])}

    def mode_rows(mode, colour):
        outer, inner = grid.rings(mode)
        rows = [("rings", outer, colour)] if outer == inner else [("outer", outer, colour), ("inner", inner, colour)]
        return [*rows, ("push", grid.push(mode), colour), ("⇆", grid.key(f"Button_{mode}_TOG"), colour)]

    for row in MODE_GRID:
        for mode in row:
            rows = mode_rows(mode, INK)
            if mode in ifr1.SHIFTED:
                rows.append((grid.title(f"{mode}^"), None, BLUE))
                rows += mode_rows(f"{mode}^", BLUE)
            out[mode] = (grid.title(mode), rows)
    for key in RIGHT_KEYS:
        out[key] = (TITLES.get(key, key), [("FMS1", grid.key(f"Button_FMS1_{key}"), INK),
                                                      ("FMS2", grid.key(f"Button_FMS2_{key}"), INK),
                                                      ("other modes", html.escape(like_text()), INK)])
    for white, blue in BOTTOM:
        out[f"B_{white}"] = (f"{white} / {blue}", [
            ("other modes", grid.key(f"Button_AP_{white}"), INK),
            (f"FMS1 {blue}", grid.key(f"Button_FMS1_{blue}"), BLUE),
            (f"FMS2 {blue}", grid.key(f"Button_FMS2_{blue}"), BLUE)])
    return out, grid


class Sheet:
    """The cheat sheet's drawing of a profile (svg()); boxes ({callout: (x, y, w, h)}), drawn ({callout: its lines})
    and leads ({callout: [(x, y)]}) keep what was drawn, for the tests"""

    def __init__(self, ifr1_profile):
        self.p = ifr1_profile
        self.texts, self.grid = boxes_of(ifr1_profile)
        self.out, self.boxes, self.drawn, self.leads = [], {}, {}, {}
        self.x0 = (W - BODY[0] * S) / 2
        self.y0 = 0.0

    def controls(self):
        """A reflowable version of the same boxes, for all screen widths and screen readers."""
        out = ['<div class="controls">', f'<p>{html.escape(SCREEN_INTRO)}</p>']
        for key, (title, rows) in self.texts.items():
            out.append(f'<section id="{key}"><h2>{common.spoken(title)}</h2>')
            for label, cell, colour in rows:
                label = common.spoken(label)
                if cell is None:
                    out.append(f'<h3 class="shift">{label}</h3>')
                else:
                    style = ' class="shift"' if colour == BLUE else ""
                    head = f"<b{style}>{label}</b> " if label else ""
                    out.append(f"<p>{head}{cell}</p>")
            out.append("</section>")
        return "\n".join([*out, "</div>"])

    def P(self, x, y):
        """A device point (mm, y down) on the page"""
        return self.x0 + x * S, self.y0 + y * S

    # ---------------- drawing ----------------
    def text(self, x, y, s, px=TEXT_PX, fill=INK, weight="normal", anchor="start"):
        self.out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{px}" font-weight="{weight}" fill="{fill}" '
                        f'text-anchor="{anchor}">{html.escape(s)}</text>')

    def lines(self, callout, room):
        """A box's lines, room px wide: [(runs, weight, size)]"""
        title, rows = self.texts[callout]
        out = [([(title, "title")], "bold", TITLE_PX)]
        for label, cell, colour in rows:
            if cell is None:                                   # a shifted mode's title
                out.append(([(label, "blue")], "bold", TITLE_PX))
                continue
            head = [(f"{label}:", "blue" if colour == BLUE else "label"), (" ", "ink")] if label else []
            for line in wrap(head + runs(cell), room - SLACK):
                out.append((line, "normal", TEXT_PX))
        return out

    def box(self, callout, x, top, w, lines):
        h = self.height(lines)
        self.boxes[callout], self.drawn[callout] = (x, top, w, h), lines
        self.out.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" fill="#ffffff" '
                        'stroke="#bdcfd5"/>')
        # A tinted title band leaves the original text baselines and line routes intact.
        tint = common.PALETTE[next((t for c, t in TINTS.items() if callout.startswith(c)), "tint")]
        self.out.append(f'<path d="M{x + 1:.1f},{top + 20:.1f} v-14 q0,-5 5,-5 h{w - 12:.1f} q5,0 5,5 v14 Z" '
                        f'fill="{tint}"/>')
        for i, (line, weight, px) in enumerate(lines):
            merged = []                                        # one span for each run of a style
            for text, style in line:
                if merged and merged[-1][1] == style:
                    merged[-1] = (merged[-1][0] + text, style)
                else:
                    merged.append((text, style))
            spans = "".join(f'<tspan fill="{FILLS[style]}"{ATTRS.get(style, "")}>{html.escape(text)}</tspan>'
                            for text, style in merged)
            self.out.append(f'<text x="{x + PAD:.1f}" y="{top + PAD + BASELINE + i * LINE_H:.1f}" font-size="{px}" '
                            f'font-weight="{weight}">{spans}</text>')
        return h

    @staticmethod
    def height(lines):
        """A box's height for its lines"""
        return len(lines) * LINE_H + 2 * PAD - 2

    def lead(self, callout, points):
        self.leads[callout] = points
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.out.append(f'<polyline points="{d}" fill="none" stroke="#ffffff" stroke-width="4" '
                        'stroke-linejoin="round" stroke-opacity="0.85"/>')
        self.out.append(f'<polyline points="{d}" fill="none" stroke="{LINE}" stroke-width="1.4" '
                        'stroke-linejoin="round"/>')
        x, y = points[-1]
        self.out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{LINE}"/>')

    def key(self, cx, cy, w, h, legend, size=13, fill="#f7fbff", lamp=False):
        x, y = self.P(cx - w / 2, cy - h / 2)
        self.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="7" '
                        'fill="url(#key)" stroke="#07111b" stroke-width="2"/>')
        if lamp:                                               # the bottom row's light bar
            lx, ly = self.P(cx - w * 0.355, cy - 0.55)
            self.out.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{w * 0.71 * S:.1f}" height="{1.1 * S:.1f}" '
                            'rx="2.3" fill="#d9dadc"/>')
        elif legend:
            self.text(*self.P(cx, cy + 1.6), legend, size, fill, "bold", "middle")

    def device(self):
        self.out.append('<defs>')
        for name, top, bottom in (("deck", "#2c4152", "#101f2e"), ("key", "#384e60", "#0b1722"),
                                  ("dial", "#485e71", "#172939")):
            self.out.append(f'<linearGradient id="{name}" x2="0" y2="1"><stop stop-color="{top}"/>'
                            f'<stop offset="1" stop-color="{bottom}"/></linearGradient>')
        self.out.append('</defs>')
        w, h, r = BODY
        x, y = self.P(0, 0)
        self.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="{r * S:.1f}" '
                        'fill="url(#deck)" stroke="#102435" stroke-width="3"/>')
        gloss = [*GLOSS, (w, h), (0, h)]
        d = " ".join(f"{px:.1f},{py:.1f}" for px, py in (self.P(*p) for p in gloss))
        self.out.append(f'<clipPath id="body"><rect x="{x:.1f}" y="{y:.1f}" width="{w * S:.1f}" '
                        f'height="{h * S:.1f}" rx="{r * S:.1f}"/></clipPath>')
        self.out.append(f'<polygon points="{d}" fill="#34485b" clip-path="url(#body)"/>')
        gx, gy0 = self.P(DIVIDER[0], DIVIDER[1])
        _, gy1 = self.P(DIVIDER[0], DIVIDER[2])
        self.out.append(f'<line x1="{gx:.1f}" y1="{gy0:.1f}" x2="{gx:.1f}" y2="{gy1:.1f}" stroke="#16171a" '
                        'stroke-width="8" stroke-linecap="round"/>')
        lx, ly = self.P(LED[0], LED[1])
        self.out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{LED[2] * S:.1f}" fill="#141518"/>')
        kx, ky = self.P(KNOB[0], KNOB[1])
        centre = f'cx="{kx:.1f}" cy="{ky:.1f}"'
        for radius in KNOB[2:]:
            self.out.append(f'<circle {centre} r="{radius * S:.1f}" fill="url(#dial)" stroke="#06121d" '
                            'stroke-width="3"/>')
            self.out.append(f'<circle {centre} r="{radius * S - 4:.1f}" fill="none" stroke="#859aab" '
                            'stroke-width="4" stroke-dasharray="1.6 3.4"/>')
        self.out.append(f'<circle {centre} r="{KNOB[3] * S - 9:.1f}" fill="url(#key)" stroke="#091824"/>')
        self.key(*SWAP, "")
        # ⇆'s legend as the device prints it: one arrow, both heads filled (a font's ↔ draws too small)
        cx, cy, half, head, tip, shaft = SWAP[0], SWAP[1] + 0.2, 3.3, 1.5, 1.05, 0.28
        arrow = [(cx - half, cy), (cx - half + head, cy - tip), (cx - half + head, cy - shaft),
                 (cx + half - head, cy - shaft), (cx + half - head, cy - tip), (cx + half, cy),
                 (cx + half - head, cy + tip), (cx + half - head, cy + shaft), (cx - half + head, cy + shaft),
                 (cx - half + head, cy + tip)]
        d = " ".join(f"{px:.1f},{py:.1f}" for px, py in (self.P(*p) for p in arrow))
        self.out.append(f'<polygon points="{d}" fill="#c9cbcf"/>')
        for mode in (m for row in MODE_GRID for m in row):
            cx, cy = _mode_key(mode)
            self.key(cx, cy, *KEY, mode)
            if mode in SHIFTS:
                self.text(*self.P(cx, cy - KEY[1] / 2 - 1.3), SHIFTS[mode], 10.5, LEGEND, "bold", "middle")
        for key, cy in zip(RIGHT_KEYS, ROWS, strict=True):
            self.key(RIGHT_COL, cy, *KEY, LEGENDS.get(key, key))
        for (white, blue), cx in zip(BOTTOM, BOTTOM_COLS, strict=True):
            self.key(cx, BOTTOM_ROW, *BOTTOM_KEY, "", lamp=True)
            self.text(*self.P(cx, BOTTOM_ROW - BOTTOM_KEY[1] / 2 - 1.3), blue, 10.5, LEGEND, "bold", "middle")
            self.text(*self.P(cx, BOTTOM_ROW + BOTTOM_KEY[1] / 2 + 4.6), white, 14, "#ffffff", "bold", "middle")

    # ---------------- layout ----------------
    @staticmethod
    def stack(tops, heights, lo, hi):
        """Tops as near the wanted ones as boxes of these heights allow, in order, GAP apart, within lo and hi"""
        out = []
        for top in tops:
            out.append(max(top, lo, out[-1] + heights[len(out) - 1] + GAP if out else lo))
        over = out[-1] + heights[-1] - hi if out else 0
        if over > 0:                                           # push back up from the bottom
            out[-1] -= over
            for i in range(len(out) - 2, -1, -1):
                out[i] = min(out[i], out[i + 1] - GAP - heights[i])
        return out

    def _top(self, lines, bottom):
        """The boxes above the device side by side, ending at bottom, each over its line where the others leave
        room"""
        calls = SIDES["top"]
        left = self.P(BODY[0] / 2, 0)[0] - (len(calls) * TOP_BOX + (len(calls) - 1) * GAP) / 2
        for i, callout in enumerate(calls):
            bx = left + i * (TOP_BOX + GAP)
            self.box(callout, bx, bottom - self.height(lines[callout]), TOP_BOX, lines[callout])
            points = [self.P(*p) for p in ROUTES[callout][1]]
            ex, ey = points[-1]
            ax = _clamp(ex, bx + INSET, bx + TOP_BOX - INSET)
            self.lead(callout, [(ax, bottom), (ax, ey - STUB - ELBOW), (ex, ey - STUB), *reversed(points)])

    def _sides(self, side_w, bottom_top):
        """The boxes left and right of the device, stacked from the top of the page to BAND over the row below,
        each as near its line's height"""
        for side in ("left", "right"):
            calls = SIDES[side]
            lines = {c: self.lines(c, side_w - 2 * PAD) for c in calls}
            heights = [self.height(lines[c]) for c in calls]
            exits = [self.P(*ROUTES[c][1][-1])[1] for c in calls]
            tops = self.stack([e - h / 2 for e, h in zip(exits, heights, strict=True)], heights, TITLE_BOTTOM,
                              bottom_top - BAND)
            bx = MARGIN if side == "left" else W - MARGIN - side_w
            for callout, top, h in zip(calls, tops, heights, strict=True):
                self.box(callout, bx, top, side_w, lines[callout])
                points = [self.P(*p) for p in ROUTES[callout][1]]
                ex, ey = points[-1]
                sign = -1 if side == "left" else 1
                edge = bx + side_w if side == "left" else bx
                self.lead(callout, [(edge, _clamp(ey, top + INSET, top + h - INSET)), (ex + sign * STUB, ey),
                                    *reversed(points)])

    def _bottom(self, lines, top, box_w):
        """The row of boxes below, across the page: each line straight down from its key into the band under the
        side boxes and across it to its box, so that it passes no other box"""
        for i, callout in enumerate(SIDES["bottom"]):
            bx = MARGIN + i * (box_w + GAP)
            self.box(callout, bx, top, box_w, lines[callout])
            points = [self.P(*p) for p in ROUTES[callout][1]]
            ex = points[-1][0]
            ax = _clamp(ex, bx + INSET, bx + box_w - INSET)
            self.lead(callout, [(ax, top), (ex, top - CROSS), *reversed(points)])

    def svg(self):
        side_w = self.x0 - MARGIN - 2 * STUB - SIDE_GAP
        top_lines = {c: self.lines(c, TOP_BOX - 2 * PAD) for c in SIDES["top"]}
        top_h = max(self.height(lines) for lines in top_lines.values())
        self.y0 = TITLE_BOTTOM + top_h + 2 * STUB + BAND
        bottom_w = (W - 2 * MARGIN - (len(SIDES["bottom"]) - 1) * GAP) / len(SIDES["bottom"])
        bottom_lines = {c: self.lines(c, bottom_w - 2 * PAD) for c in SIDES["bottom"]}
        bottom_top = self.y0 + BODY[1] * S + 2 * STUB + BAND
        self.device()
        self._top(top_lines, TITLE_BOTTOM + top_h)
        self._sides(side_w, bottom_top)
        self._bottom(bottom_lines, bottom_top, bottom_w)
        height = bottom_top + max(self.height(lines) for lines in bottom_lines.values()) + MARGIN
        intro = INTRO + (NOTHING if self.grid.reasons else "")
        if width(intro, HEAD_PX) > W - 2 * MARGIN:
            raise ValueError(f"the drawing's line above the device is wider than the page: {intro!r}")
        head = [(f'<text x="{W / 2:.1f}" y="{HEAD_Y}" font-size="{HEAD_PX}" fill="{MUTED}" text-anchor="middle">'
                 f'{html.escape(intro)}</text>')]
        body = "\n".join(head + self.out)
        label = html.escape(f"The Octavi IFR-1 with what each control does in the profile {self.p.NAME}", quote=True)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height:.0f}" font-family="{FONT}" '
                f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
                f'<rect class="paper" width="{W}" height="{height:.0f}" fill="#f5f9fa"/>\n{body}\n</svg>\n')


def plain(ifr1_profile):
    """{callout: [row as plain text]}: what each box says, its title first, a row "label: text", a no-break space as
    a space (for the tests)"""
    texts, _ = boxes_of(ifr1_profile)
    out = {}
    for callout, (title, rows) in texts.items():
        out[callout] = [title] + [(label if cell is None else
                                   (f"{label}: " if label else "") + "".join(t for t, _ in runs(cell)))
                                  .replace(NBSP, " ") for label, cell, _ in rows]
    return out


def svg(ifr1_profile):
    """The drawing of a profile's cheat sheet, and the Grid that numbered its reasons (for the notes under it)"""
    sheet = Sheet(ifr1_profile)
    return sheet.svg(), sheet.grid
