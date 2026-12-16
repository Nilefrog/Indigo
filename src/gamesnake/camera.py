from gamesnake import _runtime as _rt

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
        return _rt.Screen.width / 2 if self._x is None else self._x

    @x.setter
    def x(self, value):
        self._x = value

    @property
    def y(self):
        return _rt.Screen.height / 2 if self._y is None else self._y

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
            w, h = _rt.Screen.surface.get_size()
            z = self._zone._rect()
            self.x = _limit(self.x, z.left + w / 2, z.right - w / 2)
            self.y = _limit(self.y, z.top + h / 2, z.bottom - h / 2)


# Keeps value between low and high. If the zone is smaller than the screen, we centre on it instead
def _limit(value, low, high):
    if low > high:
        return (low + high) / 2
    return max(low, min(high, value))


