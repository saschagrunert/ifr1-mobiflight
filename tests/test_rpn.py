"""The tests' own simulator (tests/rpn.py), which most behaviour tests run the profiles' codes on, held to the RPN
the simulator runs: its operators, registers and events, and the codes it refuses; and the statements the tables are
written with (mobiflight/families/rpn.py), run on it."""
import pytest

from mobiflight.families import rpn as statements
from tests import rpn
from tests.rpn import every_path, run, well_formed


@pytest.mark.parametrize(("code", "value"), [
    ("2.5 near", 3), ("-2.5 near", -2), ("2.49 near", 2),          # near rounds half up, as the SDK's page says
    ("-10 dnor", 350), ("370 dnor", 10), ("360 dnor", 0),          # dnor wraps to 0 to 360
    ("-7 3 %", -1), ("7 3 %", 1),                                  # % takes the dividend's sign, as C's fmod
    ("3 4 -", -1), ("8 2 /", 4), ("3 4 min", 3), ("3 4 max", 4), ("-2 abs", 2), ("2 neg", -2), ("2.7 flr", 2),
    ("1 0 and", False), ("1 0 or", True), ("0 !", True), ("2 1 >", True), ("2 2 ==", True), ("0x12 1 +", 19),
])
def test_an_operator_does_what_the_sdk_says(code, value):
    assert run(f"{code} (>L:X)") == [("L:X", value)]


def test_registers_keep_a_value_for_the_code():
    # sN keeps the top of the stack in N, spN takes it there, lN puts it back
    assert run("5 s0 l0 + (>L:X)") == [("L:X", 10)]
    assert run("5 sp0 l0 l0 * (>L:X)") == [("L:X", 25)]
    with pytest.raises(KeyError):
        run("l3 (>L:X)")                                           # a register nothing stored


def test_events_and_variables():
    # K:2: takes its two values in order (the index below the value), a B: _Set sets what the input event reads, an
    # L: variable reads as set, an H: event goes out after the K: events, as the gauge runs it
    assert run("2 1013 (>K:2:KOHLSMAN_SET)") == [("K:KOHLSMAN_SET", (1013, 2))]
    assert run("1 (>B:X_Set) (B:X) (>L:Y)") == [("B:X_Set", 1), ("L:Y", 1)]
    assert run("3 (>L:X) (L:X, Number) 1 + (>L:Y)") == [("L:X", 3), ("L:Y", 4)]
    assert run("(>H:A) (>K:B) 1 (>L:C)") == [("K:B", None), ("L:C", 1), ("H:A", None)]
    assert run("(A:X, Bool) if{ 1 (>L:Y) } els{ 2 (>L:Y) }", {"X": 0}) == [("L:Y", 2)]


@pytest.mark.parametrize(("code", "why"), [
    ("1 (>H:A)", "with a value on the stack"),                    # an H: event takes no value
    ("(>L:X)", "from an empty stack"),
    ("1 } 2 (>L:X)", "closes no block"),                           # a stray } would end the run unseen
    ("1 (>L:X) }", "closes no block"),
    ("1 if{ 1 (>L:X) } }", "closes no block"),
    ("1.5 (>K:A)", "K:A"),                                         # the sim takes a K: value as a whole number
    ("1 2 (>L:X)", None),                                          # a value left on the stack
])
def test_the_simulator_refuses_what_the_sim_would_not_run(code, why):
    with pytest.raises(AssertionError, match=why):
        run(code)


@pytest.mark.parametrize(("code", "why"), [
    ("@ (>K:A)", "@"),                                             # MobiFlight puts the button's value there
    ("1 (>L:X)  (>K:A)", None),                                    # two spaces: not the tokens joined
    ("(A:X, Bool) if{ (>K:A)", None),                              # a block left open
    ("1 2 +", None),                                               # sets nothing
    ("1 (>L:X) foo", "foo"),                                       # a token RPN does not have
    (" ".join(["(>K:AP_MASTER)"] * 67), None),                     # 1000 bytes or more
])
def test_well_formed_refuses_what_mobiflight_would_not_take(code, why):
    with pytest.raises(AssertionError, match=why):
        well_formed(code)


@pytest.mark.parametrize(("size", "taken"), [(998, True), (999, True), (1000, False), (1001, False)])
def test_well_formed_takes_a_code_under_1000_bytes(size, taken):
    code = f"{'1' * (size - 7)} (>L:X)"                            # a number of so many digits, set
    assert len(code) == size
    if taken:
        well_formed(code)
    else:
        with pytest.raises(AssertionError):
            well_formed(code)


def test_every_path_needs_a_path_that_runs():
    with pytest.raises(AssertionError, match="no path"):
        every_path("1 0 / (>L:Y)")                                 # a code no path of runs is no code checked


def test_the_statements_run_as_they_say():
    assert run(statements.k("AP_MASTER")) == [("K:AP_MASTER", None)]
    assert run(statements.k("XPNDR_SET", 4608)) == [("K:XPNDR_SET", 4608)]
    assert run(statements.h("AS1000_PFD_BARO_INC")) == [("H:AS1000_PFD_BARO_INC", None)]
    assert statements.bezel("AS530_", {"CLR": "CLR_Push"}) == {"CLR": "(>H:AS530_CLR_Push)"}
    assert run(statements.lset("X", 2)) == [("L:X", 2)]
    assert run(statements.flip("X"), {"L:X": 1}) == [("L:X", False)]
    assert statements.radio("(A:NAV OBS:#, degrees)", 2) == "(A:NAV OBS:2, degrees)"
    for reading, degrees, value in ((359.7, 1, 1), (0.4, -1, 359), (355, 10, 5), (200, -10, 190)):
        assert run(statements.turn("HEADING", "HEADING_BUG_SET", degrees), {"HEADING": reading}) == [
            ("K:HEADING_BUG_SET", value)], (reading, degrees)


@pytest.mark.parametrize(("kept_at", "now", "when", "kept"), [
    (1_000_040, 50, 1_000_050, True),                               # kept 10 s ago in a flight of 50 s
    (1_000_000, 50, 1_000_050, True),                               # kept as the flight started
    (999_900, 50, 1_000_050, False),                                # before this flight
    (1_000_090, 50, 1_000_050, False),                              # ahead of the sim's time, past the slack
    (0, 50, 1_000_050, False),                                      # never kept
])
def test_kept_is_a_value_kept_in_this_flight(kept_at, now, when, kept):
    state = {"E:SIMULATION TIME": now, "E:ABSOLUTE TIME": when, "L:X_KeptAt": kept_at}
    assert run(f"{statements.kept('X')} (>L:Y)", state) == [("L:Y", kept)]
    assert run(statements.keep("X", 3), state) == [("L:X", 3), ("L:X_KeptAt", when)]


def test_every_path_finds_a_branch_that_leaves_the_stack_unbalanced():
    # a value left behind on a way no other test takes fails, as does one taken off an empty stack
    every_path("(A:AUTOPILOT MASTER, Bool) if{ 1 } els{ 0 } (>L:x)")
    for code in ("(A:AUTOPILOT MASTER, Bool) if{ 1 2 } els{ 0 } (>L:x)", "(A:AUTOPILOT MASTER, Bool) if{ + } 1 (>L:x)",
                 "(A:AUTOPILOT MASTER, Bool) if{ 4 } (>A:TRANSPONDER STATE:1, Enum)",      # a variable set from nothing
                 "(A:AUTOPILOT MASTER, Bool) if{ 1 sp0 } l0 (>L:x)"):                      # a register never stored
        with pytest.raises((AssertionError, IndexError, KeyError)):
            every_path(code)


def test_every_path_refuses_a_code_of_too_many_branches():
    # 2 ** its if{ blocks runs: one past the cap fails at once, before the tests grow slow; the cap is the limit
    branch = "(A:AUTOPILOT MASTER, Bool) if{ 1 (>L:x) }"
    every_path(" ".join([branch] * rpn.MAX_IFS))
    with pytest.raises(AssertionError, match=f"{rpn.MAX_IFS + 1} if{{ blocks take"):
        every_path(" ".join([branch] * (rpn.MAX_IFS + 1)))
