import asyncio
import math
import os
import random
import sys
import textwrap
from importlib.resources import as_file, files

import pygame

__all__ = [
    "Box",
    "Gamepad",
    "Keyboard",
    "Mouse",
    "Particles",
    "Screen",
    "Sound",
    "Sprite",
    "Stage",
    "Text",
    "TileMap",
    "Zone",
    "color",
    "colour",
    "random_float",
    "random_number",
]

# All Of This Code is Based off of the pygame library!, You Can Read About it Here: https://www.pygame.org/docs/
# Pygame allows python to draw to the screen, and read inputs!

# This Is Useful for a Variety of Things, especially, making games!


# ======Intialisation======

# Typically, we have to ask pygame to intialise (or set itself up) before we can do anything in our script
# This is Done For You
pygame.init()

# We also setup the clock internally, Which will be used in later scripts
_clock = pygame.time.Clock()

# The font used for zone labels
_font = pygame.font.Font(None, 20)

# General Other Constants
_ROTATE_MODES = ("all", "flip", "none")
_EDGE_MODES = ("free", "onscreen", "bounce")

# ===== NEW: Controller Support =====
# Pygame has a standardised controller system, which gives Xbox, PlayStation and Switch controllers ONE shared layout.
# It is optional, so if this version of pygame doesnt have it, controllers are simply switched off (the keyboard still works!)
try:
    from pygame._sdl2 import controller as _controller

    _controller.init()
except Exception:
    _controller = None

# More Setup Can Be Found Later in the Script, But We Need to Intialise Pygame First, as a variety of Functions Depend On It!

# ======TYPES======

# Types are kinds of variables, For example Strings, or Integers
# Pygame also adds some Extra Types of Variables You Can use in Your code.

# This Function Allows You To Create a New Colour Variable!
# You Can Use Names of Colours, Which You Can Find Here: https://www.pygame.org/docs/ref/color_list.html
# Or, you can input an R,G,B Value as an Iterable, For Example a list using [r,g,b] or a Tuple as (r,g,b),
# For Example: (255,55,77)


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


# ======SCREEN======


class _Screen:
    def __init__(self, width=480, height=360, resizable=False):

        # You Can Read Any Screen Variables Using screen.(variable)
        # For Example, You can Get the screen width using
        # Screen.width

        self.width = width
        self.height = height
        self.resizable = resizable
        self.is_fullscreen = False
        self.surface = None
        self.fps = 30
        self.running = True
        self.background = "white"
        self._freeze = (
            0  # NEW: how many frames of hitstop are still waiting to be played
        )
        self.frame_hooks = []  # NEW: functions called at the start of every frame (Remote.py works out which phone buttons were just pressed)
        self.overlays = []  # NEW: functions called with the finished picture just before it is shown (the QR code; Remote.py also copies the picture to phones)
        self._screen_set()

    def _screen_set(
        self,
    ):  # This is called internally, to apply your changes after you set them
        flags = pygame.SCALED
        if self.resizable:
            flags |= pygame.RESIZABLE
        if self.is_fullscreen:
            flags |= pygame.FULLSCREEN
        self.surface = pygame.display.set_mode((self.width, self.height), flags)
        self.surface.fill(
            self.background
        )  # Fixes a Bug Where the Screen would be black for exactly 1 frame after running

    # The Update function is Very Important!
    # Your Screen Doesnt Visually Change, Unless you do Screen.update() at the end of your code!
    # The Example Script Has This Implemented for you, but if you start from a fresh file, remember that!

    # Remember to do Screen.update() At The End of Your Gameloop!

    # This is probably the most important function in the code
    async def update(self):
        Keyboard._new_frame()
        Mouse._new_frame()
        for hook in self.frame_hooks:
            hook()
        self._read_events()
        Gamepad._poll()  # NEW: controllers are read once per frame, just like the keyboard

        await self._show_frame(advance=True)

        # NEW: Hitstop! If Screen.hitstop() was called during this frame, we hold the picture here for a few frames.
        # Your game loop is stuck inside this function while we do, so EVERYTHING freezes without you changing any code.
        while self._freeze > 0 and self.running:
            self._freeze -= 1
            self._read_events()  # still listen to the keyboard, WITHOUT clearing it, so a button pressed during the freeze still counts afterwards
            await self._show_frame(advance=False)

    # Reads everything the window has told us since last time (key presses, clicks, the window being closed)
    def _read_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            Keyboard._handle(event)
            Mouse._handle(event)

    # Draws one frame and waits for the next one. advance=False redraws the exact same picture (nothing moves)
    async def _show_frame(self, advance):
        Stage._draw_frame(
            advance
        )  # Draw order -> camera, backdrop, tiles, sprites, particles, then zones
        for overlay in self.overlays:  # NEW: finished-picture hooks (QR code, and the copy of the screen that phones show)
            overlay(self.surface)
        pygame.display.flip()
        self.surface.fill(self.background)
        _clock.tick(self.fps)
        await asyncio.sleep(
            0
        )  # hands control back to the browser for a moment (required on the web, free on desktop)

    # NEW: Freezes the whole game for a few frames. Great for making big hits feel heavy!
    # Example: Screen.hitstop(6) freezes for 6 frames (a tenth of a second at 60 fps)
    # The freeze happens at the next Screen.update(), and bigger numbers stack by taking the largest, not adding.
    def hitstop(self, frames):
        self._freeze = max(self._freeze, int(frames))

    # Using Pygame, We can Modify the Size of The Screen, to Enlarge it, and go beyond the typical size!
    def size(
        self, width, height
    ):  # Simply input your desired width and height in pixels!
        self.width = width
        self.height = height
        self._screen_set()

    # We Can Also Set Whether or Not The Window Can Be Resized By Users, By Clicking and Dragging on the Edge
    def set_resizable(self, on=True):  # Simply input True, or False
        self.resizable = on
        self._screen_set()

    # We Can Also, Toggle Fullscreen For the User!
    def fullscreen(self, on=True):  # Simply input True or False
        self.is_fullscreen = on
        self._screen_set()

    def toggle_fullscreen(
        self,
    ):  # This Does The Same Thing as Fullscreen, but it will toggle it for you
        self.is_fullscreen = (
            not self.is_fullscreen
        )  # This Flips Fullscreen from off to on, and on to off!
        self._screen_set()


# ======ASSETS======

# Sprites and Backdrops can be placed into the folders Next to Your Script!
# Tiles (for TileMap) go in a folder called "tiles"
_IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".bmp")
_SOUND_TYPES = (".wav", ".ogg", ".mp3")
_FONT_TYPES = (".ttf", ".otf")


def _find_project_folder():
    main = sys.modules.get("__main__")
    path = getattr(main, "__file__", None)
    return os.path.dirname(os.path.abspath(path)) if path else os.getcwd()


_project_dir = _find_project_folder()

# This is Used Internally, to Load Images from disk, once!,

# Why would we only load them once?, well say your using a list to create alot of sprites at once, loading the images alot of times is
# Really, Really Slow.
# To Fix this, were going to create an _image_cache, and store the images there.

# Images are loaded from the disk ONCE, then remembered.
_image_cache = {}


def _load_images_from_disk(kind, name):
    folder = os.path.join(_project_dir, kind)
    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Error!: No Folder Named '{kind}'. It Should Be Next to Your Script, Here: {_project_dir}"
        )

    for ext in _IMAGE_TYPES:  # Single Sprites
        path = os.path.join(folder, name + ext)
        if os.path.isfile(path):
            return [(name, pygame.image.load(path).convert_alpha())]

    sub = os.path.join(folder, name)  # Folders of Costumes
    if os.path.isdir(sub):
        files = sorted(f for f in os.listdir(sub) if f.lower().endswith(_IMAGE_TYPES))
        if files:
            return [
                (
                    os.path.splitext(f)[0],
                    pygame.image.load(os.path.join(sub, f)).convert_alpha(),
                )
                for f in files
            ]

    found = sorted({os.path.splitext(f)[0] for f in os.listdir(folder)})
    raise FileNotFoundError(
        f"Error!: Could Not Find '{name}' in your '{kind}' folder. Found: {', '.join(found) or 'Nothing'}"
    )


# This Loads the images directly out of the cache.
def _load_images(kind, name):
    kind = assets/kind
    if (kind, name) not in _image_cache:
        _image_cache[(kind, name)] = _load_images_from_disk(kind, name)
    return _image_cache[(kind, name)]


def _find_sound(name):
    folder = os.path.join(_project_dir, assets / "sounds")
    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Error!: No Folder Named 'sounds'. It Should Be Next to Your Script, Here: {_project_dir}"
        )
    for ext in _SOUND_TYPES:
        path = os.path.join(folder, name + ext)
        if os.path.isfile(path):
            return path
    for file in sorted(
        os.listdir(folder)
    ):  # same name with different capitals (Windows doesn't mind, Linux and browsers do)
        base, ext = os.path.splitext(file)
        if base.lower() == name.lower() and ext.lower() in _SOUND_TYPES:
            return os.path.join(folder, file)
    found = sorted({os.path.splitext(f)[0] for f in os.listdir(folder)})
    raise FileNotFoundError(
        f"Error!: Could Not Find '{name}' in your 'sounds' folder. Found: {', '.join(found) or 'Nothing'}"
    )


# ======SPRITES======

# Pygame Doesnt Really Support Sprites, But They Have Been Created as a Custom Class For You!, Think of a Class as a collection of variables and functions.


class Sprite:
    def __init__(self, name, x=None, y=None, size=100):
        self._costumes = self._load_costumes(name)
        self.name = name  # Current Sprite Name
        self.costume = 0  # The Current Costume
        self.x = Screen.width / 2 if x is None else x  # Sprite Centre
        self.y = Screen.height / 2 if y is None else y
        self.direction = 90  # 90 = right, 0 = up, 180 = down, 270 = left
        self.size = size  # a percentage, like Scratch
        self.visible = True
        self.fixed = (
            False  # True = stuck to the screen, ignores the camera (for scores etc.)
        )
        self.show_hitbox = False  # set True to draw the hitbox for debugging
        self._rotate_mode = "all"  # "all", "flip" or "none"
        self._edge_mode = "free"  # "free", "onscreen" or "bounce"
        self._hitbox = (
            None  # None = use the whole image, Otherwise use the specified Hitbox
        )
        self._x_limits = None  # see clamping below
        self._y_limits = None
        self._zone = None  # a Zone the sprite is locked inside
        Stage._sprites.append(self)  # the Stage will now draw it for us

    # Where a sprite's costumes come from. A normal Sprite loads pictures from the "sprites" folder.
    # Text and Box override this, so they can draw their own picture instead!
    def _load_costumes(self, name):
        return _load_images("sprites", name)

    # rotate_mpde lets you alter whether the sprite flips or rotates freely, or doesnt rotate at all
    @property
    def rotate_mode(self):
        return self._rotate_mode

    @rotate_mode.setter
    def rotate_mode(self, mode):
        mode = str(mode).lower()
        if mode not in _ROTATE_MODES:
            raise ValueError(
                f"Error!: '{mode}' is not a rotate mode. Choose from: {', '.join(_ROTATE_MODES)}"
            )
        self._rotate_mode = mode

    # edge_mode lets you choose from being allowed of screen, capped at the edge of the screen, or rotating at the edge of the screen.
    @property
    def edge_mode(self):
        return self._edge_mode

    @edge_mode.setter
    def edge_mode(self, mode):
        mode = str(mode).lower()
        if mode not in _EDGE_MODES:
            raise ValueError(
                f"Error!: '{mode}' is not an edge mode. Choose from: {', '.join(_EDGE_MODES)}"
            )
        self._edge_mode = mode

    # --- motion ---

    # Move Or Step Moves You in Your Current Forward Direction, Like Steps in Scratch
    def move(self, steps):
        rad = math.radians(self.direction)
        self.x += steps * math.sin(rad)
        self.y -= (
            steps * math.cos(rad)
        )  # IMPORTANT NOTE!, Pygame Puts 0,0 as the top left corner of the screen, so increasing y would normally cause you to go down!, its been inverted for you here.
        self._apply_edge_mode()
        self._apply_limits()

    def turn_right(self, degrees):
        self.direction = (self.direction + degrees) % 360

    def turn_left(self, degrees):
        self.direction = (self.direction - degrees) % 360

    # Teleports You To The Specified Co-ordinates
    def go_to(self, x, y):
        self.x, self.y = x, y

    # Makes Your Sprite Face a Point
    def point_towards(self, x, y):
        self.direction = math.degrees(math.atan2(x - self.x, self.y - y)) % 360

    # --- looks ---

    # Moves to The Next Costume
    def next_costume(self):
        self.costume = (self.costume + 1) % len(self._costumes)

    # Moves to The Previous Costume
    def previous_costume(self):
        self.costume = (self.costume - 1) % len(self._costumes)

    # Switches to a specfic costume
    def switch_costume(self, which):
        names = [n for n, _ in self._costumes]
        if isinstance(which, int):
            self.costume = which % len(names)
        elif which in names:
            self.costume = names.index(which)
        else:
            raise ValueError(
                f"Error!: '{self.name}' has no costume called '{which}'. It has: {', '.join(names)}"
            )

    def show(self):
        self.visible = True

    def hide(self):
        self.visible = False

    def delete(self):  # Deletes the Current Sprite
        Stage._sprites.remove(self)

    # --- hitboxes ---

    # Sets a custom collision box. width/height are in pixels (at size 100), and the
    # offsets move the box away from the sprite's centre. Y points down, due to pygame!
    # The hitbox scales with size, but does not rotate!
    # Example: player.set_hitbox(20, 40, 0, 5)
    # Turn on player.show_hitbox = True to see it as a red outline!
    def set_hitbox(self, width, height, offset_x=0, offset_y=0):
        self._hitbox = (width, height, offset_x, offset_y)

    # Goes back to using the Sprite as a hitbox reference.
    def reset_hitbox(self):
        self._hitbox = None

    # --- clamping ---

    # Locks the sprite's x between low and high. Use None for "no limit" on a side.
    # Example: paddle.clamp_x(50, 430)  or  paddle.clamp_y(200, 200) to pin it to a line!
    def clamp_x(self, low=None, high=None):
        self._x_limits = (low, high)
        self._apply_limits()

    def clamp_y(self, low=None, high=None):
        self._y_limits = (low, high)
        self._apply_limits()

    # Keeps the sprite's hitbox inside a Zone
    def limit_to(self, zone):
        self._zone = zone
        self._apply_limits()

    # Removes every clamp and zone limit
    def unclamp(self):
        self._x_limits = None
        self._y_limits = None
        self._zone = None

    # --- sensing ---

    # Pygame Uses Rects - Short For Rectangle, In Order to Detect Colision, via rect().colliderect()
    def touching(self, other):
        return (
            self.visible
            and other.visible
            and self._hitbox_rect().colliderect(other._hitbox_rect())
        )

    def touching_mouse(self):
        if self.fixed:
            return self._hitbox_rect().collidepoint(Mouse.x, Mouse.y)
        return self._hitbox_rect().collidepoint(Mouse.world_x, Mouse.world_y)

    def touching_edge(self):
        return not self._view().contains(self._hitbox_rect())

    def touching_zone(self, zone):
        return self._hitbox_rect().colliderect(zone._rect())

    def inside_zone(self, zone):
        return zone._rect().contains(self._hitbox_rect())

    def touching_solid(self, tilemap):
        return tilemap.touching(self)

    # --- Cloning ---

    # To Create Copies of a Sprite, use (newspritename) = (sprite name).clone()
    def clone(self):
        twin = Sprite(self.name, self.x, self.y, self.size)
        self._copy_settings(twin)
        return twin

    # Copies everything about how this sprite behaves onto another one (clone uses it, and so do Text and Box)
    def _copy_settings(self, twin):
        twin.costume = self.costume
        twin.direction = self.direction
        twin.visible = self.visible
        twin.fixed = self.fixed
        twin.show_hitbox = self.show_hitbox
        twin.rotate_mode = self.rotate_mode
        twin.edge_mode = self.edge_mode
        twin._hitbox = self._hitbox
        twin._x_limits = self._x_limits
        twin._y_limits = self._y_limits
        twin._zone = self._zone

    # --- internal ---

    # What "the edge" means: the screen for fixed sprites, the part of the world the camera can see otherwise
    def _view(self):
        return Screen.surface.get_rect() if self.fixed else Stage._view_rect()

    # Keeps the sprite on the screen if its edge_mode says so.
    # "onscreen" pushes it back in, and "bounce" pushes it back in AND turns it around
    def _apply_edge_mode(self):
        if self._edge_mode == "free":
            return
        screen = self._view()
        rect = self._hitbox_rect()
        if screen.contains(rect):  # completely on screen, so nothing to do
            return

        fixed = rect.clamp(
            screen
        )  # the same rectangle, moved to the nearest spot fully on screen
        shift_x = (
            fixed.x - rect.x
        )  # positive = it was off the LEFT edge, negative = off the RIGHT
        shift_y = (
            fixed.y - rect.y
        )  # positive = it was off the TOP edge, negative = off the BOTTOM
        self.x += shift_x
        self.y += shift_y

        if self._edge_mode == "bounce":
            rad = math.radians(self.direction)
            heading_x = math.sin(rad)  # positive = heading right
            heading_y = -math.cos(
                rad
            )  # positive = heading down (the minus, because pygame's y points down)
            # Only bounce if it is heading INTO the wall, otherwise it could flip back and forth
            if (shift_x > 0 and heading_x < 0) or (shift_x < 0 and heading_x > 0):
                self.direction = (360 - self.direction) % 360  # mirror left-right
            if (shift_y > 0 and heading_y < 0) or (shift_y < 0 and heading_y > 0):
                self.direction = (180 - self.direction) % 360  # mirror top-bottom

    # Pushes the sprite back inside any clamps or zone it has
    def _apply_limits(self):
        if self._x_limits:
            low, high = self._x_limits
            if low is not None and self.x < low:
                self.x = low
            if high is not None and self.x > high:
                self.x = high
        if self._y_limits:
            low, high = self._y_limits
            if low is not None and self.y < low:
                self.y = low
            if high is not None and self.y > high:
                self.y = high
        if self._zone is not None:
            rect = self._hitbox_rect()
            fixed = rect.clamp(self._zone._rect())
            self.x += fixed.x - rect.x
            self.y += fixed.y - rect.y

    def _image(self):
        image = self._costumes[self.costume][1]
        if self.size != 100:
            w = max(1, int(image.get_width() * self.size / 100))
            h = max(1, int(image.get_height() * self.size / 100))
            image = pygame.transform.smoothscale(image, (w, h))

        direction = self.direction % 360
        if self._rotate_mode == "all":
            if direction != 90:
                image = pygame.transform.rotate(image, 90 - direction)
        elif self._rotate_mode == "flip":
            if 180 < direction < 360:
                image = pygame.transform.flip(
                    image, True, False
                )  # (flip sideways, don't flip upside down)
        return image

    def _rect(self):
        return self._image().get_rect(center=(self.x, self.y))

    def _hitbox_rect(self):
        if self._hitbox is None:
            return self._rect()
        w, h, off_x, off_y = self._hitbox
        scale = self.size / 100
        box = pygame.Rect(0, 0, max(1, int(w * scale)), max(1, int(h * scale)))
        box.center = (round(self.x + off_x * scale), round(self.y + off_y * scale))
        return box

    def _draw(self):
        if self.visible:
            ox, oy = (0, 0) if self.fixed else Stage._offset()
            image = self._image()
            Screen.surface.blit(
                image, image.get_rect(center=(self.x - ox, self.y - oy))
            )
            if self.show_hitbox:
                pygame.draw.rect(
                    Screen.surface, (255, 0, 0), self._hitbox_rect().move(-ox, -oy), 1
                )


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


# ======CAMERA======


# The camera is the point in the world that sits in the middle of the screen.
# Sprites keep their world co-ordinates, and we just shift everything when drawing.
class _Camera:
    def __init__(self):
        self._x = None  # None = centre of the screen, so nothing moves
        self._y = None
        self.target = None
        self.smooth = 0
        self._zone = None

    @property
    def x(self):
        return Screen.width / 2 if self._x is None else self._x

    @x.setter
    def x(self, value):
        self._x = value

    @property
    def y(self):
        return Screen.height / 2 if self._y is None else self._y

    @y.setter
    def y(self, value):
        self._y = value

    def go_to(self, x, y):
        self.x, self.y = x, y

    # Follow a sprite! smooth is 0-99: 0 snaps to it, higher numbers lag behind more.
    def follow(self, sprite, smooth=0):
        self.target = sprite
        self.smooth = max(0, min(99, smooth))

    def stop_following(self):
        self.target = None

    # Puts the camera back exactly how it started: centred on the screen, following nothing, with no limits. Great after a level ends!
    def reset(self):
        self._x = None
        self._y = None
        self.target = None
        self.smooth = 0
        self._zone = None

    # The camera will never show anything outside the zone (the screen edge stays inside it)
    def limit_to(self, zone):
        self._zone = zone

    def unlimit(self):
        self._zone = None

    def _update(self):
        if self.target is not None:
            if self.smooth == 0:
                self.x, self.y = self.target.x, self.target.y
            else:
                k = 1 - self.smooth / 100
                self.x += (self.target.x - self.x) * k
                self.y += (self.target.y - self.y) * k
        if self._zone is not None:
            w, h = Screen.surface.get_size()
            z = self._zone._rect()
            self.x = _limit(self.x, z.left + w / 2, z.right - w / 2)
            self.y = _limit(self.y, z.top + h / 2, z.bottom - h / 2)


# Keeps value between low and high. If the zone is smaller than the screen, we centre on it instead
def _limit(value, low, high):
    if low > high:
        return (low + high) / 2
    return max(low, min(high, value))


# ======STAGE======


# Whilst Not An Offical element of pygame, backdrops or stages are supported in this scrpit
class _Stage:
    def __init__(self):
        self._sprites = []  # A List of all the Sprites on the stage
        self._zones = []
        self._tilemaps = []
        self._backdrop = None
        self._stretch = True
        self._cache = None  # the backdrop stretched to fit the screen
        self._cache_size = None
        self.camera = _Camera()

    # We can use backdrop to Select The Current Image the Stage Displays
    # For Example Stage.backdrop("forest"), or Stage.backdrop(None) to remove
    # stretch=True fits the image to the screen. stretch=False draws it at full size
    # starting at world (0,0), so a big image becomes a big room the camera can explore!
    def backdrop(self, name, stretch=True):
        self._backdrop = None if name is None else _load_images("backdrops", name)[0][1]
        self._stretch = stretch
        self._cache_size = None

    # How far the world is shifted on screen, and the part of the world currently visible
    def _offset(self):
        w, h = Screen.surface.get_size()
        return round(self.camera.x - w / 2), round(self.camera.y - h / 2)

    def _view_rect(self):
        w, h = Screen.surface.get_size()
        ox, oy = self._offset()
        return pygame.Rect(ox, oy, w, h)

    def _draw_backdrop(self):
        if self._backdrop is None:
            return
        if self._stretch:
            size = Screen.surface.get_size()
            if self._cache_size != size:  # only re-stretch if the screen size changed
                self._cache = pygame.transform.smoothscale(self._backdrop, size)
                self._cache_size = size
            Screen.surface.blit(self._cache, (0, 0))
        else:
            ox, oy = self._offset()
            Screen.surface.blit(self._backdrop, (-ox, -oy))

    # advance=False (used by hitstop) draws the picture WITHOUT moving anything: sprites, camera and particles all stay frozen
    def _draw_frame(self, advance=True):
        if advance:
            for sprite in self._sprites:
                sprite._apply_edge_mode()
                sprite._apply_limits()
            self.camera._update()  # after sprites are limited, so it follows where they really are
            Particles._update()  # NEW: particles move once per real frame
        self._draw_backdrop()
        for tilemap in self._tilemaps:
            tilemap._draw()
        for sprite in self._sprites:
            sprite._draw()
        Particles._draw()  # NEW: on top of sprites, underneath debug zones
        for zone in self._zones:
            zone._draw()


# ======ZONES======


# A Zone is a rectangle in the world that you can See. Use it to limit the camera or sprites.
# Zones allow limiting Player movement easily, and can generarlly make debugging slightly easier.
# x,y is the centre, like a sprite.
class Zone:
    def __init__(self, x, y, width, height, colour="red", name=""):
        self.x, self.y = x, y
        self.width, self.height = width, height
        self.colour = color(colour)
        self.name = name
        self.visible = False
        Stage._zones.append(self)

    # Show the Zone as a Coloured Square, for debugging
    # Change The Zone Colour with Zone.colour
    def show(self):
        if self.visible == True:
            print("Warning!: This Zone was Already Shown!")
        self.visible = True

    def hide(self):
        if self.visible == False:
            print("Warning!: This Zone was Already Hidden!")
        self.visible = False

    def delete(self):
        Stage._zones.remove(self)

    def contains_point(self, x, y):
        return self._rect().collidepoint(x, y)

    def _rect(self):
        rect = pygame.Rect(0, 0, max(1, int(self.width)), max(1, int(self.height)))
        rect.center = (round(self.x), round(self.y))
        return rect

    def _draw(self):
        if not self.visible:
            return
        ox, oy = Stage._offset()
        rect = self._rect().move(-ox, -oy)
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((*tuple(self.colour)[:3], 70))
        Screen.surface.blit(shade, rect)
        pygame.draw.rect(Screen.surface, self.colour, rect, 2)
        if self.name:
            Screen.surface.blit(
                _font.render(self.name, True, self.colour), (rect.x + 4, rect.y + 4)
            )


# ======TILEMAP======

assets = files("indigo") / "assets"

# Draw your level as text! Every character is one tile.
# legend says which image (from the 'tiles' folder) each character uses.
# Any character not in the legend is empty space, '.' is a good one to use.
# solid is a string of the characters that sprites can't walk through.
#
#    level = TileMap("""
#    ##########
#    #....P...#
#    #...##...#
#    ##########
#    """, {"#": "wall"}, tile_size=32, solid="#")
class TileMap:
    def __init__(self, layout, legend, tile_size=32, solid=""):
        rows = textwrap.dedent(layout).split(
            "\n"
        )  # dedent means you can indent the map in your code
        while rows and not rows[0].strip():
            rows.pop(0)
        while rows and not rows[-1].strip():
            rows.pop()
        if not rows:
            raise ValueError("Error!: the TileMap layout is empty!")
        self.tile_size = tile_size
        self.cols = max(len(r) for r in rows)
        self.rows = len(rows)
        self._grid = [r.ljust(self.cols, ".") for r in rows]
        self._solid = set(solid)
        self._images = {}
        for char, name in legend.items():
            image = _load_images("tiles", name)[0][1]
            self._images[char] = pygame.transform.scale(image, (tile_size, tile_size))
        Stage._tilemaps.append(self)

    @property
    def width(self):  # whole map width in pixels
        return self.cols * self.tile_size

    @property
    def height(self):
        return self.rows * self.tile_size

    # Creates A Zone covering the whole map, handy for Stage.camera.limit_to(level.zone())
    def zone(self, colour="blue", name="map"):
        return Zone(
            self.width / 2, self.height / 2, self.width, self.height, colour, name
        )

    # Finds every tile with that character, and returns a list of (x, y) centres.
    # Great for start positions: x, y = level.find("P")[0]
    def find(self, char):
        ts = self.tile_size
        return [
            (c * ts + ts / 2, r * ts + ts / 2)
            for r in range(self.rows)
            for c in range(self.cols)
            if self._grid[r][c] == char
        ]

    # Checks if Co-ordinates x,y contain a solid block
    def is_solid(self, x, y):
        return (
            self._cell(int(x // self.tile_size), int(y // self.tile_size))
            in self._solid
        )

    # Checks if a Sprite is touching a specific character, if no character is provided, checks if theyre touching solid ground.
    def touching(self, sprite, char=None):
        rect = sprite._hitbox_rect()
        ts = self.tile_size
        # If a specific character is passed, check for that. Otherwise, use solid tiles.
        target_chars = set(char) if char is not None else self._solid
        for row in range(rect.top // ts, (rect.bottom - 1) // ts + 1):
            for col in range(rect.left // ts, (rect.right - 1) // ts + 1):
                if self._cell(col, row) in target_chars:
                    return True
        return False

    def delete(self):
        Stage._tilemaps.remove(self)

    def _cell(self, col, row):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self._grid[row][col]
        return " "

    def _draw(self):  # only draws the tiles the camera can see
        ts = self.tile_size
        ox, oy = Stage._offset()
        w, h = Screen.surface.get_size()
        for row in range(max(0, oy // ts), min(self.rows, (oy + h) // ts + 1)):
            for col in range(max(0, ox // ts), min(self.cols, (ox + w) // ts + 1)):
                image = self._images.get(self._grid[row][col])
                if image:
                    Screen.surface.blit(image, (col * ts - ox, row * ts - oy))


# ======PARTICLES=======


# Particles are tiny, short-lived dots. Perfect for blood, sparks, dust, smoke, explosions, confetti...
# You never have to move or draw them, the Stage does it for you!
#
#    Particles.burst(x, y)                                   -> a puff of 12 red dots going every direction
#    Particles.burst(x, y, count=30, colour="orange")        -> a bigger orange one
#    Particles.burst(x, y, direction=90, spread=40)          -> a spray going RIGHT, within 40 degrees of it
#
# direction uses the same angles as a Sprite: 0 = up, 90 = right, 180 = down, 270 = left. Leave it out to go every way.
# spread is how wide the spray is, in degrees (only matters when you set a direction).
# speed, life and size can each be one number, or a (min, max) pair so every particle is a little different.
# colour can be one colour, or a LIST of colours that each particle picks from, e.g. ["darkred", (200, 0, 0)]
# life is in frames, size is the starting radius in pixels (particles shrink as they age)
# gravity pulls them down each frame, and drag slows them (1 = never slows, 0.9 = slows very fast)
# fixed=True sticks them to the screen instead of the world, ignoring the camera
class _Particle:
    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "life",
        "max_life",
        "size",
        "colour",
        "gravity",
        "drag",
        "fixed",
    )


class _Particles:
    def __init__(self):
        self._list = []
        self.max = (
            600  # safety cap, so spamming bursts can never slow the game to a crawl
        )

    @property
    def count(self):  # how many particles are alive right now
        return len(self._list)

    def burst(
        self,
        x,
        y,
        count=12,
        colour="red",
        direction=None,
        spread=360,
        speed=(2, 6),
        life=(20, 40),
        size=(2, 4),
        gravity=0.2,
        drag=0.98,
        fixed=False,
    ):
        palette = self._palette(colour)
        speed, life, size = _span(speed), _span(life), _span(size)
        for _ in range(int(count)):
            if len(self._list) >= self.max:
                self._list.pop(
                    0
                )  # recycle the oldest one instead of refusing the new one
            p = _Particle()
            angle = (
                random.uniform(0, 360)
                if direction is None
                else direction + random.uniform(-spread / 2, spread / 2)
            )
            rad = math.radians(angle)
            s = random.uniform(*speed)
            p.x, p.y = x, y
            p.vx = s * math.sin(rad)
            p.vy = -s * math.cos(
                rad
            )  # minus, because pygame's y points down (same as Sprite.move)
            p.max_life = p.life = max(1, int(random.uniform(*life)))
            p.size = random.uniform(*size)
            p.colour = random.choice(palette)
            p.gravity, p.drag, p.fixed = gravity, drag, fixed
            self._list.append(p)

    # Removes every particle straight away (handy when you change level)
    def clear(self):
        self._list.clear()

    def _palette(self, colour):
        # One colour like (255,0,0) or "red" -> a list of one. A list OF colours -> each one converted.
        if (
            isinstance(colour, (list, tuple))
            and colour
            and not isinstance(colour[0], (int, float))
        ):
            return [color(c) for c in colour]
        return [color(colour)]

    def _update(self):
        alive = []
        for p in self._list:
            p.vy += p.gravity
            p.vx *= p.drag
            p.vy *= p.drag
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            if p.life > 0:
                alive.append(p)
        self._list = alive

    def _draw(self):
        if not self._list:
            return
        ox, oy = Stage._offset()
        for p in self._list:
            radius = max(
                1, round(p.size * p.life / p.max_life)
            )  # shrinks to nothing as it ages
            px, py = (p.x, p.y) if p.fixed else (p.x - ox, p.y - oy)
            pygame.draw.circle(Screen.surface, p.colour, (round(px), round(py)), radius)


# A single number becomes a (min, max) pair that doesnt vary
def _span(value):
    if isinstance(value, (int, float)):
        return (value, value)
    return (min(value), max(value))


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


class _Mouse:
    def __init__(self):
        self._clicked = False
        self._right_clicked = False
        self._middle_clicked = False

    # This Returns The Mouse's X Co-Ordinate (on the screen)
    @property
    def x(self):
        return pygame.mouse.get_pos()[0]

    # This Returns The Mouse's Y Co-Ordinate (on the screen)
    @property
    def y(self):
        return pygame.mouse.get_pos()[1]

    # Mouse position in the WORLD, rather than on the screen. They differ when the camera has moved!
    @property
    def world_x(self):
        return self.x + Stage._offset()[0]

    @property
    def world_y(self):
        return self.y + Stage._offset()[1]

    # This Checks If the Mouse's Left Click is Currently Being Held Down
    @property
    def left_down(self):
        return pygame.mouse.get_pressed()[0]

    down = left_down  # down is Kept as a Shortcut for left_down

    # This Checks If the Mouse's Right Click is Currently Being Held Down
    @property
    def right_down(self):
        return pygame.mouse.get_pressed()[2]

    # This Checks If the Mouse's Middle Click is Currently Being Held Down
    @property
    def middle_down(self):
        return pygame.mouse.get_pressed()[1]

    # This Returns The Mouse has just been clicked.
    @property
    def clicked(self):
        return self._clicked

    # This Returns if Right Click Has Just Been Pressed
    @property
    def right_clicked(self):
        return self._right_clicked

    # This returns if Middle Click has Just Been Pressed
    @property
    def middle_clicked(self):
        return self._middle_clicked

    # The Rest of This Does Similar Things to self._pressed in Keyboard, by simply reseting every frame to False
    # and Showing True if it was clicked this Frame
    def _new_frame(self):
        self._clicked = False
        self._middle_clicked = False
        self._right_clicked = False

    def _handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._clicked = True
            elif event.button == 2:
                self._middle_clicked = True
            elif event.button == 3:
                self._right_clicked = True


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
    _BUTTONS = {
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
    _AXES = {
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
        )  #|IDEK what this does i just stole it from the docs
        if lx < -self.deadzone or dpad("LEFT"):
            on.add("left")
        if lx > self.deadzone or dpad("RIGHT"):
            on.add("right")
        if ly < -self.deadzone or dpad("UP"):
            on.add("up")
        if ly > self.deadzone or dpad("DOWN"):
            on.add("down")

        if pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT) / 32768 > self.trigger:
            on.add("lt")  # Dont ask why 32768 is the magic numbers, trust the docs
        if pad.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) / 32768 > self.trigger:
            on.add("rt")
        return on


# ======SOUND======
class _Sound:
    def __init__(self):
        self._cache = {}  # sounds are stored here
        self._volume = 100  # a percentage, like Scratch
        self._works = (
            pygame.mixer.get_init() is not None
        )  # did pygame find the speakers?
        if not self._works:
            try:
                pygame.mixer.init()
                self._works = True
            except pygame.error:
                print("Warning!: Speakers not found, so sounds are switched off.")

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, percent):
        self._volume = max(0, min(100, percent))  # keeps it between 0 and 100
        if self._works:
            pygame.mixer.music.set_volume(self._volume / 100)

    # Play Sounds can Overlap Themselves!
    def play(self, name):
        if name not in self._cache:
            path = _find_sound(
                name
            )  # runs even with no speakers, so typos are still caught
            try:
                self._cache[name] = pygame.mixer.Sound(path) if self._works else None
            except pygame.error as e:
                raise ValueError(
                    f"Error!: Could not load '{name}' ({e}). Try a .wav or .ogg file!"
                )
        sound = self._cache[name]
        if sound:
            sound.set_volume(self._volume / 100)
            sound.play()

    # play_music comes with an explicit number of loops to be played, using -1 will repeat the music infintely.
    def play_music(self, name, loops=-1):  # -1 means repeat forever
        path = _find_sound(name)
        if not self._works:
            return
        try:
            pygame.mixer.music.load(path)
        except pygame.error as e:
            raise ValueError(
                f"Error!: Could not load '{name}' ({e}). Try a .wav or .ogg file!"
            )
        pygame.mixer.music.set_volume(self._volume / 100)
        pygame.mixer.music.play(loops)

    def stop_music(self):
        if self._works:
            pygame.mixer.music.stop()

    def stop_all(self):  # like Scratch's "stop all sounds"
        if self._works:
            pygame.mixer.stop()
            pygame.mixer.music.stop()


# ======RANDOM======


# This Code Uses The Random Module to generate a random number!
# To Use this Module, it must be imported at the top of the script, which is done automatically for you with this script.
# random_number, takes 2  numbers, a Min and a Max Number and generates a number between them.
def random_number(x, y):
    if not isinstance(x, int) or not isinstance(y, int):
        raise ValueError(
            "Error!: random_number takes two integers as inputs, a min and a max!"
        )

    return random.randint(x, y)


# random float also generates a random number, but this time its a decimal between 0 and 1
# Note That it Can generate the number 0, but not the number one, think of it as 0 <= x < 1
def random_float():
    return random.random()


# ====== SETUP ======

# There are a Few Final Things to Setup, Which we do at The End of This Script.
Screen = _Screen()  # This Creates a New Screen, called "Screen". We call this Instantiating, Which is Creating a new Object out of a Class!
Keyboard = _Keyboard()  # This Allows You To Use Keyboard to Detect Keyboard input!
Mouse = _Mouse()  # This allows You to Use Mouse input
Gamepad = _Gamepad()  # THis allows you to use controller input
Stage = _Stage()  # Sets up the stage
Particles = _Particles()  # Sets up the particle system
Sound = _Sound()  # Sets up the audio system
