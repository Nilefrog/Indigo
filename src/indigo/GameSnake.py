"""Compatibility shim.

The GameSnake engine has been split into the standalone ``gamesnake`` package.
This module re-exports the public API to preserve existing imports.
"""

from gamesnake import *
from gamesnake import (  # noqa: F401
    Box,
    Gamepad,
    Keyboard,
    Mouse,
    Particles,
    Screen,
    Sound,
    Sprite,
    Stage,
    Text,
    TileMap,
    Zone,
    __all__,
    _Camera,
    _Drawn,
    _Gamepad,
    _Keyboard,
    _limit,
    _Mouse,
    _Particle,
    _Particles,
    _Screen,
    _Sound,
    _span,
    _Stage,
    color,
    colour,
    random_float,
    random_number,
)
