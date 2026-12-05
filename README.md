# MobiFlight profiles for the Octavi IFR-1

Ready MobiFlight projects that turn the Octavi IFR-1, a desktop knob and key box with eight modes, into the
controls of the aircraft the [Avionics Panel][panel] has profiles for. Each one sends what the panel's profile
of the same name sends. For MSFS 2024 with MobiFlight 11.3.1.5 or newer on Windows. Only the Bonanza's VNV has
been flown on the device yet: what to try first is in [To check on the device](docs/checks.md), and a
[report][report] of what works and what does not is welcome.

## Downloads

One project per profile (an aircraft's own, or one for any aircraft with those avionics), from the release
[Latest build][rolling], each with a cheat sheet (the IFR-1 with what every control does in plain words) and a
card (every event and variable a control sends). Print them on A4 in landscape (on Letter, scaled to fit). All
of them are also on [one page][pages] and in
[avionics-panel-ifr1-cards.zip][cards].

| Profile | Project | Cheat sheet | Card |
| --- | --- | --- | --- |
| Black Square Bonanza | [avionics-panel-ifr1-black-square-bonanza.mfproj][p-black-square-bonanza] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-black-square-bonanza-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-black-square-bonanza-card.html) |
| Carenado C182T | [avionics-panel-ifr1-carenado-c182t.mfproj][p-carenado-c182t] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-carenado-c182t-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-carenado-c182t-card.html) |
| COWS DA40 | [avionics-panel-ifr1-cows-da40.mfproj][p-cows-da40] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-cows-da40-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-cows-da40-card.html) |
| G1000 NXi, as the Cessna 172 Skyhawk G1000 | [avionics-panel-ifr1-g1000.mfproj][p-g1000] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-g1000-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-g1000-card.html) |
| GFC 500 and G3X Touch, as the CubCrafters XCub, Draco X | [avionics-panel-ifr1-g3x.mfproj][p-g3x] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-g3x-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-g3x-card.html) |
| GNS 530/430, as the Cessna 172 Skyhawk Classic | [avionics-panel-ifr1-gns.mfproj][p-gns] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-gns-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-gns-card.html) |
| TDS GTN 750Xi/650Xi, as the Cessna 172 Skyhawk Classic with TDS's GTNs | [avionics-panel-ifr1-gtn.mfproj][p-gtn] | [cheat sheet](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-gtn-sheet.html) | [card](https://saschagrunert.de/ifr1-mobiflight/avionics-panel-ifr1-gtn-card.html) |

## Quick start

1. Install MobiFlight 11.3.1.5 or newer, and its WASM module when it offers it (with the sim closed).
2. Quit Octavi's own plugin and configuration tool: only one program can open the IFR-1.
3. Plug in the IFR-1 and open the project in MobiFlight (File, Open). It binds to the IFR-1 by itself.
4. Start a flight with the avionics on and choose Run: in COM1, one detent of the inner ring steps COM 1's
   standby frequency. Save the project.

For another VFR code than 7000 and what to do when nothing happens: [Setting up](docs/setup.md).

## Docs

- [Setting up](docs/setup.md): installing, troubleshooting, the VFR code, updating, flying with the panel too
- [What each control does](docs/controls.md): every mode, ring, key and hold, per profile
- [VNV in the Bonanza](docs/vnv-bonanza.md): the vertical speed calculator; the KAP 140's in the C182T, GNS
  and GTN profiles works as the panel's ([VNV without VNAV][vnv])
- [To check on the device](docs/checks.md): what to try first on a real IFR-1
- [Development](docs/development.md): building the profiles, keeping in step with the panel, releases

Not affiliated with Octavi, MobiFlight, Microsoft, Garmin or the makers of the aircraft and avionics named
here. Licensed under the [Apache License 2.0](LICENSE).

[panel]: https://github.com/saschagrunert/avionics-panel
[vnv]: https://github.com/saschagrunert/avionics-panel/blob/main/docs/using/mapping.md#vnv-without-vnav
[rolling]: https://github.com/saschagrunert/ifr1-mobiflight/releases/tag/rolling
[cards]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-cards.zip
[pages]: https://saschagrunert.de/ifr1-mobiflight/
[report]: https://github.com/saschagrunert/ifr1-mobiflight/issues/new/choose
[p-black-square-bonanza]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-black-square-bonanza.mfproj
[p-cows-da40]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-cows-da40.mfproj
[p-carenado-c182t]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-carenado-c182t.mfproj
[p-g1000]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-g1000.mfproj
[p-g3x]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-g3x.mfproj
[p-gns]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-gns.mfproj
[p-gtn]: https://github.com/saschagrunert/ifr1-mobiflight/releases/download/rolling/avionics-panel-ifr1-gtn.mfproj
