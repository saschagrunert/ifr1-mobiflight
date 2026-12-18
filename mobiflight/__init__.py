"""MobiFlight profiles for the Octavi IFR-1, one per avionics family or aircraft (README.md), begun from the Avionics
Panel's (github.com/saschagrunert/avionics-panel), whose tables this package took over (docs/development.md, The
panel's tables). Standard library only.

- families/: the avionics parts (autopilots, cockpits, navigators; model.py), each a table of the panel's button
  names (buttonmap.py, the panel's firmware/buttonmap.py) -> MobiFlight calculator code written with the statements
  of rpn.py, and the profiles joined from them (shared.py, vnv.py and a module per family) or written for an aircraft.
- mfproj.py: the parts of a MobiFlight project (.mfproj), as MobiFlight 11.3.1.5 and newer read it; files.py: every
  file the command line (__main__.py) writes, whole or not at all, and the commit the files are from.
- ifr1/: the profiles for the IFR-1, from the panel's tables (its modules: ifr1/__init__.py).
- pages/: the IFR-1's cards and cheat sheets and their index (its modules: pages/__init__.py).
"""
import sys

if sys.version_info < (3, 11):  # noqa: UP036 (before any module whose syntax an older Python cannot read)
    sys.exit("mobiflight needs Python 3.11 or newer")
