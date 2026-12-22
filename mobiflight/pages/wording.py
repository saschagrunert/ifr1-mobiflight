"""What each control of the panel does in each profile, in a few plain words, as the panel's cheat sheets say it, for
the IFR-1's cheat sheets (grid.words_of()): an IFR-1 control that sends what a panel control sends says it in these
words. A profile's words on its pages are a record (Words, WORDS by the profile's key). The words are written by hand
from the profiles' tables and the panel's docs/using/mapping.md. A text is None where the profile maps nothing.

The texts are keyed by the panel's controls (panel.CONTROLS): a key by its button and its shifted button
(buttonmap.py's names), a knob by its rings and push, plain and with SHIFT. They come in blocks as the
families are built from parts: the radios and audio every profile shares, then an autopilot, a cockpit and a
navigator. The details and the reasons are in the panel's docs/using/mapping.md.
"""
from dataclasses import dataclass, field

from mobiflight.families.shared import VFR

# ---------------- every profile: audio, radios, transponder, the FREQ knob ----------------
RADIOS = {
    "MIC1": "talk on, hear COM 1",
    "COM1": "COM 1 receive on or off (stays on while transmitting on COM 1)",
    "NAV1_AUDIO": "listen to the NAV 1 ident",
    "MIC2": "talk on, hear COM 2",
    "DME_AUDIO": "listen to the DME ident",
    "COM2": "COM 2 receive on or off (stays on while transmitting on COM 2)",
    "NAV2_AUDIO": "listen to the NAV 2 ident",
    "VFR": f"squawk {VFR} and ALT; again: the code before",
}

# the ALT/HDG knob as the simulator's autopilot and instruments have it
ALT_HDG = {
    "SYNC": "heading bug to the heading",
    "BARO": "altimeter setting",
}

# ---------------- autopilots ----------------
GFC700 = {
    "AP": "autopilot on or off",
    "TEST": None,
    "ALT": "ALT hold",
    "ARM": "PFD top menu only: Tmr/Ref window (minimums)",
    "HDG": "HDG mode",
    "FD": "flight director (only with AP off)",
    "YD": "yaw damper",
    "VNV": "VNAV",
    "NAV": "NAV mode",
    "GPSS": None,
    "UP": "nose up: VS, IAS or pitch",
    "VS": "VS mode",
    "APR": "approach",
    "BC": "back course",
    "DN": "nose down: VS, IAS or pitch",
    "FLC": "FLC mode",
    "LVL": "wings and pitch level, engages AP",
    "HALF_BANK": None,
}

GFC500 = {
    **GFC700,
    "ARM": None,
    "BC": None,
    "FLC": "IAS mode",
}

KAP140 = {
    "AP": "KAP 140 on or off",
    "TEST": None,
    "ALT": "ALT hold",
    "ARM": None,
    "HDG": "HDG mode",
    "FD": None,
    "YD": None,
    "VNV": "to waypoint: works out, sets VS",
    "NAV": "NAV mode",
    "GPSS": None,
    "UP": "VS rate up (ALT hold: altitude)",
    "VS": "VS: leaves ALT hold for VS",
    "APR": "APR mode",
    "BC": "REV (back course)",
    "DN": "VS rate down (ALT hold: altitude)",
    "FLC": None,
    "S_FLC": None,
    "LVL": None,
    "HALF_BANK": None,
}

KFC150 = {
    "AP": "KFC 150 AP ENG",
    "ALT": "ALT hold",
    "ARM": "KAS 297B ALT ARM",
    "HDG": "HDG mode",
    "FD": "flight director (only with AP off)",
    "YD": "yaw damper, if fitted",
    "VNV": "to waypoint: sets VS, VS ENG",
    "NAV": "NAV mode",
    "UP": "rocker: ALT, VS or pitch up",
    "VS": "KAS 297B VS ENG",
    "APR": "APR mode",
    "BC": "BC mode",
    "DN": "rocker: ALT, VS or pitch down",
    "FLC": None,
    "S_FLC": None,
    "LVL": None,
    "HALF_BANK": None,
    "GPSS": None,
}

# ---------------- cockpits: the knobs round the autopilot, lighting ----------------
NO_DIMMERS = {"PANEL": None, "FLOOD": None, "CABIN": "cabin lights"}

G1000_COCKPIT = {
    "CRS_CTR": "centre the course (CRS push)",
    "STD": "PFD top menu only: STD and back",
    "BARO": "PFD BARO knob",
    **NO_DIMMERS,
}

BENDIX_KING = {
    "CRS_CTR": "NAV 1 course to the VOR or LOC",
    "STD": "STD; again: the setting before",
    **NO_DIMMERS,
}
G3X_COCKPIT = {
    "CRS_CTR": "centre a VOR or LOC course",
    "STD": "STD; again: the setting before",
    **NO_DIMMERS,
}

# ---------------- navigators ----------------
G1000_NAV = {
    "CDI": "GPS, NAV 1, NAV 2",
    "OBS": "GPS OBS mode (in SUSP use the PFD's SUSP softkey instead)",
    "HOME": "MFD engine menu; again: back",
    "FPL": "FPL",
    "VNAV": "MFD map: Detail (declutter)",
    "DIRECT": "D→",
    "MSG": "PFD top menu only: Alerts window",
    "MENU": "MENU",
    "NRST": "PFD top menu only: Nearest window",
    "PROC": "PROC",
    "TERR": "MFD map: Checklist softkey",
    "CLR": "CLR",
    "MAP": "MFD map: Charts",
    "ENT": "ENT",
    "FMS_OUTER": "FMS outer knob",
    "FMS_INNER": "FMS inner knob",
    "CRSR": "cursor (FMS push)",
    "RANGE": "MFD map range",
    "PAN_UD": "pan the MFD map",
    "PAN_LR": "pan the MFD map",
    "S_RANGE": "PFD map range",
    "S_PAN_UD": "pan the PFD inset map",
}

G3X_NAV = {
    "CDI": "GPS or NAV 1",
    "OBS": "OBS mode",
    "HOME": None,
    "FPL": None,
    "VNAV": None,
    "DIRECT": "D→",
    "MSG": None,
    "MENU": "MENU",
    "NRST": "NRST",
    "PROC": None,
    "TERR": None,
    "CLR": "BACK",
    "MAP": None,
    "ENT": None,
    "S_ENT": None,
    "FMS_OUTER": "right knob, outer (full-screen PFD: BARO)",
    "FMS_INNER": "right knob, inner (full-screen PFD: course)",
    "CRSR": "right knob push (full-screen PFD: centres the course)",
    "RANGE": None,
    "PAN_UD": None,
    "PAN_LR": None,
    "PTR": None,
    "S_RANGE": None,
    "S_PAN_UD": None,
    "S_PAN_LR": None,
    "S_PTR": None,
}

GNS_NAV = {
    "CDI": "GNS CDI: GPS or VLOC",
    "OBS": "GNS OBS",
    "HOME": None,
    "FPL": "FPL",
    "VNAV": "VNAV (GNS 530, unit 1)",
    "DIRECT": "D→",
    "MSG": "MSG",
    "MENU": "MENU",
    "NRST": None,
    "PROC": "PROC",
    "TERR": None,
    "CLR": "CLR",
    "MAP": "CLR held: default map page",
    "ENT": "ENT",
    "FMS_OUTER": "large right knob",
    "FMS_INNER": "small right knob",
    "CRSR": "CRSR (knob push)",
    "RANGE": "GNS 530 RNG (clockwise zooms out)",
    "PAN_UD": "COM 1 volume",
    "PAN_LR": None,
    "PTR": None,
    "S_RANGE": "GNS 430 RNG",
    "S_PAN_UD": "COM 2 volume",
    "S_PAN_LR": None,
    "S_PTR": None,
}

GTN_NAV = {
    "CDI": None,
    "OBS": None,
    "HOME": "HOME",
    "FPL": None,
    "VNAV": None,
    "DIRECT": "D→",
    "MSG": None,
    "MENU": None,
    "NRST": None,
    "PROC": None,
    "TERR": None,
    "CLR": None,
    "MAP": None,
    "ENT": None,
    "S_ENT": None,
    "FMS_OUTER": "large knob",
    "FMS_INNER": "small knob",
    "CRSR": "knob push: COM or NAV; held: flip",
    "RANGE": "GTN 750 map zoom (clockwise out)",
    "PAN_UD": "GTN 750 volume",
    "PAN_LR": None,
    "S_RANGE": "GTN map zoom",
    "S_PAN_UD": "GTN volume",
    "S_PAN_LR": None,
}

BONANZA_NAV = {
    "CDI": "GPS or VLOC (GNS, HSI, MD41)",
    "OBS": "GNS OBS",
    "HOME": "GTN HOME",
    "FPL": "FPL (GNS; PMS50 GTN: flight plan)",
    "VNAV": "VNAV (GNS 530, unit 1)",
    "DIRECT": "D→",
    "MSG": "MSG",
    "MENU": "MENU (KLN 90B: ALT)",
    "NRST": "MD41 APR ARM (unit 1)",
    "PROC": "PROC (GNS; PMS50 GTN: procedures)",
    "TERR": "MD41 OBS (unit 1)",
    "CLR": "CLR",
    "MAP": "CLR held: default map page",
    "ENT": "ENT",
    "FMS_OUTER": "navigator's outer right knob",
    "FMS_INNER": "navigator's inner right knob",
    "CRSR": "CRSR (GTN: COM or NAV)",
    "RANGE": "map range; KLN 90B left inner knob",
    "PAN_UD": "COM 1 / GTN volume",
    "PAN_LR": "KLN 90B left outer knob",
    "S_RANGE": "map range of the secondary",
    "S_PAN_UD": "COM 2 / GTN 650 volume",
}

BONANZA = {
    "BARO": "both altimeters' setting, 0.01 inHg",
    "STD": "STD on both; again: the setting before",
    "VFR": f"squawk {VFR} and GTX ALT; again: the code before",
    "MIC1": "talk on, hear COM 1 (and the selector)",
    "MIC2": "talk on, hear COM 2 (and the selector)",
    "GPSS": "HSI source: NAV 1 or RNAV",
    "FLC": "radar antenna down 5 %",
    "LVL": "KDI 572R DME selector, next",
    "PANEL": "instrument lights, 5 % steps",
    "FLOOD": "glareshield flood and yoke light",
    "CABIN": "reading lights",
}

# ---------------- the profiles ----------------
@dataclass(frozen=True)
class Words:
    """A profile's words on its pages: SHEET, the panel's cheat sheet words of each control ({control: text},
    panel.CONTROLS); UNIT2, the words for a button of both units that name what unit 1's alone does, for unit 2
    (FMS2 or FMS1: {panel button: text}); OWN, the words of an Own source whose name says too little in a box of its own
    ({name: text}); BUILT_WITH, the aircraft a profile for any aircraft with those avionics was built and checked with
    (README.md#downloads), None for an aircraft's own profile, which is named after it"""
    SHEET: dict
    UNIT2: dict = field(default_factory=dict)
    OWN: dict = field(default_factory=dict)
    BUILT_WITH: str | None = None


WORDS = {
    "g1000": Words({**RADIOS, **ALT_HDG, **GFC700, **G1000_COCKPIT, **G1000_NAV},
                   BUILT_WITH="Cessna 172 Skyhawk G1000"),
    "g3x": Words({**RADIOS, **ALT_HDG, **GFC500, **G3X_COCKPIT, **G3X_NAV},
                 UNIT2={**dict.fromkeys(("FMS_OUTER_CW", "FMS_OUTER_CCW"), "right knob, outer (selects the page)"),
                        **dict.fromkeys(("FMS_INNER_CW", "FMS_INNER_CCW"),
                                        "right knob, inner (map page: zoom, clockwise in)"),
                        "FMS_CRSR": "right knob push"}, BUILT_WITH="CubCrafters XCub and Draco X"),
    "gns": Words({**RADIOS, **ALT_HDG, **KAP140, **BENDIX_KING, **GNS_NAV}, UNIT2={"MAP": "default NAV page"},
                 BUILT_WITH="Cessna 172 Skyhawk Classic with the KAP 140"),
    "gtn": Words({**RADIOS, **ALT_HDG, **KAP140, **BENDIX_KING, **GTN_NAV},
                 BUILT_WITH="Cessna 172 Skyhawk Classic with TDS's GTNs and the KAP 140"),
    "black-square-bonanza": Words({**RADIOS, **ALT_HDG, **KFC150, **BENDIX_KING, **BONANZA_NAV, **BONANZA},
                                  UNIT2={"CDI": "CDI (GNS 430, PMS50 GTN): GPS or VLOC", "MENU": "MENU",
                                         "MAP": "default NAV page"},
                                  OWN={"long press": "EDM 800 long press"}),        # the EDM 800's holds
    "cows-da40": Words({**RADIOS, **ALT_HDG, **GFC700, **G1000_COCKPIT, **G1000_NAV,
                        "BARO": "PFD BARO knob and the standby",
                        "STD": "PFD top menu only: STD on both and back",
                        "PANEL": "panel lights, 5 % steps", "FLOOD": "glareshield lights, 5 % steps",
                        "CABIN": "the three cabin lights"}),
    "carenado-c182t": Words({**RADIOS, **ALT_HDG, **KAP140, **G1000_COCKPIT, **G1000_NAV,
                             "VNV": "to waypoint: NXi VSR or works it out",
                             "PANEL": "panel lights, 5 % steps (displays stay full)",
                             "FLOOD": "cabin lights, 5 % steps", "CABIN": "the two cabin lights"}),
}
