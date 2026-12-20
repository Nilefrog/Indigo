import math

import indigo.game.game as _game
from indigo import MatchSystem as ms
from indigo.characters.bombhead import Blast
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Text, Zone


class AlphonseRocket:
    """A downward rocket that accelerates briefly, then explodes on impact."""

    def __init__(self, owner, x, y):
        self.home = self.owner = owner
        self.x, self.y = x, y
        self.age = 0
        self.speed = 5
        self.parried = False
        self.done = False
        self.width, self.height = 15, 46
        self.box = Box(
            self.width, self.height, (245, 145, 45), x, y,
            border=2, border_colour=(65, 35, 20), radius=3, fixed=False
        )
        self.zone = Zone(x, y, self.width, self.height)

    def update(self, targets):
        if self.done:
            return
        self.age += 1
        if self.age > 8 and not self.parried:
            self.speed = min(14, self.speed + 1.5)
        self.y += self.speed
        self.box.go_to(self.x, self.y)
        self.zone.x, self.zone.y = self.x, self.y

        # Detonate on the floor or on a solid surface.
        level = _game.level
        if level is not None and (
            level.is_solid(self.x, self.y + self.height / 2)
            or level.is_solid(self.x, self.y)
        ):
            self.detonate()
            return

        for target in [p for p in _game.players if p is not self.owner]:
            if not target.touching_zone(self.zone):
                continue
            if target.parrying:
                self.owner = target
                self.speed = -max(6, self.speed)
                self.parried = True
                target.on_parry_success()
                return
            self.detonate()
            return

    def detonate(self):
        if self.done:
            return
        self.home.effects.append(
            Blast(
                self.owner, self.x, self.y, 112,
                damage=10, kbx=2, kby=3, stun=18
            )
        )
        Particles.burst(
            self.x, self.y, count=18,
            colour=[(255, 220, 90), (255, 135, 35), (150, 150, 150)],
            speed=(2, 6), life=(10, 22), size=(2, 5),
            gravity=0.08, drag=0.96
        )
        self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        self.box.delete()
        self.zone.delete()



class AlphonseBleed:
    """A light bleed effect applied by Alphonse's knife slash."""

    INTERVAL = 20
    TICKS = 3

    def __init__(self, owner, target):
        self.owner, self.target = owner, target
        self.timer = self.INTERVAL
        self.ticks_left = self.TICKS
        self.done = False

    def update(self, targets):
        if self.done:
            return
        if self.target not in targets:
            self.delete()
            return
        self.timer -= 1
        if self.timer > 0:
            return
        stats = getattr(self.target, "stats", None)
        if stats is None or getattr(stats, "invuln", 0) <= 0:
            self.target.health += 1
            ms.record_hit(self.owner, self.target, 1)
            from indigo.game.training import training_on_hit
            training_on_hit(self.owner, self.target, 1)
        self.ticks_left -= 1
        if self.ticks_left <= 0:
            self.delete()
        else:
            self.timer = self.INTERVAL

    def delete(self):
        self.done = True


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
            # Preserve steep upward shots (especially the Revolver) while allowing
            # the projectile to curve towards targets above or below it.
            self.angle = max(-55, min(90, desired))
            if dx < 0:
                self.facing = -1
            elif dx > 0:
                self.facing = 1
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
            dx, dy = direction if direction is not None else (self.facing, -0.4)
            t.actionableTimer = 18
            t.x_velocity = dx * 21
            t.y_velocity = dy * 21
            t.NoGravTimer = 2 if dy < 0 else 0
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
                if o.held("up"):
                    direction = (0, -1)
                elif o.held("down"):
                    direction = (0, 0.7)
                elif o.held("left"):
                    direction = (-1, -0.35)
                elif o.held("right"):
                    direction = (1, -0.35)
                else:
                    direction = (self.facing, -0.4)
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
                damage=4, kbx=5, kby=32, angle=-90, travel_angle=-90,
                speed=22, width=13, height=13, lifetime=35,
                spawn_offset=(-24, 25)
            )
        if self.frame >= 17:
            self.end(recovery=8)


class ParryStrike(Move):
    """A committed dash: it punishes an opponent already parrying, but is parried otherwise."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 12
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 70, 54, (38, 0), 24, 18, 9, 20, 32)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 17 * self.facing
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        o.x_velocity = 17 * self.facing
        o.y_velocity = 0
        o.NoGravTimer = 2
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
                        if o.motivation >= 100:
                            self.hitbox.kbx = 34
                            self.hitbox.kby = 22
                            o.motivation = 0
                        target.parrying = False
                        target.parryTimer = 0
                        self.hitbox.hit(target, self.facing)
                    else:
                        Particles.burst(
                            o.x, o.y, count=28,
                            colour=[(80, 255, 100), (25, 190, 65), (190, 255, 190)],
                            speed=(2, 7), life=(10, 22), size=(2, 5),
                            gravity=0.05
                        )
                        o.on_parried(target)
                        target.on_parry_success()
                        o.x_velocity = o.y_velocity = 0
                        o.NoGravTimer = 2
                        self.end()
                        return
                    o.x_velocity = o.y_velocity = 0
                    o.NoGravTimer = 2
                    self.end(recovery=14)
                    return
        if self.timer <= 0:
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            self.end(recovery=10)


class Kick(Move):
    """Dash forward; hitting a fighter or a wall rebounds Alphonse backwards and up."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 18
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 76, 52, (48, 0), 8, 6, 3, 10, 16)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 2 * self.facing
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
        self.max_speed = 9
        self.walk_acceleration = 4
        self.air_acceleration = 0.7
        self.rocket_ready = True
        self.was_grounded = False
        self.effects = []
        self.motivation = 0
        self.power = 1.0
        self.knockback_power = 1.0

    def reset_state(self):
        self.clear_effects()
        super().reset_state()
        self.rocket_ready = True
        self.was_grounded = False
        self.motivation = 0
        self.power = 1.0
        self.knockback_power = 1.0
        self.max_speed = 9

    def on_dealt_hit(self, damage, target):
        self.motivation = min(100, self.motivation + damage * 2)

    def handle_movement(self, currentLevel):
        motivated = self.motivation >= 100
        self.power = 1.2 if motivated else 1.0
        self.knockback_power = 1.2 if motivated else 1.0
        super().handle_movement(currentLevel)
        grounded = self.coyote_time == COYOTE_TIME
        if grounded and not self.was_grounded:
            self.rocket_ready = True
        self.was_grounded = grounded

    def update_attack(self, targets):
        super().update_attack(targets)
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def clear_effects(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    def cleanup(self):
        self.clear_effects()

    def make_hud(self, x, y):
        colour = PLAYER_COLOURS[self.slot]
        self.passive_pips = []
        for i in range(10):
            self.passive_pips.append(
                Box(
                    8, 12, (105, 105, 105), x - 45 + i * 10, y,
                    border=1, border_colour="black", radius=2
                )
            )
        self.passive_label = Text("MOTIVATION", x, y - 19, 15, colour, outline=2)
        self.hud_sprites = self.passive_pips + [self.passive_label]

    def update_hud(self):
        colour = PLAYER_COLOURS[self.slot]
        filled = int(self.motivation // 10)
        for i, pip in enumerate(self.passive_pips):
            pip.colour = colour if i < filled else (105, 105, 105)
            pip.alpha = 255 if i < filled else 100
        self.passive_label.text = "MAX MOTIVATION" if self.motivation >= 100 else "MOTIVATION"

    def _fire(self, target=None, damage=4, kbx=7, kby=3, angle=0, travel_angle=None,
              speed=15, width=14, height=14, lifetime=55, gravity=0, on_hit=None,
              mode="angle", spawn_offset=(0, 0)):
        hb = Hitbox(self, width, height, (0, 0), damage, kbx, kby, angle, 9, mode=mode)
        hb.on_hit = on_hit
        cls = SeekingProjectile if target is not None else Projectile
        kwargs = {"target": target} if target is not None else {}
        cls(
            self.x + (24 + spawn_offset[0]) * self.facing,
            self.y - 2 + spawn_offset[1], self.facing,
            speed=speed, lifetime=lifetime, hitbox=hb,
            angle=angle if travel_angle is None else travel_angle,
            gravity=gravity, **kwargs
        )

    def _fire_next(self, **kwargs):
        self._fire(**kwargs)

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
                self.upward_slash()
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
                    target.actionableTimer += 14
            self._fire_next(damage=7, kbx=14, kby=5, speed=21, width=12, height=12, on_hit=airborne_bonus)
        self.start_attack(Attack(self, 1, 1, (0, 0), 5, 0, 10, 0, 0, 0, 0, 0, on_fire=fire))

    def upward_slash(self):
        self.start_attack(
            Attack(
                self,
                width=82,
                height=64,
                offset=(38, -28),
                startup=3,
                active=4,
                recovery=9,
                damage=5,
                knockbackx=9,
                knockbacky=16,
                angle=65,
                stun=11,
            )
        )

    def revolver(self):
        def fire(owner):
            self._fire_next(damage=8, kbx=8, kby=18, angle=90, travel_angle=90, speed=12, width=18, height=18, lifetime=70)
        self.start_attack(Attack(self, 1, 1, (0, 0), 12, 0, 16, 0, 0, 0, 0, 0, on_fire=fire))

    def headshot(self):
        self.start_attack(Headshot(self))

    def knife_slash(self):
        attack = Attack(self, 62, 38, (38, 0), 3, 4, 8, 5, 12, 5, 12, 10)
        attack.hitbox.on_hit = lambda target: self.effects.append(
            AlphonseBleed(self, target)
        )
        self.start_attack(attack)

    # HEAVY

    def shotgun(self):
        def recoil(owner):
            owner.x_velocity = -9 * self.facing
            owner.y_velocity = -1
        self.start_attack(Attack(
            self, 250, 45, (125, 0), 7, 4, 18, 11, 18, 2, 0, 14,
            on_fire=recoil
        ))

    def rocket_launcher(self):
        if not self.rocket_ready:
            return

        def launch(owner):
            owner.rocket_ready = False
            owner.x_velocity = -3 * self.facing
            owner.y_velocity = -15
            owner.NoGravTimer = 8
            owner.effects.append(
                AlphonseRocket(owner, owner.x, owner.y + 24)
            )
            Particles.burst(
                owner.x, owner.y + 16, count=12,
                colour=[(255, 190, 70), (255, 120, 35)],
                speed=(2, 6), life=(9, 18), size=(2, 4), gravity=0
            )
        self.start_attack(Attack(self, 1, 1, (0, 0), 5, 0, 12, 0, 0, 0, 0, 0, on_fire=launch))

    def kick(self):
        self.start_attack(Kick(self))

