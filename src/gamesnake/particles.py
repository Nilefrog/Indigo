import random

import pygame

from gamesnake import _runtime as _rt
from gamesnake.common import color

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
        ox, oy = _rt.Stage._offset()
        for p in self._list:
            radius = max(
                1, round(p.size * p.life / p.max_life)
            )  # shrinks to nothing as it ages
            px, py = (p.x, p.y) if p.fixed else (p.x - ox, p.y - oy)
            pygame.draw.circle(_rt.Screen.surface, p.colour, (round(px), round(py)), radius)


# A single number becomes a (min, max) pair that doesnt vary
def _span(value):
    if isinstance(value, (int, float)):
        return (value, value)
    return (min(value), max(value))


