from typing import ClassVar

import pygame

# Pygame has a standardised controller system, which gives Xbox, PlayStation and Switch controllers one shared layout.
# It is optional, so if this pygame build doesn't have it, controllers are simply switched off (the keyboard still works!)
try:
    from pygame._sdl2 import controller as _controller

    _controller.init()
except Exception:  # noqa: BLE001 - controller support is optional on some platforms
    _controller = None

# ======GAMEPAD======


# Controllers work just like the Keyboard, except every function also needs to know WHICH controller you mean.
# Slot 0 is the first controller plugged in, slot 1 is the second, and so on. Plugging in and unplugging mid-game is fine!
#
#    Gamepad.held(0, "a")              -> is the first controller's A button down right now?
#    Gamepad.pressed(0, "a")           -> was it pressed THIS frame (just once, not while held)?
#    Gamepad.released(0, "a")          -> was it let go of this frame?
#    Gamepad.held(0, ("a", "b"))       -> a tuple means "any of these"
#    Gamepad.axis(0, "left_x")         -> how far the left stick is pushed sideways, from -1.0 to 1.0
#    Gamepad.count                     -> how many controllers are connected
#
# Buttons are named by their POSITION, so it works the same on Xbox, PlayStation and Switch controllers:
#    "a" "b" "x" "y"   the four face buttons (a = bottom, b = right, x = left, y = top. On PlayStation: Cross, Circle, Square, Triangle)
#    "lb" "rb"         the shoulder buttons          "lt" "rt"      the triggers (count as pressed once pulled half way)
#    "start" "back"    the menu buttons              "l3" "r3"      pressing the sticks in
#    "left" "right" "up" "down"                      the left stick OR the d-pad, whichever you use
#
# Axis names are "left_x" "left_y" "right_x" "right_y" "lt" "rt". Sticks read 0 inside the deadzone. Up is NEGATIVE, like pygame's y.
# You can change Gamepad.deadzone (how far a stick must be pushed to count, default 0.5) and Gamepad.trigger (default 0.5)
class _Gamepad:
    _BUTTONS: ClassVar[dict[str, str]] = {
        "a": "A",
        "b": "B",
        "x": "X",
        "y": "Y",
        "back": "BACK",
        "start": "START",
        "l3": "LEFTSTICK",
        "r3": "RIGHTSTICK",
        "lb": "LEFTSHOULDER",
        "rb": "RIGHTSHOULDER",
    }
    _AXES: ClassVar[dict[str, str]] = {
        "left_x": "LEFTX",
        "left_y": "LEFTY",
        "right_x": "RIGHTX",
        "right_y": "RIGHTY",
        "lt": "TRIGGERLEFT",
        "rt": "TRIGGERRIGHT",
    }
    _NAMES = tuple(_BUTTONS) + ("left", "right", "up", "down", "lt", "rt")

    def __init__(self):
        self.deadzone = 0.5
        self.trigger = 0.5
        self.enabled = _controller is not None
        self._pads = []  # the connected controllers, in slot order
        self._count = (
            -1
        )  # how many devices there were last time we looked (to spot plugging in/out)
        self._now = []  # for each slot, the set of inputs that are active this frame
        self._prev = []  # ...and last frame, which is how pressed() knows the difference between "held" and "just pressed"

    @property
    def count(self):
        return len(self._pads)

    def held(self, slot, names):
        return self._active(self._now, slot, names)

    def pressed(self, slot, names):
        return self._active(self._now, slot, names) and not self._active(
            self._prev, slot, names
        )

    def released(self, slot, names):
        return self._active(self._prev, slot, names) and not self._active(
            self._now, slot, names
        )

    # Returns the name of an input that was pressed THIS frame, or None if nothing was. Leave slot out to listen to every controller.
    # Handy for "press a button to rebind" screens:  name = Gamepad.any_pressed()
    def any_pressed(self, slot=None):
        slots = range(len(self._now)) if slot is None else [slot]
        for s in slots:
            if 0 <= s < len(self._now):
                before = self._prev[s] if s < len(self._prev) else set()
                fresh = self._now[s] - before
                if fresh:
                    return min(
                        fresh, key=self._NAMES.index
                    )  # buttons come first in the list, so they win over a drifting stick
        return None

    def axis(self, slot, name):
        if name not in self._AXES:
            raise ValueError(
                f"Error!: '{name}' is not a controller axis. Choose from: {', '.join(self._AXES)}"
            )
        if not 0 <= slot < len(self._pads):
            return 0.0
        value = (
            self._pads[slot].get_axis(
                getattr(pygame, "CONTROLLER_AXIS_" + self._AXES[name])
            )
            / 32768
        )
        if name in ("lt", "rt"):
            return value
        return value if abs(value) >= self.deadzone else 0.0

    # Is ANY of these inputs active in this snapshot? A missing controller just counts as "nothing pressed" (so you dont keep pressing inputs when controllers are disconnected)
    def _active(self, state, slot, names):
        if isinstance(names, str):
            names = (names,)
        for n in names:
            if n not in self._NAMES:
                raise ValueError(
                    f"Error!: '{n}' is not a controller input. Choose from: {', '.join(self._NAMES)}"
                )
        return 0 <= slot < len(state) and any(n in state[slot] for n in names)

    # Called for you inside Screen.update(), once per frame
    def _poll(self):
        if not self.enabled:
            return
        count = _controller.get_count()
        if (
            count != self._count
        ):  # something was plugged in or unplugged, so look for controllers again
            self._count = count
            for pad in self._pads:
                pad.quit()
            self._pads = [
                _controller.Controller(i)
                for i in range(count)
                if _controller.is_controller(i)
            ]
        self._prev = self._now
        self._now = [self._read(pad) for pad in self._pads]

    # Works out everything one controller is doing right now, as a set of names
    def _read(self, pad):
        on = set()
        for name, suffix in self._BUTTONS.items():
            if pad.get_button(getattr(pygame, "CONTROLLER_BUTTON_" + suffix)):
                on.add(name)

        lx = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32768
        ly = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32768  # stick up is negative
        dpad = lambda d: pad.get_button(
            getattr(pygame, "CONTROLLER_BUTTON_DPAD_" + d)
        )  # the d-pad mirrors the stick directions
        if lx < -self.deadzone or dpad("LEFT"):
            on.add("left")
        if lx > self.deadzone or dpad("RIGHT"):
            on.add("right")
        if ly < -self.deadzone or dpad("UP"):
            on.add("up")
        if ly > self.deadzone or dpad("DOWN"):
            on.add("down")

        if pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT) / 32768 > self.trigger:
            on.add("lt")  # SDL reports axes as integers in the range -32768..32767
        if pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) / 32768 > self.trigger:
            on.add("rt")
        return on
