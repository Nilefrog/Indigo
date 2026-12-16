import math

import indigo.game.game as _game
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Particles


class SeekingProjectile(Projectile):
    """A projectile that gently steers towards a stored target."""

    def __init__(self, *args, target=None, **kwargs):
        self.target = target
        super().__init__(*args, **kwargs)

    def update(self, targets, tilemap):
        if self.target in targets:
            dx = self.target.x - self.x
            dy = self.target.y - self.y
            desired = math.degrees(math.atan2(-dy, abs(dx) or 0.001))
            self.angle = max(-55, min(55, desired))
            if dx < 0:
                self.facing = -1
        super().update(targets, tilemap)


class Grab(Move):
    """Close-range grab. The victim is held until Alphonse jumps or throws early."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "grab", 10
        self.target = None
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 48, 54, (28, 0), 2, 2, 2, 20, 8)
        )
        self.hitbox.on_hit = self._grabbed
        self.hitbox.set_active(True)

    def _grabbed(self, target):
        self.target = target
        target.actionableTimer = 10**6
        target.x_velocity = target.y_velocity = 0
        self.state = "hold"
        self.timer = 10**6

    def cancel(self):
        if self.target is not None:
            self.target.actionableTimer = 0
            self.target.NoGravTimer = 0
            self.target = None
        super().cancel()

    def _release(self, direction=None):
        if self.target is not None:
            t = self.target
            t.actionableTimer = 18
            t.x_velocity = (direction if direction is not None else self.facing) * 13
            t.y_velocity = -5
            t.NoGravTimer = 2
            self.target = None
        self.end(recovery=12)

    def update(self, targets):
        o = self.owner
        if self.state == "grab":
            self.timer -= 1
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            if self.timer <= 0:
                self.hitbox.set_active(False)
                self.end(recovery=8)
        elif self.state == "hold":
            if self.target not in targets:
                self.end(recovery=8)
                return
            self.target.x = o.x + 32 * self.facing
            self.target.y = o.y
            self.target.x_velocity = self.target.y_velocity = 0
            self.target.NoGravTimer = 2
            if o.pressed("light") or o.pressed("heavy"):
                direction = -1 if o.held("left") else 1 if o.held("right") else self.facing
                self._release(direction)
            elif o.coyote_time != COYOTE_TIME:
                self._release()


class Headshot(Move):
    """Three downward shots, spaced out so they fire one after another."""

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0

    def update(self, targets):
        self.frame += 1
        if self.frame in (2, 7, 12):
            fire = self.owner._fire_next if self.frame == 2 else self.owner._fire
            fire(
                damage=4, kbx=5, kby=15, angle=-82, travel_angle=-90,
                speed=13, width=13, height=13, lifetime=35
            )
        if self.frame >= 17:
            self.end(recovery=8)


class ParryStrike(Move):
    """A committed dash: it punishes an opponent already parrying, but is parried otherwise."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 16
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 70, 54, (38, 0), 24, 18, 9, 20, 32)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 17 * self.facing
        owner.y_velocity = 0
        owner.NoGravTimer = 8

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        o.x_velocity = 17 * self.facing
        o.y_velocity = 0
        self.hitbox.place(o.x, o.y, self.facing)
        if self.hitbox.active:
            for target in targets:
                if target in self.hitbox.already_hit:
                    continue
                if target._hitbox_rect().colliderect(self.hitbox.zone._rect()):
                    self.hitbox.already_hit.add(target)
                    if target.parrying:
                        # A parrying opponent is the intended target: bypass the normal
                        # projectile/melee parry response and reward the read.
                        target.parrying = False
                        target.parryTimer = 0
                        self.hitbox.hit(target, self.facing)
                    else:
                        o.on_parried(target)
                        target.on_parry_success()
                        self.end()
                        return
                    self.end(recovery=14)
                    return
        if self.timer <= 0:
            self.end(recovery=10)


class Kick(Move):
    """Dash forward; hitting a fighter or a wall rebounds Alphonse backwards and up."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 18
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 76, 52, (48, 0), 8, 15, 4, 10, 16)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 14 * self.facing
        owner.y_velocity = 0
        owner.NoGravTimer = 6

    def _rebound(self):
        self.owner.x_velocity = -12 * self.facing
        self.owner.y_velocity = -10
        self.owner.NoGravTimer = 5
        self.end(recovery=14)

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        self.hitbox.place(o.x, o.y, self.facing)
        if self.hitbox.check(targets, self.facing):
            self._rebound()
            return
        if self.cancelled:
            return
        level = _game.level
        if level is not None and level.is_solid(o.x + 28 * self.facing, o.y):
            self._rebound()
            return
        o.x_velocity = 14 * self.facing
        if self.timer <= 0:
            self.end(recovery=10)


class Alphonse(Player):
    title = "Alphonse"
    blurb = "A relentless gunfighter. Every shot counts."
    sprite_name = "player"
    preview = "player"

    def __init__(
        self, currentLevel, name, x=None, y=None, size=100, spawnIcon="p",
        controls=None, pad=None, pad_controls=None, slot=None,
    ):
        super().__init__(
            currentLevel, name, x, y, size, spawnIcon, controls, pad, pad_controls, slot
        )
        self.overtime_hits = 0
        self.seeking_ready = False
        self.tracked_target = None

    def reset_state(self):
        super().reset_state()
        self.overtime_hits = 0
        self.seeking_ready = False
        self.tracked_target = None

    def on_dealt_hit(self, damage, target):
        self.overtime_hits += 1
        self.tracked_target = target
        if self.overtime_hits >= 3:
            self.seeking_ready = True

    def _fire(self, target=None, damage=4, kbx=7, kby=3, angle=0, travel_angle=None,
              speed=15, width=14, height=14, lifetime=55, gravity=0, on_hit=None,
              mode="angle"):
        hb = Hitbox(self, width, height, (0, 0), damage, kbx, kby, angle, 9, mode=mode)
        hb.on_hit = on_hit
        cls = SeekingProjectile if target is not None else Projectile
        kwargs = {"target": target} if target is not None else {}
        cls(
            self.x + 24 * self.facing, self.y - 2, self.facing,
            speed=speed, lifetime=lifetime, hitbox=hb,
            angle=angle if travel_angle is None else travel_angle,
            gravity=gravity, **kwargs
        )

    def _fire_next(self, **kwargs):
        target = self.tracked_target if self.seeking_ready else None
        if self.seeking_ready:
            self.seeking_ready = False
            self.overtime_hits = 0
        self._fire(target=target, **kwargs)

    def attackChecks(self, targets=()):
        if not self.actionable:
            return
        light, heavy = self.pressed("light"), self.pressed("heavy")
        if not (light or heavy):
            return
        grounded = self.coyote_time == COYOTE_TIME
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")

        if light:
            if down:
                if grounded:
                    self.start_attack(Grab(self))
                else:
                    self.headshot()
            elif up:
                self.revolver()
            elif side:
                self.knife_slash()
            else:
                self.pistol()
        else:
            if down:
                self.start_attack(ParryStrike(self))
            elif up:
                self.rocket_launcher()
            elif side:
                self.kick()
            else:
                self.shotgun()

    # LIGHT

    def pistol(self):
        def fire(owner):
            def airborne_bonus(target):
                if target.coyote_time != COYOTE_TIME:
                    target.x_velocity *= 1.5
                    target.y_velocity *= 1.5
            self._fire_next(damage=4, kbx=7, kby=3, speed=17, width=12, height=12, on_hit=airborne_bonus)
        self.start_attack(Attack(self, 1, 1, (0, 0), 5, 0, 10, 0, 0, 0, 0, 0, on_fire=fire))

    def revolver(self):
        def fire(owner):
            self._fire_next(damage=8, kbx=8, kby=18, angle=90, travel_angle=0, speed=8, width=18, height=18, lifetime=70)
        self.start_attack(Attack(self, 1, 1, (0, 0), 12, 0, 16, 0, 0, 0, 0, 0, on_fire=fire))

    def headshot(self):
        self.start_attack(Headshot(self))

    def knife_slash(self):
        self.start_attack(Attack(self, 62, 38, (38, 0), 3, 4, 8, 5, 12, 5, 12, 10))

    # HEAVY

    def shotgun(self):
        def recoil(owner):
            owner.x_velocity = -9 * self.facing
            owner.y_velocity = -1
        self.start_attack(Attack(
            self, 250, 45, (125, 0), 7, 4, 18, 9, 15, 2, 0, 14,
            on_fire=recoil
        ))

    def rocket_launcher(self):
        def launch(owner):
            owner.x_velocity = -3 * self.facing
            owner.y_velocity = -15
            owner.NoGravTimer = 8
            self._fire_next(
                damage=10, kbx=10, kby=12, angle=-90, travel_angle=-90,
                speed=5, width=48, height=48, lifetime=80, gravity=0.35,
                mode="radial"
            )
            Particles.burst(owner.x, owner.y, count=12, colour=(255, 150, 50),
                            speed=(3, 7), life=(10, 20), gravity=0.1)
        self.start_attack(Attack(self, 1, 1, (0, 0), 5, 0, 18, 0, 0, 0, 0, 0, on_fire=launch))

    def kick(self):
        self.start_attack(Kick(self))

