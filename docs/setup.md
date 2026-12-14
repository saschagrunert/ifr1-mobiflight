# Setting up

1. Install MobiFlight 11.3.1.5 or newer. Every command goes through MobiFlight's WASM module in the sim's
   Community folder: when MobiFlight offers it, choose Install Now with the sim closed.
2. Quit Octavi's own plugin and keep it from starting with the sim. Only one program can open the IFR-1 at a
   time: with the plugin or Octavi's configuration tool running, MobiFlight sees no input.
3. Plug in the IFR-1 and open the downloaded profile in MobiFlight (File, Open). MobiFlight binds it to the
   connected IFR-1 by itself, by the name the IFR-1 gives itself, and says "We've updated your project to work
   with" the IFR-1. Two IFR-1s on one PC are not supported.
4. Start a flight with the avionics on and choose Run. In COM1, turn the inner ring one detent: COM 1's
   standby frequency must step by one channel.
5. Save the project (File, Save), so that MobiFlight keeps the binding. Until you do, it binds the project
   again and shows its "We've updated your project" message each time you open it.

## If nothing happens

If the frequency does not step:

- Octavi's plugin or configuration tool still runs (step 2): MobiFlight then shows no input from the IFR-1.
- MobiFlight's WASM module is missing from the Community folder: install it from MobiFlight with the sim
  closed (Extras, Microsoft Flight Simulator, Re-install WASM Module).
- The IFR-1 was not plugged in when the project opened: plug it in and open the project again.
- MobiFlight shows the IFR-1 as missing: bind it in Extras, Controller Bindings. MobiFlight takes an IFR-1 that
  names itself "Octavi" as well as "IFR1", but binds a project by the name and GUID it carries.
- D→, MENU, CLR and ENT do nothing outside FMS1 and FMS2: MobiFlight before 11.3.1.5 reports them only there.
  Update MobiFlight.
- Octavi's registry fix for the IFR-1's GUID is not needed. The project carries the GUID that fix sets, so with
  it applied the two match without binding.

To report what does not work, MobiFlight's log helps: in Extras, Settings, General, turn on Show Log Panel and
set Log Level to Debug, try the control again, then choose Extras, Copy logs to clipboard and paste the log
into the [report][report].

The AP keys' lights are meant to show the autopilot's modes in every mode of the IFR-1, from the sim's
autopilot flags ([To check on the device](checks.md)). The flash of the mode key in shift is
MobiFlight's own and needs the IFR-1's firmware 1.2 or newer, which Octavi offers as early access only.

## The VFR code

⇆ in XPDR and MODE squawks 7000, the VFR code in EASA's airspace. For another, as 1200 in the US, either
change the project by hand or write it anew with that code.

By hand, in MobiFlight: in the project's list, open the input item named `XPDR_TOG: XPNDR_SET, …` and, in its
On Release action, change `7000` in the custom code to your code; then the same in the item
`XPDR^_TOG: XPNDR_SET, …`. The code stands once in each, without leading zeros: 0400 is `400`. Save the project.

Written anew: install Python 3.10 or newer from [python.org](https://www.python.org/downloads/) first. Download
Source code (zip) from the release [Latest build][rolling], unpack it, and in a terminal in its folder run
`py -m mobiflight --ifr1 cows-da40 --vfr 1200` (`python3` in place of `py` on Linux and macOS), with your
profile's key in place of `cows-da40`: the part of its file name after `avionics-panel-ifr1-`, or one of what
`py -m mobiflight --list` lists. `--vfr` takes all four digits: `--vfr 0400`. It writes
`avionics-panel-ifr1-cows-da40.mfproj` ([Development](development.md#building)). Add `--serial` with your
IFR-1's serial, the `JS-…` after `"Serial":` in a project MobiFlight bound and you saved (step 5), and the new
project is bound to your IFR-1 already.

The printed cheat sheets say 7000. For sheets with your code, write the cards with it too:
`py -m mobiflight --cards cards.zip --vfr 1200`, and open the sheets in `cards.zip`. The projects its index
links are the release's, which squawk 7000, as the index says: use the one you wrote.

## Updating

Latest build is replaced with each change, and the date and commit at the end of the project's name in
MobiFlight say which build is open (watch the repository's releases to hear of a new one). Download the new
project and open it in place of the old; any change of your own, as another VFR code or a mapping on a control
that does nothing, is to be made again.

## With an Avionics Panel too

MobiFlight runs one project at a time, and a project holds several profiles, each on a tab of its own. To fly
both, add the IFR-1's profile to the panel's project as a tab: the + beside the tabs, From existing project
(the panel's [Generated profiles][panel-profiles]). To update it later, remove that tab (its menu, Remove), add
the new project's profile the same way, and save the project. The two are no longer kept in step
([Development](development.md#the-panels-tables)): a panel project built from a later commit than the panel's
47f9158, as its latest build may be, may set its variables otherwise, so a squawk or altimeter setting kept by
one may not come back from the other.

[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[report]: https://github.com/saschagrunert/ifr1-mobiflight/issues/new/choose
[panel-profiles]: https://github.com/saschagrunert/avionics-panel/blob/47f9158a087e267ea198cfc0b2ca5aa7412cdcf1/docs/using/mapping.md#generated-profiles
