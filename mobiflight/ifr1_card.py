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
STYLE = card.PAGE_STYLE + f"""
body {{ width: {PAGE_W}mm; }}
@media print {{ figure svg {{ max-height: {SHEET_H}mm; }} }}
""" + """
body.card { line-height: 1; }
h2 { font-size: 7.5pt; margin: 1mm 0 0.3mm; color: var(--teal); }
th, td { text-align: left; vertical-align: top; padding: 0.15mm 0.8mm; border-bottom: 0.25mm solid var(--line);
  overflow-wrap: anywhere; }
thead th { border-bottom: 0.4mm solid var(--ink); background: #e3ebf1; }
tbody th { color: var(--teal); background: var(--tint); }
tbody tr:nth-child(even) td { background: #f3f7fa; }
col.head { width: 16mm; }
tr { break-inside: avoid; }
i { color: #854706; }
ol { columns: 2; column-gap: 4mm; margin: 1mm 0 0; padding-left: 3mm; color: var(--soft); }
figure { margin: 0; }
figure svg { display: block; width: 100%; height: auto; }
@media print {
  .paper { fill: #fff; }
  nav, .controls { display: none; }
  aside { margin-top: 1mm; color: var(--soft); }
}
@media screen {
  html { background: #eaf0f3; }
  body, body.card { width: auto; max-width: 1640px; padding: 16px clamp(12px, 2vw, 32px) 32px;
    font: 14px/1.42 Arial, sans-serif; overflow-wrap: anywhere; }
  nav { display: flex; align-items: center; gap: 1.25em; font-weight: bold; font-size: 13px; }
  nav a { color: var(--teal); padding: 8px 0; text-underline-offset: 3px; }
  nav a:hover { color: var(--blue); }
  nav strong { margin-right: auto; letter-spacing: 0.12em; text-transform: uppercase; }
  nav strong::before { content: ""; display: inline-block; vertical-align: -1px; margin: 0 12px 0 3px;
    width: 5px; height: 12px; background: var(--teal); box-shadow: 7px 0 #e99527; transform: skew(-22deg); }
  header { display: block; background: var(--ink); padding: 16px 22px; border: 0; border-radius: 10px 10px 0 0;
    margin: 6px 0 0; color: white; }
  h1 { font-size: clamp(20px, 2vw, 30px); white-space: normal; line-height: 1.2; }
  .version { display: inline-block; font: 12px/1.6 monospace; color: #b6e4dd; }
  header p { margin-top: 6px; color: #d7e5ec; max-width: 108ch; }
  nav.jump { justify-content: space-evenly; background: white; border-radius: 0 0 8px 8px; }
  nav.jump a { padding: 11px 0; }
  aside { background: white; margin-top: 16px; padding: 14px 18px; border-left: 4px solid #e99527; }
  :target { scroll-margin-top: 12px; }
  section:target, aside:target { outline: 2px solid var(--teal); }
  figure, table { background: white; box-shadow: 0 4px 12px #1633480c; }
  h2 { font-size: 18px; margin: 22px 0 6px; }
  table { table-layout: fixed; }
  col.head { width: 13%; }
  thead th { background: #254760; color: white; border: 0; }
  tbody th { border-left: 3px solid var(--teal); }
  th, td { padding: 9px 12px; border-width: 1px; }
  i { font-weight: bold; font-style: normal; }
  footer { margin-top: 18px; }
  ol { padding-left: 1.5em; }
  li { margin-bottom: 5px; break-inside: avoid; }
  li::marker { color: var(--teal); font-weight: bold; }
}
@media screen and (min-width: 1200px) {
  /* Keep the same descriptions available to readers that cannot use the diagram. */
  .jump { display: none; }
  .controls { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
}
@media screen and (max-width: 1199px) {
  figure { display: none; }
  figure:target { display: block; overflow: auto; }
  figure svg { min-width: 1600px; }
  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
    gap: 12px; margin-top: 12px; }
  .controls > p { grid-column: 1 / -1; margin: 0 4px; color: var(--soft); }
  section { background: white; border-radius: 8px; overflow: hidden; }
  section h2, tbody th { background: var(--tint); color: var(--teal); border-left: 4px solid;
    padding: 8px 12px; margin: 0; font-size: 17px; }
  #KNOB h2, #SWAP h2 { background: #fcebd2; color: #854706; }
  section[id^="B_"] h2 { background: #e2edf7; color: var(--blue); }
  section p, section h3 { margin: 8px 16px; }
  section h3 { font-size: 1em; }
  .shift { color: var(--blue); text-decoration: underline; }
}
@media screen and (max-width: 900px) {
  body, body.card { font-size: 15px; padding-top: 6px; }
  nav { font-size: 12px; gap: 12px; }
  header { padding: 14px 16px; }
  header p { font-size: 14px; }
  ol { columns: 1; }
  table, tbody, tr, th, td { display: block; }
  table { background: transparent; box-shadow: none; }
  thead, colgroup { display: none; }
  tr { background: white; margin-bottom: 12px; border-radius: 8px; overflow: hidden; }
  td { display: grid; grid-template-columns: 26% 1fr; gap: 10px; padding: 8px 12px; border: 0; }
  tbody tr:nth-child(even) td { background: white; }
  td + td { border-top: 1px solid var(--line); }
  td::before { content: attr(data-label); font-size: 13px; font-weight: bold; color: var(--soft); }
}
"""


_UNDERSCORE = re.compile(r"_(?![^<>]*>)")             # an underscore in a text, not in a tag


def breakable(rows):
    """Rows of the card with a line break allowed after each underscore of their text, as in AP_ALT_VAR_INC: an
    event's name is a word to the browser, too long for its cell"""
    return _UNDERSCORE.sub("_<wbr>", rows)


def files(key):
    """The file names of a profile's pages in the cards zip, named as its project: (the IFR-1's card, its cheat
    sheet)"""
    stem = ifr1.filename(key).removesuffix(".mfproj")
    return f"{stem}-card.html", f"{stem}-sheet.html"


def page(ifr1_profile, version=None, words=False):
    """The IFR-1's card (words False) or cheat sheet (words True) of a profile, as a page of HTML, with the commit of
    the files in its title (version: as card.stamps()'s). The card is a grid of the modes and keys; the cheat sheet the
    IFR-1 drawn with a box of words for each control (ifr1_sheet.py). Both list why a control does nothing below."""
    if words:
        sheet = ifr1_sheet.Sheet(ifr1_profile)
        grid = sheet.grid
        links = (("COM1", "Modes"), ("DCT", "Right keys"), ("B_AP", "Bottom row"), ("diagram", "Diagram"))
        body = f'<figure id="diagram">\n{sheet.svg()}</figure>\n{sheet.controls()}\n'
    else:
        grid = Grid(ifr1_profile)
        modes, keys = breakable(grid.modes()), breakable(grid.keys())
        links = (("modes", "Modes"), ("keys", "Keys"), ("holds", "Tap and hold"))
        body = f"""<h2 id="modes">Modes</h2>
<table>
<colgroup><col class="head"><col><col><col><col></colgroup>
<thead><tr><th>Mode</th><th>Outer ring {TURN}</th><th>Inner ring {TURN}</th><th>Knob push</th><th>⇆</th></tr></thead>
<tbody>
{modes}
</tbody>
</table>
<h2 id="keys">Keys</h2>
<table>
<colgroup><col class="head"><col><col><col></colgroup>
<thead><tr><th>Key</th><th>FMS1</th><th>FMS2</th><th>Every other mode</th></tr></thead>
<tbody>
{keys}
</tbody>
</table>
<aside id="holds">{html.escape(hold_rules())}</aside>
"""
    footer = grid.footer()
    what = "cheat sheet" if words else "card"
    name = html.escape(ifr1_profile.NAME)
    stamp, title_stamp = card.stamps(version)
    one_card, one_sheet = files(ifr1_profile.KEY)
    jumps = "".join(f'<a href="#{target}">{text}</a>' for target, text in links)
    intro = ifr1.filename(ifr1_profile.KEY)
    if not words:
        intro += " · MobiFlight events and variables. Ring directions are clockwise / counter-clockwise."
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
<nav aria-label="Reference">
<strong>{'Cheat sheet' if words else 'Event card'}</strong>
<a href="index.html">All profiles</a>
<a href="{one_card if words else one_sheet}">{'Event card' if words else 'Cheat sheet'}</a>
</nav>
<header>
<h1>{NAME}: {name}{stamp}</h1>
<p>{html.escape(intro)}</p>
</header>
<nav class="jump" aria-label="On this page">{jumps}</nav>
{body}{footer}</body>
</html>
"""
