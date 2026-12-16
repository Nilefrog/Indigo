import pygame

from gamesnake import _runtime as _rt
from gamesnake.assets import _load_images
from gamesnake.camera import _Camera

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
        w, h = _rt.Screen.surface.get_size()
        return round(self.camera.x - w / 2), round(self.camera.y - h / 2)

    def _view_rect(self):
        w, h = _rt.Screen.surface.get_size()
        ox, oy = self._offset()
        return pygame.Rect(ox, oy, w, h)

    def _draw_backdrop(self):
        if self._backdrop is None:
            return
        if self._stretch:
            size = _rt.Screen.surface.get_size()
            if self._cache_size != size:  # only re-stretch if the screen size changed
                self._cache = pygame.transform.smoothscale(self._backdrop, size)
                self._cache_size = size
            _rt.Screen.surface.blit(self._cache, (0, 0))
        else:
            ox, oy = self._offset()
            _rt.Screen.surface.blit(self._backdrop, (-ox, -oy))

    # advance=False (used by hitstop) draws the picture WITHOUT moving anything: sprites, camera and particles all stay frozen
    def _draw_frame(self, advance=True):
        if advance:
            for sprite in self._sprites:
                sprite._apply_edge_mode()
                sprite._apply_limits()
            self.camera._update()  # after sprites are limited, so it follows where they really are
            _rt.Particles._update()  # NEW: particles move once per real frame
        self._draw_backdrop()
        for tilemap in self._tilemaps:
            tilemap._draw()
        for sprite in self._sprites:
            sprite._draw()
        _rt.Particles._draw()  # NEW: on top of sprites, underneath debug zones
        for zone in self._zones:
            zone._draw()


