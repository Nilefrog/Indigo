import math

from indigo.characters.the_watcher import portal_transit

# Projectile - a hitbox that travels on its own


class Projectile:  # Player Attack Projectiles
    def __init__(
        self,
        x,
        y,
        facing,
        speed,
        lifetime,
        hitbox,
        pierce=False,
        angle=0,
        gravity=0,
        ignore_tiles=False,
    ):
        self.x, self.y, self.facing = x, y, facing
        self.speed, self.lifetime = speed, lifetime
        self.angle = angle  # degrees away from straight ahead: 0 = forward, 90 = straight up, negative = down
        self.gravity = gravity  # pulls it down a bit more every frame, so shots can arc
        self.fall = 0
        self.ignore_tiles = (
            ignore_tiles  # True = flies straight through walls and the floor
        )
        self.portal_travel = not ignore_tiles  # Rex's ship ignores portals
        self.hitbox = hitbox
        self.hitbox.projectile = self
        self.pierce = pierce  # False = disappears on its first hit
        hitbox.set_active(True)
        projectiles.append(self)

    @property
    def owner(self):  # whoever it currently belongs to (changes when reflected)
        return self.hitbox.owner

    def reflect(self, parrier):
        """Parried! Send it back the way it came, faster, and make it the parrier's projectile."""
        self.facing = -self.facing
        self.speed = min(self.speed * 1.5, 24)  # capped so it can't skip over a player
        self.lifetime = max(self.lifetime, 45)
        self.hitbox.owner = parrier
        self.hitbox.already_hit = {parrier}
        # the old owner can be hit again, the parrier can't

    def update(self, targets, tilemap):
        old_x, old_y = self.x, self.y
        a = math.radians(self.angle)
        self.fall += self.gravity
        self.x += self.speed * math.cos(a) * self.facing
        self.y += -self.speed * math.sin(a) + self.fall
        if self.portal_travel:
            portal_transit(self, old_x, old_y, lambda x, y: not tilemap.is_solid(x, y))
        self.lifetime -= 1
        self.hitbox.place(self.x, self.y, self.facing)

        landed = self.hitbox.check(targets, self.facing)
        if (
            self.lifetime <= 0
            or (not self.ignore_tiles and tilemap.is_solid(self.x, self.y))
            or (landed and not self.pierce)
        ):
            self.hitbox.delete()
            projectiles.remove(self)


projectiles = []
