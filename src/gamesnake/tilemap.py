import textwrap

import pygame

from gamesnake import _runtime as _rt
from gamesnake.assets import _load_images
from gamesnake.zone import Zone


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
        _rt.Stage._tilemaps.append(self)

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
        _rt.Stage._tilemaps.remove(self)

    def _cell(self, col, row):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self._grid[row][col]
        return " "

    def _draw(self):  # only draws the tiles the camera can see
        ts = self.tile_size
        ox, oy = _rt.Stage._offset()
        w, h = _rt.Screen.surface.get_size()
        for row in range(max(0, oy // ts), min(self.rows, (oy + h) // ts + 1)):
            for col in range(max(0, ox // ts), min(self.cols, (ox + w) // ts + 1)):
                image = self._images.get(self._grid[row][col])
                if image:
                    _rt.Screen.surface.blit(image, (col * ts - ox, row * ts - oy))
