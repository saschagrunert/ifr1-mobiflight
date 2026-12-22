"""The statements the family tables write MobiFlight's calculator code with, in the simulator's RPN (MSFS 2024
SDK, Reverse Polish Notation). MobiFlight's WASM module runs a code as it is, with "@" replaced by the input's
value (MSFS2020CustomInputAction.cs), so no code holds one.

- k(): a key event of the SDK's Key Events pages, with its one parameter in front if it takes one;
- h(): an H: event, which the SDK's RPN page describes as going to an instrument's JavaScript only;
- bezel(): a unit's buttons as H: events of one prefix, the instrument's, as {button: h(prefix + suffix)};
- lset(): an L: variable set to a value, which an aircraft's own code, or the profile itself, reads;
- flip(): an L: variable of a switch flipped (Boolean);
- radio(): a code written for any NAV radio, its number as "#", for one of them;
- keep() and kept(): a value kept in an L: variable for the flight it was kept in, and the test that it was, with
  forget(), which a light runs over and over to notice another flight;
- turn(): a step of so many degrees from a reading, rounded to whole degrees (near: the SDK's HEADING_BUG_SET
  takes whole ones) and wrapped to 0 to 360 (dnor), set with a key event that takes degrees (HEADING_BUG_SET,
  VOR1_SET, GPS_OBS_SET).
"""
import re


def k(event, value=None):
    return f"(>K:{event})" if value is None else f"{value} (>K:{event})"


def h(event):
    return f"(>H:{event})"


def bezel(prefix, suffixes):
    return {button: h(prefix + suffix) for button, suffix in suffixes.items()}


def lset(variable, value):
    return f"{value} (>L:{variable})"


def flip(variable):
    return f"(L:{variable}, Bool) ! (>L:{variable})"


def radio(code, number):
    return code.replace("#", str(number))


def turn(reading, event, degrees):
    return f"(A:{reading}, degrees) {abs(degrees)} {'+' if degrees > 0 else '-'} near dnor (>K:{event})"


# the sim's clock, as gauges and MobiFlight's own blinking read it: seconds since the flight started, which starts
# anew with each flight loaded (follow() stops VNV when it went back)
NOW = "(E:SIMULATION TIME, seconds)"
# the sim's date and time (seconds since the year 1), which runs with NOW (keep())
WHEN = "(E:ABSOLUTE TIME, seconds)"
KEPT_AT = "_KeptAt"              # of an L: variable keep() keeps a value in, the variable it keeps WHEN in
_SLACK_S = 30                    # how far the two clocks may part in a flight


def keep(variable, value):
    """Keeps a value (an RPN value) in an L: variable, and when (WHEN) in the variable's KEPT_AT, for kept()"""
    return f"{value} (>L:{variable}) {WHEN} (>L:{variable}{KEPT_AT})"


def kept(variable):
    """The test that keep() kept its value in this flight: no longer ago than the flight has run (NOW), and not
    ahead, within _SLACK_S. L: variables outlive a flight, so a VFR code or STD of the flight before leaves nothing to
    return to: one of another date or time is too far off, and one of a flight that started at the same time was
    kept later in it than this one has run, until this one has run as long: forget() clears it before that.
    Setting the sim's clock by hand forgets a value too, which does no harm. As an interval round half of NOW,
    without a register."""
    return f"{WHEN} (L:{variable}{KEPT_AT}, Number) - {NOW} 2 / - abs {NOW} 2 / {_SLACK_S} + <"


def forget(codes, clock):
    """What keep() kept in these codes forgotten as another flight starts, run over and over: NOW gone back since the
    last run, kept in the L: variable clock, clears each KEPT_AT. NOW stands still in a pause and runs on when the
    sim's time of day is set, so neither clears one, nor does the first run (clock 0). A flight loaded while this does
    not run goes unnoticed once it has run past clock. Leaves nothing on the stack."""
    stamps = dict.fromkeys(re.findall(rf"\(>L:(\w+{KEPT_AT})\)", codes))
    return f"{NOW} s0 (L:{clock}, Number) < if{{ {' '.join(lset(s, 0) for s in stamps)} }} l0 (>L:{clock})"
