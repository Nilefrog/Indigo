import pygame

from gamesnake.common import _key_code

# ===== INPUT =====

# We Can Use Pygame To Detect What Keys are Being Pressed!
# Alot of this is used Internally However, in the Screen.update()
# However You Can Still Access These Via Keyboard.(function), For Example, Keyboard.held()


class _Keyboard:
    def __init__(self):
        self._pressed = set()  # Note That a Set, is a Type of Iterable (List) that uses the {} Curly Brackets
        self._released = set()

    # This Function Returns Either True, or False Based on Whether the Inputed Key Is Held Down or Not.
    # Note That it uses the _key_code function, Which Converts a String Into A key code
    def held(self, key):
        return bool(pygame.key.get_pressed()[_key_code(key)])

    # This Function Simply Checks If A Key Was Pressed Last Frame

    def pressed(self, key):
        return _key_code(key) in self._pressed

    # Returns the NAMES of every key pressed last frame, e.g. ["space", "left shift"]. Handy for "press any key" screens
    def pressed_keys(self):
        return [pygame.key.name(code) for code in self._pressed]

    # This Function Simply Checks If A Key Was Released Last Frame

    def released(self, key):
        return _key_code(key) in self._released

    # These Clear The Sets Which Contain All Keys Pressed And Released Last Frame
    # This Is Automatically Called for You inside of Screen.update(), and is used internally
    def _new_frame(self):
        self._pressed.clear()
        self._released.clear()

    # This Function is also used internally, and makes ensures pressed or released contains the keyboard keys pressed/ released this frame
    def _handle(self, event):
        if event.type == pygame.KEYDOWN:
            self._pressed.add(event.key)
        elif event.type == pygame.KEYUP:
            self._released.add(event.key)


# Pygame Also Allows Us To Get Input From the Mouse
# Similarly, You Can Access this with Mouse.(function), e.g Mouse.down


