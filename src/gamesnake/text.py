import os

import pygame

from gamesnake import _runtime as _rt
from gamesnake.assets import _project_dir, _FONT_TYPES, assets
from gamesnake.common import color
from gamesnake.sprite import Sprite

# ======TEXT AND BOX======


# Normal Sprites load their picture from the "sprites" folder.
# A _Drawn sprite makes its OWN picture using code instead, and redraws it whenever you change one of its settings.
# Text and Box are both _Drawn, which means they are ALSO Sprites, so everything a Sprite can do works on them for free:
# go_to, move, show, hide, clone, size, direction, touching, touching_mouse, clamp_x, delete...
# Sprites are drawn in the order they were made, so a Box made BEFORE some Text will sit behind it!
class _Drawn(Sprite):
    _LOOKS = ()  # the settings that change the picture. Changing any of them makes it redraw
    _COLOURS = ()  # the settings that hold a colour, so you can write colour="red" or colour=(255, 0, 0)
    _STRINGS = ()  # the settings that must always be text

    def __init__(self, kind, x, y, fixed):
        super().__init__(kind, x, y, 100)
        self.fixed = fixed  # True = stuck to the screen (menus, scores). False = lives in the world, so the camera moves it

    def __setattr__(self, name, value):
        if name in self._COLOURS:
            value = color(value)
        elif name in self._STRINGS:
            value = str(value)
        if name in self._LOOKS and getattr(self, name, None) != value:
            object.__setattr__(self, "_dirty", True)
        object.__setattr__(self, name, value)

    def _load_costumes(self, name):
        self._dirty = False
        return self._render()

    def _image(self):
        if self._dirty:
            self._dirty = False
            self._costumes = self._render()
        return super()._image()


# Fonts are slow to make, so we only make each one once
_font_cache = {}


def _get_font(name, size, bold, italic):
    key = (name, size, bold, italic)
    if key not in _font_cache:
        font = None
        if (
            name is not None
        ):  # first look in a folder called "fonts" next to your script, then at the fonts installed on the computer
            folder = os.path.join(_project_dir, assets / "fonts")
            if os.path.isdir(
                folder
            ):  # compared in lower case, because "Pixelart.TTF" is a different file to "Pixelart.ttf" on Linux and in the browser
                for file in sorted(os.listdir(folder)):
                    base, ext = os.path.splitext(file)
                    if base.lower() == name.lower() and ext.lower() in _FONT_TYPES:
                        font = pygame.font.Font(os.path.join(folder, file), size)
                        break
            if font is None:
                try:
                    font = pygame.font.SysFont(name, size)
                except (
                    Exception
                ):  # no system fonts at all (a browser): use pygame's built in one
                    font = pygame.font.Font(None, size)
        else:
            font = pygame.font.Font(None, size)
        font.set_bold(bold)
        font.set_italic(italic)
        _font_cache[key] = font
    return _font_cache[key]


# Splits text into lines no wider than width pixels (and keeps any \n you wrote yourself)
def _wrap_lines(text, font, width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            trial = word if not line else line + " " + word
            if line and font.size(trial)[0] > width:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
    return lines


# Text is a Sprite that draws WORDS instead of a picture. Perfect for menus, scores and name tags!
#
#    score = Text("Score: 0", 100, 30)               -> x,y is the CENTRE of the words, like every other sprite
#    score.text = "Score: 10"                        -> change any setting below and it redraws itself for you
#    title = Text("My Game", font_size=72, colour="gold", outline=4)
#    note = Text("Long words wrap to fit 300 pixels", wrap=300, align="left")
#    tag = Text("P1", fixed=False)                   -> lives in the world, so the camera moves it (name tags above heads!)
#
# font_size is in pixels. Leave font out for the built in font, or use the name of a file in a folder called "fonts" (without the .ttf),
# or the name of a font installed on the computer, like font="arial". outline is how thick the outline is, 0 = none.
# align ("left", "center" or "right") only matters when there is more than one line (you used \n, or wrap).
# fixed is True by default, so the words stay stuck to the screen. text.width and text.height tell you how big the words are.
class Text(_Drawn):
    _LOOKS = (
        "text",
        "font_size",
        "colour",
        "font",
        "bold",
        "italic",
        "outline",
        "outline_colour",
        "align",
        "wrap",
    )
    _COLOURS = ("colour", "outline_colour")
    _STRINGS = ("text",)

    def __init__(
        self,
        text="",
        x=None,
        y=None,
        font_size=32,
        colour="black",
        font=None,
        bold=False,
        italic=False,
        outline=0,
        outline_colour="black",
        align="center",
        wrap=None,
        fixed=True,
    ):
        self.text, self.font_size, self.colour = text, font_size, colour
        self.font, self.bold, self.italic = font, bold, italic
        self.outline, self.outline_colour = outline, outline_colour
        self.align, self.wrap = align, wrap
        super().__init__("text", x, y, fixed)

    @property
    def color(self):  # for the Americans
        return self.colour

    @color.setter
    def color(self, value):
        self.colour = value

    @property
    def width(self):
        return self._image().get_width()

    @property
    def height(self):
        return self._image().get_height()

    def clone(self):
        twin = Text(
            self.text,
            self.x,
            self.y,
            self.font_size,
            self.colour,
            self.font,
            self.bold,
            self.italic,
            self.outline,
            self.outline_colour,
            self.align,
            self.wrap,
            self.fixed,
        )
        self._copy_settings(twin)
        return twin

    def _render(self):
        font = _get_font(self.font, max(1, int(self.font_size)), self.bold, self.italic)
        lines = (
            _wrap_lines(self.text, font, self.wrap)
            if self.wrap
            else self.text.split("\n")
        )
        pad = int(self.outline)
        line_height = font.get_linesize()
        faces = [
            font.render(line or " ", True, self.colour) for line in lines
        ]  # (an empty line still needs a height)
        width = max(face.get_width() for face in faces) + 2 * pad
        image = pygame.Surface(
            (max(1, width), max(1, line_height * len(faces) + 2 * pad)), pygame.SRCALPHA
        )
        for i, face in enumerate(faces):
            if self.align == "left":
                x = pad
            elif self.align == "right":
                x = width - pad - face.get_width()
            else:
                x = (width - face.get_width()) // 2
            y = pad + i * line_height
            if (
                pad > 0
            ):  # the outline is just the words drawn in the outline colour, shifted all around the real ones
                edge = font.render(lines[i] or " ", True, self.outline_colour)
                for dx in range(-pad, pad + 1):
                    for dy in range(-pad, pad + 1):
                        if dx or dy:
                            image.blit(edge, (x + dx, y + dy))
            image.blit(face, (x, y))
        return [("text", image)]


# Box is a Sprite that draws a coloured rectangle. Use it for panels, buttons, highlights, health bars, or a see-through black Box over
# everything to dim the screen. Make it BEFORE the Text you want sitting on top of it.
#
#    panel = Box(300, 80, "navy", 240, 100)
#    panel.alpha = 128                      -> 0 = invisible, 255 = solid
#    button = Box(200, 50, "green", border=3, border_colour="white", radius=10)    -> a rounded button with an outline
#    if button.touching_mouse() and Mouse.clicked: ...
#
# Changing width, height, colour, alpha, border, border_colour or radius redraws it. Like Text, it is fixed to the screen by default.
class Box(_Drawn):
    _LOOKS = ("width", "height", "colour", "alpha", "border", "border_colour", "radius")
    _COLOURS = ("colour", "border_colour")

    def __init__(
        self,
        width,
        height,
        colour="white",
        x=None,
        y=None,
        alpha=255,
        border=0,
        border_colour="white",
        radius=0,
        fixed=True,
    ):
        self.width, self.height, self.colour = width, height, colour
        self.alpha, self.border, self.border_colour, self.radius = (
            alpha,
            border,
            border_colour,
            radius,
        )
        super().__init__("box", x, y, fixed)

    @property
    def color(self):
        return self.colour

    @color.setter
    def color(self, value):
        self.colour = value

    def clone(self):
        twin = Box(
            self.width,
            self.height,
            self.colour,
            self.x,
            self.y,
            self.alpha,
            self.border,
            self.border_colour,
            self.radius,
            self.fixed,
        )
        self._copy_settings(twin)
        return twin

    def _render(self):
        image = pygame.Surface(
            (max(1, int(self.width)), max(1, int(self.height))), pygame.SRCALPHA
        )
        rect = image.get_rect()
        if self.alpha > 0:
            r, g, b = tuple(self.colour)[:3]
            pygame.draw.rect(
                image,
                (r, g, b, max(0, min(255, int(self.alpha)))),
                rect,
                border_radius=int(self.radius),
            )
        if self.border > 0:
            pygame.draw.rect(
                image,
                self.border_colour,
                rect,
                int(self.border),
                border_radius=int(self.radius),
            )
        return [("box", image)]


