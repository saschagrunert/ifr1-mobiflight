"""What the IFR-1's pages take from the panel's cheat sheet (sheet.py in the panel's repository): its controls, each
by the panel's buttons (CONTROLS), which the words of wording.WORDS name, so the IFR-1's grid says what a panel
button does in the panel's words (grid.words_of()).
"""
from mobiflight import buttonmap

# the knobs' rings and pushes, plain and with SHIFT, by the ids the words of wording.WORDS name them by:
# {id: buttons}
KNOBS = {
    # ALT / HDG: outer, inner, push; with SHIFT BARO, CRS, STD
    "ALT_KNOB": [*buttonmap.turn("ALT_100"), *buttonmap.turn("ALT_1000")],
    "HDG_KNOB": [*buttonmap.turn("HDG_1"), *buttonmap.turn("HDG_10")],
    "SYNC": ["HDG_SYNC"],
    "BARO": buttonmap.turn("BARO"),
    "CRS": [*buttonmap.turn("CRS_1"), *buttonmap.turn("CRS_10")],
    "STD": ["BARO_STD"],
    # RANGE: turn, tilt up/down, tilt left/right, push; with SHIFT the same of unit 2
    "RANGE": ["RANGE_CW", "RANGE_CCW"],
    "PAN_UD": ["PAN_UP", "PAN_DN"],
    "PAN_LR": ["PAN_LEFT", "PAN_RIGHT"],
    "PTR": ["PTR"],
    "S_RANGE": ["S_RANGE_CW", "S_RANGE_CCW"],
    "S_PAN_UD": ["S_PAN_UP", "S_PAN_DN"],
    "S_PAN_LR": ["S_PAN_LEFT", "S_PAN_RIGHT"],
    "S_PTR": ["S_PTR"],
    # FREQ: outer, inner, push; with SHIFT the squawk's rings and the transponder's mode
    "FREQ_OUTER": [*buttonmap.turn("COM_MHZ"), *buttonmap.turn("NAV_MHZ"), *buttonmap.turn("ADF_100")],
    "FREQ_INNER": [b for base in ("COM_KHZ", "NAV_KHZ", "ADF_1", "ADF_10") for b in buttonmap.turn(base)],
    "FREQ_PUSH": [],
    "SQUAWK": [b for d in (1, 2, 3, 4) for b in buttonmap.turn(f"SQK_D{d}")],
    "XPDR": ["XPDR_MODE"],
    # FMS: outer, inner, push; with SHIFT the lighting
    "FMS_OUTER": ["FMS_OUTER_CW", "FMS_OUTER_CCW"],
    "FMS_INNER": ["FMS_INNER_CW", "FMS_INNER_CCW"],
    "CRSR": ["FMS_CRSR"],
    "PANEL": buttonmap.turn("PANEL_LT"),
    "FLOOD": buttonmap.turn("FLOOD_LT"),
    "CABIN": ["CABIN_LT"],
}


# the matrix's contacts that are no key: the knobs' rings and pushes (KNOBS) and SHIFT, which sends no button
_NO_KEY = ("RANGE_A", "RANGE_B", "RANGE_C", "RANGE_D", "RANGE_COM", "ALTHDG_PUSH", "FMS_PUSH", "SHIFT")


def controls():
    """{id: buttons}: every key's button and shifted button (HOME with SHIFT is UNIT, firmware state, which sends
    none), as the panel's keys are in buttonmap.MATRIX, then every knob row"""
    out = {}
    for row in buttonmap.MATRIX:
        for name in row:
            if name not in _NO_KEY:
                out.update({b: [b] for b in (name, None if name == "HOME" else buttonmap.shifted(name)) if b})
    if both := sorted(set(KNOBS) & set(out)):
        raise ValueError(f"a knob row's id is a key's: {both}")
    return {**out, **KNOBS}


CONTROLS = controls()
