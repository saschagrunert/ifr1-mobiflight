# What each control does

The IFR-1 has eight modes, chosen with the mode keys. This page says what the knob, ⇆ and the keys do in each
mode, the same in every profile, and then what differs by profile. The reference for one aircraft is its cheat
sheet ([Downloads](../README.md#downloads)): it names what every control does in that aircraft and marks what
does nothing there, with the reason.

- ⇆ is the swap key below the knob.
- The knob has an outer (large) and an inner (small) ring, which send one step per detent, and a push. In COM1,
  COM2, NAV1, NAV2 and XPDR the push shifts to the mode of the blue legend over the mode key (HDG, BARO, CRS1,
  CRS2, MODE), and pushed again shifts back. In FMS1, FMS2 and AP it is a control of its own.
- A tap is a press let go within 0.7 s, a hold a press of 0.7 s or more. A key with a hold sends its hold at
  once when held 0.7 s, while still down, and its tap only when let go; let go after the hold, it sends nothing
  more. A key without a hold sends at once.
- In FMS1 and FMS2 the bottom row's keys are the blue legends over them (CDI, OBS, MSG, FPL, VNAV, PROC), in
  every other mode the white ones under them (AP, HDG, NAV, APR, ALT, VS).

## Modes

| Mode | Outer / inner ring | ⇆ | Knob push |
| --- | --- | --- | --- |
| COM1, COM2 | MHz / kHz of COM 1 / COM 2 | tap: flip-flop; let go after 0.7 s: listen to that radio, on or off; held 2 s: talk on it | shift to HDG / BARO |
| HDG (COM1 shifted) | heading bug 10° (ten 1° steps) / 1° | tap: heading bug to the heading | back to COM1 |
| BARO (COM2 shifted) | altimeter setting, the outer ring 10 times the inner's step | tap: STD; again: the setting before; hold: pitot heat | back to COM2 |
| NAV1, NAV2 | MHz / kHz of NAV 1 / NAV 2 | tap: flip-flop; hold: that radio's ident audio | shift to CRS1 / CRS2 |
| CRS1 (NAV1 shifted) | NAV 1's course, or the CDI's on a G1000 or G3X: 10° (ten 1° steps) / 1° | tap: the course to the VOR or LOC; hold: marker audio | back to NAV1 |
| CRS2 (NAV2 shifted) | NAV 2 course 10° (ten 1° steps) / 1° | tap: NAV 2's course to the VOR or LOC; hold: DME audio | back to NAV2 |
| FMS1, FMS2 | the unit's FMS knob (on the G3X the display's right knob, [below](#gfc-500-and-g3x-touch)); ⇆ held: its map range, or on a GNS or GTN the outer ring its volume; nothing on the G3X | tap: the GTN's HOME, or the MFD's engine page on a G1000 (again: back); nothing on a GNS or G3X | CRSR |
| AP | selected altitude 1000 ft / 100 ft; ⇆ held: the rate or speed ([below](#the-ap-rings)) | only held while turning a ring | tap, in VS or FLC: the rings on the rate or speed for 5 s; hold: VNV |
| XPDR | the squawk: the outer ring selects a digit, the inner ring steps it; ⇆ held, in the Bonanza, C182T and DA40: the outer ring the panel lights, the inner ring the flood, glareshield or cabin lights; otherwise nothing | tap: the VFR code (7000), again: the code before | shift to MODE |
| MODE (XPDR shifted) | either ring: clockwise ALT, counter-clockwise standby | tap: the VFR code, as in XPDR; hold: cabin lights (the Bonanza's reading lights) | back to XPDR |

FMS1 works the first navigator and FMS2 the second. The keys on the right (D→, MENU, CLR, ENT) do in every
other mode what they do in FMS1, but in COM2, NAV2, BARO and CRS2 what they do in FMS2, so both units' keys
are at hand without a change of mode. HDG held sets the heading bug to the heading in every profile. Each
profile has holds of its own on other keys:

| Profile | Bottom row held, outside FMS1 and FMS2 | Held in FMS1 | Held in FMS2 |
| --- | --- | --- | --- |
| Black Square Bonanza | HDG, NAV, APR, ALT, VS | MENU, CLR, ENT, CDI, OBS, MSG, FPL, PROC | CLR, ENT, CDI, OBS, MSG, FPL, VNAV |
| Carenado C182T | HDG, APR | MENU, CLR, CDI, VNAV, PROC | MENU, CLR, CDI, VNAV, PROC |
| COWS DA40 | HDG, APR, ALT, VS | MENU, CLR, CDI, OBS, FPL, PROC | MENU, CLR, CDI, OBS, FPL, PROC |
| G1000 NXi | HDG, APR, ALT, VS | MENU, CLR, PROC | MENU, CLR, PROC |
| GFC 500 and G3X Touch | HDG, VS | MENU | MENU |
| GNS 530/430 | HDG, APR | CLR | CLR |
| TDS GTN 750Xi/650Xi | HDG, APR | none | none |

What each hold does is below, by profile, and on the cheat sheet.

## ⇆

In FMS1, FMS2, AP and XPDR, ⇆ modifies the rings: held while turning a ring, the ring does what follows
"⇆ held", and ⇆ sends nothing when let go. Otherwise ⇆ sends its tap when let go, however long it was held (in
XPDR only within 0.7 s, so a press for the dimmers given up leaves the code alone). Press ⇆ first, then turn:
a click of the ring at the same moment as the press still does what it does without ⇆, and ⇆ let go then sends
its tap, unless the ring turned again. For the same reason ⇆ has no hold in these modes, and in AP no tap
either.

In the other modes ⇆ is a key with a hold, but for HDG in the C182T, GNS and GTN profiles, where it has none and
syncs the heading bug as it is pressed. In COM1 and COM2 it has two holds: let go after 0.7 s, it is that
radio's audio key on an audio panel, which turns listening to it on or off; held 2 s, it picks the radio you
talk on at that moment, and its release then sends nothing. So COM 2 can play the ATIS while you talk on COM 1.
The radio you talk on stays heard, and picking it turns its audio on. In CRS1 and BARO, ⇆ held sends the
simulator's marker audio or pitot heat event, which an aircraft may ignore.

## The AP rings

With ⇆ held the inner ring sets the held altitude, vertical speed, IAS or pitch, by the autopilot and its
mode, and the outer ring takes five of those steps at once (500 ft/min in VS, 5 kt in FLC). On the GFC 700 and
GFC 500, clockwise is a faster IAS in FLC. For 5 s after VS engages, or FLC on the GFC 700 and GFC 500, from a
key or VNV, it is the other way round: the rings set the rate or speed without ⇆ (inner 100 ft/min or 1 kt,
outer 500 ft/min or 5 kt) and the altitude with ⇆ held. Each turn restarts the 5 s, and so does ⇆ held; after
them, or as soon as the mode ends, the rings set the altitude again. Engaging the autopilot alone does not
start them. Tap the knob push in VS or FLC to switch the rings to rate or speed for 5 s, or back to
altitude. You can turn the knob as soon as you release it.

On the KAP 140, press AP, then VS. You can skip ALT. If VS is already active, the VS key puts the rings
on the rate for 5 s without changing the rate. Otherwise it requests VS, which leaves ALT hold, and the 5 s
start when VS engages. The key does nothing with AP off or while tracking a glideslope.

The knob push held is VNV ([How VNV works out the rate](#how-vnv-works-out-the-rate)). A detent within 0.7 s
of the press lets go of the push, as a push comes easily with a turn: it sends neither its tap nor VNV. As with
⇆, a click of the ring at the same moment as the press comes first, so a push with a single click still sends
its tap.

## The squawk

The outer ring in XPDR selects the digit, clockwise to the next and stopping at 4, counter-clockwise back and
stopping at 1, so a turn far counter-clockwise always finds digit 1. The inner ring steps that digit 0 … 7,
the others kept. Every change of mode starts the entry at digit 1 again. To squawk 4512 from 7000: inner ring
to 4, outer ring one detent, inner to 5, outer, inner to 1, outer, inner to 2.

⇆ tapped squawks the VFR code (7000 unless the project was written with another, [Setting
up](setup.md#the-vfr-code)) and selects ALT; tapped again, the code before. Tapped after an entry, it squawks
VFR over the code just set: tap it again to bring that code back. IDENT is not mapped: a stray tap would send
it unseen. MODE's rings take the transponder one way each however far they turn: clockwise from
standby or off to ALT, counter-clockwise from ALT or on to standby.

## VNV with the KAP 140

The C182T, GNS and GTN profiles fly the KAP 140, which has no VNAV. VNV there is a vertical speed calculator
([VNV without VNAV][vnv]): it works out the vertical speed that reaches the selected altitude at the active
waypoint and sets it ([How VNV works out the rate](#how-vnv-works-out-the-rate)).

1. In AP, set the altitude to reach with the rings, and make the fix where you want to reach it the active
   waypoint: D→ to it, or fly the flight plan's leg to it. In the C182T an altitude constraint in the plan may
   lead VNV elsewhere ([below](#how-vnv-works-out-the-rate)).
2. Hold the knob push 0.7 s, then let go. VNV leaves ALT hold for VS and sets the rate.
3. While VS holds, VNV works the rate out anew every 30 s; the AP VS light blinks meanwhile.

The KAP 140 may enter VS late and at a rate of its own, so VNV sets its rate once more: as you let go within a
second of the hold, or by itself between one and five seconds after it if VS holds another rate. A turn of the
altitude or a change of mode after the 0.7 s does not stop this; a turn of the rate stops VNV, and a change of
mode before the 0.7 s means that it never starts. With the autopilot off VNV only sets the rate; press it again
after engaging the autopilot.

In the C182T, VNAV tapped in FMS1 and FMS2 is VNV too, VS and the rate as the key is let go, the rate set once
more as VS engages (VNAV held is the MFD's Detail softkey); in the GNS FMS1's VNAV is the GNS 530's VNAV, in
the GTN it does nothing. The Bonanza's VNV, on the KFC 150, is in [VNV in the Bonanza](vnv-bonanza.md).

## How VNV works out the rate

The same in every profile with VNV, the KAP 140's above and the Bonanza's ([VNV in the
Bonanza](vnv-bonanza.md)):

- The rate is the altitude to go over the time to the active waypoint at the present ground speed, rounded to
  100 ft/min and kept between 300 and 1500 ft/min down or 300 and 2000 ft/min up.
- In the C182T, VNV takes the G1000 NXi's required vertical speed (VSR) instead when the NXi shows a descent of
  300 ft/min or more and the selected altitude is below. The VSR leads to the flight plan's next altitude
  constraint, which may be at a later fix and another altitude, so VNV may then miss the selected altitude at
  the active waypoint: check the rate, or remove the constraint. With a smaller VSR or none, VNV works to the
  active waypoint.
- VNV guards the airspeed by the aircraft's own speeds in the sim: a climb only at 1.3 times the stall speed or
  faster, a descent only below 95 % of Vne. These limits apply as soon as VS holds the rate.
- VNV sets nothing within 100 ft of the selected altitude, without a distance to the active waypoint, or at
  30 kt or less over the ground, with a VSR too.
- VNV stops when VS ends or when you set the rate yourself: the IFR-1's rings stop it at once, while a change
  of the selected altitude leaves it running. If another controller changes the rate in the 5 s after VNV sets
  one, VNV may set it back once.
- VNV also stops with 100 ft or less to go, with no distance left to read, at 30 kt or less over the ground, or
  when a speed guard trips, first setting 300 ft/min toward the selected altitude (0 ft/min in a climb too
  slow). The autopilot's altitude capture then ends the climb or descent.
- Passing the waypoint does not stop VNV by itself. Where the navigator reads 0 nm as it passes, VNV stops (no
  distance); where it gives the next waypoint's distance at once, VNV works the rate out to that waypoint
  instead, at its next 30 s recalculation. The Bonanza reads several distances in turn ([VNV in the
  Bonanza](vnv-bonanza.md)).
- Past a D→'s fix outside the flight plan, or the plan's last waypoint, Working Title's GNS and G1000 NXi count
  the distance up again (by their source, [to check](checks.md)). VNV then goes on toward the selected altitude
  with the rate to the fix behind: at first up to its limit, then flatter as the fix falls behind. Set the rate
  or press ALT to end it.

## By profile

### G1000 NXi

**Return to the PFD's top softkeys before tapping ⇆ in BARO.** This also applies to the DA40 and C182T.
The shortcut presses softkeys 4 and 10 (PFD Opt, then STD Baro). If the PFD shows another softkey menu, the
shortcut presses other keys: in the XPDR menu softkey 4 switches the transponder ON. In the DA40 the standby
altimeter may go to STD even when the PFD does not. ALT held (Tmr/Ref, not in the C182T), MENU held (Nearest)
and MSG (Alerts) need the PFD's top softkeys too: in the PFD Opt menu ALT held is STD Baro and MENU held Back.
⇆ in FMS1 and FMS2 needs the MFD's top softkeys (in the Map Opt menu it toggles Traffic), and the MFD's other
softkey shortcuts need them too, on the page the cheat sheet names.

- FMS1 is the PFD and FMS2 the MFD, as the G1000 numbers them. ⇆ held with a ring zooms the PFD's inset map in
  FMS1, which shows only with the inset on, and the MFD's map in FMS2. ⇆ tapped opens the MFD's engine page,
  and tapped again goes back. Use ⇆ for both steps. If you leave the engine page another way, the next tap
  still sends Back and can toggle Charts on the map page.
- CRS1 sets the CDI's course (the PFD's CRS knob), and ⇆ there centres it. BARO is the PFD's BARO knob.
- HDG's ⇆ held is LVL.
- VNAV is the GFC 700's VNV, as the IFR-1's legend reads, not the MFD's Detail softkey.
- VS held is FLC. In FLC the AP VS light blinks, as FLC has no light.
- Held: ALT the PFD's Tmr/Ref window (minimums), APR back course, MENU the PFD's Nearest window, CLR the MFD's
  charts, PROC the MFD's Checklist softkey.

### COWS DA40

As the G1000 NXi, and:

- BARO sets the standby altimeter with the PFD's, and ⇆ there sets STD on both.
- Held in FMS1 and FMS2 alike: CDI the electric fuel pump, FPL the NG's fuel transfer pump (the XLS ignores
  it), OBS pitot heat.
- XPDR's dimmers are the panel and glareshield lights, MODE's ⇆ held the three cabin lights.

### Carenado C182T

The G1000 NXi's displays (as in the G1000 NXi profile: FMS1 the PFD, FMS2 the MFD, CRS1, BARO) with the KAP
140:

- VNV is VNAV tapped in FMS1 and FMS2, and the knob push held in AP ([VNV with the KAP
  140](#vnv-with-the-kap-140)); VNAV held is the MFD's Detail softkey.
- Press AP, then VS: VS leaves ALT hold for VS mode, and the rings set the rate for 5 s. VS has no hold.
- Held: APR the KAP 140's REV (back course), MENU the PFD's Nearest window, CLR the MFD's charts, PROC the MFD's
  Checklist softkey, CDI the electric fuel pump (FMS1 and FMS2 alike).
- XPDR's inner ring with ⇆ held dims the two cabin lights. The G1000's displays stay at full brightness: the
  profile keeps the avionics dimmer full while MobiFlight runs, and XPDR's outer ring with ⇆ held dims the
  other panel lights.

### GFC 500 and G3X Touch

- FMS1 is the PFD and FMS2 the MFD, each by the right knob of its display. ⇆ in FMS1 and FMS2 does nothing: the
  G3X has no map range or HOME key from outside.
- While the PFD fills its screen, as it does when it starts, its right knob sets the altimeter and the course:
  FMS1's outer ring steps the altimeter setting as BARO's inner ring does, its inner ring the course, and the
  push centres the course. The inner ring and the push do so with the CDI on a NAV radio, or on GPS in OBS mode,
  else nothing. In split screen FMS1 works the MFD pane.
- CRS1's outer ring takes one 10° step.
- HDG's ⇆ held is LVL.
- VNAV is the GFC 500's VNV. VS held is IAS, the GFC 500's FLC; the AP rings' 5 s also start when IAS engages.
- Held: MENU NRST. CLR is BACK; ENT, MSG, FPL and PROC do nothing.

### GNS 530/430

- FMS1 is the GNS 530, FMS2 the GNS 430. With ⇆ held the inner ring is the unit's map range and the outer ring
  COM 1's or COM 2's volume. ⇆ tapped does nothing: the GNS has no HOME key.
- VNV is the knob push held in AP ([VNV with the KAP 140](#vnv-with-the-kap-140)); VNAV is the GNS 530's VNAV
  key, and does nothing in FMS2.
- Press AP, then VS: VS leaves ALT hold for VS mode, and the rings set the rate for 5 s. VS has no hold.
- Held: APR the KAP 140's REV (back course), CLR the GNS's default map page.

### TDS GTN 750Xi/650Xi

- FMS1 is the GTN 750Xi, FMS2 the GTN 650Xi. TDS's GTN takes only its bezel from outside: HOME, D→, the knobs.
  With ⇆ held the outer ring is the GTN's volume and the inner ring its inner knob turned the other way, so
  clockwise zooms out on a map page; on any other page it works the knob backwards: turn it without ⇆ there. ⇆
  tapped is HOME.
- MENU is HOME too, held down as long as MENU is: the GTN times the press itself, a tap is HOME and held 2 s it
  is back to the map. ENT is the volume knob's push (squelch with COM selected, ident with NAV), sent as a
  tap, as held 2 s it would tune 121.5. CLR does nothing, and neither do CDI, OBS, MSG, FPL, VNAV and PROC,
  which are on the touchscreen. The knob push toggles COM and NAV, and held flips the frequencies.
- VNV is the knob push held in AP ([VNV with the KAP 140](#vnv-with-the-kap-140)).
- Press AP, then VS: VS leaves ALT hold for VS mode, and the rings set the rate for 5 s. VS has no hold.
- Held: APR the KAP 140's REV (back course).

### Black Square Bonanza

The Bonanza's keys are laid out for TDS's GTN 750Xi and 650Xi. Where a key is free on the GTNs, it also does
what it does on the other navigators the Bonanza's tablet offers (GNS 530/430, PMS50's GTN, KLN 90B). FMS1
works the primary navigator, whichever the tablet selects, and FMS2 the secondary.

- With ⇆ held, FMS1's outer ring is the GNS 530's map range, the GTN 750's volume and the KLN 90B's left outer
  knob, its inner ring the map range and the KLN 90B's left inner knob; FMS2's are the GNS 430's map range and
  the GTN 650's volume, and the secondary's map range. On a GTN the inner ring is its inner knob turned the
  other way: off a map page turn it without ⇆. ⇆ tapped is the GTN's HOME.
- MENU tapped is the navigators' MENU (the KLN 90B's ALT) and also the GTN's HOME, held down as long as MENU
  is: held 2 s, the GTN goes back to the map. In FMS1, MENU held 0.7 s is also the MD41's APR ARM.
- In FMS1, CLR and ENT are the EDM 800's STEP and LEAN FIND, side by side as its left and right buttons: a tap
  is a short press, sent as the key is let go, held 0.7 s a long press. In FMS2 they are the GNS 430's (and
  PMS50's); CLR held is the default map page.
- In FMS1, VNAV is the vertical speed calculator ([VNV in the Bonanza](vnv-bonanza.md)), and PROC held the
  MD41's OBS. In FMS2, VNAV steps the KDI 572R DME selector.
- HDG's ⇆ also sets the HSI's course (the yellow arrow) to the heading, and held is the yaw damper. HDG held
  does the same as HDG's ⇆ tapped.
- NAV held is the HSI's source switch, NAV 1 or RNAV, which CRS1 needs on RNAV.
- APR held is the go-around (the sim's TOGA event, which Black Square's manual gives for the throttle's GA
  button), in place of back course, as a back course is seldom flown. It works with TDS's GTN, not with Working
  Title's GNS, which has no go-around mode. Back course is FMS1's CDI held.
- ALT held is the KAS 297B's ARM. VS held is the flight director, with the autopilot off only.
- In FMS1, where the Bonanza is mostly flown, OBS, MSG and FPL held do what HDG, NAV and APR held do, the keys
  in their positions; their taps stay the navigators' keys.
- Held in FMS2: ENT the KFC 150's self-test with the autopilot off, MSG the oxygen valve, FPL the tip tank
  transfer pumps (both off if either runs, else both on), OBS prop heat, CDI the fuel boost pump, one position
  on from where it is (off, low, high, off), VNAV the air conditioner with its blower, as Black Square's
  Bonanza manual names these switches. The fuel selector stays in the cockpit.
- BARO's rings and ⇆ set both altimeters, the right-hand one to the left-hand one's setting.
- In every mode but FMS2, COM2, NAV2, BARO and CRS2, CLR and ENT are the EDM 800's.

## Limitations

- MobiFlight sends a key's release to the mode the IFR-1 is in when the key comes up, and a hold to the button
  the key went down on. A change of mode, or leaving shift with the knob push, lets go of ⇆ and of every key
  with a hold: one still held then sends nothing, neither its tap nor its hold. So a key of the bottom row or
  on the right held while the knob push leaves shift does nothing; entering shift keeps the keys on the right,
  which do the same in a mode and its shifted mode, but lets go of ⇆, so a hold of COM1's or COM2's ⇆ sends
  nothing in HDG or BARO.
- A key of TDS's GTN held while changing mode is still let go on the GTN it went down on: the knob push with
  the change itself, D→ and MENU (GTN and Bonanza profiles) when let go in any mode.
- If MobiFlight restarts or loses the IFR-1 while ⇆ is held, the profile never sees ⇆ come up, and the rings of
  FMS1, FMS2, AP and XPDR keep doing what they do with ⇆ held. Change mode to end it. A tap of ⇆ ends it too,
  but also sends its tap: the VFR code in XPDR, HOME or the engine page in FMS1 and FMS2.
- The rings send one step per detent, without acceleration. MobiFlight passes on every detent of a fast spin;
  whether the sim keeps up is [to check](checks.md).
- D→, MENU, CLR and ENT outside FMS1 and FMS2 need MobiFlight 11.3.1.5 or newer, which reports them in every
  mode.
- The AP keys' lights show the autopilot's modes from the sim's flags, in the G3X profile those for NAV and
  APR from its autopilot's own state of the two keys too; the flash of the mode key in shift is MobiFlight's
  own and needs the IFR-1's firmware 1.2 or newer (early access only from Octavi as of December 2026).

What the profiles leave without a control: in every profile the transponder's IDENT, 121.5
and the ADF, including its ident audio, and the maps' pan and pointer; in the Bonanza, the GNS 530's and 430's
COM volume (the GTNs' volume is FMS1's and FMS2's outer ring with ⇆ held), the GTNs' volume push, the GNS
530's CLR, ENT, MAP (CLR held long) and VNAV and PMS50's GTN 750's and the KLN 90B's CLR and ENT (FMS1's CLR
and ENT are the EDM 800's, its VNAV the vertical speed calculator), the MD41's lamp test, the KLN 90B's left
CRSR, the KR 87's keys and the weather radar; the GFC 700's and GFC 500's FD and YD; in the G1000 NXi and DA40
profiles the MFD's Detail softkey. The cheat sheets mark every control that does nothing in a profile, with
the reason.

[vnv]: https://github.com/saschagrunert/avionics-panel/blob/47f9158a087e267ea198cfc0b2ca5aa7412cdcf1/docs/using/mapping.md#vnv-without-vnav
