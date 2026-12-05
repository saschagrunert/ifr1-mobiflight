# MobiFlight profiles for the Octavi IFR-1

MobiFlight profiles for the Octavi IFR-1, a desktop knob and key box with eight modes, for the aircraft of the
[Avionics Panel][panel]'s [ready profiles][panel-profiles]. Each IFR-1 profile sends what the panel's profile of
the same name sends: the profiles' tables (`mobiflight/families/`) are a copy of the panel's, kept in step with
them ([Keeping in step with the panel](#keeping-in-step-with-the-panel)). They are for MSFS 2024 with MobiFlight
11.3 or newer on Windows (11.3.1.5 or newer for the keys on the right outside FMS1 and FMS2). They are not yet
tried on the device; the Black Square Bonanza, COWS DA40 and Carenado C182T will be tried first
([To check on the device](#to-check-on-the-device)).

## Downloads

From the release [Latest build][rolling], one project per profile, and [avionics-panel-ifr1-cards.zip][cards]
with each profile's card (the events every control sends) and cheat sheet. The cheat sheet draws the IFR-1 with a
box of plain words for each control round it and a line from each box to its control: a mode key's box says what
the rings, the knob push and ⇆ do in that mode and in its shifted mode, and the boxes of the keys on the right and
below say what each does in FMS1, FMS2 and the other modes.

| Profile | Project |
| --- | --- |
| Black Square Bonanza | [avionics-panel-ifr1-black-square-bonanza.mfproj][p-bonanza] |
| Carenado C182T | [avionics-panel-ifr1-carenado-c182t.mfproj][p-c182t] |
| COWS DA40 | [avionics-panel-ifr1-cows-da40.mfproj][p-da40] |
| G1000 NXi | [avionics-panel-ifr1-g1000.mfproj][p-g1000] |
| GFC 500 and G3X Touch | [avionics-panel-ifr1-g3x.mfproj][p-g3x] |
| GNS 530/430 | [avionics-panel-ifr1-gns.mfproj][p-gns] |
| TDS GTN 750Xi/650Xi | [avionics-panel-ifr1-gtn.mfproj][p-gtn] |

Extract the cards zip and open its `index.html`, which lists every card and cheat sheet with the commit of the
download in their titles. Open one in a browser and print it on A4 in landscape (on Letter, scaled to fit the
page).

## Setting up

1. Install MobiFlight 11.3 or newer (the profiles are made for 11.3.1.5; before it, D→, MENU, CLR and ENT do
   nothing outside FMS1 and FMS2, as MobiFlight reports them only there). Every command goes through
   MobiFlight's WASM module in the sim's Community folder: when MobiFlight offers it, choose Install Now with
   the sim closed.
2. Quit Octavi's own plugin and keep it from starting with the sim. Only one program can open the IFR-1 at a
   time: with the plugin or Octavi's configuration tool running, MobiFlight sees no input.
3. Plug in the IFR-1 and open the downloaded profile in MobiFlight (File, Open). MobiFlight binds it to the
   connected IFR-1 by itself, by the name the IFR-1 gives itself. Octavi's registry fix for the IFR-1's GUID
   is not needed; the profile carries the GUID that fix sets, so with it applied the two should match without
   binding. Two IFR-1s on one PC are not supported.
4. Start a flight with the avionics on and choose Run. In COM1, turn the inner ring one detent: COM 1's
   standby frequency must step by one channel.
5. Save the project (File, Save).

If the frequency does not step:

- Octavi's plugin or configuration tool still runs (step 2): MobiFlight then shows no input from the IFR-1.
- MobiFlight's WASM module is missing from the Community folder: install it from MobiFlight with the sim
  closed (step 1).
- The IFR-1 was not plugged in when the project opened: plug it in and open the project again.
- MobiFlight shows the IFR-1 as missing: bind it in Extras, Controller Bindings. MobiFlight takes an IFR-1 that
  names itself "Octavi" as well as "IFR1", but binds a project by the name and GUID it carries.

The AP keys' lights are meant to show the autopilot's modes in every mode of the IFR-1, from the sim's
autopilot flags ([To check on the device](#to-check-on-the-device)). The flash of the mode key in shift is
MobiFlight's own and needs the IFR-1's firmware 1.2 or newer, which Octavi offers as early access only.

MobiFlight runs one project at a time, and a project holds several profiles, each on a tab of its own: to fly
the panel and the IFR-1 together, add the IFR-1's profile to the panel's project as a tab, with the + beside
the tabs, From existing project (the panel's [Generated profiles][panel-profiles]).

For another VFR code than 7000, as 1200 in the US, write the profile with that code: `py -m mobiflight --ifr1
cows-da40 --vfr 1200` in a terminal in the repository's folder (`python3` on Linux and macOS) writes
`avionics-panel-ifr1-cows-da40.mfproj` ([Building](#building)). Or change `7000` in the project's `XPDR_TOG` and
`XPDR^_TOG` items, where it stands once in each (without leading zeros: 0400 is `400`), as for the panel (its
[Generated profiles][panel-profiles]).

## What each control does

| Mode | Outer / inner ring | ⇆ | Knob push, keys |
| --- | --- | --- | --- |
| COM1, COM2 | MHz / kHz of COM 1 / COM 2 | tap: flip-flop; let go after 0.7 s: COM 1 / COM 2 audio (listen; stays on while you talk on it); held 2 s: talk on COM 1 / COM 2, and listen | shift |
| HDG (COM1 shifted) | heading bug 10° (ten 1° steps) / 1° | heading bug to the heading (in the Bonanza the HSI's course too); held, in the Bonanza: yaw damper | shift back |
| BARO (COM2 shifted) | altimeter setting on both rings; in the Bonanza of both altimeters, in the DA40 of the PFD and the standby | tap: STD; again: the setting before, where the panel does so (in the Bonanza both altimeters, in the DA40 the PFD and the standby); hold: pitot heat | shift back |
| NAV1, NAV2 | MHz / kHz of NAV 1 / NAV 2 | tap: flip-flop; hold: NAV 1 / NAV 2 audio (ident) | shift |
| CRS1 (NAV1 shifted) | course 10° (ten 1° steps, in the G3X one 10° step) / 1°: in the G1000 NXi, DA40, C182T and G3X profiles the CDI's course, else NAV 1's | tap: the course to the VOR or LOC; hold: marker audio | shift back |
| CRS2 (NAV2 shifted) | NAV 2 course 10° (ten 1° steps) / 1° | tap: NAV 2's course to the VOR or LOC; hold: DME audio | shift back |
| FMS1, FMS2 | the unit's FMS knob; ⇆ held: its map range, where the profile has one (the G3X has none), the outer ring on a GTN its volume | tap: the unit's HOME, where it has one | CRSR; D→, MENU, CLR, ENT and CDI, OBS, MSG, FPL, VNAV (in the G1000 NXi and DA40 profiles the GFC 700's VNV, in the Bonanza's FMS1 the vertical speed calculator), PROC; held CLR, MENU, PROC: MAP, NRST, TERR; each where the profile has it (in the Bonanza's FMS1, CLR and ENT are the EDM 800's, held its long press, and OBS, MSG and FPL held what HDG, NAV and APR hold below them) |
| AP | selected altitude 1000 ft / 100 ft; ⇆ held: the inner ring is the panel's UP and DN (the held altitude, VS, IAS or pitch, by autopilot; on the GFC 700 and GFC 500 clockwise is a faster FLC, though the panel's UP, nose up, slows it), the outer ring five of them at once (500 ft/min in VS, 5 kt in FLC, five pitch steps in pitch hold, in ALT hold five altitude steps on the KAP 140 and KFC 150, in the Bonanza 500 ft of the altitude its UP and DN step, [to check](https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav)). For 5 s after VS engages with the autopilot or the flight director (on the KAP 140, which has none, the autopilot), or FLC on the GFC 700 and GFC 500, from any key or VNV, the other way round: the rings set the rate or speed without ⇆ (inner 100 ft/min or 1 kt, outer 500 ft/min or 5 kt) and the altitude to level off at with ⇆ held, in a climb too. Each turn restarts the 5 s, and so does ⇆ held; after them, or as soon as the mode ends, the rings set the altitude again | none: it only modifies the rings | tap, in VS or FLC: the rings on the rate or speed for 5 s, or back to the altitude; held: VNV |
| XPDR | the squawk, a digit at a time, as on the panel: the outer ring selects the digit (1 to 4, stopping at both ends; every entry starts at digit 1), the inner ring steps it 0 … 7; ⇆ held: panel dimmer / flood dimmer (the C182T's cabin lights), where the profile knows the aircraft's | tap: VFR and back | shift: MODE |
| MODE (XPDR shifted) | either ring: clockwise ALT (from standby or off), counter-clockwise standby | tap: VFR and back; hold: cabin light | shift back |
| Every mode but FMS1 and FMS2 | | | D→, MENU, CLR, ENT: as in FMS1, but in COM2, NAV2, BARO and CRS2 as in FMS2; AP, HDG (held: heading bug to the heading; in the Bonanza the HSI's course too), NAV (in the Bonanza held: GPSS), APR (held: BC; in the Bonanza GA), ALT (held: ARM), VS (held: FLC on the GFC 700 and GFC 500, FD on the KFC 150), each where the profile has it |

- ⇆ in FMS1, FMS2, AP and XPDR: held while turning a ring, the ring does what follows "⇆ held" and ⇆ sends
  nothing when let go. Otherwise ⇆ sends its tap when let go, however long it was held (in XPDR only within
  0.7 s). Press ⇆ first, then
  turn: a detent that comes with the press, in the same report of the IFR-1, reaches the profile before it
  (MobiFlight 11.3.1), so that detent does what it does without ⇆, and ⇆ let go at once then sends its tap,
  unless the ring turned again. For that reason ⇆ has no hold in these modes, and in AP no tap either: a hold
  or tap there, as LVL or FLC, would come with a turn meant for the ring.
- A key with a hold sends its hold at once when held 0.7 s, while still down, and its own function on a tap,
  when let go; let go after the hold, it sends nothing more, but for a GTN key it holds down (the Bonanza's
  MENU, below), which it lets go of, and for the KAP 140's VNV (the AP knob's push
  held in the C182T, GNS and GTN profiles), which sets its rate again then, as the panel's VNV does (not if
  the mode changed with it still down: press VNV again then, as MobiFlight's message on a change of mode has
  no room for it). The amber functions of the panel's keys are such holds: APR (BC), ALT (ARM), CLR (MAP),
  MENU (NRST) and PROC (TERR), each where the profile maps that function; the cheat sheet says what it is in
  the aircraft. ⇆ in NAV1, NAV2 and CRS2, held, is the panel's NAV 1, NAV 2 or DME audio; in CRS1 and BARO the
  simulator's event for the marker audio or pitot heat, which an aircraft may ignore; in MODE the cabin light.
  The AP knob's push held is VNV; tapped in VS or FLC, it puts the rings on the rate or speed for 5 s, or back
  on the altitude (in another mode it leaves them on the altitude). A detent while it is down lets go of it
  (neither the tap nor VNV), as a push comes easily with a turn of the rings; but, as with ⇆, a detent in the
  same report as the press reaches the profile first, so a push that comes with a single click still sends its
  tap. In FLC on the GFC 700 and GFC 500 the AP VS light blinks, as FLC has no light. VS held is FLC on the
  GFC 700 and GFC 500 (the GFC 500's IAS mode) and FD on the KFC 150 (with the autopilot off only, as on the
  panel). AP sends at once, as disengaging the autopilot cannot wait for the release, and NAV and VS too where
  they have no hold; HDG has one everywhere (the heading bug to the heading), so it sends on release.
- ⇆ in COM1 and COM2 has two holds in place of 121.5: let go after 0.7 s, it is the panel's COM 1 or COM 2
  audio, which turns listening to that radio on or off; held for 2 s, it is the panel's MIC 1 or MIC 2 at that
  moment, which picks the radio you talk on, and its release then sends nothing. So COM 2 can play the ATIS
  while you talk on COM 1. As on an audio panel, the radio you talk on stays heard, and picking it to talk on
  turns its audio on. A hold is twice the panel's 0.35 s, so a flip-flop pressed a little slow does not turn a
  radio's audio off unseen.
- FMS1 and FMS2 are the panel's units 1 and 2, but in the G1000 NXi, DA40 and C182T profiles FMS1 is the PFD
  and FMS2 the MFD, as the G1000 numbers them (the panel's unit 1 is the MFD): there ⇆ held with a ring zooms
  the PFD's inset map in FMS1, which shows only when the inset is on, and the MFD's map in FMS2. In the Black
  Square Bonanza, FMS1 is the primary selection of its tablet and FMS2 the secondary, every selection at once,
  as on the panel. With ⇆ held, the outer ring is the GNS's map range and the GTN's volume (TDS's and
  PMS50's), and in FMS1 also the KLN 90B's left outer knob; the inner ring is the map range, and in FMS1 also
  the KLN 90B's left inner knob. On a GTN (TDS's or PMS50's) that range is its inner knob, which sets the
  range on a map page and works the knob on any other page. In the G1000 NXi and DA40 profiles VNAV is the GFC
  700's VNV, as the IFR-1's legend reads, not the MFD's Detail softkey the panel's amber VNAV is there; the
  C182T's KAP 140 has no VNAV, and its VNAV stays the softkey. In the Bonanza FMS1's VNAV is the vertical
  speed calculator ([VNV in the Bonanza](#vnv-in-the-bonanza)).
- On TDS's GTN, in the GTN profile, MENU, CLR and ENT of FMS1 and FMS2 set its volume up and down and push its
  volume knob (squelch with COM selected, ident with NAV), as TDS's GTN takes those keys only on its
  touchscreen; in the Bonanza none do, as the volume keys are seldom used: there the outer ring with ⇆ held
  sets each GTN's volume.
- In the Bonanza, FMS1's MENU is also the GTN 750's HOME, held down for as long as MENU is, as TDS's GTN takes
  no MENU key (its Menu is on the touchscreen) and names its HOME key MENU in its events. The GTN times the
  press itself: a tap is HOME, and held 2 s it is HOME's long press, back to the map. MENU's tap stays the
  other navigators' MENU, and its hold NRST, the MD41's APR ARM beside the KLN 90B, so a hold of 0.7 s also
  arms the MD41's approach mode when the KLN 90B is fitted. In every other mode but FMS2, COM2, NAV2, BARO and
  CRS2, MENU does the same.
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
  and ENT give way, and CLR's amber MAP), and VNAV is the vertical speed calculator; in FMS2, VNAV steps the DME
  selector, and CLR and ENT are the GNS 430's (and PMS50's). Held in FMS2, MENU runs the KFC 150's self-test
  with the autopilot off, MSG opens or shuts the oxygen valve, FPL switches the tip tank transfer pumps (both
  off if either runs, else both on), OBS prop heat, CDI steps the fuel boost pump one position from where it
  is (off, low, high, off) and VNAV switches the air conditioner with its blower, as the guide's "Hardware
  Inputs & Outputs" and the project the Bonanza is flown with set them. The fuel selector stays in the
  cockpit.
- The COWS DA40 has its electric fuel pump on CDI held, the NG's fuel transfer pump on FPL held (the XLS
  ignores it) and pitot heat on OBS held, in FMS1 and FMS2 alike. BARO's rings and ⇆ set the standby
  altimeter with the PFD's, as the panel's BARO does. The Carenado C182T has its electric fuel
  pump on CDI held, in FMS1 and FMS2 alike, and its inner ring in XPDR with ⇆ held dims its two cabin lights,
  as on the panel.
- The KAP 140's VS key leaves ALT hold for VS, as the panel's does; it has no hold.
- The squawk goes a digit at a time, as on the panel: the outer ring selects the digit, clockwise to the next,
  stopping at 4, counter-clockwise back, stopping at 1, so a turn far counter-clockwise always finds digit 1;
  the inner ring steps that digit (the simulator's XPNDR_1000_INC and the like, as the panel's), the others
  kept. Every change of mode starts the entry at digit 1 again. To squawk 4512 from 7000: inner ring to 4,
  outer one detent, inner to 5, outer, inner to 1, outer, inner to 2. ⇆ tapped in XPDR squawks the VFR code,
  and tapped again the code before; the IFR-1 has no IDENT, which a tap sent too easily, and unseen (the
  panel's keeps it). Only a quick tap counts: ⇆ held 0.7 s or longer and let go without a turn sends nothing,
  so a press for the dimmers given up leaves the code alone. 7000 on the display is easy to notice where a
  stray IDENT was not. Unlike the panel's VFR, which right after a digit is IDENT, ⇆ tapped after an entry
  squawks VFR over the code just set: tap it again to bring that code back. The knob push in XPDR shifts to
  MODE, whose rings take the transponder one way each however far they turn: clockwise from standby or off to
  ALT, counter-clockwise from ALT or on to standby; ⇆ there toggles the VFR code too. Push the knob again to
  come back to XPDR.
- The rings send one step per detent, without the panel's quick turn. MobiFlight passes on every detent of a
  fast spin; whether the sim keeps up is to check.
- D→, MENU, CLR and ENT, the keys on the right, do in every other mode what they do in FMS1, but in COM2,
  NAV2 and their shifted modes (BARO, CRS2) what they do in FMS2 (MobiFlight 11.3.1.5 reports them in every
  mode). So both units' keys are at hand without a change of mode, the second unit's in the modes of the
  second radios, and in the Bonanza, CLR and ENT are the EDM 800's in every mode but FMS2, COM2, NAV2, BARO
  and CRS2.
- MobiFlight sends a key's release to the mode the IFR-1 is in when the key comes up, and a hold to the button
  the key went down on. A change of mode, or leaving shift with the knob push, lets go of ⇆ and of every key
  with a hold, so one still held then sends nothing, neither held on nor let go (but the key-up of a GTN key it
  holds down, as below); entering shift lets go of ⇆,
  so a hold of COM1 or COM2 sends nothing in HDG or BARO. A key on the right does the same in a mode and its
  shifted mode, so one held as the knob push enters shift sends its tap or hold as before. A key of TDS's GTN
  held while changing mode stays down in the GTN until pressed again, but for D→, MENU, CLR and ENT let go in
  a mode where they are the same GTN's keys; its key-up never reaches the other GTN.

What the IFR-1 has no control for, of the panel's functions: in every profile the transponder's IDENT, 121.5
and the ADF, including its ident audio, and the maps' pan and pointer; the COM volume in the GNS and Bonanza
profiles; in the Bonanza, the GTNs' volume push, the GNS 530's CLR, ENT, MAP (CLR held long) and VNAV and
PMS50's GTN 750's CLR and ENT (FMS1's CLR and ENT are the EDM 800's, its VNAV the vertical speed calculator),
the MD41's lamp test, the KLN 90B's left CRSR, the KR 87's keys and the weather radar; the GFC 700's and GFC
500's FD, YD and LVL; in the G1000 NXi and DA40 profiles the MFD's Detail softkey. The cheat sheets mark every
control that does nothing in a profile, with the reason.

## VNV in the Bonanza

The KFC 150 has no VNAV and the GTNs drive none through it, so VNV is a vertical speed calculator ([VNV without
VNAV](https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav)): one press works out the vertical speed that reaches the KAS 297B's
selected altitude at the GTN's active waypoint, up or down, sets it and engages VS. Then it works the rate out
anew every 30 s, while the IFR-1's profile runs, which gets close to following a path.

1. Fly with the autopilot engaged, in ALT hold or any other mode (not on a glideslope).
2. In AP, turn the rings to the altitude to reach (outer 1000 ft, inner 100 ft), on the KAS 297B; within 5 s
   of VS engaging, hold ⇆ while turning, as the rings set the rate then.
3. On the GTN 750 make the fix where you want to be at that altitude the active waypoint: D→ to it, or fly
   the flight plan's leg to it.
4. Press VNAV in FMS1 (the key over ALT), or hold the AP knob's push for 0.7 s in AP. The KAS 297B shows the
   rate for 2 s and the KFC 150 enters VS; the KAS 297B captures the altitude at the end.
5. Every 30 s VNV sets the rate again from the distance and ground speed left; the AP VS light blinks while it
   does. It stops when the altitude is captured or VS ends, when you set the rate yourself (the AP rings for
   5 s after VS engages, VNV's own VS too, or after a tap of the knob push: inner 100 ft/min, outer
   500 ft/min), and with 100 ft or less to go or the waypoint passed, first easing
   a descent to 300 ft/min or levelling a climb off; the AP VS light then shows VS steady again. Press VNAV
   again to start it anew.

The rate is rounded to 100 ft/min and kept between 300 and 1500 ft/min down or 300 and 2000 ft/min up. VNV
guards the airspeed by the Bonanza's own speeds in the sim: a climb only at 1.3 times the stall speed or
faster, a descent only below 95 % of Vne; a recalculated climb that slows below that levels off (0 ft/min),
and a descent that reaches it eases to 300 ft/min, and VNV stops. VNV sets nothing within 100 ft of the
selected altitude, without a distance from the GTN (no active waypoint), or at 30 kt or less over the ground.

## To check on the device

- Bonanza with TDS's GTN 750Xi: MENU in FMS1 tapped shows the GTN's HOME page, and held 2 s its map. The
  profile sends HOME's key-down on the press and its key-up on the release, as the panel's HOME does; if
  holding it does nothing more than a tap, TDS's GTN does not time a press from its events, and the long
  press needs its own event: look in developer mode (Tools, Behaviors) at the `LONG_CLICK_CODE` of
  `TDSGTNXI_750_HOME`.
- With MobiFlight 11.3.1.5 or newer, D→, MENU, CLR and ENT in COM1 do what they do in FMS1, and in COM2 what
  they do in FMS2.
- In COM1, a fast spin of 20 detents steps exactly 20 channels; so do HDG, CRS1 and CRS2's outer rings, which
  send ten 1° steps a detent (but CRS1's in the G3X), and the dimmers and the Bonanza's BARO rings, which read
  the sim's value and write a new one each detent. With firmware 1.2, the mode key flashes only while shifted.
- The squawk's inner ring steps only the digit selected: XPNDR_1_INC on 7007 gives 7000, not 7010, and the
  other digit events alike (the panel's digits send the same events). If a digit carries into the next, the
  IFR-1's and the panel's squawk digits both need XPNDR_SET of the whole code instead.
- The holds: 0.7 s feels right, neither a tap taken for a hold nor a hold that keeps one waiting; the hold goes
  out while the key is still down, and nothing when it comes up.
- The AP lights: the G1000 NXi lights HDG, NAV and APR in those modes (if it sets the sim's flags for them);
  the KAP 140's NAV and APR armed or captured; the KFC 150's modes on the sim's flags, or Black Square's own.
- The lights go out when the sim closes or MobiFlight stops.
- The AP outer ring with ⇆ held: five steps of UP or DN sent at once take five steps, on the Garmin autopilots
  and the KFC 150 (the sim's increment events) and on the KAP 140, whose KAP140.js handles each push: if it
  sets the rate from the sim's value plus 100, five pushes in one go read the same value and take one step.
- The AP rings' 5 s: VS or FLC entered from the panel, the cockpit or VNV opens them as the IFR-1's keys do,
  and the knob push's tap works as it is let go, on the AP Master light's next run. Both go through the AP
  Master light's code, which MobiFlight runs over and over; the window runs on the sim's clock, so at a higher
  sim rate it is shorter, and it stays open while the sim is paused. On the KAP 140, engaging the autopilot
  enters VS, so the rings set the rate for the first 5 s after it.
- A bounce of the knob push (shift on and off at once, reported with MobiFlight) lets go of a ⇆ or key with a
  hold held meanwhile in COM1, COM2, NAV1, NAV2 or XPDR or their shifted modes: MobiFlight sends the same
  button for leaving shift as for a change of mode.
- ⇆ held in CRS1: the aircraft takes the simulator's marker audio event (Black Square's guide has it for the
  Bonanza); in BARO, the pitot heat event in the G1000 NXi, G3X, GNS and GTN profiles (the Bonanza, DA40 and
  C182T projects already send it).
- ⇆ pressed with a ring turned at once, in FMS1, FMS2, AP and XPDR: how often the IFR-1 reports the press and
  a detent together, which sends the detent without ⇆ and, with no further turn, ⇆'s tap when let go. In XPDR
  that detent changes a digit unseen and ⇆ then squawks VFR, keeping the changed code, which a second tap
  brings back: check the code after it. If it happens, the dimmers leave XPDR's ⇆ layer.
- Fast spins: MobiFlight sends each detent of a report as its own command at once, so several may read the
  same value of the sim in one frame and step it once (BARO, the dimmers, the G3X's 10° course step); if the
  fast spin above loses detents, those rings step from a value of their own instead. In the DA40, check that
  the standby altimeter ends where the PFD does after a fast spin of BARO and a few slow detents (with the PFD
  in hPa within 0.025 inHg of it; on the panel's BARO knob too).
- COM1 and COM2: ⇆ let go after 0.7 s and before 2 s turns only that radio's audio on or off, and held for 2 s
  picks only the radio to talk on, while still held, with nothing more on its release.
- MODE: each ring takes the transponder to ALT clockwise and to standby counter-clockwise in every profile.
- KAP 140 (C182T, GNS, GTN): VNV held from ALT hold keeps the rate it set once let go, after the autopilot
  code entered VS a frame late (as the panel's, [VNV without
  VNAV](https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav)).
- KAP 140 (C182T, GNS, GTN): the VS key sends AP_PANEL_VS_ON past the KAP 140's own keys; its display shows VS
  and not ALT after it.
- Bonanza: VS held takes the KFC 150's FD (the simulator's TOGGLE_FLIGHT_DIRECTOR, which Black Square's guide
  does not list).
- VFR (⇆ in XPDR and MODE, and the panel's VFR key): squawks 7000 and ALT, and pressed again the code before.
  The code goes to XPNDR_SET packed a digit to a hex digit (0x7000); it once showed 1350, the sim having passed
  7000 unconverted. If the code before does not come back, the sim does not give the code as its digits in
  `(A:TRANSPONDER CODE:1, number)`: watch that variable in developer mode while the transponder shows 1200.
- Bonanza: VNV (FMS1's VNAV, or the AP knob's push held) from ALT hold with the altitude set 3000 ft lower on
  the KAS 297B and a GTN waypoint 10 nm ahead enters VS at a rate down. If nothing happens, the selected
  altitude is not in `AUTOPILOT ALTITUDE LOCK VAR:1` in ALT hold: in the sim's developer mode (Tools,
  Behaviors, LocalVariables) look for the KAS 297B's selected altitude among the L: variables (`kas297b`,
  `Preselect`).
- The AP rings set the rate for 5 s after VS engages, on the sim's AUTOPILOT VERTICAL HOLD flag with the
  autopilot or the flight director on (the KFC 150, the GFC 700 and the GFC 500; the KAP 140, which has no
  flight director, with the autopilot on), and the speed after FLC on the GFC 700 and GFC 500 (AUTOPILOT
  FLIGHT LEVEL CHANGE). The AP Master light's code watches for the change, as MobiFlight runs it over and
  over, and the window runs on the sim's clock (`E:SIMULATION TIME`). If they still set the altitude, look at
  the AP VS light, which reads the VS flag (and blinks on the FLC flag): dark in VS, the aircraft keeps VS to
  itself (in the Bonanza, the KAS 297B's `L:var_VsAdjustMode` may tell it); and in developer mode at
  `L:AvPanelIFR1_APWindow`, the sim's time the window closes at.
- Bonanza: with the two altimeters set apart, the right-hand one is the simulator's altimeter 2 and takes
  KOHLSMAN_SET's two parameters in the order the profile gives them (index, then the setting); either BARO
  ring sets both to the same setting; ⇆ tapped twice sets both to STD and back to the setting before, as the
  panel's BARO does. The rings step 0.01 inHg; with the sim in hPa, the setting moves 1 hPa about every third
  detent.
- Bonanza: CRS2 turns NAV 2's indicator; CRS1 with the HSI on RNAV (NAV held); ⇆ in HDG turns the HSI's course
  to the heading.
- Bonanza: CLR and ENT in FMS1 tapped press the EDM 800's STEP and LEAN FIND, held 0.7 s their long press; the
  outer ring with ⇆ held sets TDS's and PMS50's volume.
- Bonanza with PMS50's GTN 650: which prefix it takes, `GTN650_` (Black Square's guide) or `GTN650_2_`
  (PMS50's list for a GTN on COM 2); the profile sends both. MENU, CLR, ENT, MSG and PROC on PMS50's GTN.
- Bonanza: ⇆ held in HDG switches the yaw damper (the sim's YAW_DAMPER_TOGGLE, if the Bonanza has one); FMS1's
  CDI held engages BC.
- Bonanza in FMS1: OBS held syncs the heading bug, MSG held switches GPSS, FPL held starts the go-around, as HDG,
  NAV and APR held do in the other modes.
- VNV's recalculation: the AP VS light blinks once a second while VNV follows in VS, and the rate changes every
  30 s. If the light stays steady or dark, watch in developer mode `L:AvPanel_VNV` (1 while VNV follows) and the
  sim's clock `E:SIMULATION TIME`, which the blinking and the 30 s timer read.
- Bonanza: APR held starts the KFC 150's go-around with TDS's GTN 750 (AUTO_THROTTLE_TO_GA), and the GTN
  sequences into the missed approach.
- Bonanza: the oxygen valve from FMS2's MSG held.
- TDS's GTN takes the tap of ⇆ in FMS1 and FMS2, sent down and up at once, as HOME.
- Flying the panel and the IFR-1 together, both profiles in one MobiFlight project.

## Building

Python 3.10 or newer, with no other package: from the repository's folder,

```
python3 -m mobiflight --ifr1 g1000 [--vfr 1200] [-o OUT.mfproj] [--stamp TEXT]
python3 -m mobiflight --cards avionics-panel-ifr1-cards.zip [--tag TAG]
python3 -m mobiflight --list
```

(`py` in place of `python3` on Windows). `--list` lists the profiles; a project's name ends in the commit of the
files in a release's source code (`mobiflight/version.py`, which `git archive` fills in), or in what `--stamp`
gives. The tests and the lint run with `python3 -m pytest` (pytest) and `ruff check .`; the cards' print test
needs Playwright for Python with Chromium, and is skipped without it.

## Keeping in step with the panel

The IFR-1's profiles are translations of the panel's: each IFR-1 control names the panel button whose codes it
sends (`mobiflight/ifr1.py`). So these files are copies of the [Avionics Panel][panel]'s, at the same paths
there, with what the IFR-1 has no use for (the panel's joysticks, its projects and parts, its own card and cheat
sheet) left out:

- `mobiflight/families/`, the profiles' tables and the parts they are joined from;
- `mobiflight/buttonmap.py`, the panel's `firmware/buttonmap.py`, by whose button names the tables go;
- `mobiflight/profile.py`, `card.py`, `sheet.py` and `sheet_text.py`, the parts of the panel's project, card and
  cheat sheet the IFR-1's take;
- `tests/rpn.py`, `tests/key_events.txt`, `tests/inputs.txt` and the tests of the tables in
  `tests/test_mobiflight.py`.

A change to a profile's tables goes into both repositories; the IFR-1's tests check that every IFR-1 control
still sends its panel source's code, and that every event and variable is one its source names.

[panel]: https://github.com/saschagrunert/avionics-panel
[panel-profiles]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#generated-profiles
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[cards]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-cards.zip
[p-bonanza]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-black-square-bonanza.mfproj
[p-da40]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-cows-da40.mfproj
[p-c182t]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-carenado-c182t.mfproj
[p-g1000]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-g1000.mfproj
[p-g3x]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-g3x.mfproj
[p-gns]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-gns.mfproj
[p-gtn]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-gtn.mfproj
