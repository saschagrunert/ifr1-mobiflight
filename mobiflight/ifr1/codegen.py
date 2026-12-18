"""The code an IFR-1 button sends (entry()): a modifier (modifier()) and the rings it modifies (knob()), a key with a
hold and one without, a GTN key held down as long as the key, and the buttons that let go of every held key on a change
of mode (clear()). The state lives in L: variables named by the mode and key (_down(), key_down()).
"""
from mobiflight.families import rpn, vnv
from mobiflight.families.rpn import lset
from mobiflight.ifr1.autopilots import AP_MODE, AUTOPILOTS, FLAG, SWAPPED, WINDOW_S, window_open
from mobiflight.ifr1.hardware import (
    BUTTONS,
    MODIFIED,
    QUICK,
    SHIFTED,
    SQUAWK_DIGIT,
    STATE,
    TALK_MS,
    is_modifier,
    is_ring,
    like,
    mode,
    state_var,
)
from mobiflight.ifr1.sources import KeyUp, Own, Panel, Sent, tapped


def _down(key):
    """the L: variable that keeps a key down (entry()), named by its mode and key alone, as clear() lets go of each by
    name in one message, "^" of a shifted mode spelt out (an L: variable's name takes letters, digits and _): a release
    that MobiFlight delivers to another mode, the one the user changed to with the key held, sends nothing there. A
    key with a hold keeps it so, and a key of TDS's GTN, so its key-up goes only to the unit its key-down went to."""
    return f"{STATE}{key.replace('^', '_Shifted')}"


def release_if(test, code, flag):
    """A release that sends code only where test holds (the key went down here), then lets go of flag"""
    return f"{test} if{{ {code} }} {lset(flag, 0)}"


def clear(keys, shifting=False, key_ups=(), modifiers=MODIFIED):
    """Button_UNSHIFT_SW, which MobiFlight sends on every change of mode and on leaving shift: every modifier and each
    of keys (the profile's keys with a hold, by their mode and key) let go, so the release of a ⇆ or key pressed in the
    mode left sends nothing in the new one (modifier(), entry()). Only the profile's own keys, in as many items as the
    code needs (pieces()); and the squawk entry back at digit 1 (SQUAWK_DIGIT). The bottom row's keys, the same button
    in every mode but FMS1 and FMS2, are let go of too, so a key let go in FMS1 cannot leave its flag set and its hold
    fire late. key_ups: the key-ups of TDS's GTN keys that a release in another mode may not reach (the knob push and
    keys without a matching GTN key on the other unit, build()), each where its key is down. shifting:
    Button_SHIFT_SW, which MobiFlight sends on entering shift, where only ⇆ of the modes with a shift (SHIFTED) changes
    button: it lets go of those and of their modes' keys alone, so the longer hold MobiFlight sends while ⇆ is still
    down (TALK_MS) sends nothing in the shifted mode, and the bottom row's keys stay down. modifiers: the modes whose ⇆
    the profile has as a modifier (one with nothing to do sends nothing, so it sets nothing to let go of)."""
    if shifting:
        return Own("lets go of ⇆ in the modes with a shift",
                   " ".join([*(lset(state_var(m), 0) for m in modifiers if m in SHIFTED),
                             *(lset(_down(key), 0) for key in keys if mode(f"Button_{key}") in SHIFTED)]))
    return Own("lets go of ⇆ and the held keys of every mode, squawk digit 1 again",
               " ".join([*(lset(state_var(m), 0) for m in modifiers), *(lset(_down(key), 0) for key in keys),
                         lset(SQUAWK_DIGIT, 0),
                         *(release_if(*key_up) for key_up in key_ups)]))


def key_down(button):
    """The L: variable that keeps an IFR-1 key down (_down()): a key on the right in another mode shares its FMS key's
    (like()), as it does the same, so clear() lets go of both by one name and its message stays as long"""
    return _down((like(button) or button).removeprefix("Button_"))


def _shared_marks():
    """Number the buttons sharing each FMS key once, in BUTTONS order."""
    groups = {}
    for button in BUTTONS:
        if fms := like(button):
            groups.setdefault(fms, [fms]).append(button)
    return {button: i for group in groups.values() for i, button in enumerate(group, 1)}


_SHARED_MARKS = _shared_marks()


def key_mark(button):
    """What a key's press sets its L: variable (key_down()) to: 1, or for a key whose variable the keys on the right
    of other modes share, a number of its own (the FMS key 1, the others 2 on, in BUTTONS' order), which its hold
    tests (went_down()). MobiFlight fires a hold on the button the key went down on HOLD_MS after the press, even
    when its release went to another mode's button: a press of the key in another mode within HOLD_MS, after a change
    of mode let go of the first, then takes no hold of the first press for its own."""
    return _SHARED_MARKS.get(button, 1)


def shared_key(button):
    """Whether a key's L: variable (key_down()) is shared by the keys on the right of several modes"""
    return button in _SHARED_MARKS


def is_down(button):
    """The read of a key's L: variable as a test that it is down: a flag, or the number of the button it went down on
    where several share it (key_mark()), or the KAP 140's retry deadline (vnv.kap140_push)"""
    return f"(L:{key_down(button)}, {'Number' if shared_key(button) or button == 'Button_AP_CRSR' else 'Bool'})"


def went_down(button):
    """The test that the key went down on this button, for its hold (key_mark()): its L: variable set, by this button
    where others share it"""
    return f"{is_down(button)} {key_mark(button)} ==" if shared_key(button) else is_down(button)


def modifier(name, tap):
    """⇆ of the mode name as a modifier: pressed, it sets its L: variable (state_var()) and clears its _Turned; let go,
    it sends tap (None: nothing) unless a detent came between or the mode changed since the press (clear() let go of
    it), however long it was held, then clears the modifier. It has no hold (Autopilot.vs_hold). Its long release is its
    release, so a slow tap counts, but in a mode of QUICK, where it only clears the modifier; either way the ring leaves
    its held layer whatever MobiFlight sends on a release after a hold."""
    on, turned = state_var(name), state_var(name, True)
    release = release_if(f"(L:{on}, Bool) (L:{turned}, Bool) ! and", tap, on) if tap else lset(on, 0)
    press = f"{lset(on, 1)} {lset(turned, 0)}" if tap else lset(on, 1)      # _Turned only where a tap reads it
    return {"press": press, "release": release,
            "long": lset(on, 0) if name in QUICK else release}


def knob(name, turn_code, held_code=None, mark=True, autopilot=""):
    """A detent of the knob of the mode name, whose ⇆ is a modifier: turn_code, or held_code while ⇆ is held; in a
    mode of SWAPPED while its window is open, the other way round, and each detent then keeps it open WINDOW_S more,
    with ⇆ held too, so a ring held on the altitude through the window's end stays on it. Without held_code (no use
    with ⇆ held, or one the profile leaves unmapped) it sends turn_code either way, except in XPDR, where a
    missing dimmer must never change the squawk. Every detent marks the knob turned, so ⇆ let go sends nothing
    (but where ⇆ sends nothing at all: not mark). A detent that sends nothing at all is None."""
    on, turned = f"(L:{state_var(name)}, Bool)", state_var(name, True)
    window = SWAPPED.get(name)
    held_layer = on
    if held_code and window:       # with the window open, swap the layers and extend it
        ap = AUTOPILOTS[autopilot]
        # The first detent can beat the AP Master light. Use the same transition rule here,
        # record the mode and extend the window once, whichever saw the change first.
        previous = f"(L:{AP_MODE}, Number)"
        mode_code = ap.mode.replace(previous, "l2")
        opens = ap.opens.replace(previous, "l2")
        # Cache the flags shared by the mode, VNV cancellation and the reference selector.
        # The Bonanza's five-step detent would otherwise exceed the message size.
        reads = []
        for register, flag in enumerate((FLAG["AP VS"], FLAG["AP ALT"]), 4):
            if (mode_code + held_code).count(flag) > 1:
                reads.append(f"{flag} sp{register}")
                mode_code = mode_code.replace(flag, f"l{register}")
                held_code = held_code.replace(flag, f"l{register}")
        layer = (f"{previous} sp2 {mode_code} s0 (>L:{AP_MODE}) l0 l2 == if{{ {window_open(window)} }} "
                 f"els{{ {opens} 0 > }} s0 {rpn.NOW} {WINDOW_S} + * (>L:{window}) l0 {on} == !")
        held_layer = " ".join([*reads, layer])
    if held_code and turn_code:
        code = f"{held_layer} if{{ {held_code} }} els{{ {turn_code} }}"
    elif held_code:
        code = f"{held_layer} if{{ {held_code} }}"
    elif name == "XPDR" and turn_code:
        code = f"{on} ! if{{ {turn_code} }}"
    else:
        code = turn_code
    return f"{code} {lset(turned, 1)}" if code and mark else code or None


def hold_codes(used):
    """A key's (tap, hold, longer hold) codes, each sent at once (tapped()), from its Uses; a longer hold takes the
    place of a hold that sends nothing or only the tap (TALK where a profile leaves the radio's audio unmapped)"""
    plain, hold, longer = (tapped(used[use].entry) if use in used else None for use in ("key", "hold", "long_hold"))
    if longer is not None and (hold is None or hold == plain):
        hold, longer = longer, None
    return plain, (hold if hold != plain else None), longer


def entry(button, used, inert=False, vnv_args=None, autopilot="", marks=True):
    """What an IFR-1 button sends (Sent) from its Uses ({use: Use}), or None where it sends nothing. inert: its mode's
    ⇆ is a modifier with nothing to do (inert()), which sends nothing. marks: its mode's ⇆ has a tap, which a detent
    of its rings must keep from going out (knob()); without one they mark no turn, which nothing would read. A key with
    a hold goes to _with_hold(). One without sends its entry as it is (_plain_key()), so an entry that tells a tap from
    a hold itself ("long") keeps MobiFlight's long release. vnv_args: the vertical speed calculator's inputs (VNV_ARGS).
    The AP rings use autopilot to check the current vertical mode on every detent."""
    sent = {use: u.entry for use, u in used.items()}
    name = mode(button)
    if sent.get("bezel") is not None and (is_modifier(button) or is_ring(button)):
        raise ValueError(f"{button}: a bezel key goes only with a key, not with ⇆ or a ring")
    if is_modifier(button):
        if sent.get("hold") is not None:
            raise ValueError(f"{button}: a modifier has no hold, as a detent that comes with its press would send it")
        return None if inert else Sent(modifier(name, tapped(sent.get("tap"))))
    if is_ring(button):
        turn_code = tapped(sent.get("turn"))
        held_code = tapped(sent.get("held"))
        if vnv_args and name == "AP" and held_code:
            # Give a manual rate step priority even while settle() is waiting for VS to engage.
            # ALT takes precedence over VS on the KFC 150 (shared.reference).
            cancel = (f"(L:{vnv.VNV_ACTIVE}, Bool) (A:AUTOPILOT VERTICAL HOLD, Bool) and "
                      "(A:AUTOPILOT ALTITUDE LOCK, Bool) ! and")
            held_code = f"{cancel} if{{ {lset(vnv.VNV_ACTIVE, 0)} }} {held_code}"
        code = turn_code
        if name in MODIFIED:
            code = knob(name, turn_code, held_code, mark=marks and not inert, autopilot=autopilot)
        return Sent(code) if code else None
    plain = hold = longer = None
    if sent.get("hold") is not None or sent.get("long_hold") is not None:
        plain, hold, longer = hold_codes(used)
    bezel = sent.get("bezel")
    if bezel is not None and (longer is not None or set(bezel) != {"press", "release"}):
        raise ValueError(f"{button}: a bezel key goes only with a key that has one hold or none: {bezel!r}")
    if hold is not None:
        return _with_hold(button, used, plain, hold, longer, bezel, vnv_args)
    return _plain_key(button, sent.get("key"), bezel)


def _with_hold(button, used, plain, hold, longer, bezel, vnv_args):
    """A key with a hold (entry()): a tap on its release, a hold at once, each only if the key went down here; with a
    hold of two steps, a bezel key or a longer hold (⇆ of COM1 and COM2) as below"""
    down, mark, mine = key_down(button), key_mark(button), went_down(button)
    key_name = button.removeprefix("Button_")
    # the keys clear() lets go of: a key with a hold, by its own name; not a key on the right in another mode, whose
    # FMS key's L: variable it shares (key_down())
    own = () if like(button) else (key_name,)

    def end(code):
        """A release: code where the key is down (any release, as one after a shift goes to the shifted mode's
        button), and the key let go"""
        return release_if(is_down(button), code, down) if code else lset(down, 0)

    def at_hold(code):
        """A hold: code where the key went down on this button, as MobiFlight sends it, and the key let go; where
        the variable is shared, only then, so a late hold of a press let go of in another mode leaves a new
        press of the key there alone (key_mark())"""
        if shared_key(button):
            return f"{mine} if{{ {' '.join(filter(None, (code, lset(down, 0))))} }}"
        return end(code)
    # only VNV's hold has two steps: another entry of a press and a release (a KAP 140 key, shared.kap140_key()) goes
    # at once, as hold_codes() taps it
    two = used["hold"].entry if "hold" in used and used["hold"].source == Panel(1, "VNV") else None
    if longer is None and isinstance(two, dict) and set(two) == {"press", "release"}:
        if bezel is not None:
            raise ValueError(f"{button}: a bezel key goes only with a hold of one step: {bezel!r}")
        if not vnv_args:
            raise ValueError(f"{button}: a VNV of two steps needs the profile's VNV_ARGS")
        return Sent(vnv.kap140_push(down, plain, **vnv_args), clears=own)
    # A long release may precede the timer. Both paths consume the same press, so only one fires.
    # A release after entering shift may reach another button sharing the same key. As for a tap,
    # consume any mark there. Only the timer needs to check which button started the hold.
    if longer is None and bezel is not None:
        # and a key of TDS's GTN held as long as the key (HOME, whose long press the GTN times itself): its key-down
        # on press, its key-up on any release, after the hold too, by a flag of its own, as the hold lets go of the
        # key's. Its key-up from a button that shares the key's flag (key_down()), as a GTN key's without a hold
        # (_plain_key()), and clear() leaves the flag alone likewise.
        gtn = f"{down}_Bezel"
        up = release_if(f"(L:{gtn}, Bool)", bezel["release"], gtn)
        return Sent({"press": f"{lset(down, mark)} {lset(gtn, 1)} {bezel['press']}",
                     "release": f"{end(plain)} {up}", "long": f"{end(hold)} {up}",
                     "hold": at_hold(hold)},
                    clears=own, key_up=KeyUp(f"(L:{gtn}, Bool)", bezel["release"], gtn))
    if longer is None:
        return Sent({"press": lset(down, mark), "release": end(plain), "long": end(hold),
                     "hold": at_hold(hold)}, clears=own)
    # ⇆ of COM1 and COM2: the hold when let go after HOLD_MS, the longer hold at once after TALK_MS
    return Sent({"press": lset(down, mark), "release": end(plain), "long": end(hold), "hold": at_hold(longer)},
                clears=own, hold_ms=TALK_MS)


def _plain_key(button, plain, bezel):
    """A key without a hold (entry()): its entry as it is, or None. A bezel key's key-down on press, then the tap,
    and its key-up on release, as a GTN key's. A key held as long as the panel's (TDS's GTN): its key-up only from a
    button that shares the flag of the one that sent its key-down (key_down()), so a release MobiFlight delivers to
    another mode reaches no other unit; one delivered to the other FMS key's buttons sends it there (build()).
    clear() releases a knob push or a key with no matching GTN key on the other unit. An entry that tells a tap from
    a hold ("long") goes as it is, with MobiFlight's long release after HOLD_MS (project())."""
    if bezel is not None:
        plain = {"press": " ".join(filter(None, (bezel["press"], tapped(plain)))), "release": bezel["release"]}
    if isinstance(plain, dict) and "release" in plain and "long" not in plain:
        down = key_down(button)
        return Sent({**plain, "press": " ".join(filter(None, (lset(down, 1), plain.get("press")))),
                     "release": release_if(is_down(button), plain["release"], down)},
                    key_up=KeyUp(is_down(button), plain["release"], down))
    return Sent(plain) if plain else None


def ring_lets_go(clears):
    """What a detent of the AP rings adds: the AP knob's push let go, and the second step of its hold of two (the
    KAP 140's VNV) too, so neither its tap nor its hold, nor that step on its release, comes with a turn"""
    return lset(_down("AP_CRSR"), 0) if "AP_CRSR" in clears else ""
