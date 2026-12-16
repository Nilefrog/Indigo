import pygame

__all__ = ["color", "colour"]

# General Other Constants
ROTATE_MODES = ("all", "flip", "none")
EDGE_MODES = ("free", "onscreen", "bounce")

_IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".bmp")
_SOUND_TYPES = (".wav", ".ogg", ".mp3")
_FONT_TYPES = (".ttf", ".otf")


def color(c):
    if isinstance(c, str):
        try:
            return pygame.Color(c)
        except (
            ValueError
        ):  # If You Input Something Invalid, A Reminder is Sent as an Error Message
            raise ValueError(
                f"Error!: Unknown Colour '{c}', Try Using a Valid Colour Found at https://www.pygame.org/docs/ref/color_list.html, or a (r,g,b) value!"
            )
    try:
        return pygame.Color(*c)
    except (TypeError, ValueError):
        raise ValueError(
            f"Error!: Incorrect RGB Value, it should be in the form (r,g,b), with brackets around it! eg. (255,0,0)"
        )


colour = color  # Incase The Spirit Of The British Takes You Over


# This Function Is Acctually Used Internally, But It Uses the key_code Function of pygame.
# You Can Find Valid Keycodes Here: https://www.pygame.org/docs/ref/key.html
def _key_code(name):
    try:
        return pygame.key.key_code(name.lower().replace(" arrow", ""))
    except ValueError:
        raise ValueError(
            f"Error!: Invalid Key {name}, Find Valid Keys Here!: https://www.pygame.org/docs/ref/key.html"
        )
