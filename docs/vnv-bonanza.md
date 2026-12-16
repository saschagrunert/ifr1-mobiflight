# VNV in the Bonanza

The KFC 150 has no VNAV and the GTNs drive none through it, so VNV is a vertical speed calculator ([VNV without
VNAV][vnv]): one press works out the vertical speed that reaches the KAS 297B's selected altitude at the
active waypoint, up or down, sets it and engages VS. Then it works the rate out anew every 30 s, while the
IFR-1's profile runs, which gets close to following a path. The distance comes from the KNS 81 while the HSI
is on RNAV (NAV held), else from TDS's GTN, else from the sim's distance to the active waypoint, which the
GNS 530 and PMS50's GTN give.

1. Fly with the autopilot engaged, in ALT hold or any other mode (not on a glideslope).
2. In AP, turn the rings to the altitude to reach (outer 1000 ft, inner 100 ft), on the KAS 297B.
3. On the GTN 750 make the fix where you want to be at that altitude the active waypoint: D→ to it, or fly
   the flight plan's leg to it.
4. Press VNAV in FMS1 (the ALT key, VNAV in its legend over it), or hold the AP knob's push for 0.7 s in AP.
   The KAS 297B shows the rate for 2 s and the KFC 150 enters VS; the KAS 297B captures the altitude at the
   end. From ALT hold the KAS 297B may show its old rate for a moment; VNV corrects it after about a second.
   One press is enough.
5. Every 30 s VNV sets the rate again from the distance and ground speed left; the AP VS light blinks while it
   does. For 5 s after VS engages (VNV's VS too) the AP rings set the rate, not the altitude: hold ⇆ while
   turning to set the altitude then. VNV stops when the altitude is captured or VS ends, or when you set the
   rate yourself (the AP rings in those 5 s or after a tap of the knob push: inner 100 ft/min, outer
   500 ft/min; or with ⇆ held). It also stops with 100 ft or less to go, with no distance left to read, or at
   30 kt or less over the ground, first setting 300 ft/min toward the selected altitude (0 ft/min in a climb
   too slow, below); the autopilot's capture then ends the climb or descent. The AP VS light then shows VS
   steady again. Press VNAV again to start it anew.

The rate is rounded to 100 ft/min and kept between 300 and 1500 ft/min down or 300 and 2000 ft/min up. VNV
guards the airspeed by the Bonanza's own speeds in the sim: a climb only at 1.3 times the stall speed or
faster, a descent only below 95 % of Vne. These limits apply as soon as VS holds the rate. A slow climb
levels off (0 ft/min), a fast descent eases to 300 ft/min, and VNV stops. VNV sets nothing within 100 ft of the
selected altitude, without a distance to the active waypoint (none active), or at 30 kt or less over the
ground.

Passing the waypoint does not stop VNV by itself. Where a source reads 0 nm as it passes, VNV takes the next
one in the order above, down to the sim's distance to the active waypoint, and stops only where every one
reads 0 (no distance); where a source gives the next waypoint's distance at once, VNV works the rate out to
that waypoint instead, at its next 30 s recalculation.

The distance of TDS's GTN (`L:TDSGTNXI_NextWaypointDistanceNM`) is not the GTN 750's alone: the variable is
one for both TDS units, and it keeps its last value when the tablet changes the Bonanza's first navigator from
TDS's GTN to another (the GNS 530, the KLN 90B, PMS50's GTN) during a flight. VNV then reads that old distance
ahead of the sim's. The profile cannot tell this case apart: TDS's variable for its module
(`L:TDSGTNXI_INSTALLED`) says only that the module runs, not that a GTN is fitted, and the sim's distance may
be its own flight plan's rather than the navigator's. With another navigator fitted, check in the sim's
developer mode that `L:TDSGTNXI_NextWaypointDistanceNM` reads 0 ([checks](checks.md)); while it holds a
distance, VNV takes it.

[vnv]: https://github.com/saschagrunert/avionics-panel/blob/47f9158a087e267ea198cfc0b2ca5aa7412cdcf1/docs/using/mapping.md#vnv-without-vnav
