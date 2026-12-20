import math

import indigo.game.game as _game
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox, _NoReflect
from indigo.game.combat.move import Move
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Text, random_number

PORTAL_COLOURS = [(60, 140, 255), (255, 150, 40)]  # portal 1 = blue, portal 2 = orange
portal_sets = []  # every Watcher's PortalSet (only sets with BOTH portals out do anything)


class Portal:
    W, H = 22, 96

    def __init__(self, index, x, y):
        self.index, self.x, self.y = index, x, y
        self.box = Box(
            self.W,
            self.H,
            PORTAL_COLOURS[index],
            x,
            y,
            alpha=170,
            border=3,
            border_colour="white",
            radius=11,
            fixed=False,
        )

    def delete(self):
        self.box.delete()


class PortalSet:
    def __init__(self, owner):
        self.owner = owner
        self.slots = [None, None]

    def place(self, index, x, y):
        self.slots[index] = Portal(index, x, y)
        Particles.burst(
            x,
            y,
            count=18,
            colour=PORTAL_COLOURS[index],
            speed=(2, 5),
            life=(10, 22),
            size=(2, 4),
            gravity=0,
        )

    def remove(self, index):
        portal = self.slots[index]
        if portal is not None:
            Particles.burst(
                portal.x,
                portal.y,
                count=18,
                colour=PORTAL_COLOURS[index],
                speed=(2, 5),
                life=(10, 22),
                size=(2, 4),
                gravity=0,
            )
            portal.delete()
            self.slots[index] = None

    def clear(self):
        self.remove(0)
        self.remove(1)

    def ambient(self):  # a little shimmer so you can see where they are
        for portal in self.slots:
            if portal is not None:
                Particles.burst(
                    portal.x,
                    portal.y + random_number(-40, 40),
                    count=1,
                    colour=PORTAL_COLOURS[portal.index],
                    speed=(0.3, 1),
                    life=(10, 20),
                    size=(2, 3),
                    gravity=0,
                )


def portal_transit(obj, old_x, old_y, fits):
    """Anything with .x and .y that moved from (old_x, old_y) to where it is now: if that path crossed a portal, it comes out
    of the other one, carrying on in the same direction. `fits(x, y)` says whether the exit is clear (a blocked portal does nothing).
    Checking the whole path (not just the end point) means fast things can't skip over a portal."""
    for pset in portal_sets:
        a, b = pset.slots
        if a is None or b is None:
            continue
        for src, dst in ((a, b), (b, a)):
            before, after = old_x - src.x, obj.x - src.x
            if (
                before == 0 or before * after > 0
            ):  # started on the line, or never crossed it
                continue
            t = before / (before - after)
            cross_y = old_y + (obj.y - old_y) * t
            if abs(cross_y - src.y) > Portal.H / 2:  # went over or under the portal
                continue
            direction = 1 if before < 0 else -1
            new_x = (
                dst.x + direction * max(abs(after), 1)
            )  # however far it had gone past the first portal, it is that far out of the second
            new_y = obj.y + (dst.y - src.y)
            if not fits(new_x, new_y):
                continue
            for portal in (src, dst):
                Particles.burst(
                    portal.x,
                    obj.y,
                    count=8,
                    colour=PORTAL_COLOURS[portal.index],
                    speed=(1, 4),
                    life=(8, 16),
                    size=(2, 3),
                    gravity=0,
                )
            obj.x, obj.y = new_x, new_y
            return True
    return False


def player_fits(player, x, y):
    old = player.x, player.y
    player.x, player.y = x, y
    clear = not _game.level.touching(player)
    player.x, player.y = old
    return clear


def portal_slices(rect, origin_x):
    """For a melee hitbox rect that overlaps a portal: ONLY the part past the portal (away from the attacker, origin_x)
    is copied out of the other portal. Returns a list of (rect, centre)."""
    out = []
    for pset in portal_sets:
        a, b = pset.slots
        if a is None or b is None:
            continue
        for src, dst in ((a, b), (b, a)):
            top = max(rect.top, int(src.y - Portal.H / 2))
            bottom = min(rect.bottom, int(src.y + Portal.H / 2))
            sx = int(src.x)
            if bottom <= top or not (rect.left < sx < rect.right):
                continue
            left, right = (sx, rect.right) if origin_x < src.x else (rect.left, sx)
            piece = rect.copy()
            piece.update(left, top, max(1, right - left), bottom - top)
            piece = piece.move(int(dst.x - src.x), int(dst.y - src.y))
            out.append((piece, piece.center))
    return out


def floor_below(x, y, limit=240):
    """The y of the top of the first solid tile under (x, y), or None if there isn't one close enough."""
    ts = _game.level.tile_size
    yy = y
    while yy < y + limit:
        if _game.level.is_solid(x, yy):
            return int(yy // ts) * ts
        yy += 8
    return None


class SpikeTentacle(Move):
    """A tentacle that bursts out of nowhere in front of the Watcher and grows along one axis.
    up=True : rises out of the FLOOR just in front of him and spikes UP.
    up=False: drops out of THIN AIR above and in front of him and spikes DOWN."""

    def __init__(self, owner, up):
        super().__init__(owner)
        self.up = up
        self.frame = 0
        self.x = owner.x + 70 * self.facing
        if _game.level.is_solid(
            self.x, owner.y
        ):  # a wall in the way: come up right under him instead
            self.x = owner.x
        if up:
            self.startup, self.active, self.recovery = 12, 12, 16
            floor = floor_below(self.x, owner.y)
            self.anchor = floor if floor is not None else owner.y + 13
            self.hitbox = self.add_hitbox(
                Hitbox(
                    owner, 44, 34, (0, 0), damage=8, kbx=3, kby=20, angle=88, stun=20
                )
            )
        else:
            self.startup, self.active, self.recovery = 14, 10, 14
            self.anchor = owner.y - 55
            self.hitbox = self.add_hitbox(
                Hitbox(
                    owner, 42, 34, (0, 0), damage=7, kbx=3, kby=19, angle=-80, stun=18
                )
            )
        self.total_frames = self.startup + self.active + self.recovery

    def update(self, targets):
        age = self.frame - self.startup
        if self.frame == 3:  # a little warning where it will appear
            Particles.burst(
                self.x,
                self.anchor,
                count=8,
                colour=[(150, 70, 200), (90, 40, 130)],
                speed=(1, 3),
                life=(10, 18),
                size=(2, 3),
                gravity=0.05,
            )
        if 0 <= age < self.active:
            height = min(260, 48 + 36 * age)  # much taller tentacle reach
            self.hitbox.set_active(True)
            self.hitbox.zone.height = height
            self.hitbox.zone.x = self.x
            self.hitbox.zone.y = (
                self.anchor - height / 2 if self.up else self.anchor + height / 2
            )
            self.hitbox.check(targets, self.facing)
        else:
            self.hitbox.set_active(False)
        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class TentacleBarrage(Move):
    """side + light: after a long wind-up, three tentacles lash out horizontally, one above the other."""

    START, ACTIVE, TOTAL = 8, 8, 32
    ROWS = (-22, 0, 22)

    def __init__(self, owner):
        super().__init__(owner)
        self.total_frames = self.TOTAL
        self.frame = 0
        shared = set()  # a victim is only hit by one of the three
        self.tents = []
        for dy in self.ROWS:
            hb = self.add_hitbox(
                Hitbox(
                    owner, 20, 16, (30, dy), damage=5, kbx=15, kby=8, angle=20, stun=12
                )
            )
            hb.already_hit = shared
            self.tents.append(hb)

    def update(self, targets):
        o = self.owner
        age = self.frame - self.START
        on = 0 <= age < self.ACTIVE
        length = min(150, 40 + 30 * age) if on else 0
        for hb in self.tents:  # switch them ALL on before any of them checks (they share one "already hit" set)
            hb.set_active(on)
            if on:
                hb.zone.width = length
                hb.offset = (14 + length / 2, hb.offset[1])
            hb.place(o.x, o.y, self.facing)
        for hb in self.tents:
            hb.check(targets, self.facing)
        self.frame += 1
        if self.frame >= self.TOTAL:
            self.end()


class TentacleLift(Move):
    """up + heavy: a tentacle pushes up from beneath him and shoves him skyward (a recovery move)."""

    STARTUP, ACTIVE, RECOVERY = 5, 12, 8

    def __init__(self, owner):
        super().__init__(owner)
        self.total_frames = self.STARTUP + self.ACTIVE + self.RECOVERY
        self.frame = 0
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 20, 20, (0, 24), damage=4, kbx=2, kby=13, angle=-80, stun=10)
        )
        owner.lifts -= 1

    def update(self, targets):
        o = self.owner
        age = self.frame - self.STARTUP
        if age < 0:  # hang for a moment while it gathers
            o.y_velocity = 0
            o.NoGravTimer = 2
        elif age == 0:
            o.y_velocity = -13
            o.NoGravTimer = 6
        if 0 <= age < self.ACTIVE:
            height = min(80, 24 + 14 * age)
            self.hitbox.set_active(True)
            self.hitbox.zone.height = height
            self.hitbox.offset = (
                0,
                14 + height / 2,
            )  # hangs below his feet, growing downward
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
        else:
            self.hitbox.set_active(False)
        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class TentacleBall:
    """side + heavy: a ball that sails out; shortly after it's thrown, four tentacles strike out of it (up, down, left, right),
    hold for a moment, and retract. It goes through portals like any other projectile."""

    STRIKE_AT, EXTEND, HOLD, RETRACT = 14, 6, 8, 8
    LENGTH, THICK = 95, 14

    def __init__(self, owner, x, y, direction):
        self.owner, self.x, self.y, self.facing = owner, x, y, direction
        self.vx, self.vy = 11 * direction, -1
        self.t = 0
        self.done = False
        self.box = Box(
            18,
            18,
            (150, 70, 200),
            x,
            y,
            border=3,
            border_colour="black",
            radius=9,
            fixed=False,
        )
        self.body = Hitbox(
            owner, 18, 18, (0, 0), damage=3, kbx=8, kby=7, angle=25, stun=8
        )
        self.body.projectile = (
            _NoReflect()
        )  # a parry blocks it, but doesn't stun the Watcher
        self.body.set_active(True)
        shared = set()  # one victim, one tentacle hit
        self.arms = []  # (hitbox, direction x, direction y, facing used for knockback)
        for (dx, dy), face, angle, kbx, kby in [
            ((1, 0), 1, 25, 13, 9),
            ((-1, 0), -1, 25, 13, 9),
            ((0, -1), 1, 90, 4, 14),
            ((0, 1), 1, -80, 4, 13),
        ]:
            hb = Hitbox(
                owner,
                self.THICK,
                self.THICK,
                (0, 0),
                damage=6,
                kbx=kbx,
                kby=kby,
                angle=angle,
                stun=12,
            )
            hb.projectile = _NoReflect()
            hb.already_hit = shared
            self.arms.append((hb, dx, dy, face))

    def reach(self):
        age = self.t - self.STRIKE_AT
        if age < 0:
            return 0
        if age < self.EXTEND:
            return self.LENGTH * (age + 1) / self.EXTEND
        if age < self.EXTEND + self.HOLD:
            return self.LENGTH
        return self.LENGTH * (1 - (age - self.EXTEND - self.HOLD + 1) / self.RETRACT)

    def update(self, targets):
        self.t += 1
        old_x, old_y = self.x, self.y
        self.vy = min(self.vy + 0.15, 8)
        self.vx *= 0.97
        nx = self.x + self.vx
        if _game.level.is_solid(nx + math.copysign(9, self.vx), self.y):
            self.vx = 0
        else:
            self.x = nx
        ny = self.y + self.vy
        if _game.level.is_solid(self.x, ny + (9 if self.vy > 0 else -9)):
            self.vy = 0
        else:
            self.y = ny
        portal_transit(self, old_x, old_y, lambda x, y: not _game.level.is_solid(x, y))
        self.box.go_to(self.x, self.y)

        victims = [p for p in _game.players if p is not self.owner]
        self.body.place(self.x, self.y, 1)
        self.body.check(victims, self.facing)

        reach = max(0, self.reach())
        for (
            hb,
            dx,
            dy,
            face,
        ) in self.arms:  # on first, THEN check (they share a hit set)
            hb.set_active(reach > 0)
            if reach > 0:
                hb.zone.width, hb.zone.height = (
                    (reach, self.THICK) if dx else (self.THICK, reach)
                )
                hb.zone.x = self.x + dx * (9 + reach / 2)
                hb.zone.y = self.y + dy * (9 + reach / 2)
        for hb, dx, dy, face in self.arms:
            hb.check(victims, face)

        if self.t - self.STRIKE_AT >= self.EXTEND + self.HOLD + self.RETRACT:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.body.delete()
            for hb, _, _, _ in self.arms:
                hb.delete()
            self.box.delete()


class Watcher(Player):
    title = "The Watcher"
    blurb = "Portal magician. also fuck doorman"

    PORTAL_COOLDOWN = (
        45  # frames before a portal that was just retrieved can be placed again
    )
    MAX_LIFTS = 1  # up + heavy uses between touching the floor
    SEG_W, SEG_GAP = 40, 6

    def __init__(
        self,
        currentLevel,
        name,
        x=None,
        y=None,
        size=100,
        spawnIcon="p",
        controls=None,
        pad=None,
        pad_controls=None,
        slot=None,
    ):
        super().__init__(
            currentLevel, name, x, y, size, spawnIcon, controls, pad, pad_controls, slot
        )
        self.max_dash_charges = 2
        self.dash_charges = 2
        self.portals = PortalSet(self)
        portal_sets.append(self.portals)
        self.portal_cd = [0, 0]
        self.deny_timer = 0
        self.lifts = self.MAX_LIFTS
        self.effects = []
        self.tick = 0

    # ---------------- portals ----------------

    def portal_spot(self):
        """Where a portal goes: in front of him, standing on the floor level of his feet, pulled back if a wall is in the way."""
        y = self.y + 13 - Portal.H / 2
        for dist in (90, 70, 50, 30, 0):
            x = self.x + dist * self.facing
            blocked = any(
                _game.level.is_solid(x + dx, y + dy)
                for dx in (-Portal.W / 2, 0, Portal.W / 2)
                for dy in (-Portal.H / 2 + 2, 0, Portal.H / 2 - 2)
            )
            if not blocked:
                return x, y
        return self.x, y

    def toggle_portal(self, index):
        if self.portals.slots[index] is not None:  # already out: retrieve it
            self.portals.remove(index)
            self.portal_cd[index] = self.PORTAL_COOLDOWN
        elif self.portal_cd[index] == 0:
            x, y = self.portal_spot()
            self.portals.place(index, x, y)
        else:
            self.deny_timer = 20

    def handle_movement(self, currentLevel):
        for i in range(2):
            if self.portal_cd[i] > 0:
                self.portal_cd[i] -= 1
        if self.deny_timer > 0:
            self.deny_timer -= 1
        if self.coyote_time == COYOTE_TIME:
            self.lifts = self.MAX_LIFTS
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        self.tick += 1
        if self.tick % 10 == 0:
            self.portals.ambient()
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def reset_state(self):
        super().reset_state()
        self.portals.clear()
        self.portal_cd = [0, 0]
        self.lifts = self.MAX_LIFTS

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()
        self.portals.clear()
        if self.portals in portal_sets:
            portal_sets.remove(self.portals)

    # ---------------- HUD ----------------

    def make_hud(self, x, y):  # two boxes: portal 1 (blue) and portal 2 (orange)
        total = 2 * self.SEG_W + self.SEG_GAP
        left = x - total / 2 + self.SEG_W / 2
        self.segs = [
            Box(
                self.SEG_W,
                10,
                PORTAL_COLOURS[i],
                left + i * (self.SEG_W + self.SEG_GAP),
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(2)
        ]
        self.label = Text(
            "PORTALS", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2
        )
        self.hud_sprites = self.segs + [self.label]

    def update_hud(self):
        for i, seg in enumerate(self.segs):
            if self.portals.slots[i] is not None:  # solid: this portal is out
                seg.colour, seg.alpha = PORTAL_COLOURS[i], 255
            elif self.portal_cd[i] > 0:  # grey: just retrieved, recharging
                seg.colour, seg.alpha = (120, 120, 120), 160
            elif self.deny_timer > 0:
                seg.colour, seg.alpha = (230, 60, 60), 255
            else:  # faded: ready to place
                seg.colour, seg.alpha = PORTAL_COLOURS[i], 40

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")

        if heavy:
            if down:
                self.portal_two()
            elif up:
                self.tentacle_lift()
            elif side:
                self.tentacle_ball()
            else:
                self.portal_one()
        else:
            if down:
                self.sky_tentacle()
            elif up:
                self.big_swipe()
            elif side:
                self.tentacle_barrage()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise a tentacle out of the floor
                if not self.try_riposte(targets):
                    self.floor_tentacle()

    # ---------------- HEAVY ----------------

    def _portal_move(self, index):
        if self.portals.slots[index] is None and self.portal_cd[index] > 0:
            self.deny_timer = 20  # still recharging
            return

        def fire(owner):
            owner.toggle_portal(index)

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=6,
                active=0,
                recovery=8,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def portal_one(
        self,
    ):  # neutral + heavy: place portal 1, or retrieve it if it's already out
        self._portal_move(0)

    def portal_two(
        self,
    ):  # down + heavy: place portal 2, or retrieve it if it's already out
        self._portal_move(1)

    def tentacle_lift(
        self,
    ):  # up + heavy: a tentacle under him shoves him upward (once per floor touch)
        if self.lifts > 0:
            self.start_attack(TentacleLift(self))

    def tentacle_ball(
        self,
    ):  # side + heavy: throw a ball that sprouts four tentacles shortly after
        def fire(owner):
            owner.effects.append(
                TentacleBall(
                    owner, owner.x + 20 * owner.facing, owner.y - 4, owner.facing
                )
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=12,
                active=0,
                recovery=16,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    # ---------------- LIGHT ----------------

    def big_swipe(
        self,
    ):  # up + light: a big box a little in front of and above him, launches upward
        self.start_attack(
            Attack(
                self,
                width=90,
                height=110,
                offset=(25, -55),
                startup=8,
                active=5,
                recovery=12,
                damage=7,
                knockbackx=4,
                knockbacky=13,
                angle=90,
                stun=14,
            )
        )

    def tentacle_barrage(
        self,
    ):  # side + light: three tentacles lash out sideways after a long startup
        self.start_attack(TentacleBarrage(self))

    def floor_tentacle(
        self,
    ):  # neutral + light: a tentacle bursts out of the floor just ahead, spikes upward
        self.start_attack(SpikeTentacle(self, up=True))

    def sky_tentacle(
        self,
    ):  # down + light: a tentacle from thin air above and ahead, spikes downward
        self.start_attack(SpikeTentacle(self, up=False))
