# To check on the device

What the profiles are not yet tried for on the device, and what to look at if one does not work. Only the
Bonanza's VNV has been flown, from VNAV and the AP knob's push alike: from ALT hold it entered VS at the KAS
297B's former rate until a second press set its own, which one press now does (below).

## First flight

Five checks that show the profile is loaded and bound to the IFR-1, before the rest:

1. COM1's inner ring steps COM 1's standby frequency by one channel a detent.
2. ⇆ tapped in COM1 swaps COM 1's frequencies.
3. A hold: turn the heading bug away, then hold HDG in COM1 for 0.7 s: the bug goes to the heading while the
   key is still down, and nothing happens when it comes up.
4. The AP lights: AP Master lights with the autopilot on, and HDG with it in HDG.
5. ⇆ tapped in XPDR squawks 7000 (or the code `--vfr` gave) and ALT; tapped again, the code before.

## All profiles

- With MobiFlight 11.3.1.5 or newer, D→, MENU, CLR and ENT in COM1 do what they do in FMS1, and in COM2 what
  they do in FMS2.
- In COM1, a fast spin of 20 detents steps exactly 20 channels; so do HDG, CRS1 and CRS2's outer rings, which
  send ten 1° steps a detent (but CRS1's in the G3X), and the dimmers and the Bonanza's BARO rings, which read
  the sim's value and write a new one each detent. With firmware 1.2, the mode key flashes only while shifted.
- BARO's outer ring steps the altimeter setting ten of the inner ring's steps a detent: ten of the PFD's BARO
  events in the G1000 NXi, DA40 and C182T, ten of the sim's KOHLSMAN_INC in the G3X, GNS and GTN, and 0.10
  inHg on both altimeters at once in the Bonanza. Check that a detent moves the setting 10 hPa or 0.10 inHg,
  ten times as far as an inner one, in a slow turn and a fast spin: in the G1000 NXi, DA40 and C182T the ten
  events go out in one code. Try one isolated clockwise detent from 29.90 inHg or 1000 hPa. Expect 30.00 inHg
  or 1010 hPa (in the Bonanza, always 0.10 inHg a detent, about 1003 hPa). A single step suggests the NXi used
  the same cached setting for the whole burst.
- The squawk's inner ring steps only the digit selected: XPNDR_1_INC on 7007 gives 7000, not 7010, and the
  other digit events alike.
  - If a digit carries into the next, the squawk digits need XPNDR_SET of the whole code instead.
- The holds: 0.7 s feels right, neither a tap taken for a hold nor a hold that keeps one waiting; the hold
  goes out while the key is still down, and nothing when it comes up.
- The lights go out when the sim closes or MobiFlight stops.
- With the AP rings on altitude in the G1000 NXi, DA40 and G3X, and an altitude already selected, turn the
  inner ring 12 detents at a moderate speed in each direction. Expect 1200 ft each way. Check that the last
  steps stay at 100 ft. In a fast spin detents within one frame are lost, by Working Title's source.
  - Before an altitude is selected, after the avionics power up, VS held (FLC, IAS) should do nothing and the
    first detent of either ring go to the next 100 ft from the present altitude, by the same source.
- The AP outer ring with ⇆ held: five steps of UP or DN sent at once take five steps, on the Garmin autopilots
  and the KFC 150 (the sim's increment events), on both KAP 140s of the GNS and GTN, KAP140.js handling each
  push and the newer KAP 140 each press and release, all five pairs in one code, and on the C182T's, five of
  its input event in one code: if one sets the rate from the sim's value plus 100, five pushes in one go read
  the same value and take one step. In pitch mode on the Garmin autopilots expect that one step (0.5°), by
  Working Title's source.
- A bounce of the knob push (shift on and off at once, reported with MobiFlight) lets go of a ⇆ or key with a
  hold held meanwhile in COM1, COM2, NAV1, NAV2 or XPDR or their shifted modes: MobiFlight sends the same
  button for leaving shift as for a change of mode.
- ⇆ held in CRS1: the aircraft takes the simulator's marker audio event (Black Square's guide has it for the
  Bonanza); in BARO, the simulator's pitot heat event (`PITOT_HEAT_TOGGLE`), in every profile alike.
- ⇆ held in MODE: the cabin lights. The G1000 NXi, G3X, GNS and GTN profiles send the simulator's
  `TOGGLE_CABIN_LIGHTS`; an aircraft whose cabin lights are its own input events (the DA40's and C182T's `B:`
  events, which their profiles send) may ignore it.
- ⇆ pressed with a ring turned at once, in FMS1, FMS2, AP and XPDR: how often the IFR-1 reports the press and
  a detent together, which sends the detent without ⇆ and, with no further turn, ⇆'s tap when let go. In XPDR
  that detent changes a digit unseen and ⇆ then squawks VFR, keeping the changed code, which a second tap
  brings back: check the code after it. If it happens, the dimmers leave XPDR's ⇆ layer.
- The knob push with a ring turned at once, in COM1, COM2, NAV1, NAV2 and XPDR: how often the IFR-1 reports the
  two together, which sends the detent in the mode the push leads to. In XPDR a counter-clockwise one then
  selects standby, unseen on the IFR-1: check the transponder after it.
- Fast spins: MobiFlight sends each detent of a report as its own command at once, so several may read the
  same value of the sim in one frame and step it once (BARO's inner ring, the dimmers, the G3X's 10° course
  step); if the fast spin above loses detents, those rings step from a value of their own instead. The AP rings
  on altitude lose them too (above), where a value of their own would not help, by Working Title's source.
- COM1 and COM2: ⇆ let go after 0.7 s and before 2 s turns only that radio's audio on or off, and held for 2 s
  picks only the radio to talk on, while still held, with nothing more on its release. Try releasing
  just after 2 s too. MobiFlight runs the two items in order so the talk action has priority if the
  release reaches it before the hold timer.
- In G1000 NXi, G3X, GNS and GTN, hold ⇆ first and turn either XPDR ring. The selected digit, squawk and
  saved code should stay unchanged, including on release.
- In MODE, turn either ring clockwise from off, standby, test or ON to select ALT. Turn counter-clockwise from
  ALT or ON to select standby. From off, counter-clockwise does nothing.
- VFR (⇆ in XPDR and MODE): squawks 7000 and ALT, and pressed again the code before, in the same flight only:
  a code kept in the flight before is forgotten, as STD's setting is, as the sim's date and time it was kept
  at (`E:ABSOLUTE TIME`) lies outside the time this flight has run (`E:SIMULATION TIME`). Setting the sim's
  clock by hand forgets them too. The AP APR light's code forgets them as the sim's clock goes back, while
  MobiFlight runs: restart a flight at the same set time and check that ⇆ on 7000 does not bring the old code
  back, also once it has run longer than the flight before. Check that a code kept before an active pause, a
  slew or a replay still comes back: if the two clocks part there, it is forgotten instead. The code goes to
  XPNDR_SET packed a digit to a hex digit (0x7000); it once showed 1350, the sim having passed 7000
  unconverted.
  - If the code before does not come back, the sim does not give the code as its digits in
    `(A:TRANSPONDER CODE:1, number)`: watch that variable in developer mode while the transponder shows 1200.
- The AP rings set the rate for 5 s after VS engages, on the sim's AUTOPILOT VERTICAL HOLD flag with the
  autopilot or the flight director on (the KFC 150, the GFC 700 and the GFC 500; the KAP 140 below), and the
  speed after FLC on the GFC 700 and IAS on the GFC 500 (AUTOPILOT FLIGHT LEVEL CHANGE). The AP Master light's
  code watches for the change, as MobiFlight runs it over and over, and the window runs on the sim's clock
  (`E:SIMULATION TIME`), so at a higher sim rate it is shorter, and it stays open while the sim is paused. VS
  or FLC entered from the cockpit or VNV opens it as the IFR-1's keys do, and the knob push's tap works as it
  is let go. Turn immediately after a tap, after VS or FLC engages and after altitude capture. In each case
  turn again after the lights update. Both turns should adjust the same setting.
  - If they still set the altitude, look at the AP VS light, which reads the VS flag (and blinks on the FLC
    flag): dark in VS, the aircraft keeps VS to itself (in the Bonanza, the KAS 297B's `L:var_VsAdjustMode`
    may tell it); and in developer mode at `L:AvPanelIFR1_APWindow`, the sim's time the window closes at.
- VNV's recalculation (the Bonanza and the KAP 140 profiles): the AP VS light blinks once a second while VNV
  follows in VS, and the rate changes every 30 s.
  - If the light stays steady or dark, watch in developer mode `L:AvPanel_VNV` (1 while VNV follows, 2
    on the NXi's VSR) and the sim's clock `E:SIMULATION TIME`, which the blinking and the 30 s timer read.
- C182T: slow down in a VNV descent to an altitude constraint on a VSR just above 300 ft/min, with a lower
  altitude selected. VNV should follow the VSR below 300 ft/min, level off at the constraint, and may go
  on down up to a minute before the next descent starts, by Working Title's source.
  - If it dives before the constraint, watch `L:AvPanel_VNV` (2) and `L:WTAP_VNav_Constraint_Leg_Index` (not -1).
- VNV after MobiFlight is stopped in a VNV descent and started again a minute later: it should not follow until
  pressed.
- Turn a ring to change VS within a second of engaging it with VNV and again on another run just as the
  30 s interval ends. The rate you set should stay and the blinking should stop. A change to the selected
  altitude should keep the light blinking.
  - If the rate never updates, watch `L:AvPanel_VNV_Due`. The AP ALT light copies `L:AvPanel_VNV_Next` there
    with the new rate in `L:AvPanel_VNV_Proposed` and the selected altitude in `L:AvPanel_VNV_Target`.
    The AP VS light checks the rate still held and the airspeed. If the selected altitude changed, it
    waits for a new calculation on the next poll without advancing `L:AvPanel_VNV_Next`.
- VNV's recalculation within 100 ft of the selected altitude, or with no distance left, sets 300 ft/min toward
  it, up or down, and stops; a climb too slow levels off (0 ft/min) instead. After that only the autopilot's
  altitude capture ends the climb or descent: check that one ended this way 80 ft below the selected altitude
  reaches it and levels off there, on the KAP 140 (its altitude armed, ARM on its display) and on the
  Bonanza's KAS 297B (its preselect armed, which VNV's rate set again does not press).
- VNV stops as the waypoint passes ([VNV in the Bonanza](vnv-bonanza.md)) only where every distance it reads
  is 0 at its next recalculation: one that reads 0 gives way to the next, down to the sim's `GPS WP DISTANCE`.
  Where a navigator gives the next waypoint's, VNV works its rate out to that one instead.
  - Watch the distances VNV reads (`L:TDSGTNXI_NextWaypointDistanceNM` for TDS's GTN, then
    `GPS WP DISTANCE`) as the waypoint is passed.
  - Past a D→'s fix outside the flight plan, or the plan's last waypoint, Working Title's GNS and G1000 NXi count
    the distance up again, by their source: VNV should go on toward the selected altitude, at first up to its
    limit, then flatter, down to 300 ft/min. Check what TDS's GTN gives there.
- GNS: with ⇆ held in FMS1, the outer ring turns COM 1's volume, the GNS 530's volume knob; in FMS2 COM 2's,
  the GNS 430's. Check that the GNS's volume shows the change.
- G3X: ⇆ held in HDG is the GFC 500's LVL (wings and pitch level, `AP_WING_LEVELER_ON` and
  `AP_PITCH_LEVELER_ON`, which engage the autopilot), as on the G1000 NXi and DA40 below.
- G3X: ⇆ tapped twice in BARO sets STD and then the setting before. Check that the PFD's STD BARO label goes out
  with it: it follows `L:XMLVAR_Baro1_ForcedToSTD`, which Working Title's G3X only reads, so it shows only where
  the aircraft sets that variable. After a turn of a BARO ring on STD, the next tap should set STD again, not
  the old setting.
- G3X: with the PFD full-screen, FMS1's outer ring steps the altimeter setting, and with the CDI on NAV 1 its
  inner ring steps the course and the push centres it, as Working Title's source has the PFD's right knob. In
  split screen, which CLR opens and closes, the three work the MFD pane.
- G1000 NXi, DA40 and G3X: the AP lights HDG, NAV and APR in those modes. Working Title's autopilot never sets
  `AUTOPILOT APPROACH HOLD`, by its source, as is all that follows here: so APR also lights on `AUTOPILOT
  GLIDESLOPE ARM` and `AUTOPILOT GLIDESLOPE ACTIVE` in the G1000 NXi and DA40, and on
  `L:WTAP_Garmin_Approach_Mode_On` in the G3X. If a light is wrong, compare those variables in developer mode.
  - Press APR for an ILS with the CDI on NAV, for one with the CDI on GPS (its approach active in the flight
    plan and its frequency tuned), and for an active GPS approach with a glidepath: APR should light at once
    and go out with the autopilot and flight director off. On GPS without these the press arms nothing, and
    APR stays dark.
  - HDG should put APR out once the localizer is captured, or on a GPS approach with a glidepath. A localizer
    only armed stays armed in HDG, and APR lit.
  - In the G1000 NXi and DA40, after an approach ended by HDG, a go-around or the autopilot and flight
    director off, the first press of APR or NAV only clears the autopilot's own state: press it again.
  - ALT, VS or FLC on the glideslope should put APR out in the G1000 NXi and DA40, and leave it lit in the G3X
    while the localizer is flown. The next APR press then ends the approach.
  - Press NAV, then APR, on GPS for an ILS: as the localizer captures, `AUTOPILOT NAV1 LOCK` goes off and NAV
    goes dark, while APR stays lit. NAV pressed after that ends the approach and keeps the localizer: NAV
    should light again in the G3X, by `L:WTAP_Garmin_Nav_Mode_On`, and may stay dark in the G1000 NXi and
    DA40, which do not set it.
- G3X: VNAV and the AP knob's push held send `H:AS1000_VNAV_TOGGLE`, the G1000 NXi's event, taken to be the
  G3X's AFCS's too (`mobiflight/families/shared.py`): with an altitude constraint ahead, VNV shows armed on
  the AFCS status bar.

## Bonanza

- With TDS's GTN 750Xi and 650Xi: MENU tapped shows the GTN 750's HOME page in FMS1 and the GTN 650's in FMS2,
  and held 2 s its map. The profile sends HOME's key-down on the press and its key-up on the release.
  - If holding it does nothing more than a tap, TDS's GTN does not time a press from its events, and the long
    press needs its own event: look in developer mode (Tools, Behaviors) at the `LONG_CLICK_CODE` of
    `TDSGTNXI_750_HOME` and `TDSGTNXI_650_HOME`.
- With the GNS 530 as the primary navigator: the AP lights NAV and APR on an ILS. APR lights on `AUTOPILOT
  APPROACH HOLD`, `AUTOPILOT APPROACH ACTIVE` or `AUTOPILOT BACKCOURSE HOLD`, as Working Title's autopilot never
  sets the first, by its source.
- Which altitude the KFC 150 steps in ALT hold. The AP rings with ⇆ held send UP and DN (`AP_ALT_VAR_INC` and
  `_DEC`), taken to step the altitude held, while VNV reads the KAS 297B's selected altitude from the same
  variable: both cannot be right. In ALT hold, set an altitude 1000 ft below on the KAS 297B, hold ⇆ in AP and
  turn the inner ring one detent clockwise. If the aircraft climbs 100 ft and the KAS 297B keeps its altitude,
  UP and DN are right and VNV must read the selection elsewhere; if the KAS 297B's altitude steps up 100 ft
  and the aircraft stays level, VNV is right and UP and DN are not; if neither moves, the KFC 150 takes them
  from no key event.
- VS held takes the KFC 150's FD (the simulator's TOGGLE_FLIGHT_DIRECTOR, which Black Square's guide does not
  list).
- VNV (FMS1's VNAV, or the AP knob's push held) from ALT hold with a lower altitude set on the KAS 297B enters
  VS and descends.
  - If it does nothing, the selected altitude is not in `AUTOPILOT ALTITUDE LOCK VAR:1` in ALT hold: in the
    sim's developer mode (Tools, Behaviors, LocalVariables) look for the KAS 297B's selected altitude among
    the L: variables (`kas297b`, `Preselect`).
- VNV pressed in ALT hold enters VS and flies VNV's rate within a second, with no second press: the AP VS
  light keeps blinking, and the KAS 297B still captures the selected altitude at the end (VS ENG arms it only
  where its own rate led there, and the rate set again presses no VS ENG). The AP HDG light's code sets the
  rate again a second after the press where VS holds another. A rate you set in the second after a 30 s
  recalculation stays, and VNV stops.
  - VNV pressed in VS already, level or the other way, presses no VS ENG either: check whether ALT ARM shows,
    and that ALT held arms it if not.
  - If VNV still stops after 5 s, watch `L:AvPanel_VNV_Rate` and the sim's `AUTOPILOT VERTICAL HOLD VAR:1` in
    developer mode. If a rate you set is set back, watch `L:AvPanel_VNV_Next` and `L:AvPanel_VNV_Settled`,
    which the AP HDG light's code sets to it within a frame of a recalculation.
- With a navigator other than TDS's GTN chosen in the tablet during a flight (the GNS 530, the KLN 90B,
  PMS50's GTN): VNV reads TDS's distance first, which may still hold the GTN's last one
  ([VNV in the Bonanza](vnv-bonanza.md)).
  - Watch `L:TDSGTNXI_NextWaypointDistanceNM` in developer mode after the change: while it is not 0, VNV works
    its rate out to that distance.
- With the two altimeters set apart, either BARO ring sets both to the same setting; ⇆ tapped twice sets both
  to STD and back to the setting before. The inner ring steps 0.01 inHg, the outer 0.10; with the sim in hPa,
  the setting moves 1 hPa about every third detent of the inner ring. The right-hand altimeter is the
  simulator's altimeter 2, set by KOHLSMAN_SET with the setting on top of the stack and the index below it, as
  MobiFlight's own profiles send it: worth a glance that it follows the left one.
- CRS2 turns NAV 2's indicator; CRS1 with the HSI on RNAV (NAV held); ⇆ in HDG turns the HSI's course to the
  heading.
- CLR and ENT in FMS1 tapped press the EDM 800's STEP and LEAN FIND, held 0.7 s their long press; the outer
  ring with ⇆ held sets TDS's and PMS50's volume.
- With PMS50's GTN 650: which prefix it takes, `GTN650_` (Black Square's guide) or `GTN650_2_` (PMS50's list
  for a GTN on COM 2); the profile sends both. MENU, CLR, ENT, MSG, PROC and FPL, and in FMS2 CDI, on PMS50's
  GTN. FPL and CDI go by HubHop's presets for its GTN 750, which list none for the GTN 650: its names are
  assumed. Whether CDI needs PMS50's Premium version, as the pages do, is not known.
- ⇆ held in HDG switches the yaw damper (the sim's YAW_DAMPER_TOGGLE, if the Bonanza has one); FMS1's CDI held
  engages BC.
- In FMS1: OBS held syncs the heading bug, MSG held switches the HSI source between NAV 1 and RNAV, FPL held
  starts the go-around, as HDG, NAV and APR held do in the other modes.
- NAV held: HSI source NAV 1 / RNAV (the Bonanza's HSI source switch): check that the HSI's source follows.
- APR held starts the KFC 150's go-around with TDS's GTN 750 (AUTO_THROTTLE_TO_GA), and the GTN sequences into
  the missed approach.
- The oxygen valve from FMS2's MSG held.
- MODE and VFR: the GTX 327 is the sim's own (Asobo's AS330), which keeps its mode in `TRANSPONDER STATE:1`,
  so MODE and VFR set that variable as in the other profiles: check that the GTX 327's display follows.

## G1000 NXi, DA40 and C182T

- ⇆ tapped in BARO from the PFD's top softkeys shows STD and leaves the softkeys at the top again. It sends
  two softkeys in one code, PFD Opt then STD Baro: if the PFD opens Tmr/Ref instead, it takes the second
  before its menu changed. Return to the top before using this shortcut. Check the transponder mode stays
  unchanged and on the DA40 check both altimeters. In the XPDR menu softkey 4 would select ON.
- Open the MFD engine menu with ⇆ and use ⇆ again to return. After leaving with the mouse, check whether
  the next ⇆ toggles Charts instead.
- In FMS2 tap FPL, turn both rings, press MENU, CLR and PROC, and turn a ring with ⇆ held (map range), then
  the same in FMS1 on the PFD, in the DA40 above all.
  - If these do nothing but the softkey shortcuts work, the display takes no bezel events from calculator code.
- PROC held on the MFD's map page opens the checklist (its softkey 12, which has no handler in Working Title's
  source).
- While the PFD shows SUSP past the missed approach point, OBS turns OBS mode on, pressed again makes a D→ to
  the same fix, and only the PFD's SUSP softkey resumes the flight plan, by the source.
- G1000 NXi and DA40: ⇆ held in HDG is the GFC 700's LVL (wings and pitch level, which engages the
  autopilot); its tap still syncs the heading bug.
- DA40: the standby altimeter ends where the PFD does after a fast spin of BARO's inner ring and a few slow
  detents. BARO's outer ring sends the PFD its ten steps alone; for 2 s after a detent of either ring the AP
  HDG light's code sets the standby to the PFD's setting, in either unit and from STD too. So a detent
  overwrites a standby set apart with its own knob. Check after detents of each ring in each unit, and from
  STD, that the standby reads the PFD's setting.
  - If it does not, watch in developer mode `L:AvPanelIFR1_StandbyFollow` (the sim's time the following
    ends at, against `E:SIMULATION TIME`) and `L:KOHLSMAN SETTING HG:2` (the standby, in inHg).
- DA40: in FMS1, CDI held switches the electric fuel pump, FPL held the NG's transfer pump and OBS held the
  pitot heat; in XPDR with ⇆ held, the outer ring dims the panel lights and the inner ring the glareshield
  lights.
  - If one does nothing, look for its name in the sim's Behaviors window: `B:FUEL_PUMP_1`, `L:XFER_SWITCH`,
    `B:LIGHTING_PANEL_1`, `B:LIGHTING_GLARESHIELD_1`. The pump may take `K:TOGGLE_ELECT_FUEL_PUMP1` instead.
- C182T: `L:WTAP_VNAV_Required_VS`, which VNV reads, follows the PFD's VSR with the KAP 140 fitted.
- C182T: the PFD and MFD stay at full brightness with the panel lights dimmed, and after the avionics dimmer
  knob is turned down in the cockpit (the AP NAV light's code sets `LIGHTING_POTENTIOMETER_4` full again).

## KAP 140 (C182T, GNS, GTN)

- GNS and GTN: each key and detent sends both KAP 140s' events (KAP140.js's `H:KAP140_Push_AP` and the newer
  one's `H:KAP140_AP_PRESS` and `H:KAP140_AP_RELEASE`): a detent of the AP rings steps the altitude once, UP
  and DN step once, and every key works. A KAP 140 that takes both kinds steps twice and turns a mode on and
  off again, so that a mode key does nothing; one that takes neither does nothing either.
  - HDG and APR, which have a hold, send their press and release at once on the key's release, as APR held
    sends REV: the newer KAP 140 takes them. If it does not, it may want time between the two, which these
    keys do not give it.
  - AP, NAV and ALT, which have no hold, send the press on press and the release on release; held across a
    change of mode, their release goes with the change, and the next press of the key works.
- C182T: Carenado's KAP 140 takes none of those, but its own input events, as its mouse code sends them (the
  sim's Behaviors window): a key `B:AS1000_PFD_1_AP_1_Toggle` and the like, the inner ring
  `L:KASVsAltWheelUP` or `DN` and `B:INSTRUMENT_INNER_Knob_Inc` or `_Dec`, the outer ring
  `B:AS1000_ControlPad_1_Altitude_1000_Inc` or `_Dec`. AP's click toggles its event, UP's and DN's push
  theirs (`B:AS1000_PFD_1_VS_UP_Push`); NAV, APR, REV and ALT are taken to toggle theirs as AP does: check
  that each works once a press.
- The AP lights: NAV and APR armed or captured. APR lights on `AUTOPILOT APPROACH HOLD` or
  `AUTOPILOT APPROACH ACTIVE`, and on `AUTOPILOT BACKCOURSE HOLD` with REV. Working Title's autopilot, which may
  fly behind the KAP 140 in the GNS and C182T profiles, sets no `AUTOPILOT APPROACH HOLD` by its source, and
  `AUTOPILOT APPROACH ACTIVE` only with a glideslope, a glidepath or the back course.
  - If APR stays dark on another approach, or NAV goes dark as a localizer armed on GPS captures, watch those
    variables and `AUTOPILOT NAV1 LOCK` in developer mode.
- In ALT hold, ⇆ held in AP with the inner ring steps the altitude held: see how far a detent moves it on each
  KAP 140, Carenado's too.
- Engage AP and check that the rings still set altitude. Press VS directly and turn the inner ring.
  It should adjust the rate for 5 s. Press VS again to restart the 5 s without changing the rate. Repeat
  from ALT hold. With AP off or the glideslope captured, VS should do nothing. A transition from glideslope
  to VS made in the cockpit should still open the window. Check AUTOPILOT VERTICAL HOLD, ALTITUDE LOCK and
  GLIDESLOPE ACTIVE.
  - If VS from ALT hold leaves the rings on the altitude, or engaging opens the window after all, watch those
    flags and `L:AvPanelIFR1_APMode` (-1 in ALT or GS, 1 in VS) in developer mode.
- VNV held from ALT hold keeps the rate it set once let go, after the autopilot code entered VS a frame late.
  On a second run, hold for more than 5 s and change the rate in the cockpit. Once the AP VS light stops
  blinking, releasing the knob should leave that rate alone. With the glideslope captured VNV should not leave
  it; ALT, then VNV should climb to a higher selected altitude.
- C182T in FMS1 and FMS2, release VNAV just after 0.7 s. The MFD's Detail softkey should fire once and
  the autopilot should stay in its previous mode.
- When VS is inactive and AP is on outside glideslope capture, the VS key sends AP_PANEL_VS_ON.
  Check that the display switches to VS. If VS was already active, check that the key leaves the rate alone.

## GTN

- TDS's GTN: a key held down in FMS1 (D→, and MENU) and let go after a change to FMS2 or COM2 sends its key-up
  to the GTN 750 there, and the other way round, so no key stays down; the knob push held across any change of
  mode sends its key-up with the change.
- The GTN profile's FMS2 works the second GTN in an aircraft with a GTN 650Xi as TDS's unit 2, as unit 1, and
  with two GTN 750Xi. If it does nothing, report the aircraft and its GTNs.
- On a map page, ⇆ held with the inner ring clockwise zooms out (in the Bonanza too).
  - If it zooms in, `RANGE_CW` and `RANGE_CCW` are to be swapped in `_map()` (`mobiflight/families/gtn.py`).
- A frequency set in COM1, COM2, NAV1 or NAV2 shows on its GTN.
  - If not, look in TDS's settings which COM and NAV that GTN works, or tune it with the FMS knob.
- The GTN profile: MENU is the GTN's HOME, tapped its HOME page and held 2 s its map, as in the Bonanza; ENT
  is the volume knob's push (squelch, or ident with NAV); CLR does nothing. The volume is the outer ring's
  with ⇆ held.
- Tap ⇆ in FMS1 and FMS2 for HOME. Tap ENT for the volume push. Both send down and up at once.
  - If ENT does nothing, the GTN drops a push of no length (down and up in one code): ENT should then hold the
    push again, let go before 2 s (121.5).

## Mappings to confirm in the sim

Ideas for controls the profiles leave unmapped or map otherwise, as the sim's behaviour is not known yet. Each
says what to try and which result would justify changing the mapping.

- GTN: whether the sim's `TOGGLE_GPS_DRIVES_NAV1` switches TDS's GTN 750Xi between GPS and VLOC. Send it with
  an ILS tuned and watch the GTN's CDI source. If it follows, FMS1's CDI could send it, and OBS the sim's
  `GPS_OBS`, as in the G3X, in place of leaving both to the touchscreen.
- Bonanza: which values `L:var_dmeMode` takes. FMS2's VNAV steps it 0 to 4 and back to 0, where a KDI 572
  selector usually has 4 positions. Watch it in developer mode while turning the KDI 572R's selector through
  every position with the mouse. If it takes only 0 to 3, the key should step it round 4 positions.
- C182T: whether Carenado's `B:AS1000_PFD_1_*_Toggle` events need a value of 1 on the stack; the profile
  pushes none for the KAP 140's AP, HDG, NAV, APR, ALT and REV, nor for UP's and DN's `_Push`. Look in the
  Behaviors window at what the mouse code sends for a click. If it sends `1 (>B:…_Toggle)`, or a key works only
  now and then, those keys should push 1 first, as the rings' events do.
- G1000 NXi: whether an H: event for a long press of CLR exists (`AS1000_MFD_CLR_Long`, `AS1000_PFD_CLR_Long`).
  Send each with the MFD on another page. If the MFD shows its default map page, CLR held could send it, as on
  the GNS, in place of the MFD's charts.
- GNS and GTN: whether the free VNAV keys (FMS2's on the GNS, as the GNS 430 has none; FMS1's and FMS2's on
  the GTN, which leaves VNAV to the touchscreen) should run the vertical speed calculator, as VNAV tapped does
  in the C182T. Fly VNV from the AP knob's push on a few descents: if reaching for the knob push in AP is the
  awkward part, map VNAV to VNV there too.
