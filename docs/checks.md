# To check on the device

What the profiles are not yet tried for on the device, and what to look at if one does not work. Only the
Bonanza's VNV has been flown, from VNAV and the AP knob's push alike: from ALT hold it entered VS at the KAS
297B's former rate until a second press set its own, which one press now does (below).

- Bonanza with TDS's GTN 750Xi and 650Xi: MENU tapped shows the GTN 750's HOME page in FMS1 and the GTN
  650's in FMS2, and held 2 s its map. The profile sends HOME's key-down on the press and its key-up on the
  release, as the panel's HOME does; if holding it does nothing more than a tap, TDS's GTN does not time a
  press from its events, and the long press needs its own event: look in developer mode (Tools, Behaviors)
  at the `LONG_CLICK_CODE` of `TDSGTNXI_750_HOME` and `TDSGTNXI_650_HOME`.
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
- A bounce of the knob push (shift on and off at once, reported with MobiFlight) lets go of a ⇆ or key with a
  hold held meanwhile in COM1, COM2, NAV1, NAV2 or XPDR or their shifted modes: MobiFlight sends the same
  button for leaving shift as for a change of mode.
- ⇆ held in CRS1: the aircraft takes the simulator's marker audio event (Black Square's guide has it for the
  Bonanza); in BARO, the pitot heat event in the G1000 NXi, G3X, GNS and GTN profiles (the projects the
  Bonanza, DA40 and C182T are flown with already send it).
- ⇆ pressed with a ring turned at once, in FMS1, FMS2, AP and XPDR: how often the IFR-1 reports the press and
  a detent together, which sends the detent without ⇆ and, with no further turn, ⇆'s tap when let go. In XPDR
  that detent changes a digit unseen and ⇆ then squawks VFR, keeping the changed code, which a second tap
  brings back: check the code after it. If it happens, the dimmers leave XPDR's ⇆ layer.
- Fast spins: MobiFlight sends each detent of a report as its own command at once, so several may read the
  same value of the sim in one frame and step it once (BARO, the dimmers, the G3X's 10° course step); if the
  fast spin above loses detents, those rings step from a value of their own instead. In the DA40, check that
  the standby altimeter ends where the PFD does after a fast spin of BARO and a few slow detents (with the PFD
  in hPa within 0.025 inHg of it).
- COM1 and COM2: ⇆ let go after 0.7 s and before 2 s turns only that radio's audio on or off, and held for 2 s
  picks only the radio to talk on, while still held, with nothing more on its release.
- MODE: each ring takes the transponder to ALT clockwise and to standby counter-clockwise in every profile,
  from off too. The Bonanza's GTX 327 is the sim's own (Asobo's AS330), which keeps its mode in
  `TRANSPONDER STATE:1`, so MODE and VFR set that variable as in the other profiles: check that the GTX 327's
  display follows.
- TDS's GTN: a key held down in FMS1 (D→, and the Bonanza's MENU) and let go after a change to FMS2 or COM2
  sends its key-up to the GTN 750 there, and the other way round, so no key stays down; the knob push held
  across any change of mode sends its key-up with the change.
- KAP 140 (C182T, GNS, GTN): VNV held from ALT hold keeps the rate it set once let go, after the autopilot
  code entered VS a frame late (as the panel's, [VNV without VNAV][vnv]).
- KAP 140 (C182T, GNS, GTN): the VS key sends AP_PANEL_VS_ON past the KAP 140's own keys; its display shows VS
  and not ALT after it.
- Bonanza: which altitude the KFC 150 steps in ALT hold. The AP rings with ⇆ held send UP and DN
  (`AP_ALT_VAR_INC` and `_DEC`), taken to step the altitude held, while VNV reads the KAS 297B's selected
  altitude from the same variable: both cannot be right. In ALT hold, set an altitude 1000 ft below on the KAS
  297B, hold ⇆ in AP and turn the inner ring one detent clockwise. If the aircraft climbs 100 ft and the KAS
  297B keeps its altitude, UP and DN are right and VNV must read the selection elsewhere; if the KAS 297B's
  altitude steps up 100 ft and the aircraft stays level, VNV is right and UP and DN are not; if neither moves,
  the KFC 150 takes them from no key event.
- Bonanza: VS held takes the KFC 150's FD (the simulator's TOGGLE_FLIGHT_DIRECTOR, which Black Square's guide
  does not list).
- VFR (⇆ in XPDR and MODE, and the panel's VFR key): squawks 7000 and ALT, and pressed again the code before,
  in the same flight only: a code kept in the flight before is forgotten, as STD's setting is, as the sim's
  date and time it was kept at (`E:ABSOLUTE TIME`) lies outside the time this flight has run
  (`E:SIMULATION TIME`). Setting the sim's clock by hand forgets them too. Check that a code kept before an
  active pause, a slew or a replay still comes back: if the two clocks part there, it is forgotten instead.
  The code goes to XPNDR_SET packed a digit to a hex digit (0x7000); it once showed 1350, the sim having passed
  7000 unconverted. If the code before does not come back, the sim does not give the code as its digits in
  `(A:TRANSPONDER CODE:1, number)`: watch that variable in developer mode while the transponder shows 1200.
- Bonanza: if VNV (FMS1's VNAV, or the AP knob's push held) from ALT hold with a lower altitude set on the KAS
  297B does nothing in your aircraft, the selected altitude is not in `AUTOPILOT ALTITUDE LOCK VAR:1` in ALT
  hold: in the sim's developer mode (Tools, Behaviors, LocalVariables) look for the KAS 297B's selected
  altitude among the L: variables (`kas297b`, `Preselect`).
- The AP rings set the rate for 5 s after VS engages, on the sim's AUTOPILOT VERTICAL HOLD flag with the
  autopilot or the flight director on (the KFC 150, the GFC 700 and the GFC 500; the KAP 140, which has no
  flight director, with the autopilot on), and the speed after FLC on the GFC 700 and GFC 500 (AUTOPILOT
  FLIGHT LEVEL CHANGE). The AP Master light's code watches for the change, as MobiFlight runs it over and
  over, and the window runs on the sim's clock (`E:SIMULATION TIME`), so at a higher sim rate it is shorter,
  and it stays open while the sim is paused. VS or FLC entered from the panel, the cockpit or VNV opens it as
  the IFR-1's keys do, and the knob push's tap works as it is let go. On the KAP 140, engaging the autopilot
  enters VS, so the rings set the rate for the first 5 s after it. If they still set the altitude, look at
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
- Bonanza: VNV pressed in ALT hold enters VS and flies VNV's rate within a second, with no second press: the
  AP VS light keeps blinking, and the KAS 297B still captures the selected altitude at the end (VS ENG arms
  it only where its own rate led there, and the rate set again presses no VS ENG). The AP HDG light's code
  sets the rate again a second after the press where VS holds another; if VNV still stops after 5 s, watch
  `L:AvPanel_VNV_Rate` and the sim's `AUTOPILOT VERTICAL HOLD VAR:1` in developer mode. A rate you set in
  the second after a 30 s recalculation stays, and VNV stops; if it is set back, watch `L:AvPanel_VNV_Next`
  and `L:AvPanel_VNV_Settled`, which the AP HDG light's code sets to it within a frame of a recalculation.
- Bonanza: APR held starts the KFC 150's go-around with TDS's GTN 750 (AUTO_THROTTLE_TO_GA), and the GTN
  sequences into the missed approach.
- Bonanza: the oxygen valve from FMS2's MSG held.
- TDS's GTN takes the tap of ⇆ in FMS1 and FMS2, and the GTN profile's ENT (the volume knob's push: squelch,
  or ident with NAV), each sent down and up at once, as HOME. If ENT does nothing, the GTN drops a push of no
  length, which the panel's tap, sent as two messages, has: ENT should then hold the push again, let go before
  2 s (121.5).
- Flying the panel and the IFR-1 together, both profiles in one MobiFlight project: a code or altimeter setting
  kept by one comes back from the other in the same flight, with a panel project generated from its tables of
  the same date or later; the panel's VNV from ALT hold flies its rate with one press, from any panel project,
  as its press's code is the IFR-1's.
- G1000 NXi, DA40 and C182T: ⇆ tapped in BARO from the PFD's top softkeys shows STD and leaves the softkeys at
  the top again. It sends two softkeys in one code, PFD Opt then STD Baro: if the PFD opens Tmr/Ref instead, it
  takes the second before its menu changed.
- G3X: VNAV and the AP knob's push held send `H:AS1000_VNAV_TOGGLE`, the G1000 NXi's event, taken to be the
  G3X's AFCS's too (parts.py): with an altitude constraint ahead, VNV shows armed on the AFCS status bar.
- VNV stops as the waypoint passes ([VNV in the Bonanza](vnv-bonanza.md), step 5) where the distance reads 0
  then; if the GTN gives the next waypoint's at once, VNV works its rate out to that one instead: watch
  `L:TDSGTNXI_NextWaypointDistanceNM` as the waypoint is passed.

[vnv]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav
