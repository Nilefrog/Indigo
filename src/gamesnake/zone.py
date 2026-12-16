import pygame

from gamesnake import _runtime as _rt
from gamesnake.common import color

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
        _rt.Stage._zones.append(self)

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
        _rt.Stage._zones.remove(self)

    def contains_point(self, x, y):
        return self._rect().collidepoint(x, y)

    def _rect(self):
        rect = pygame.Rect(0, 0, max(1, int(self.width)), max(1, int(self.height)))
        rect.center = (round(self.x), round(self.y))
        return rect

    def _draw(self):
        if not self.visible:
            return
        ox, oy = _rt.Stage._offset()
        rect = self._rect().move(-ox, -oy)
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((*tuple(self.colour)[:3], 70))
        _rt.Screen.surface.blit(shade, rect)
        pygame.draw.rect(_rt.Screen.surface, self.colour, rect, 2)
        if self.name:
            _rt.Screen.surface.blit(
                _rt._font.render(self.name, True, self.colour), (rect.x + 4, rect.y + 4)
            )


