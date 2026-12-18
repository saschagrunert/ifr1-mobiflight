"""What an IFR-1 button sends, by its source (Panel, Own, Plus, Times), and the entry it resolves to in a profile
(resolve(), Use); a table entry sent at once (tapped()) or so many times (repeated()); and what entry() makes of it
(Sent, KeyUp).
"""
import re
from collections import namedtuple

# ---------------- the sources ----------------
Panel = namedtuple("Panel", "device button")   # a panel button: what it sends in the profile
Own = namedtuple("Own", "name code")           # code no panel button sends, and what it does
Plus = namedtuple("Plus", "panel own")         # a panel button and an Own after it, on one event (at once)
Times = namedtuple("Times", "panel count")     # a panel button (or an Own) sent count times on one event (at once)


# why a ⇆ with neither a tap nor a ring that uses it held sends nothing, where its sources give no reason (none of
# them is a panel button the profile leaves unmapped)
NOTHING_TO_DO = "⇆ has nothing to do in this mode: no tap, and its rings take nothing with it held"


def tapped(entry):
    """A table entry sent at once, as a tap: its press code, then its release code (a key held as long as the panel's,
    as TDS's GTN keys); None stays None"""
    if entry is None or isinstance(entry, str):
        return entry
    if "long" in entry:
        raise ValueError(f"an entry that tells a tap from a hold cannot go out at once: {entry!r}")
    return " ".join(filter(None, (entry.get("press"), entry.get("release"))))


# ---------------- a profile ----------------
Use = namedtuple("Use", "source entry reason")   # a source, what it sends in the profile (None: nothing) and why not
NO_USE = Use(None, None, None)                   # no source: nothing sent, for no reason of the profile's
# what entry() makes of a button: its table entry (code), the keys whose L: variables clear() lets go of on a change
# of mode (held: the key's own, by its mode and key), the key-up of a key of TDS's GTN (key_up, a
# KeyUp, sent by the other FMS key's buttons, build()) and the delay of its hold (hold_ms)
Sent = namedtuple("Sent", "code clears key_up hold_ms", defaults=((), None, None))
KeyUp = namedtuple("KeyUp", "test code flag")    # a key-up: the test that the key is down, the key-up, the key's flag


def taken(reason):
    """A reason without its offer of the button for a mapping of the user's own, for a button the profile maps"""
    return reason.removesuffix(": free for your own mapping")


def own_words(reason):
    """A reason of the profile's tables without the panel's docs it names, "(docs/using/....md)", which are not
    in this repository"""
    return re.sub(r" \(docs/[^)]*\)", "", reason)


def resolve(table, family, source):
    """A source's Use in the profile, whose DEVICE tables are table (families.tables())"""
    if source is None:
        return NO_USE
    if isinstance(source, Own):
        return Use(source, source.code, None)
    if isinstance(source, Plus):
        panel = resolve(table, family, source.panel)
        code = " ".join(filter(None, (tapped(panel.entry), source.own.code)))
        return Use(source, code or None, None if code else panel.reason)
    if isinstance(source, Times):
        panel = resolve(table, family, source.panel)
        code = panel.entry and repeated(tapped(panel.entry), source.count)
        return Use(source, code or None, None if code else panel.reason)
    if source.button in table[source.device]:
        return Use(source, table[source.device][source.button], None)
    return Use(source, None, own_words(family.UNMAPPED[source.device][source.button]))


TOKEN = re.compile(r"\([^)]*\)|\S+")                     # a code's tokens: a variable read or set, or a word
_REPEATABLE = re.compile(r"\(>[KHB]:[^\d)][^)]*\)")        # an event of one value or none (not K:2:)
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def repeated(code, count):
    """A code that sends each run of its events count times where it sends it once, a run whole, so a press and its
    release stay in order: its tests (the autopilot's mode) run once, and it stays short enough for MobiFlight's
    message, where the whole code count times would not. Only for a code of the UP and DN keys' shape: events, each of
    no value or (a K: event or B: input event) a number just before it, in blocks of if{, els{ and }, each if{ after
    one read, its test. Anything else could set a variable once for count events or leave an event's computed value to
    its first send alone, so it raises ValueError."""
    tokens = TOKEN.findall(code)
    out, run = [], []
    for token, after in zip(tokens, [*tokens[1:], None], strict=True):
        if _REPEATABLE.fullmatch(token) or (_NUMBER.fullmatch(token) and after and _REPEATABLE.fullmatch(after)
                                            and after.startswith(("(>K:", "(>B:"))):
            run.append(token)
            continue
        if not (token in ("if{", "els{", "}") or (token.startswith("(") and token[1] != ">" and after == "if{")):
            raise ValueError(f"a code that is not events in tests cannot repeat ({token!r}): {code!r}")
        out += run * count + [token]
        run = []
    return " ".join(out + run * count)


def repeatable(code):
    """Whether a code may go out many times at once as repeated() sends it"""
    try:
        repeated(code, 2)
    except ValueError:
        return False
    return True
