"""The IFR-1's quick-reference card and cheat sheet of a profile (ifr1/, README.md): one page of HTML each, to print
in landscape on A4 or Letter at 100 %, the card as a grid of the IFR-1's modes and controls (grid.Grid), the
cheat sheet as the IFR-1 drawn with a box of words for each control (drawing.py, from the same grid with words).
Both list why a control does nothing below. Both pages are self-contained and depend on the profile alone, so the
same tables make the same bytes.
"""
import html
import re

from mobiflight import ifr1
from mobiflight.pages import common, drawing
from mobiflight.pages.grid import KEY_COLUMNS, MODE_COLUMNS, Grid, hold_rules

NAME = "Octavi IFR-1"              # the device, as every page's title and heading name it (home.index() too)
# mm: the page's width, which A4 (283 mm in its margins) and Letter (265 mm) in landscape both print at 100 %, and the
# cheat sheet's drawing's height at most, as A4 is the lower
PAGE_W, SHEET_H = 265, 172
# The style sheets: COMMON on both pages, CARD_STYLE on the card alone, SHEET_STYLE on the cheat sheet alone
COMMON = common.PAGE_STYLE + f"""
body {{ width: {PAGE_W}mm; }}
""" + """
h2 { font-size: 7.5pt; margin: 1mm 0 0.3mm; color: var(--teal); }
i { color: var(--amber); }
ol { columns: 2; column-gap: 4mm; margin: 1mm 0 0; padding-left: 3mm; color: var(--soft); }
@media print {
  nav { display: none; }
}
@media screen {
  html { background: #eaf0f3; }
  body { width: auto; max-width: 1640px; padding: 16px clamp(12px, 2vw, 32px) 32px;
    font: 14px/1.42 Arial, sans-serif; overflow-wrap: anywhere; }
  nav { display: flex; align-items: center; gap: 1.25em; font-weight: bold; font-size: 13px; }
  nav a { color: var(--teal); padding: 8px 0; text-underline-offset: 3px; }
  nav a:hover { color: var(--blue); }
  nav strong { margin-right: auto; letter-spacing: 0.12em; text-transform: uppercase; }
  nav strong::before { content: ""; display: inline-block; vertical-align: -1px; margin: 0 12px 0 3px;
    width: 5px; height: 12px; background: var(--teal); box-shadow: 7px 0 var(--accent); transform: skew(-22deg); }
  header { display: block; background: var(--ink); padding: 16px 22px; border: 0; border-radius: 10px 10px 0 0;
    margin: 6px 0 0; color: white; }
  h1 { font-size: clamp(20px, 2vw, 30px); white-space: normal; line-height: 1.2; }
  .version { display: inline-block; font: 12px/1.6 monospace; color: #b6e4dd; }
  header p { margin-top: 6px; color: #d7e5ec; max-width: 108ch; }
  nav.jump { justify-content: space-evenly; background: white; border-radius: 0 0 8px 8px; }
  nav.jump a { padding: 11px 0; }
  :target { scroll-margin-top: 12px; }
  h2 { font-size: 18px; margin: 22px 0 6px; }
  i { font-weight: bold; font-style: normal; }
  footer { margin-top: 18px; }
  ol { padding-left: 1.5em; }
  li { margin-bottom: 5px; break-inside: avoid; }
  li::marker { color: var(--teal); font-weight: bold; }
  li:target { outline: 2px solid var(--teal); }
}
@media screen and (max-width: 900px) {
  body { font-size: 15px; padding-top: 6px; }
  nav { font-size: 12px; gap: 12px; }
  header { padding: 14px 16px; }
  header p { font-size: 14px; }
  ol { columns: 1; }
}
"""
CARD_STYLE = """
th, td { text-align: left; vertical-align: top; padding: 0.15mm 0.8mm; border-bottom: 0.25mm solid var(--line);
  overflow-wrap: anywhere; }
thead th { border-bottom: 0.4mm solid var(--ink); background: #e3ebf1; }
tbody th { color: var(--teal); background: var(--tint); }
tbody tr:nth-child(even) td { background: #f3f7fa; }
col.head { width: 16mm; }
tr { break-inside: avoid; }
@media print {
  body { line-height: 1; }
  .rules { margin-top: 1mm; color: var(--soft); }
  .rules h2 { display: none; }
  .rules p { margin: 0; }
}
@media screen {
  .rules { background: white; margin-top: 16px; padding: 14px 18px; border-left: 4px solid var(--accent); }
  .rules h2 { margin: 0 0 6px; }
  .rules p { margin: 0; }
  .rules:target { outline: 2px solid var(--teal); }
  table { background: white; box-shadow: 0 4px 12px #1633480c; table-layout: fixed; }
  col.head { width: 13%; }
  thead th { background: #254760; color: white; border: 0; }
  th, td { padding: 9px 12px; border-width: 1px; }
  tbody th { background: var(--tint); color: var(--teal); border-left: 4px solid; padding: 8px 12px; margin: 0;
    font-size: 17px; }
}
@media screen and (max-width: 900px) {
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
SHEET_STYLE = f"""
@media print {{ figure svg {{ max-height: {SHEET_H}mm; }} }}
""" + """
figure { margin: 0; }
figure svg { display: block; width: 100%; height: auto; }
@media print {
  .paper { fill: #fff; }
  .controls { display: none; }
}
@media screen {
  figure { display: none; background: white; box-shadow: 0 4px 12px #1633480c; }
  figure:target { display: block; overflow: auto; }
  figure svg { min-width: 1600px; }
  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
    gap: 12px; margin-top: 12px; }
  .controls > p { grid-column: 1 / -1; margin: 0 4px; color: var(--soft); }
  .controls section { background: white; border-radius: 8px; overflow: hidden; }
  .controls section:target { outline: 2px solid var(--teal); }
  .controls h2 { background: var(--tint); color: var(--teal); border-left: 4px solid; padding: 8px 12px; margin: 0;
    font-size: 17px; }
  #KNOB h2, #SWAP h2 { background: var(--amber-tint); color: var(--amber); }
  section[id^="B_"] h2 { background: var(--blue-tint); color: var(--blue); }
  .controls p, .controls h3 { margin: 8px 16px; }
  .controls h3 { font-size: 1em; }
  .shift { color: var(--blue); }
}
@media screen and (min-width: 1664px) {
  body { max-width: 1664px; }
  figure { display: block; }
  .controls > p { display: none; }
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


def _card_body(ifr1_profile):
    """The card's tables and the rules of ⇆ and a held key, and the Grid that numbered the reasons"""
    grid = Grid(ifr1_profile)
    modes, keys = breakable(grid.modes()), breakable(grid.keys())
    mode_heads = "".join(f"<th>{common.spoken(c)}</th>" for c in MODE_COLUMNS)
    key_heads = "".join(f"<th>{html.escape(c)}</th>" for c in KEY_COLUMNS)
    body = f"""<h2 id="modes">Modes</h2>
<table>
<colgroup><col class="head"><col><col><col><col></colgroup>
<thead><tr><th>Mode</th>{mode_heads}</tr></thead>
<tbody>
{modes}
</tbody>
</table>
<h2 id="keys">Keys</h2>
<table>
<colgroup><col class="head"><col><col><col></colgroup>
<thead><tr><th>Key</th>{key_heads}</tr></thead>
<tbody>
{keys}
</tbody>
</table>
<section id="holds" class="rules"><h2>Tap and hold</h2><p>{html.escape(hold_rules())}</p></section>
"""
    return body, grid


def _sheet_body(ifr1_profile):
    """The cheat sheet's drawing and the list of its boxes, and the Grid that numbered the reasons"""
    sheet = drawing.Sheet(ifr1_profile)
    return f'<figure id="diagram">\n{sheet.svg()}</figure>\n{sheet.controls()}\n', sheet.grid


def page(ifr1_profile, version=None, words=False):
    """The IFR-1's card (words False) or cheat sheet (words True) of a profile, as a page of HTML, with the commit of
    the files in its title (version: as common.stamps()'s). The card is a grid of the modes and keys; the cheat sheet
    the IFR-1 drawn with a box of words for each control (drawing.py). Both list why a control does nothing below."""
    if words:
        body, grid = _sheet_body(ifr1_profile)
        links = (("COM1", "Modes"), ("DCT", "Right keys"), ("B_AP", "Bottom row"), ("diagram", "Diagram"))
        style = COMMON + SHEET_STYLE
    else:
        body, grid = _card_body(ifr1_profile)
        links = (("modes", "Modes"), ("keys", "Keys"), ("holds", "Tap and hold"))
        style = COMMON + CARD_STYLE
    footer = grid.footer()
    what = "cheat sheet" if words else "card"
    name = html.escape(ifr1_profile.NAME)
    stamp, title_stamp = common.stamps(version)
    one_card, one_sheet = files(ifr1_profile.KEY)
    jumps = "".join(f'<a href="#{target}">{text}</a>' for target, text in links)
    intro = ifr1.filename(ifr1_profile.KEY)
    if not words:
        intro += (" · MobiFlight events and variables. A number in front is the fixed value an event or simulator "
                  "variable is sent with. Ring directions are clockwise / counter-clockwise.")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME}: {name}, {what}{title_stamp}</title>
<style>
{style}</style>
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
<main>
{body}{footer}</main>
</body>
</html>
"""
