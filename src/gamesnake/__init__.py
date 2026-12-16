import pygame

# Pygame must be initialised before we create fonts/clocks or use display.
pygame.init()

from gamesnake import _runtime as _rt
from gamesnake.common import color, colour
from gamesnake.random import random_number, random_float
from gamesnake.screen import _Screen
from gamesnake.sprite import Sprite
from gamesnake.text import _Drawn, Text, Box
from gamesnake.camera import _Camera, _limit
from gamesnake.stage import _Stage
from gamesnake.zone import Zone
from gamesnake.tilemap import TileMap
from gamesnake.particles import _Particle, _Particles, _span
from gamesnake.keyboard import _Keyboard
from gamesnake.mouse import _Mouse
from gamesnake.gamepad import _Gamepad
from gamesnake.sound import _Sound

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

# Shared runtime state used by the split modules.
_rt._clock = pygame.time.Clock()
_rt._font = pygame.font.Font(None, 20)

# Singletons (same public names as the original monolithic module).
Screen = _Screen()
Keyboard = _Keyboard()
Mouse = _Mouse()
Gamepad = _Gamepad()
Stage = _Stage()
Particles = _Particles()
Sound = _Sound()

_rt.Screen = Screen
_rt.Keyboard = Keyboard
_rt.Mouse = Mouse
_rt.Gamepad = Gamepad
_rt.Stage = Stage
_rt.Particles = Particles
_rt.Sound = Sound
