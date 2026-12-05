"""The IFR-1's quick-reference card and cheat sheet of a profile (ifr1.py, README.md): one page of HTML each,
to print on A4 in landscape, the card as a grid of the IFR-1's modes and controls (ifr1_grid.Grid), the cheat sheet as
the IFR-1 drawn with a box of words for each control (ifr1_sheet.py, from the same grid with words). Both list why a
control does nothing below. Both pages are self-contained and depend on the profile alone, so the same tables make the
same bytes.
"""
import html

from mobiflight import card, ifr1, ifr1_sheet
from mobiflight.card import TURN
from mobiflight.ifr1_grid import Grid, hold_rules

STYLE = card.PAGE_STYLE + """h2 { font-size: 7.5pt; margin: 1mm 0 0.3mm; }
th, td { text-align: left; vertical-align: top; padding: 0.25mm 0.8mm; border-bottom: 0.25mm solid var(--line);
  overflow-wrap: anywhere; }
thead th { font-weight: bold; border-bottom: 0.4mm solid var(--ink); }
tbody th { font-weight: bold; }
col.head { width: 16mm; }
tr { break-inside: avoid; }
i { color: var(--soft); }
ol { columns: 2; column-gap: 4mm; margin: 1mm 0 0; padding-left: 3mm; color: var(--soft); }
figure { margin: 0; }
figure svg { display: block; width: 100%; height: auto; max-height: 172mm; }
/* the cheat sheet on screen: as wide as the window, its drawing as high, its words half as large again; printed, A4 */
@media screen {
  body.sheet { width: auto; padding: 0 1.5vw; font-size: 9pt; }
  body.sheet h1 { font-size: 16.5pt; }
  body.sheet .version { font-size: 10.5pt; }
  body.sheet h2 { font-size: 11.25pt; }
  body.sheet figure svg { max-height: 100vh; }
}
"""


def page(ifr1_profile, version=None, words=False):
    """The IFR-1's card (words False) or cheat sheet (words True) of a profile, as a page of HTML, with the commit of
    the files in its title (version: as card.stamps()'s). The card is a grid of the modes and keys; the cheat sheet the
    IFR-1 drawn with a box of words for each control (ifr1_sheet.py). Both list why a control does nothing below."""
    if words:
        drawing, grid = ifr1_sheet.svg(ifr1_profile)
        body = f'<figure>\n{drawing}</figure>\n'
    else:
        grid = Grid(ifr1_profile)
        modes, keys = grid.modes(), grid.keys()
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
                  f"they differ. {hold_rules()}")
    else:
        intro += "."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Avionics Panel for the IFR-1: {name}, {what}{title_stamp}</title>
<style>
{STYLE}</style>
</head>
<body{' class="sheet"' if words else ''}>
<header>
<h1>IFR-1: {name}{stamp}</h1>
<p>{html.escape(intro)}</p>
</header>
{body}{footer}</body>
</html>
"""
