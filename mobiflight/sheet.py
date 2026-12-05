"""What the IFR-1's pages take from the panel's cheat sheet (sheet.py there): its controls, each by the panel's
buttons (CONTROLS), which the words of sheet_text.SHEETS name, so the IFR-1's grid says what a panel button does in
the panel's words (ifr1_grid.words_of()); and the rough width of a text, by which ifr1_sheet.py fits its boxes.
"""
from mobiflight import profile

BM = profile.BM

# the knobs' rows: (id, title, shifted, buttons), the panel's left knobs first
KNOBS = {
    "ALTHDG": ("ALT / HDG", [
        ("ALT_KNOB", "outer", False, [*BM.turn("ALT_100"), *BM.turn("ALT_1000")]),
        ("HDG_KNOB", "inner", False, [*BM.turn("HDG_1"), *BM.turn("HDG_10")]),
        ("SYNC", "push", False, ["HDG_SYNC"]),
        ("BARO", "outer", True, BM.turn("BARO")),
        ("CRS", "inner", True, [*BM.turn("CRS_1"), *BM.turn("CRS_10")]),
        ("STD", "push", True, ["BARO_STD"])]),
    "RANGE": ("RANGE", [
        ("RANGE", "turn", False, ["RANGE_CW", "RANGE_CCW"]),
        ("PAN_UD", "tilt up/down", False, ["PAN_UP", "PAN_DN"]),
        ("PAN_LR", "tilt left/right", False, ["PAN_LEFT", "PAN_RIGHT"]),
        ("PTR", "push", False, ["PTR"]),
        ("S_RANGE", "turn", True, ["S_RANGE_CW", "S_RANGE_CCW"]),
        ("S_PAN_UD", "tilt up/down", True, ["S_PAN_UP", "S_PAN_DN"]),
        ("S_PAN_LR", "tilt left/right", True, ["S_PAN_LEFT", "S_PAN_RIGHT"]),
        ("S_PTR", "push", True, ["S_PTR"])]),
    "FREQ": ("FREQ", [
        ("FREQ_OUTER", "outer", False, [*BM.turn("COM_MHZ"), *BM.turn("NAV_MHZ"), *BM.turn("ADF_100")]),
        ("FREQ_INNER", "inner", False, [*BM.turn("COM_KHZ"), *BM.turn("NAV_KHZ"), *BM.turn("ADF_1"),
                                        *BM.turn("ADF_10")]),
        ("FREQ_PUSH", "push", False, []),
        ("SQUAWK", "rings", True, [b for d in (1, 2, 3, 4) for b in BM.turn(f"SQK_D{d}")]),
        ("XPDR", "push", True, ["XPDR_MODE"])]),
    "FMS": ("FMS", [
        ("FMS_OUTER", "outer", False, ["FMS_OUTER_CW", "FMS_OUTER_CCW"]),
        ("FMS_INNER", "inner", False, ["FMS_INNER_CW", "FMS_INNER_CCW"]),
        ("CRSR", "push", False, ["FMS_CRSR"]),
        ("PANEL", "outer", True, BM.turn("PANEL_LT")),
        ("FLOOD", "inner", True, BM.turn("FLOOD_LT")),
        ("CABIN", "push", True, ["CABIN_LT"])]),
}


# the matrix's contacts that are no key: the knobs' rings and pushes (KNOBS) and SHIFT, which sends no button
_NO_KEY = ("RANGE_A", "RANGE_B", "RANGE_C", "RANGE_D", "RANGE_COM", "ALTHDG_PUSH", "FMS_PUSH", "SHIFT")


def controls():
    """{id: buttons}: every key's button and shifted button (HOME with SHIFT is UNIT, firmware state, which sends
    none), as the panel's keys are in buttonmap.MATRIX, then every knob row"""
    out = {}
    for row in BM.MATRIX:
        for name in row:
            if name not in _NO_KEY:
                out.update({b: [b] for b in (name, None if name == "HOME" else BM.shifted(name)) if b})
    rows = {cid: buttons for _, knob_rows in KNOBS.values() for cid, _, _, buttons in knob_rows}
    assert not set(rows) & set(out), sorted(set(rows) & set(out))        # a knob row's id is no key's
    return {**out, **rows}


CONTROLS = controls()


def width(text, px):
    """the rough width of a text in Arial at px"""
    w = 0.0
    for ch in text:
        w += (0.28 if ch in " \u00a0" else 0.67 if ch.isupper() else 0.56 if ch.isdigit() else
              0.3 if ch in ".,;:'!|()-/" else 0.5)
    return w * px
