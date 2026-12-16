"""The cards zip (python3 -m mobiflight --cards): the file names of each profile's quick-reference card and cheat
sheet for the IFR-1 (ifr1_card.py), and the index with a download link to each profile's project
(README.md#downloads).
"""
import html
from urllib.parse import quote

from mobiflight import card, ifr1
from mobiflight.families import parts
from mobiflight.ifr1_card import NAME, files

REPO = "https://github.com/saschagrunert/ifr1-mobiflight"
# the aircraft a profile for any aircraft with those avionics was built and checked with (README.md#downloads); an
# aircraft's own profile is named after it
BUILT_WITH = {"g1000": "Cessna 172 Skyhawk G1000", "g3x": "CubCrafters XCub and Draco X",
              "gns": "Cessna 172 Skyhawk Classic", "gtn": "Cessna 172 Skyhawk Classic with TDS's GTNs"}


def release(tag=None):
    """Where a release's files are: the release tag's, or the latest build's (rolling)"""
    return f"{REPO}/releases/download/{quote(tag or 'rolling', safe='')}/"


def docs(tag=None):
    """Where the docs are: README.md as of the release tag, or on main"""
    return f"{REPO}/blob/{quote(tag or 'main', safe='')}/README.md"


def index(families, version=None, tag=None, vfr=None):
    """The index of the cards zip, as a page of HTML: for each profile of families ({key: family}, in their order) its
    cheat sheet, card and project of the release tag, or of the latest build (version: as card.stamps()'s); with a
    VFR code other than the projects' (vfr, as --vfr), a word that the pages name it and the projects do not"""
    # escaped as every attribute value is, though release() and docs() quote the tag already
    files_at, docs_at, rows = html.escape(release(tag)), html.escape(docs(tag)), []
    for key, family in families.items():
        card_name, sheet_name = files(key)
        name = html.escape(family.NAME)

        def link(href, text, name=name):                    # read out alone, as a screen reader's list of links
            what = "project, download" if text == "project" else text
            return f'<a href="{href}" aria-label="{name}, {what}">{text}</a>'
        cell = " ".join((link(sheet_name, "cheat sheet"), link(card_name, "card"),
                         link(files_at + ifr1.filename(key), "project")))
        built = (f'<br><span class="built">built with the {html.escape(BUILT_WITH[key])}</span>'
                 if key in BUILT_WITH else "")
        rows.append(f'<tr><th>{name}{built}</th><td>{cell}</td></tr>')
    stamp, title_stamp = card.stamps(version)
    body = "\n".join(rows)
    of = f"the release {html.escape(tag)}" if tag else "the latest build"
    other = ""
    if vfr is not None and vfr != parts.VFR:
        setup = html.escape(docs(tag).removesuffix("README.md") + "docs/setup.md#the-vfr-code")
        other = f"""
<p>The cheat sheets name the VFR code {html.escape(vfr)}, but the projects linked here squawk {parts.VFR}. For a
project that squawks {html.escape(vfr)}, write it with <code>--vfr {html.escape(vfr)}</code> or change it by hand
(<a href="{setup}">Setting up</a>).</p>"""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME}: cards and cheat sheets{title_stamp}</title>
<style>
:root {{ --ink: #132d42; --soft: #465e70; --line: #cbd9df; --link: #006961; --paper: #f5f9fa; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --ink: #e6e6e6; --soft: #a0a0a0; --line: #3a3a3a; --link: #8ab4f8; --paper: #1b1c1e; }} }}
* {{ box-sizing: border-box; }}
html {{ background: var(--paper); color: var(--ink); color-scheme: light dark; }}
body {{ margin: 0 auto; max-width: 60rem; padding: 1.5rem 1rem; font: 1rem/1.5 system-ui, sans-serif; }}
h1 {{ font-size: clamp(1.35rem, 3vw, 2rem); margin: 0 0 1rem; padding-left: 0.6em;
  border-left: 0.2em solid #e99527; overflow-wrap: anywhere; }}
.version {{ font-size: 0.9rem; font-weight: normal; color: var(--soft); }}
p {{ margin: 0 0 1rem; color: var(--soft); }}
a {{ color: var(--link); }}
table {{ border-collapse: collapse; width: 100%; }}
nav {{ margin-top: 1rem; }}
th, td {{ text-align: left; vertical-align: middle; padding: 0.8rem;
  border-bottom: 1px solid var(--line); }}
thead th {{ background: #19374d; color: white; }}
td {{ white-space: nowrap; }}
td a {{ display: inline-block; font-weight: 600; padding: 0.3rem 0.45rem; text-underline-offset: 3px; }}
td a:first-child {{ background: #006961; color: white; border-radius: 0.3rem; text-decoration: none; }}
td a:hover {{ text-decoration: underline; }}
tbody tr:hover {{ background: #809faf18; }}
.built {{ font-size: 0.9rem; font-weight: normal; color: var(--soft); }}
@media (max-width: 680px) {{ tr {{ display: block; padding: 0.5rem 0; border-bottom: 1px solid var(--line); }}
  td {{ white-space: normal; }} thead {{ display: none; }} th, td {{ display: block; border: 0; padding: 0.1rem 0; }} }}
</style>
</head>
<body>
<h1>{NAME}: cards and cheat sheets{stamp}</h1>
<p>For each profile for the Octavi IFR-1: the cheat sheet (what each control does, in plain words), the card (every
event and variable a control sends, as MobiFlight lists them) and the MobiFlight project of {of}. Open a cheat sheet
or card and print it in landscape, on A4 or Letter at 100 %. If you opened this page inside the zip, extract the zip
first so that the links work.</p>{other}
<table>
<thead><tr><th>Profile</th><th>Cheat sheet, card and project</th></tr></thead>
<tbody>
{body}
</tbody>
</table>
<nav><a href="{docs_at}">Docs</a></nav>
</body>
</html>
"""
