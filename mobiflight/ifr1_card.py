"""The IFR-1's quick-reference card and cheat sheet of a profile (ifr1.py, README.md): one page of HTML each, to print
in landscape on A4 or Letter at 100 %, the card as a grid of the IFR-1's modes and controls (ifr1_grid.Grid), the
cheat sheet as the IFR-1 drawn with a box of words for each control (ifr1_sheet.py, from the same grid with words).
Both list why a control does nothing below. Both pages are self-contained and depend on the profile alone, so the
same tables make the same bytes.
"""
import html
import re

from mobiflight import card, ifr1, ifr1_sheet
from mobiflight.card import TURN
from mobiflight.ifr1_grid import Grid, hold_rules

NAME = "Octavi IFR-1"              # the device, as every page's title and heading name it (cards.index() too)
# mm: the page's width, which A4 (283 mm in its margins) and Letter (265 mm) in landscape both print at 100 %, and the
# cheat sheet's drawing's height at most, as A4 is the lower
PAGE_W, SHEET_H = 265, 172
STYLE = card.PAGE_STYLE + f"""@page {{ size: landscape; }}
body {{ width: {PAGE_W}mm; }}
header p {{ text-align: left; }}
body.card {{ line-height: 1; }}
h2 {{ font-size: 7.5pt; margin: 1mm 0 0.3mm; }}
th, td {{ text-align: left; vertical-align: top; padding: 0.15mm 0.8mm; border-bottom: 0.25mm solid var(--line);
  overflow-wrap: break-word; }}
thead th {{ font-weight: bold; border-bottom: 0.4mm solid var(--ink); }}
tbody th {{ font-weight: bold; }}
col.head {{ width: 16mm; }}
tr {{ break-inside: avoid; }}
i {{ color: var(--soft); }}
ol {{ columns: 2; column-gap: 4mm; margin: 1mm 0 0; padding-left: 3mm; color: var(--soft); }}
figure {{ margin: 0; }}
figure svg {{ display: block; width: 100%; height: auto; max-height: {SHEET_H}mm; }}
/* on screen: as wide as the window, the words half as large again, the drawing as high as the window; printed, on
   white */
@media screen {{
  body {{ width: auto; max-width: 420mm; padding: 0 1.5vw; font-size: 9pt; }}
  h1 {{ font-size: 16.5pt; }}
  h2 {{ font-size: 11.25pt; }}
  .version {{ font-size: 10.5pt; }}
  figure svg {{ max-height: 100vh; }}
}}
@media print {{ .paper {{ fill: #ffffff; }} }}
"""


_UNDERSCORE = re.compile(r"_(?![^<>]*>)")             # an underscore in a text, not in a tag


def breakable(rows):
    """Rows of the card with a line break allowed after each underscore of their text, as in AP_ALT_VAR_INC: an
    event's name is a word to the browser, too long for its cell"""
    return _UNDERSCORE.sub("_<wbr>", rows)


def page(ifr1_profile, version=None, words=False):
    """The IFR-1's card (words False) or cheat sheet (words True) of a profile, as a page of HTML, with the commit of
    the files in its title (version: as card.stamps()'s). The card is a grid of the modes and keys; the cheat sheet the
    IFR-1 drawn with a box of words for each control (ifr1_sheet.py). Both list why a control does nothing below."""
    if words:
        drawing, grid = ifr1_sheet.svg(ifr1_profile)
        body = f'<figure>\n{drawing}</figure>\n'
    else:
        grid = Grid(ifr1_profile)
        modes, keys = breakable(grid.modes()), breakable(grid.keys())
        body = f"""<h2>Modes</h2>
<table>
<colgroup><col class="head"><col><col><col><col></colgroup>
<thead><tr><th>Mode</th><th>Outer ring {TURN}</th><th>Inner ring {TURN}</th><th>Knob push</th><th>⇆</th></tr></thead>
<tbody>
{modes}
</tbody>
</table>
<h2>Keys</h2>
<table>
<colgroup><col class="head"><col><col><col></colgroup>
<thead><tr><th>Key</th><th>FMS1</th><th>FMS2</th><th>Every other mode</th></tr></thead>
<tbody>
{keys}
</tbody>
</table>
"""
    footer = grid.footer()
    what = "cheat sheet" if words else "card"
    name = html.escape(ifr1_profile.NAME)
    stamp, title_stamp = card.stamps(version)
    intro = ("What each control of the IFR-1 does with the MobiFlight profile "
             if words else "What each control of the IFR-1 sets with the MobiFlight profile ")
    intro += ifr1.filename(ifr1_profile.KEY)      # the cheat sheet's drawing says the rest, the card here
    if not words:
        intro += (", as MobiFlight lists the events and variables. A ring lists clockwise / counter-clockwise where "
                  f"the events and variables they name differ. {hold_rules()}")
    else:
        intro += "."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME}: {name}, {what}{title_stamp}</title>
<style>
{STYLE}</style>
</head>
<body class="{'sheet' if words else 'card'}">
<header>
<h1>{NAME}: {name}{stamp}</h1>
<p>{html.escape(intro)}</p>
</header>
{body}{footer}</body>
</html>
"""
