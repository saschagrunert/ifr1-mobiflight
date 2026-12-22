"""What a profile of an aircraft of its own adds to the rules every profile shares (Aircraft), by the profile's key
(SETTINGS, of()): the aircraft its project is for, its own uses, BARO's coarse steps and the code a light carries for
it.
"""
from collections.abc import Callable
from dataclasses import dataclass

from mobiflight.families import black_square_bonanza
from mobiflight.ifr1.extras import bonanza_extra, c182t_extra, da40_extra


@dataclass(frozen=True)
class Aircraft:
    """A profile's own settings, each None or empty where it has none:

    - HUBHOP: the aircraft its project is for, by HubHop's names of the aircraft its presets are for
      (mfproj.project(): MobiFlight's wizard offers only their presets until "Project aircraft only" is switched off),
      where the profile is one aircraft's and the project MobiFlight saved for it names it so. The C182T and the DA40
      are one aircraft's too, but no project MobiFlight saved for either names them, and a name HubHop does not list
      would hide their presets: without one the wizard offers every preset.
    - EXTRA: its IFR-1 uses over the panel's ({(IFR-1 button, use): source}), as a function of no arguments
      (layout.uses()).
    - BARO_STEPS: BARO's outer ring, ten of the inner ring's steps at once, where a step reads the setting and
      writes it anew (the Bonanza's two altimeters): ten in one frame would read the same setting and step it once,
      so one code steps it ten at once (the function of the steps). Elsewhere the outer ring sends the panel's BARO_UP
      or _DN TENFOLD_STEPS times where it is a plain event (the G1000 NXi's), its events alone ten times and the
      setting STD kept forgotten once where the step forgets it too (the G3X's and the Bendix/King cockpit's,
      shared.NAV1_KNOBS) (layout.baro_coarse()).
    - STANDBY_FOLLOWS: the light whose code makes the standby altimeter follow the PFD. The COWS DA40's
      (aircraft.DA40_STANDBY) is set by a step of the panel's from the PFD's setting one hundredth of an inHg on, as
      the NXi steps its own only a frame or so later and in a unit the code cannot read (0.01 inHg or 1 hPa). Ten
      steps so would leave it 0.2 inHg off the PFD's 10 hPa. So BARO's outer ring sends the PFD's ten steps alone,
      forgets the setting STD kept as a step does, and starts STANDBY_FOLLOW_S of following (STANDBY_FOLLOW keeps
      the sim's time it ends at): the light's code, which MobiFlight runs over and over, sets the standby to the
      PFD's setting, to 0.01 inHg, while it runs (lights.standby_follow()), once the NXi has set it, in either unit.
      It overwrites a standby set apart with its own knob. The inner ring sends the panel's step, which moves the
      standby at once, and starts the following too, so the standby ends on the PFD's setting in hPa as well.
    - DISPLAYS_FULL: the light whose code keeps the G1000's displays full: Carenado's C182T's avionics dimmer full,
      so they are never dimmed (aircraft.C182T_DISPLAYS), by the code MobiFlight runs over and over, and not only on
      a step of the dimmers.
    """
    HUBHOP: tuple = ()
    EXTRA: Callable[[], dict] | None = None
    BARO_STEPS: Callable[[int], dict] | None = None
    STANDBY_FOLLOWS: str | None = None
    DISPLAYS_FULL: str | None = None


SETTINGS = {
    "black-square-bonanza": Aircraft(HUBHOP=({"Name": "Bonanza A36 Pro", "Vendor": "Black Square"},),
                                     EXTRA=bonanza_extra, BARO_STEPS=black_square_bonanza.baro_steps),
    "cows-da40": Aircraft(EXTRA=da40_extra, STANDBY_FOLLOWS="AP HDG"),
    "carenado-c182t": Aircraft(EXTRA=c182t_extra, DISPLAYS_FULL="AP NAV"),
}
NONE = Aircraft()


def of(key):
    """The settings of the profile of this key (Aircraft), NONE for one without"""
    return SETTINGS.get(key, NONE)


def extra(key):
    """The profile's own IFR-1 uses over the panel's ({(IFR-1 button, use): source}), {} without"""
    own = of(key).EXTRA
    return own() if own else {}
