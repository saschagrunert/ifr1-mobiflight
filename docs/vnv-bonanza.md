# VNV in the Bonanza

The KFC 150 has no VNAV and the GTNs drive none through it, so VNV is a vertical speed calculator ([VNV without
VNAV][vnv]): one press works out the vertical speed that reaches the KAS 297B's selected altitude at the
GTN's active waypoint, up or down, sets it and engages VS. Then it works the rate out anew every 30 s, while
the IFR-1's profile runs, which gets close to following a path.

1. Fly with the autopilot engaged, in ALT hold or any other mode (not on a glideslope).
2. In AP, turn the rings to the altitude to reach (outer 1000 ft, inner 100 ft), on the KAS 297B; while it
   shows the rate, as after VS ENG, the rings set the rate instead: wait until it shows the altitude again.
3. On the GTN 750 make the fix where you want to be at that altitude the active waypoint: D→ to it, or fly
   the flight plan's leg to it.
4. Press VNAV in FMS1 (the ALT key, VNAV in its legend over it), or hold the AP knob's push for 0.7 s in AP.
   The KAS 297B shows the rate for 2 s and the KFC 150 enters VS; the KAS 297B captures the altitude at the
   end.
5. Every 30 s VNV sets the rate again from the distance and ground speed left; the AP VS light blinks while it
   does. It stops when the altitude is captured or VS ends, when you set the rate yourself (the AP rings while
   the KAS 297B shows the rate, after VNV's own VS too; or with ⇆ held, inner 100 ft/min, outer 500 ft/min),
   and with 100 ft or less to go or the waypoint passed, first easing a descent to 300 ft/min or levelling a
   climb off; the AP VS light then shows VS steady again. Press VNAV again to start it anew.

The rate is rounded to 100 ft/min and kept between 300 and 1500 ft/min down or 300 and 2000 ft/min up. VNV
guards the airspeed by the Bonanza's own speeds in the sim: a climb only at 1.3 times the stall speed or
faster, a descent only below 95 % of Vne; a recalculated climb that slows below that levels off (0 ft/min),
and a descent that reaches it eases to 300 ft/min, and VNV stops. VNV sets nothing within 100 ft of the
selected altitude, without a distance from the GTN (no active waypoint), or at 30 kt or less over the ground.

[vnv]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav
