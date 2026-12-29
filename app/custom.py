"""Custom buttons. The PC defines what they do. A tablet only sees their names and taps them."""
import ctypes
import hashlib
import secrets
from urllib.parse import urlsplit
from access import save as save_json
from functools import wraps
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

FILE = Path(__file__).resolve().parent / "buttons.json"
COLORS = ("", "#8eefca", "#83c5ff", "#b7a3ff", "#ff9ec7", "#ff968c", "#ffbf69", "#ffe589", "#adf184")
MAX_BUTTONS, MAX_STEPS = 20, 12

# Physical keys, named as in KeyboardEvent.code. Values are scan codes, plus 0x100 for extended keys.
SCAN = {"Escape": 0x01, "Minus": 0x0c, "Equal": 0x0d, "Backspace": 0x0e, "Tab": 0x0f, "BracketLeft": 0x1a,
        "BracketRight": 0x1b, "Enter": 0x1c, "ControlLeft": 0x1d, "Semicolon": 0x27, "Quote": 0x28, "Backquote": 0x29,
        "ShiftLeft": 0x2a, "Backslash": 0x2b, "Comma": 0x33, "Period": 0x34, "Slash": 0x35, "ShiftRight": 0x36,
        "NumpadMultiply": 0x37, "AltLeft": 0x38, "Space": 0x39, "CapsLock": 0x3a, "Pause": 0x45, "ScrollLock": 0x46,
        "NumpadSubtract": 0x4a, "NumpadAdd": 0x4e, "NumpadDecimal": 0x53, "IntlBackslash": 0x56, "F11": 0x57, "F12": 0x58,
        "F24": 0x76, "MediaTrackPrevious": 0x110, "MediaTrackNext": 0x119, "NumpadEnter": 0x11c, "ControlRight": 0x11d,
        "AudioVolumeMute": 0x120, "MediaPlayPause": 0x122, "MediaStop": 0x124, "AudioVolumeDown": 0x12e,
        "AudioVolumeUp": 0x130, "NumpadDivide": 0x135, "PrintScreen": 0x137, "AltRight": 0x138, "NumLock": 0x145,
        "Home": 0x147, "ArrowUp": 0x148, "PageUp": 0x149, "ArrowLeft": 0x14b, "ArrowRight": 0x14d, "End": 0x14f,
        "ArrowDown": 0x150, "PageDown": 0x151, "Insert": 0x152, "Delete": 0x153, "MetaLeft": 0x15b, "MetaRight": 0x15c,
        "ContextMenu": 0x15d}
SCAN.update({f"Digit{n}": 0x01 + n if n else 0x0b for n in range(10)})
SCAN.update({f"F{n}": 0x3a + n for n in range(1, 11)} | {f"F{n}": 0x57 + n for n in range(13, 24)})
for first, letters in ((0x10, "QWERTYUIOP"), (0x1e, "ASDFGHJKL"), (0x2c, "ZXCVBNM")):
    SCAN.update({"Key" + letter: first + i for i, letter in enumerate(letters)})
SCAN.update({f"Numpad{n}": code for n, code in enumerate((0x52, 0x4f, 0x50, 0x51, 0x4b, 0x4c, 0x4d, 0x47, 0x48, 0x49))})
# Windows cannot work these out from the scan code alone.
VIRTUAL = {"Pause": 0x13, "PrintScreen": 0x2c, "NumpadDecimal": 0x6e, **{f"Numpad{n}": 0x60 + n for n in range(10)}}
MODIFIERS = {"ControlLeft": 0xa2, "ControlRight": 0xa3, "ShiftLeft": 0xa0, "ShiftRight": 0xa1,
             "AltLeft": 0xa4, "AltRight": 0xa5, "MetaLeft": 0x5b, "MetaRight": 0x5c}

_running = threading.Lock()
_buttons, _stamp = [], None
_cache_lock = threading.RLock()
_cancel = threading.Event()
_context = threading.local()
_salt = secrets.token_bytes(32)


def synchronized(fn):
    @wraps(fn)
    def locked(*args, **kwargs):
        with _cache_lock:
            return fn(*args, **kwargs)
    return locked


def target_path(value, known=()):
    """Allow explicit web links, Steam game IDs and existing local drive paths.
    A known target, or any target if known is None, may be missing for now, such as a folder on a removable disk."""
    if not isinstance(value, str) or not value.isprintable() or len(value)>2048:
        raise ValueError("Invalid target.")
    target = value.strip().strip('"')
    if re.fullmatch(r"steam://rungameid/[0-9]{1,14}", target):
        return target
    if re.match(r"https?://",target,re.I):
        parts = urlsplit(target)
        if parts.hostname and not parts.username and not parts.password and chr(92) not in target and not any(c.isspace() for c in target):
            return target
    expanded = os.path.expandvars(target)
    if not re.match(r"^[A-Za-z]:[\\/]",expanded) or ":" in expanded[2:]:
        raise ValueError("Use HTTP(S), a Steam game ID or a local path.")
    if known is None or target in known:
        return target
    path = Path(expanded)
    if not path.exists() or path.resolve().drive.startswith(chr(92)):
        raise ValueError("The local target is unavailable.")
    return target


def _step(step, known):
    """Check one step and return only the fields that belong to it."""
    if not isinstance(step, dict) or len(step.keys() & {"open", "keys", "text", "wait"}) != 1:
        raise ValueError("Choose what each step does.")
    if "open" in step:
        return {"open": target_path(step["open"], known)}
    if "keys" in step:
        keys = step["keys"]
        if not isinstance(keys, list) or not 1 <= len(keys) <= 5 or not all(isinstance(key, str) and key in SCAN for key in keys):
            raise ValueError("Press a key for the shortcut.")
        return {"keys": keys, "label": str(step.get("label", ""))[:60]}
    if "text" in step:
        text = str(step["text"]).replace("\r\n", "\n")
        if not 1 <= len(text) <= 500:
            raise ValueError("Write a text of 1 to 500 characters.")
        return {"text": text}
    if type(step["wait"]) not in (int, float) or not .1 <= step["wait"] <= 10:
        raise ValueError("Wait between 0.1 and 10 seconds.")
    return {"wait": step["wait"]}


def check(data, known=()):
    """Return a clean list of buttons, or explain what is wrong with it. See target_path for known."""
    if not isinstance(data, list) or len(data) > MAX_BUTTONS:
        raise ValueError(f"You can have up to {MAX_BUTTONS} buttons.")
    clean = []
    for number, button in enumerate(data, 1):
        name = str(button.get("name", "")).strip() if isinstance(button, dict) else ""
        try:
            if not 1 <= len(name) <= 24 or not name.isprintable():
                raise ValueError("Give it a name of 1 to 24 characters.")
            steps = button.get("steps")
            if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
                raise ValueError(f"Add from 1 to {MAX_STEPS} steps.")
            steps = [_step(step, known) for step in steps]
            if sum(step.get("wait",0) + len(step.get("text",""))*.01 for step in steps) > 20:
                raise ValueError("Use at most 20 seconds of waits and typing.")
            clean.append({"name": name, "symbol": re.sub(r"[^a-z]", "", str(button.get("symbol", "")))[:20] or "star",
                          "color": button.get("color") if button.get("color") in COLORS else "",
                          "steps": steps})
        except ValueError as e:
            raise ValueError(f"{name or f'Button {number}'}: {e}") from None
    return clean


@synchronized
def buttons():
    """Read the buttons again only when their file changes."""
    global _buttons, _stamp
    try:
        stamp = FILE.stat().st_mtime_ns
    except FileNotFoundError:
        _buttons, _stamp = [], None
        return _buttons
    if stamp != _stamp:
        found = []
        try:
            data = json.loads(FILE.read_text("utf-8"))
            if not isinstance(data,list) or len(data)>MAX_BUTTONS: raise ValueError("Invalid button list.")
            for button in data:
                try:
                    found += check([button], None)
                except ValueError as e:
                    logging.getLogger("deck").warning("[buttons] %s", e)
        except (OSError, ValueError, TypeError, KeyError) as e:
            logging.getLogger("deck").warning("[buttons] %s: %s", FILE.name, e)
        for i, button in enumerate(found):
            button["id"] = hashlib.sha256(_salt + json.dumps([i, button], sort_keys=True).encode()).hexdigest()[:16]
        _buttons, _stamp = found[:MAX_BUTTONS], stamp
    return _buttons


KINDS = {"open": lambda value: isinstance(value, str),
         "keys": lambda value: isinstance(value, list) and all(isinstance(key, str) and key in SCAN for key in value),
         "text": lambda value: isinstance(value, str), "wait": lambda value: type(value) in (int, float)}


@synchronized
def drafts():
    """Return every readable button of the file for the editor, also those that need a review before they can run."""
    try:
        data = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError, RecursionError):
        return []
    found = []
    for button in data[:MAX_BUTTONS] if isinstance(data, list) else ():
        try:
            found += check([button], None)
        except ValueError:
            steps = button.get("steps") if isinstance(button, dict) else None
            steps = [{kind: step[kind], **({"label": str(step.get("label", ""))[:60]} if kind == "keys" else {})}
                     for step in (steps if isinstance(steps, list) else ())[:MAX_STEPS] if isinstance(step, dict)
                     for kind in KINDS if kind in step and KINDS[kind](step[kind])]
            if steps:
                found.append({"name": str(button.get("name", ""))[:24], "symbol": str(button.get("symbol", "")),
                              "color": str(button.get("color", "")), "steps": steps})
    return found


def targets(items):
    return {step["open"] for button in items for step in button["steps"] if "open" in step}


def missing(items):
    """List the targets that the PC cannot open now."""
    found = []
    for target in sorted(targets(items)):
        try:
            target_path(target)
        except (OSError, ValueError):
            found.append(target)
    return found


@synchronized
def save(data):
    """Write the buttons sent by the editor and read them again at the next request."""
    global _stamp
    clean = check(data, targets(drafts()))
    save_json(FILE,clean)
    _stamp = None
    return clean


def signature():
    """Change when a tablet has to load the buttons again."""
    found = buttons()
    return hashlib.sha256("".join(button["id"] for button in found).encode()).hexdigest()[:12] if found else ""


def public():
    """Describe the buttons for a tablet, without paths, shortcuts or texts."""
    return [{key: button[key] for key in ("id", "name", "symbol", "color")} for button in buttons()]


def _send(events):
    from windows_controls import Input, KeyboardEvent
    batch = (Input * len(events))()
    for item, (vk, scan, flags) in zip(batch, events):
        item.kind = 1
        item.data.key = KeyboardEvent(vk, scan, flags, 0, 0)
    if ctypes.windll.user32.SendInput(len(batch), batch, ctypes.sizeof(Input)) != len(batch):
        raise RuntimeError("Windows rejected the keys.")


def press_keys(keys):
    """Press a shortcut in the window in front of the user."""
    user = ctypes.windll.user32
    for _ in range(10):
        if not any(user.GetAsyncKeyState(vk) & 0x8000 for vk in MODIFIERS.values()):
            break
        time.sleep(.03)
    else:
        raise RuntimeError("Release Ctrl, Shift, Alt or Win on the keyboard and try again.")
    events = []
    for key in keys:
        scan = SCAN[key]
        vk = MODIFIERS.get(key) or VIRTUAL.get(key) or user.MapVirtualKeyW(scan & 0xff | (0xe000 if scan > 0xff else 0), 3)
        events.append((vk, scan & 0xff, scan >> 8))
    try:
        guard(True)
        _send(events)
        time.sleep(.06)
    finally:
        _send([(vk, scan, flags | 2) for vk, scan, flags in reversed(events)])


def type_text(text):
    for character in text:
        guard(True)
        if character == "\n":
            press_keys(["Enter"])
            continue
        units = character.encode("utf-16-le")
        for i in range(0, len(units), 2):
            unit = int.from_bytes(units[i:i + 2], "little")
            _send([(0, unit, 4), (0, unit, 6)])
        time.sleep(.01)


def open_target(target):
    from windows_controls import Input
    # Windows lets a program come to the front only after some input. This one does nothing else.
    user = ctypes.windll.user32
    user.SendInput(1, ctypes.byref(Input()), ctypes.sizeof(Input))
    user.AllowSetForegroundWindow(-1)
    try:
        target = target_path(target)
        os.startfile(os.path.expandvars(target) if target[1:2]==":" or target.startswith("%") else target)
    except OSError:
        raise RuntimeError("Windows could not open this target.") from None


def press(key):
    """Run the steps of a button. The tablet sends only its ID."""
    button = next((button for button in buttons() if button["id"] == key), None)
    if not button:
        raise RuntimeError("This button changed on the PC. Try again.")
    run(button)


def cancel():
    _cancel.set()


def foreground():
    fn = ctypes.windll.user32.GetForegroundWindow
    fn.restype = ctypes.c_void_p
    return fn()


def guard(keyboard=False):
    if _cancel.is_set() or time.monotonic() >= _context.deadline:
        raise RuntimeError("Macro stopped.")
    if keyboard and (not _context.focus or foreground()!=_context.focus):
        raise RuntimeError("Focus changed. Macro stopped.")


def test(button):
    run(check([button])[0], delay=3)


def run(button, delay=0):
    if not _running.acquire(blocking=False):
        raise RuntimeError("Wait for the other button to finish.")
    try:
        _cancel.clear()
        if delay and _cancel.wait(delay):
            raise RuntimeError("Macro stopped.")
        _context.focus = foreground()
        _context.deadline = time.monotonic()+25
        try:
            steps = check([button])[0]["steps"]
        except ValueError:
            raise RuntimeError("Review this button on the PC.") from None
        for step in steps:
            guard("keys" in step or "text" in step)
            if "open" in step:
                open_target(step["open"])
            elif "keys" in step:
                press_keys(step["keys"])
            elif "text" in step:
                type_text(step["text"])
            elif _cancel.wait(step["wait"]):
                raise RuntimeError("Macro stopped.")
    finally:
        _running.release()
