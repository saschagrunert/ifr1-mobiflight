"""What every IFR-1 page shares (render.py, grid.py, home.py), taken over from the panel's card.py: what a table entry
sets as MobiFlight lists it, with its values (sets(), describe()), the numbered reasons a control sends nothing
(Reasons), the page's style and its commit stamp. The pages are self-contained (no scripts, fonts or pictures from
elsewhere) and depend on the profile alone, so the same tables make the same bytes.
"""
import html
import re

from mobiflight import families, mfproj

NBSP = "\u00a0"
TURN = "↻ / ↺"                   # a pair of buttons: clockwise / counter-clockwise


_VALUE = re.compile(r"(?:^| )(-?\d+(?:\.\d+)?) $")      # a number ahead of an event, its value


def sets(code):
    """What a code sets, as MobiFlight lists it (families.label()), each K: event and simulation variable that takes a
    number with it in front, as 1000 AP_ALT_VAR_INC and 100 AP_ALT_VAR_INC, or TDS's two GTNs, tell apart by it alone"""
    out = []
    for write in mfproj.WRITES.finditer(code):
        value = _VALUE.search(code[:write.start()]) if write[0].startswith(("(>K:", "(>A:")) else None
        if name := families.label(write[0]):
            out.append(f"{value[1]}{NBSP}{name}" if value else name)
    return ", ".join(dict.fromkeys(out))


def describe(entry):
    """What a table entry sets (sets()): a press and what its release undoes apart,
    and a tap and a hold apart where a release after a hold sends otherwise"""
    acts = mfproj.actions(entry)
    if "onLongRelease" not in acts:
        press, release = (sets(acts[a]) if a in acts else "" for a in ("onPress", "onRelease"))
        if press and release and press != release:                         # what a release undoes, apart
            return f"{press}; release: {release}"
        return sets(" ".join(acts.values()))
    # sent on a release after a tap, or after a hold instead
    return "; ".join([*([sets(acts["onPress"])] if "onPress" in acts else []),
                      *([f"tap: {sets(acts['onRelease'])}"] if "onRelease" in acts else []),
                      f"hold: {sets(acts['onLongRelease'])}"])


class Reasons:
    """The reasons a page's controls send nothing, numbered as they come, for the IFR-1's pages"""

    def __init__(self):
        self.reasons = {}

    def nothing(self, reason):
        """A control that sends nothing, as HTML: "nothing" and the number of its reason, a link to it"""
        number = self.reasons.setdefault(reason, len(self.reasons) + 1)
        return f'<span class="off">nothing<sup><a href="#reason-{number}">{number}</a></sup></span>'

    def footer(self):
        """The numbered reasons below the page, as HTML; none without a reason"""
        if not self.reasons:
            return ""
        notes = "\n".join(f'<li id="reason-{n}" value="{n}">{html.escape(r)}</li>' for r, n in self.reasons.items())
        return f"<footer>\n<p>Why a control does nothing in this profile:</p>\n<ol>\n{notes}\n</ol>\n</footer>\n"


# the pages' colours, for the style sheets (PAGE_STYLE, home.index()) and the cheat sheet's drawing (drawing.py)
# alike: text 4.5:1 or more on white and on the tints (WCAG)
PALETTE = {"ink": "#132d42", "soft": "#465e70", "line": "#cbd9df", "teal": "#006961", "blue": "#114f91",
           "tint": "#e3f3f0", "amber": "#854706", "amber-tint": "#fcebd2", "blue-tint": "#e2edf7", "accent": "#e99527"}
ROOT = ":root { " + " ".join(f"--{name}: {value};" for name, value in PALETTE.items()) + " }"
# a text only a screen reader reads, as the name of ⇆
HIDDEN = (".vh { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); "
          "white-space: nowrap; }")
SWAP = '⇆<span class="vh"> (swap key)</span>'     # ⇆ alone as a heading or label, named for a screen reader


def spoken(text):
    """A heading's or label's text as HTML, ⇆ alone named for a screen reader (SWAP)"""
    return SWAP if text == "⇆" else html.escape(text)


# condensed fonts first, each where a system has it (Windows: Bahnschrift; Office: Arial Narrow; Linux: Liberation
# Sans Narrow), Arial last: a card fits its page in all of them
FONTS = ('"Barlow Semi Condensed", "Roboto Condensed", "Arial Narrow", "Liberation Sans Narrow", '
         '"Bahnschrift SemiCondensed", Arial, sans-serif')
PAGE_STYLE = """@page { size: landscape; margin: 7mm; }
ROOT
HIDDEN
* { box-sizing: border-box; }
html { background: white; color: var(--ink); color-scheme: light; }
body { margin: 0 auto; font: 6pt/1.2 FONTS; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
header { display: flex; align-items: center; gap: 4mm; border-bottom: 0.45mm solid var(--teal); margin-bottom: 1mm; }
h1 { font-size: 11pt; margin: 0; white-space: nowrap; }
.version { font-size: 7pt; font-weight: normal; color: var(--soft); }
header p { margin: 0; color: var(--soft); }
table { border-collapse: collapse; width: 100%; }
.off { color: var(--soft); font-style: italic; }
footer { margin-top: 1mm; }
footer p { margin: 0.6mm 0 0; font-weight: bold; }
""".replace("FONTS", FONTS).replace("ROOT", ROOT).replace("HIDDEN", HIDDEN)


def stamps(version):
    """A page's commit, escaped, (in its heading, in its title: the printout's header and the PDF's name), as the
    command line passes it (--stamp, files.VERSION unless given; None for none)"""
    if not version:
        return "", ""
    version = html.escape(version)
    return f' <span class="version">({version})</span>', f" ({version})"
