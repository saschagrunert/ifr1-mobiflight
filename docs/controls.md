# What each control does

| Mode | Outer / inner ring | ⇆ | Knob push, keys |
| --- | --- | --- | --- |
| COM1, COM2 | MHz / kHz of COM 1 / COM 2 | tap: flip-flop; let go after 0.7 s: COM 1 / COM 2 audio (listen; stays on while you talk on it); held 2 s: talk on COM 1 / COM 2, and listen | shift |
| HDG (COM1 shifted) | heading bug 10° (ten 1° steps) / 1° | heading bug to the heading (in the Bonanza the HSI's course too); held, in the Bonanza: yaw damper | shift back |
| BARO (COM2 shifted) | altimeter setting on both rings; in the Bonanza of both altimeters, in the DA40 of the PFD and the standby | tap: STD; again: the setting before, but in the G3X profile (in the Bonanza both altimeters, in the DA40 the PFD and the standby); hold: pitot heat | shift back |
| NAV1, NAV2 | MHz / kHz of NAV 1 / NAV 2 | tap: flip-flop; hold: NAV 1 / NAV 2 audio (ident) | shift |
| CRS1 (NAV1 shifted) | course 10° (ten 1° steps, in the G3X one 10° step) / 1°: in the G1000 NXi, DA40, C182T and G3X profiles the CDI's course, else NAV 1's | tap: the course to the VOR or LOC; hold: marker audio | shift back |
| CRS2 (NAV2 shifted) | NAV 2 course 10° (ten 1° steps) / 1° | tap: NAV 2's course to the VOR or LOC; hold: DME audio | shift back |
| FMS1, FMS2 | the unit's FMS knob; ⇆ held: its map range, where the profile has one (the G3X has none), the outer ring on a GTN its volume | tap: the unit's HOME, where it has one (in the G1000 NXi, DA40 and C182T profiles the MFD's engine page; again: back) | CRSR; D→, MENU, CLR, ENT and CDI, OBS, MSG, FPL, VNAV (in the G1000 NXi and DA40 profiles the GFC 700's VNV, in the G3X the GFC 500's, in the Bonanza's FMS1 the vertical speed calculator), PROC; held CLR, MENU, PROC: MAP, NRST, TERR; each where the profile has it (in the Bonanza's FMS1, CLR and ENT are the EDM 800's, held its long press, and OBS, MSG and FPL held what HDG, NAV and APR hold below them) |
| AP | selected altitude 1000 ft / 100 ft; ⇆ held: the inner ring is the panel's UP and DN (the held altitude, VS, IAS or pitch, by autopilot; on the GFC 700 and GFC 500 clockwise is a faster FLC, though the panel's UP, nose up, slows it), the outer ring five of them at once (500 ft/min in VS, 5 kt in FLC, five pitch steps in pitch hold, in ALT hold five altitude steps on the KAP 140 and KFC 150, in the Bonanza 500 ft of the altitude its UP and DN step, [to check](checks.md)). For 5 s after VS engages with the autopilot or the flight director (on the KAP 140, which has none, the autopilot), or FLC on the GFC 700 and GFC 500, from any key or VNV, the other way round: the rings set the rate or speed without ⇆ (inner 100 ft/min or 1 kt, outer 500 ft/min or 5 kt) and the altitude to level off at with ⇆ held, in a climb too. Each turn restarts the 5 s, and so does ⇆ held; after them, or as soon as the mode ends, the rings set the altitude again. Not in the Bonanza: its KAS 297B shows the rate after VS ENG and sets it with its own knob while it does, by its own timer, so the rings always send its knob | none: it only modifies the rings | tap, in VS or FLC: the rings on the rate or speed for 5 s, or back to the altitude (not in the Bonanza); held: VNV ([in the Bonanza](vnv-bonanza.md), [on the KAP 140][vnv]) |
| XPDR | the squawk, a digit at a time: the outer ring selects the digit (1 to 4, stopping at both ends; every entry starts at digit 1), the inner ring steps it 0 … 7; ⇆ held: panel dimmer / flood dimmer (the C182T's cabin lights), where the profile knows the aircraft's | tap: VFR and back | shift: MODE |
| MODE (XPDR shifted) | either ring: clockwise ALT (from standby or off), counter-clockwise standby | tap: VFR and back; hold: cabin light | shift back |
| Every mode but FMS1 and FMS2 | | | D→, MENU, CLR, ENT: as in FMS1, but in COM2, NAV2, BARO and CRS2 as in FMS2; AP, HDG (held: heading bug to the heading; in the Bonanza the HSI's course too), NAV (in the Bonanza held: GPSS), APR (held: BC; in the Bonanza GA), ALT (held: ARM), VS (held: FLC on the GFC 700 and GFC 500, FD on the KFC 150), each where the profile has it |

- ⇆ in FMS1, FMS2, AP and XPDR: held while turning a ring, the ring does what follows "⇆ held" and ⇆ sends
  nothing when let go. Otherwise ⇆ sends its tap when let go, however long it was held (in XPDR only within
  0.7 s). Press ⇆ first, then turn: a detent that comes with the press, in the same report of the IFR-1,
  reaches the profile before it, so that detent does what it does without ⇆, and ⇆ let go
  at once then sends its tap, unless the ring turned again. For that reason ⇆ has no hold in these modes, and
  in AP no tap either: a hold or tap there, as LVL or FLC, would come with a turn meant for the ring.
- A key with a hold sends its hold at once when held 0.7 s, while still down, and its own function on a tap,
  when let go; let go after the hold, it sends nothing more, but for a GTN key it holds down (the Bonanza's
  MENU, below), which it lets go of, and for the KAP 140's VNV (the AP knob's push held in the C182T, GNS and
  GTN profiles), which sets its rate again then, as the panel's VNV does (not if the mode changed with it
  still down: press VNV again then, as MobiFlight's message on a change of mode has no room for it). The amber
  functions of the panel's keys are such holds: APR (BC), ALT (ARM), CLR (MAP), MENU (NRST) and PROC (TERR),
  each where the profile maps that function; the cheat sheet says what it is in the aircraft. ⇆ in NAV1, NAV2
  and CRS2, held, is the panel's NAV 1, NAV 2 or DME audio; in CRS1 and BARO the simulator's event for the
  marker audio or pitot heat, which an aircraft may ignore; in MODE the cabin light. The AP knob's push held
  is VNV; tapped in VS or FLC, it puts the rings on the rate or speed for 5 s, or back on the altitude (in
  another mode it leaves them on the altitude; in the Bonanza the tap does nothing, as the KAS 297B keeps that
  window itself). A detent while it is down lets go of it (neither the tap nor VNV), as a push comes easily
  with a turn of the rings; but, as with ⇆, a detent in the same report as the press reaches the profile
  first, so a push that comes with a single click still sends its tap. In FLC on the GFC 700 and GFC 500 the
  AP VS light blinks, as FLC has no light. VS held is FLC on the GFC 700 and GFC 500 (the GFC 500's IAS mode)
  and FD on the KFC 150 (with the autopilot off only, as on the panel). AP sends at once, as disengaging the
  autopilot cannot wait for the release, and NAV and VS too where they have no hold; HDG has one everywhere
  (the heading bug to the heading), so it sends on release.
- ⇆ in COM1 and COM2 has two holds: let go after 0.7 s, it is the COM 1 or COM 2 audio key of an audio panel,
  which turns listening to that radio on or off; held for 2 s, it is the MIC 1 or MIC 2 key at that moment,
  which picks the radio you talk on, and its release then sends nothing. So COM 2 can play the ATIS while you
  talk on COM 1. As on an audio panel, the radio you talk on stays heard, and picking it to talk on turns its
  audio on. A hold takes 0.7 s, so a flip-flop pressed a little slow does not turn a radio's audio off unseen.
- FMS1 and FMS2 are the panel's units 1 and 2, but in the G1000 NXi, DA40 and C182T profiles FMS1 is the PFD
  and FMS2 the MFD, as the G1000 numbers them: there ⇆ held with a ring zooms the PFD's inset map in FMS1,
  which shows only when the inset is on, and the MFD's map in FMS2. In the Black Square Bonanza, FMS1 is the
  primary selection of its tablet and FMS2 the secondary, every selection at once, as on the panel. With ⇆
  held, the outer ring is the GNS's map range and the GTN's volume (TDS's and PMS50's), and in FMS1 also the
  KLN 90B's left outer knob; the inner ring is the map range, and in FMS1 also the KLN 90B's left inner knob.
  On a GTN (TDS's or PMS50's) that range is its inner knob, which sets the range on a map page and works the
  knob on any other page. In the G1000 NXi and DA40 profiles VNAV is the GFC 700's VNV, as the IFR-1's legend
  reads, not the MFD's Detail softkey, and in the G3X the GFC 500's; the C182T's KAP 140 has no VNAV, so there
  VNAV is that softkey. In the Bonanza FMS1's VNAV is the vertical speed calculator ([VNV in the
  Bonanza](vnv-bonanza.md)).
- On TDS's GTN, in the GTN profile, MENU, CLR and ENT of FMS1 and FMS2 set its volume up and down and push its
  volume knob (squelch with COM selected, ident with NAV), as TDS's GTN takes those keys only on its
  touchscreen; in the Bonanza none do, as the volume keys are seldom used: there the outer ring with ⇆ held
  sets each GTN's volume.
- In the Bonanza, FMS1's MENU is also the GTN 750's HOME, and FMS2's the GTN 650's, held down for as long as
  MENU is, as TDS's GTN takes no MENU key (its Menu is on the touchscreen) and names its HOME key MENU in its
  events. The GTN times the press itself: a tap is HOME, and held 2 s it is HOME's long press, back to the
  map. MENU's tap stays the other navigators' MENU. In FMS1, its hold is NRST, the MD41's APR ARM beside the
  KLN 90B, so a hold of 0.7 s also arms the MD41's approach mode when the KLN 90B is fitted; in FMS2 it has no
  hold. COM2, NAV2, BARO and CRS2 do what FMS2 does, every other mode what FMS1 does.
- The Black Square Bonanza has more on the IFR-1 than on the panel's keys alone. Its keys are laid out for
  TDS's GTN 750Xi and 650Xi, which take only their bezel (HOME, D→, the knobs) from outside; the other
  selections of its tablet (GNS 530/430, PMS50's GTN, KLN 90B) keep the keys that cost the GTNs nothing.
  PMS50's GTN takes MENU, CLR, ENT and MSG as the keys its screen shows and PROC as its Procedures page (these
  with PMS50's Premium version), as on the panel, but for FMS1's CLR and ENT. ⇆ in HDG sets the HSI's course
  (the yellow arrow) to the heading with the heading bug. BARO's rings and ⇆ set both altimeters, the
  right-hand one to the left-hand one's setting, as the panel's BARO does. NAV held switches the HSI between
  NAV 1 and RNAV (GPSS, which CRS1 needs on RNAV), as the panel's amber NAV. APR held is the go-around (GA):
  the sim's TOGA event, which Black Square's guide gives for the throttle's GA button, in place of BC, as a
  back course is seldom flown; it works with TDS's GTN, not with Working Title's GNS, which has no go-around
  mode. BC goes on FMS1's CDI held, beside the navigation source, and the yaw damper on ⇆ held in HDG; HDG
  held syncs the HSI's course with the heading bug, as ⇆ in HDG does. In FMS1, where the Bonanza is mostly
  flown, OBS, MSG and FPL held do what HDG, NAV and APR held do, the keys in their positions: the heading bug
  to the heading, GPSS and the go-around; their taps stay the navigators' keys. The cockpit's functions go on
  keys: in FMS1, CLR and ENT are the EDM 800's STEP and LEAN FIND, side by side as its left and right buttons:
  a tap is a short press, sent as the key is let go, held 0.7 s a long press (the GNS 530's and PMS50's CLR
  and ENT give way, and CLR's amber MAP), and VNAV is the vertical speed calculator; in FMS2, VNAV steps the
  DME selector, and CLR and ENT are the GNS 430's (and PMS50's). Held in FMS2, ENT runs the KFC 150's
  self-test with the autopilot off, MSG opens or shuts the oxygen valve, FPL switches the tip tank transfer
  pumps (both off if either runs, else both on), OBS prop heat, CDI steps the fuel boost pump one position
  from where it is (off, low, high, off) and VNAV switches the air conditioner with its blower, as the guide's
  "Hardware Inputs & Outputs" and the project the Bonanza is flown with set them. The fuel selector stays in
  the cockpit.
- The COWS DA40 has its electric fuel pump on CDI held, the NG's fuel transfer pump on FPL held (the XLS
  ignores it) and pitot heat on OBS held, in FMS1 and FMS2 alike. BARO's rings and ⇆ set the standby altimeter
  with the PFD's, as the panel's BARO does. The Carenado C182T has its electric fuel pump on CDI held, in FMS1
  and FMS2 alike, and its inner ring in XPDR with ⇆ held dims its two cabin lights, as on the panel.
- The KAP 140's VS key leaves ALT hold for VS, as the panel's does; it has no hold.
- The squawk goes a digit at a time: the outer ring selects the digit, clockwise to the next, stopping at 4,
  counter-clockwise back, stopping at 1, so a turn far counter-clockwise always finds digit 1; the inner ring
  steps that digit (the simulator's XPNDR_1000_INC and the like, as the panel's), the others kept. Every
  change of mode starts the entry at digit 1 again. To squawk 4512 from 7000: inner ring to 4, outer one
  detent, inner to 5, outer, inner to 1, outer, inner to 2. ⇆ tapped in XPDR squawks the VFR code, and tapped
  again the code before; the IFR-1 has no IDENT, which a tap sent too easily, and unseen. Only a quick tap
  counts: ⇆ held 0.7 s or longer and let go without a turn sends nothing, so a press for the dimmers given up
  leaves the code alone. 7000 on the display is easy to notice where a stray IDENT was not. ⇆ tapped after an
  entry squawks VFR over the code just set: tap it again to bring that code back. The knob push in XPDR shifts
  to MODE, whose rings take the transponder one way each however far they turn: clockwise from standby or off
  to ALT, counter-clockwise from ALT or on to standby; ⇆ there toggles the VFR code too. Push the knob again
  to come back to XPDR.
- The rings send one step per detent, without acceleration. MobiFlight passes on every detent of a fast spin;
  whether the sim keeps up is to check.
- D→, MENU, CLR and ENT, the keys on the right, do in every other mode what they do in FMS1, but in COM2, NAV2
  and their shifted modes (BARO, CRS2) what they do in FMS2 (MobiFlight 11.3.1.5 reports them in every mode).
  So both units' keys are at hand without a change of mode, the second unit's in the modes of the second
  radios, and in the Bonanza, CLR and ENT are the EDM 800's in every mode but FMS2, COM2, NAV2, BARO and CRS2.
- MobiFlight sends a key's release to the mode the IFR-1 is in when the key comes up, and a hold to the button
  the key went down on. A change of mode, or leaving shift with the knob push, lets go of ⇆ and of every key
  with a hold, so one still held then sends nothing, neither held on nor let go (but the key-up of a GTN key
  it holds down, as below); entering shift lets go of ⇆, so a hold of COM1 or COM2 sends nothing in HDG or
  BARO. A key on the right does the same in a mode and its shifted mode, so one held as the knob push enters
  shift sends its tap or hold as before. A key of TDS's GTN held while changing mode stays down in the GTN
  until pressed again, but for D→, MENU, CLR and ENT let go in a mode where they are the same GTN's keys; its
  key-up never reaches the other GTN.

What the IFR-1 has no control for, of the panel's functions: in every profile the transponder's IDENT, 121.5
and the ADF, including its ident audio, and the maps' pan and pointer; the COM volume in the GNS and Bonanza
profiles; in the Bonanza, the GTNs' volume push, the GNS 530's CLR, ENT, MAP (CLR held long) and VNAV and
PMS50's GTN 750's CLR and ENT (FMS1's CLR and ENT are the EDM 800's, its VNAV the vertical speed calculator),
the MD41's lamp test, the KLN 90B's left CRSR, the KR 87's keys and the weather radar; the GFC 700's and GFC
500's FD, YD and LVL; in the G1000 NXi and DA40 profiles the MFD's Detail softkey. The cheat sheets mark every
control that does nothing in a profile, with the reason.

[vnv]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav
