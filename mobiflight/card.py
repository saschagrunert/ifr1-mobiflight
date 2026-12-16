"""What the IFR-1's quick-reference card and cheat sheet share with the panel's card (ifr1_card.py, ifr1_grid.py), as
in the panel's card.py: what a table entry sets as MobiFlight lists it (describe()), the numbered reasons a control
sends nothing (Reasons), the page's style and its commit stamp. The pages are self-contained (no scripts, fonts or
pictures from elsewhere) and depend on the profile alone, so the same tables make the same bytes.
"""
import html

from mobiflight import profile

TURN = "↻ / ↺"                   # a pair of buttons: clockwise / counter-clockwise


def describe(entry):
    """What a table entry sets, as MobiFlight lists it (profile.label()): a press and what its release undoes apart,
    and a tap and a hold apart where a release after a hold sends otherwise"""
    acts = profile.actions(entry)
    if "onLongRelease" not in acts:
        press, release = (profile.label(acts[a]) if a in acts else "" for a in ("onPress", "onRelease"))
        if press and release and press != release:                         # what a release undoes, apart
            return f"{press}; release: {release}"
        return profile.label(" ".join(acts.values()))
    # sent on a release after a tap, or after a hold instead
    return "; ".join([*([profile.label(acts["onPress"])] if "onPress" in acts else []),
                      *([f"tap: {profile.label(acts['onRelease'])}"] if "onRelease" in acts else []),
                      f"hold: {profile.label(acts['onLongRelease'])}"])


class Reasons:
    """The reasons a page's controls send nothing, numbered as they come, for the IFR-1's pages"""

    def __init__(self):
        self.reasons = {}

    def nothing(self, reason):
        """A control that sends nothing, as HTML: "nothing" and the number of its reason"""
        number = self.reasons.setdefault(reason, len(self.reasons) + 1)
        return f'<span class="off">nothing<sup>{number}</sup></span>'

    def footer(self):
        """The numbered reasons below the page, as HTML; none without a reason"""
        if not self.reasons:
            return ""
        notes = "\n".join(f'<li value="{n}">{html.escape(r)}</li>' for r, n in self.reasons.items())
        return f"<footer>\n<p>Why a control does nothing in this profile:</p>\n<ol>\n{notes}\n</ol>\n</footer>\n"


# condensed fonts first, each where a system has it (Windows: Bahnschrift; Office: Arial Narrow; Linux: Liberation
# Sans Narrow), Arial last: a card fits its page in all of them
FONTS = ('"Barlow Semi Condensed", "Roboto Condensed", "Arial Narrow", "Liberation Sans Narrow", '
         '"Bahnschrift SemiCondensed", Arial, sans-serif')
PAGE_STYLE = """@page { size: landscape; margin: 7mm; }
:root { --ink: #132d42; --soft: #465e70; --line: #cbd9df; --teal: #006961; --blue: #114f91; --tint: #e3f3f0; }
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
""".replace("FONTS", FONTS)


def stamps(version):
    """A page's commit, escaped, (in its heading, in its title: the printout's header and the PDF's name), as the
    command line passes it (--stamp, profile.VERSION unless given; None for none)"""
    if not version:
        return "", ""
    version = html.escape(version)
    return f' <span class="version">({version})</span>', f" ({version})"
