"""The IFR-1's pages: per profile a card (what each button sends) and a cheat sheet (the IFR-1 drawn, with what each
control does in a few words), and their index.

- common.py: what every page shares: an entry's words (describe()), the reasons, the colours and the print style;
- panel.py and wording.py: the panel's controls and, per profile, what each does in a few words;
- grid.py: what each IFR-1 button sends, as a cell of a card's or cheat sheet's grid;
- drawing.py: the cheat sheet's drawing of the IFR-1, a box of words for each control;
- render.py: a profile's card or cheat sheet as a page (page());
- home.py: the index of every profile's pages and project (index()).
"""
from mobiflight.pages import common, drawing, grid, home, panel, render, wording

__all__ = ["common", "drawing", "grid", "home", "panel", "render", "wording"]
