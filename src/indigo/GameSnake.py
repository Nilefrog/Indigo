"""Compatibility shim.

The GameSnake engine has been split into the standalone ``gamesnake`` package.
This module re-exports the public API to preserve existing imports.
"""

from gamesnake import *  # noqa: F401,F403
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
    color,
    colour,
    random_float,
    random_number,
    _Drawn,
    _Camera,
    _Stage,
    _Screen,
    _Keyboard,
    _Mouse,
    _Gamepad,
    _Particles,
    _Sound,
    _Particle,
    _span,
    _limit,
)

from gamesnake import __all__  # noqa: F401
