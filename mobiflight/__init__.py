"""MobiFlight profiles for the Octavi IFR-1, one per avionics family or aircraft (README.md), made from the Avionics
Panel's (github.com/saschagrunert/avionics-panel), whose tables this package keeps a copy of. Standard library only.

- families/: the avionics parts (autopilots, cockpits, navigators; part.py), each a table of the panel's button names
  (buttonmap.py, the panel's firmware/buttonmap.py) -> MobiFlight calculator code written with the statements of
  rpn.py, and the profiles joined from them or written for an aircraft. Kept as the panel has them, so a fix in one
  repository carries over to the other.
- profile.py: the parts of a MobiFlight project (.mfproj) of MobiFlight 11.2 and newer, and every file the command
  line (__main__.py) writes, whole or not at all.
- ifr1.py: the profiles for the IFR-1, from the panel's tables; ifr1_grid.py, ifr1_card.py and ifr1_sheet.py their
  cards and cheat sheets, with what they share with the panel's (card.py, sheet.py, sheet_text.py's words); cards.py
  the index of them all.
"""
import sys

if sys.version_info < (3, 10):  # noqa: UP036 (before any module whose syntax an older Python cannot read)
    sys.exit("mobiflight needs Python 3.10 or newer")
