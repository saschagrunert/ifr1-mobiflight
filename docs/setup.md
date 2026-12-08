# Setting up

1. Install MobiFlight 11.3.1.5 or newer (on 11.3 before it, D→, MENU, CLR and ENT do nothing outside FMS1 and
   FMS2, as MobiFlight reports them only there). Every command goes through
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
  closed (Extras, Microsoft Flight Simulator, Re-install WASM Module).
- The IFR-1 was not plugged in when the project opened: plug it in and open the project again.
- MobiFlight shows the IFR-1 as missing: bind it in Extras, Controller Bindings. MobiFlight takes an IFR-1 that
  names itself "Octavi" as well as "IFR1", but binds a project by the name and GUID it carries.

The AP keys' lights are meant to show the autopilot's modes in every mode of the IFR-1, from the sim's
autopilot flags ([To check on the device](checks.md)). The flash of the mode key in shift is
MobiFlight's own and needs the IFR-1's firmware 1.2 or newer, which Octavi offers as early access only.

For another VFR code than 7000, as 1200 in the US, change `7000` in the project's `XPDR_TOG` and `XPDR^_TOG`
items, where it stands once in each (without leading zeros: 0400 is `400`). Or write the profile with that
code: download Source code (zip) from the release [Latest build][rolling], unpack it, and with Python 3.10 or
newer run `py -m mobiflight --ifr1 cows-da40 --vfr 1200` in a terminal in its folder (`python3` on Linux and
macOS), with your profile's key in place of `cows-da40`: the part of its file name after
`avionics-panel-ifr1-`, or one of what `py -m mobiflight --list` lists. It writes
`avionics-panel-ifr1-cows-da40.mfproj` ([Development](development.md#building)). The printed cheat sheets still
say 7000.

To update: Latest build is replaced with each change, and the date and commit at the end of the project's name
in MobiFlight say which build is open (watch the repository's releases to hear of a new one). Download the new
project and open it in place of the old; any change of your own, as another VFR code or a mapping on a control
that does nothing, is to be made again.

With an Avionics Panel too: MobiFlight runs one project at a time, and a project holds several profiles, each
on a tab of its own. To fly both, add the IFR-1's profile to the panel's project as a tab, with the + beside
the tabs, From existing project (the panel's [Generated profiles][panel-profiles]).

[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[panel-profiles]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#generated-profiles
