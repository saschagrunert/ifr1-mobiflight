"""The simulator's RPN for the tests (tests/test_rpn.py holds it to the SDK's): a code's tokens, what it sets, a
run of it on given variables, the checks every generated code passes: well_formed() and every_path(), and the unit
each variable is read in (unit())."""
import itertools
import math
import re

from mobiflight.families import vnv
from mobiflight.families.rpn import KEPT_AT

# a code's tokens: a variable, read as (A:NAME:INDEX, unit), (L:NAME, unit), (E:NAME, unit) (an environment variable,
# as the sim's clock) or (B:NAME) (an input event's value), or set as (>X:NAME) or (>A:NAME:INDEX, unit), a number or
# an operator. An L: name is letters, digits and _, or one an aircraft names otherwise (L_NAME: the COWS DA40's
# standby altimeter, aircraft.py).
TOKEN = re.compile(r"\([^()]*\)|[^\s()]+")
L_NAME = r"L:[A-Za-z0-9_]+|L:KOHLSMAN SETTING HG:2"
READ = re.compile(r"\((?:(?:A:([A-Z0-9 ]+(?::[1-9])?)|(" + L_NAME + r")), [A-Za-z][A-Za-z0-9 ]*|(B:[A-Z0-9_]+)|"
                  r"(E:[A-Z ]+), [A-Za-z][A-Za-z0-9 ]*)\)")
WRITE = re.compile(r"\(>(?:(K:(?:2:)?[A-Z0-9_]+|H:[A-Za-z0-9_-]+|" + L_NAME +
                   r"|B:[A-Za-z0-9_]+_(?:Set|Toggle|Inc|Dec|Push))|(A:[A-Z ]+:[1-9]), Enum)\)")
MAX_IFS = 12                # every_path() runs a code 2 ** its if{ blocks times
REGISTER = re.compile(r"(sp|s|l)([0-9])")         # a register: store and pop, store, load
NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?|0x[0-9A-F]+")
VALUE = re.compile(NUMBER.pattern + r"|[-+!<>%*/]|==|and|or|neg|abs|min|max|dnor|near|flr|if\{|els\{|\}|" +
                   REGISTER.pattern)


def sets(token):
    """What a token sets, as K:EVENT, H:EVENT, L:VARIABLE or A:VARIABLE:INDEX, or None"""
    write = WRITE.fullmatch(token)
    return write and (write[1] or write[2])


def run(code, variables=(), branches=None, default=None):
    """Runs a code as the simulator's RPN does, on these variables ({name: value}, an L: variable with its prefix):
    [(what it set, value)], with None for an event sent without a value, its H: events after the rest, as the gauge
    runs them after the code's K: events. An L: variable it sets reads as set after that,
    and a B: input event's value as its _Set event sets it; a read in any unit gives the value as given (the simulator
    converts no L: variable to Bco16: shared.squawk() packs the code itself). Registers keep values for the code: sN
    keeps the top of the stack in N, spN takes it there, lN puts it back. branches: an iterator of bools that decides
    each if{ in place of the value it takes off the stack (every_path()); default: the value of a variable not in
    variables (None: a KeyError)."""
    variables, stack, out, registers = dict(variables), [], [], {}
    binary = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "%": math.fmod, "*": lambda x, y: x * y,
              "/": lambda x, y: x / y, ">": lambda x, y: x > y, "<": lambda x, y: x < y,
              "==": lambda x, y: x == y, "and": lambda x, y: bool(x and y), "or": lambda x, y: bool(x or y),
              "min": min, "max": max}
    # near rounds half up and % is the signed remainder (the dividend's sign, as C's fmod), as the SDK's RPN page
    # says (Python's round() goes to the even number, its % takes the divisor's sign)
    unary = {"!": lambda x: not x, "near": lambda x: math.floor(x + 0.5), "dnor": lambda x: x % 360, "abs": abs,
             "neg": lambda x: -x, "flr": math.floor}

    def block(tokens, live):
        """Runs the tokens up to the } that closes their block, if live, and returns the ones after it"""
        while tokens and tokens[0] != "}":
            token, tokens = tokens[0], tokens[1:]
            if token == "if{":
                value = stack.pop() if live else None
                taken = live and (next(branches) if branches is not None else bool(value))
                tokens = block(tokens, taken)
                if tokens[:1] == ["els{"]:
                    tokens = block(tokens[1:], live and not taken)
            elif not live:
                continue
            elif READ.fullmatch(token):
                read = READ.fullmatch(token)
                name = read[1] or read[2] or read[3] or read[4]
                value = variables[name] if default is None or name in variables else default
                stack.append(value)
            elif REGISTER.fullmatch(token):
                op, n = REGISTER.fullmatch(token).groups()
                if op == "l":
                    stack.append(registers[n])
                else:
                    registers[n] = stack.pop() if op == "sp" else stack[-1]
            elif sets(token):
                name = sets(token)
                # an event (an input event's _Toggle or _Push too) may go without a value; a variable takes one,
                # which an empty stack would leave unset
                valueless = name.startswith(("K:", "H:")) or re.fullmatch(r"B:\w+_(?:Toggle|Push)", name)
                assert stack or valueless, (
                    f"{name} set from an empty stack", code)
                # an H: event takes no value: the sim would leave one on the stack for what follows, so the tests
                # refuse it, stricter than the sim
                assert not (name.startswith("H:") and stack), (f"{name} sent with a value on the stack", code)
                value = stack.pop() if stack else None
                if name.startswith("K:2:"):
                    name, value = f"K:{name[4:]}", (value, stack.pop())
                out.append((name, value))
                name = out[-1][0]
                if name.startswith("L:"):                # an L: variable reads as set from then on
                    variables[name] = out[-1][1]
                elif name.startswith("B:"):
                    variables[name.removesuffix("_Set")] = out[-1][1]
            elif token in binary:
                right = stack.pop()
                stack.append(binary[token](stack.pop(), right))
            elif token in unary:
                stack.append(unary[token](stack.pop()))
            else:
                stack.append(float(token) if "." in token else int(token, 0))
        return tokens[1:]

    # the code's own } after its end: a stray } before it would stop the run there, unseen
    assert block([*TOKEN.findall(code), "}"], True) == [], ("a } closes no block", code)
    assert not stack, code
    for name, value in out:             # the sim takes a K: event's value as a whole number
        assert not name.startswith("K:") or value is None or all(
            float(v).is_integer() for v in (value if isinstance(value, tuple) else (value,))), (name, value, code)
    # the gauge runs the H: events after the code's K: events (vnv._FROM_ALT): they go out in that order
    return [*(o for o in out if not o[0].startswith("H:")), *(o for o in out if o[0].startswith("H:"))]


def well_formed(code):
    """Asserts a code is one MobiFlight takes: every token reads a variable, sets an event or variable, or is a
    number or operator, every block is closed, and it sets something; no "@", which MobiFlight would replace with
    the button's value; and it fits the 1024 bytes of the message MobiFlight's WASM module takes it in
    (MOBIFLIGHT_MESSAGE_SIZE in its Module.cpp), with room for the command in front of it"""
    tokens = TOKEN.findall(code)
    assert " ".join(tokens) == code and "@" not in code, code
    assert len(code.encode()) < 1000, code
    depth = 0
    for token in tokens:
        assert READ.fullmatch(token) or sets(token) or VALUE.fullmatch(token), (token, code)
        depth += (token in ("if{", "els{")) - (token == "}")
        assert depth >= 0, code
    assert depth == 0 and any(sets(token) for token in tokens), code


def every_path(code):
    """Runs a code down each way its if{ blocks can go, every variable it reads 1 where a path needs no other, and
    asserts each leaves the stack empty, takes nothing off an empty one, sets no variable from an empty stack and loads
    no register that no store on it set: a branch no other test runs is checked too. A path that divides by 0 there
    cannot be told apart from one a real value never takes, and is passed over, but one path at least must run. Each if{
    goes either way on its own, so a code that tests one condition twice fails on a path no value takes (a register
    stored under the first test and loaded under the second, say): write it so each path that loads a register stores
    it. The runs double with each if{: a code of more than MAX_IFS fails at once, before the tests grow slow."""
    ifs = TOKEN.findall(code).count("if{")
    assert ifs <= MAX_IFS, f"{ifs} if{{ blocks take {2 ** ifs} runs: split the code, or raise MAX_IFS: {code}"
    ran = 0
    for way in itertools.product((True, False), repeat=ifs):
        try:
            run(code, branches=iter(way), default=1)
        except ZeroDivisionError:
            continue
        ran += 1
    assert ran, f"no path of the code runs without dividing by 0, so none is checked: {code}"


def unit(variable):
    """The unit a variable is read in: degrees for a heading or course, millibars for the altimeter's setting, inHg
    for the one the COWS DA40's standby is set from, feet for an altitude, knots for the ground speed, nmiles for
    the GPS's distance, number for an index, the G1000's CDI source, a dimmer, a selector, a valve, a pump's switch
    or an L: variable's distance, feet per minute for a rate, enum for a state, bool for a flag (an autopilot's
    mode, as AUTOPILOT HEADING LOCK)"""
    if variable.startswith("AUTOPILOT ") and variable.endswith((" LOCK", " HOLD")):
        return "bool"
    if re.search(r"HEADING|OBS|RADIAL|NAV LOCALIZER", variable):
        return "degrees"
    if variable.startswith("KOHLSMAN SETTING MB"):
        return "millibars"
    if variable.startswith("KOHLSMAN SETTING HG"):
        return "inhg"                                    # the PFD's, which the DA40's standby takes (aircraft.py)
    if variable in ("INDICATED ALTITUDE", "AUTOPILOT ALTITUDE LOCK VAR"):
        return "feet"
    if variable in ("GROUND VELOCITY", "AIRSPEED INDICATED", "AIRSPEED BARBER POLE", "DESIGN SPEED VS1"):
        return "knots"
    if variable in ("E:SIMULATION TIME", "E:ABSOLUTE TIME"):
        return "seconds"                                 # the sim's clock, VNV's recalculation (vnv.follow)
    if variable == "AUTOPILOT VERTICAL HOLD VAR":
        return "feet per minute"
    if variable.endswith((vnv.VNV_RATE, vnv.VNV_NEXT, vnv.VNV_SETTLED, vnv.VNV_DUE,
                          vnv.VNV_PROPOSED, vnv.VNV_TARGET, "Constraint_Leg_Index", KEPT_AT)):
        return "number"                                  # and the sim's time a setting was kept at (keep())
    if variable == "GPS WP DISTANCE":
        return "nmiles"
    if variable == "TRANSPONDER CODE":
        return "number"                                  # its digits (shared.CODE)
    if variable.endswith("AvionicsPanel_Squawk"):
        return "number"                                  # the code VFR kept, as its digits (shared.vfr)
    if variable.endswith("Required_VS"):
        return "feet per minute"
    if variable.endswith(("SELECTED", "PFD_CDI_Source", "LightingKnob", "dmeMode", "RadarTilt", "DistanceNM",
                          "RNAV_DME", "AvionicsPanel_Baro", "AvionicsPanel_Standby_Baro", "KOHLSMAN SETTING HG:2",
                          "oxygenOn", "Switch_Pump_1")):
        return "number"
    return "enum" if variable.endswith("STATE") else "bool"
