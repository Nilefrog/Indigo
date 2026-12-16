import math

import pygame

from gamesnake import _runtime as _rt
from gamesnake.assets import _load_images
from gamesnake.common import EDGE_MODES, ROTATE_MODES

# ======SPRITES======

# Pygame Doesnt Really Support Sprites, But They Have Been Created as a Custom Class For You!, Think of a Class as a collection of variables and functions.


class Sprite:
    def __init__(self, name, x=None, y=None, size=100):
        self._costumes = self._load_costumes(name)
        self.name = name  # Current Sprite Name
        self.costume = 0  # The Current Costume
        self.x = _rt.Screen.width / 2 if x is None else x  # Sprite Centre
        self.y = _rt.Screen.height / 2 if y is None else y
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
        _rt.Stage._sprites.append(self)  # the Stage will now draw it for us

    # Where a sprite's costumes come from. A normal Sprite loads pictures from the "sprites" folder.
    # Text and Box override this, so they can draw their own picture instead!
    def _load_costumes(self, name):
        return _load_images("sprites", name)

    # rotate_mode lets you alter whether the sprite flips or rotates freely, or doesn't rotate at all
    @property
    def rotate_mode(self):
        return self._rotate_mode

    @rotate_mode.setter
    def rotate_mode(self, mode):
        mode = str(mode).lower()
        if mode not in ROTATE_MODES:
            raise ValueError(
                f"Error!: '{mode}' is not a rotate mode. Choose from: {', '.join(ROTATE_MODES)}"
            )
        self._rotate_mode = mode

    # edge_mode lets you choose from being allowed of screen, capped at the edge of the screen, or rotating at the edge of the screen.
    @property
    def edge_mode(self):
        return self._edge_mode

    @edge_mode.setter
    def edge_mode(self, mode):
        mode = str(mode).lower()
        if mode not in EDGE_MODES:
            raise ValueError(
                f"Error!: '{mode}' is not an edge mode. Choose from: {', '.join(EDGE_MODES)}"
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
        _rt.Stage._sprites.remove(self)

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
            return self._hitbox_rect().collidepoint(_rt.Mouse.x, _rt.Mouse.y)
        return self._hitbox_rect().collidepoint(_rt.Mouse.world_x, _rt.Mouse.world_y)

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
        return _rt.Screen.surface.get_rect() if self.fixed else _rt.Stage._view_rect()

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
        if self._rotate_mode == "all" and direction != 90:
            image = pygame.transform.rotate(image, 90 - direction)
        elif self._rotate_mode == "flip" and 180 < direction < 360:
            image = pygame.transform.flip(
                image, True, False
            )  # flip sideways, don't flip upside down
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
            ox, oy = (0, 0) if self.fixed else _rt.Stage._offset()
            image = self._image()
            _rt.Screen.surface.blit(
                image, image.get_rect(center=(self.x - ox, self.y - oy))
            )
            if self.show_hitbox:
                pygame.draw.rect(
                    _rt.Screen.surface,
                    (255, 0, 0),
                    self._hitbox_rect().move(-ox, -oy),
                    1,
                )
