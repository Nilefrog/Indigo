import math

import indigo.game.game as _game
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.characters.bombhead import Blast
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, RIPOSTE_RANGE_X, RIPOSTE_RANGE_Y, Player
from indigo.GameSnake import Box, Particles, Screen, Stage, Text


class GodhunterSpike:
    """A thrown spike that can hit while travelling, then erupts upward on landing."""

    def __init__(self, owner, x, y, vx, vy):
        self.owner, self.x, self.y = owner, x, y
        self.vx, self.vy = vx, vy
        self.age = 0
        self.erupting = False
        self.hitbox = Hitbox(
            owner, 24, 24, (0, 0), damage=4, kbx=7, kby=6, angle=18, stun=12
        )
        self.hitbox.set_active(True)
        self.done = False

    def update(self, targets, tilemap):
        if self.done:
            return
        if not self.erupting:
            old_y = self.y
            self.x += self.vx
            self.y += self.vy
            self.vy += 0.48
            self.age += 1
            self.hitbox.place(self.x, self.y, self.owner.facing)
            if self.hitbox.check(targets, self.owner.facing):
                self.delete()
                if self in projectiles:
                    projectiles.remove(self)
                return
            if tilemap.is_solid(self.x, self.y + 8) and self.vy > 0:
                self.y = old_y
                self.erupting = True
                self.age = 0
                # Re-use the projectile hitbox for the upward eruption.
                self.hitbox.zone.width = 18
                self.hitbox.zone.height = 58
                self.hitbox.offset = (0, -29)
                self.hitbox.already_hit.clear()
                self.hitbox.set_active(True)
                Particles.burst(
                    self.x,
                    self.y - 8,
                    count=14,
                    colour=(190, 205, 225),
                    speed=(2, 6),
                    life=(12, 24),
                    size=(2, 5),
                    gravity=0.12,
                    drag=0.94,
                )
        else:
            self.hitbox.place(self.x, self.y, self.owner.facing)
            self.hitbox.check(targets, self.owner.facing)
            self.age += 1
            if self.age >= 10:
                self.delete()
                if self in projectiles:
                    projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()
        self.done = True



class GodhunterExplosive:
    """A small dropped charge that bursts on contact with a fighter or the floor."""

    def __init__(self, owner, x, y, vx, vy):
        self.owner = owner
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.timer = 90
        self.done = False
        self.box = Box(
            10, 10, (70, 70, 75), x, y,
            border=2, border_colour=(220, 220, 225), radius=3, fixed=False
        )

    def update(self, targets):
        if self.done:
            return
        old_x, old_y = self.x, self.y
        self.x += self.vx
        self.y += self.vy
        self.vy = min(self.vy + 0.35, 8)
        self.box.go_to(self.x, self.y)
        rect = self.box._hitbox_rect()
        touched_enemy = any(
            target._hitbox_rect().colliderect(rect) for target in targets
        )
        level = _game.level
        touched_floor = level is not None and (
            level.is_solid(self.x, self.y + 5)
            or level.is_solid(self.x, self.y)
        )
        self.timer -= 1
        if touched_enemy or touched_floor or self.timer <= 0:
            self.owner.effects.append(
                Blast(self.owner, self.x, self.y, 44, damage=3, kbx=3, kby=4, stun=8, life=3)
            )
            Particles.burst(
                self.x, self.y, count=8,
                colour=[(185, 185, 195), (90, 90, 100)],
                speed=(1, 3), life=(8, 16), size=(2, 4), gravity=0.08
            )
            self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        self.box.delete()


class GodhunterTeleportDive(Move):
    """Teleport to the top of the view, steer briefly, then dive. A hit rebounds into a second spike."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "steer", 38
        self.steer_age = 0
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner, 64, 92, (0, 35), damage=10, kbx=10, kby=17, angle=-88, stun=20
            )
        )
        # Keep the player's current horizontal position; move them to the top of the view.
        owner.y = Stage.camera.y - Screen.height / 2 + 48
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 40

    def update(self, targets):
        o = self.owner
        if self.state == "steer":
            o.NoGravTimer = 2
            o.y_velocity = 0
            o.x_velocity = -10 if o.held("left") else 10 if o.held("right") else 0
            self.steer_age += 1
            if self.steer_age > 1 and o.pressed("heavy"):
                self.timer = 0
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "dive", 90
                o.NoGravTimer = 0
                o.x_velocity = 0
                o.y_velocity = 18
                self.hitbox.set_active(True)
        elif self.state == "dive":
            self.hitbox.place(o.x, o.y, 1)
            if self.hitbox.check(targets, 1):
                if self.cancelled:
                    return
                self.hitbox.set_active(False)
                # A successful hit ends the dive. The rebound is the finish, not
                # the start of another downward slam.
                o.y_velocity = -15
                o.NoGravTimer = 0
                self.end(recovery=18)
                return
            else:
                self.timer -= 1
                if o.coyote_time == COYOTE_TIME or self.timer <= 0:
                    self.hitbox.set_active(False)
                    self.end(recovery=12)


class GodhunterSideCharge(Move):
    """Fast horizontal charge. Holding Heavy extends its travel."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 0
        self.distance = 0
        self.dragged_targets = set()
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 78, 42, (38, 0), damage=9, kbx=17, kby=6, angle=12, stun=18)
        )
        self.hitbox.on_hit = lambda target: self.dragged_targets.add(target)
        self.hitbox.set_active(True)
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        if self.timer < 18 or (o.held("heavy") and self.timer < 48):
            o.x_velocity = 19 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            for target in tuple(self.dragged_targets):
                if target not in targets:
                    self.dragged_targets.discard(target)
                    continue
                target.x = o.x + 42 * self.facing
                target.y = o.y
                target.x_velocity = o.x_velocity
                target.y_velocity = 0
                target.NoGravTimer = 2
            self.distance += 1
            self.timer += 1
        else:
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 0
            for target in self.dragged_targets:
                target.x_velocity = 12 * self.facing
                target.y_velocity = -2
                target.NoGravTimer = 0
            self.hitbox.set_active(False)
            self.end(recovery=10)


class GodhunterDownHeavy(Move):
    """A flat sliding strike. Air activation also drops three small contact explosives."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 20
        self.airborne = owner.coyote_time != COYOTE_TIME
        self.hit_enabled = not self.airborne or not owner.used_down_heavy
        if self.airborne and self.hit_enabled:
            owner.used_down_heavy = True
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 94, 40, (43, 0), damage=8, kbx=16, kby=3, angle=0, stun=16)
        )
        self.hitbox.set_active(self.hit_enabled)
        if self.airborne:
            for offset, vx in ((-12, -3), (0, 0), (12, 3)):
                owner.effects.append(
                    GodhunterExplosive(owner, owner.x + offset, owner.y + 13, vx, 1)
                )
        owner.x_velocity = 18 * self.facing
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        o.x_velocity = 18 * self.facing
        o.y_velocity = 0
        o.NoGravTimer = 2
        if self.hit_enabled:
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
        self.timer -= 1
        if self.timer <= 0:
            self.hitbox.set_active(False)
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=12)


class GodhunterAerialDownHeavy(Move):
    """A downward dash that bounces Godhunter upward when it catches an opponent."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 24
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner, 54, 74, (0, 34), damage=10, kbx=14, kby=13, angle=-42, stun=20
            )
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 0
        owner.y_velocity = 19
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        o.y_velocity = 19
        o.NoGravTimer = 2
        self.hitbox.place(o.x, o.y, self.facing)
        if self.hitbox.check(targets, self.facing):
            if self.cancelled:
                return
            o.y_velocity = -17
            o.x_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=8)
            return
        self.timer -= 1
        if o.coyote_time == COYOTE_TIME or self.timer <= 0:
            self.hitbox.set_active(False)
            o.NoGravTimer = 0
            self.end(recovery=10)


class GodhunterExecuteRiposte(Move):
    """A special riposte that executes opponents above 100% and creates a screen-height column."""

    def __init__(self, owner, victim):
        super().__init__(owner)
        self.timer = 3
        self.victim = victim
        self.execute = victim.health > 100
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 90, 70, (35, 0), damage=35, kbx=3, kby=3, angle=45, stun=30)
        )
        self.hitbox.set_active(True)
        self.hitbox.on_hit = self._on_riposte_hit

    def _on_riposte_hit(self, target):
        if self.execute and target is self.victim:
            target.force_ko = True
            column = Hitbox(
                self.owner,
                72,
                Screen.height * 2,
                (0, 0),
                damage=24,
                kbx=10,
                kby=14,
                angle=90,
                stun=24,
            )
            column.set_active(True)
            column.place(target.x, target.y, 1)
            column.check(
                [p for p in _game.players if p is not self.owner and p is not target], 1
            )
            column.delete()

    def update(self, targets):
        self.timer -= 1
        self.hitbox.place(self.owner.x, self.owner.y, self.facing)
        self.hitbox.check(targets, self.facing)
        if self.cancelled:
            return
        if self.timer <= 0:
            self.end(recovery=35)


class Godhunter(Player):
    title = "Godhunter"
    blurb = "A fragile executioner with a deadly riposte and a broad arsenal of spikes."

    MAX_HITS = 10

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
        self.hits_taken = 0
        self.used_up_special = False
        self.used_side_special = False
        self.used_down_heavy = False
        self.effects = []
        self.hits_left_hud = None

    def make_hud(self, x, y):
        super().make_hud(x, y)
        self.hits_left_hud = Text(
            f"HITS LEFT  {self.MAX_HITS}", x, y - 18, 20, "white", outline=2
        )
        self.hud_sprites.append(self.hits_left_hud)

    def update_hud(self):
        if self.hits_left_hud is not None:
            remaining = max(0, self.MAX_HITS - self.hits_taken)
            self.hits_left_hud.text = f"HITS LEFT  {remaining}/{self.MAX_HITS}"

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        landed = self.coyote_time == COYOTE_TIME and not was_grounded
        if landed:
            self.used_up_special = False
            self.used_side_special = False
            self.used_down_heavy = False

    def on_hit(self):
        super().on_hit()
        self.hits_taken += 1
        if self.hits_taken >= self.MAX_HITS:
            self.force_ko = True

    def reset_state(self):
        self.clear_effects()
        super().reset_state()
        self.hits_taken = 0
        self.used_up_special = False
        self.used_side_special = False
        self.used_down_heavy = False

    def should_die(self):
        return self.hits_taken >= self.MAX_HITS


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

    def try_riposte(self, targets):
        near = [
            t
            for t in targets
            if t.parried_timer > 0
            and abs(t.x - self.x) <= RIPOSTE_RANGE_X
            and abs(t.y - self.y) <= RIPOSTE_RANGE_Y
        ]
        if not near:
            return False
        victim = min(near, key=lambda t: abs(t.x - self.x))
        self.facing = 1 if victim.x >= self.x else -1
        self.start_attack(GodhunterExecuteRiposte(self, victim))
        return True

    def attackChecks(self, targets=()):
        if not self.actionable:
            return
        heavy, light = self.pressed("heavy"), self.pressed("light")
        if not (heavy or light):
            return
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")
        grounded = self.coyote_time == COYOTE_TIME

        if light:
            if down:
                if grounded:
                    self.pull_shot()
                else:
                    self.dive_slash()
            elif up:
                self.up_slash()
            elif side:
                self.side_slash()
            elif not self.try_riposte(targets):
                self.spike_burst()
        else:
            if down:
                if grounded:
                    self.rising_cross()
                else:
                    self.aerial_dive()
            elif up:
                self.teleport_dive()
            elif side:
                self.side_charge()
            else:
                self.heavy_bolt()

    # ---------------- LIGHT ----------------

    def up_slash(self):
        self.start_attack(Attack(self, 52, 86, (8, -42), 4, 5, 9, 6, 8, 15, 90, 12))

    def side_slash(self):
        self.start_attack(Attack(self, 68, 38, (34, 0), 3, 4, 8, 5, 16, 8, 20, 10))

    def spike_burst(self):
        def fire(owner):
            for fan in (-32, -16, 0, 16, 32):
                angle = math.radians(fan)
                spike = GodhunterSpike(
                    owner,
                    owner.x + 14 * owner.facing,
                    owner.y - 2,
                    8 * math.cos(angle) * owner.facing,
                    -8 * math.sin(angle) - 2.5,
                )
                projectiles.append(spike)

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 6, 0, 16, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def pull_shot(self):
        """Grounded down-light: fire a short projectile that teleports Godhunter on fighter contact."""
        def fire(owner):
            def teleport(target):
                old_x, old_y = owner.x, owner.y
                owner.x = target.x - 34 * owner.facing
                owner.y = target.y
                if _game.level is not None and _game.level.touching(owner):
                    owner.x = target.x + 34 * owner.facing
                    if _game.level.touching(owner):
                        owner.x, owner.y = old_x, old_y
                        return
                owner.x_velocity = owner.y_velocity = 0
                owner.NoGravTimer = 3

            hb = Hitbox(owner, 22, 22, (0, 0), damage=4, kbx=7, kby=6, angle=0, stun=12)
            hb.on_hit = teleport
            Projectile(
                owner.x + 18 * owner.facing,
                owner.y,
                owner.facing,
                speed=13,
                lifetime=55,
                hitbox=hb,
                angle=0,
                gravity=0.02,
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 5, 0, 14, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def dive_slash(self):
        """Aerial down-light: a straightforward downward pogo strike."""
        def bounce(owner):
            owner.x_velocity = 0
            owner.y_velocity = -14
            owner.NoGravTimer = 0

        self.start_attack(
            Attack(
                self,
                width=54,
                height=42,
                offset=(0, 27),
                startup=2,
                active=5,
                recovery=8,
                damage=6,
                knockbackx=2,
                knockbacky=24,
                angle=-90,
                stun=14,
                on_connect=bounce,
            )
        )

    # ---------------- HEAVY ----------------

    def heavy_bolt(self):
        def fire(owner):
            hb = Hitbox(
                owner, 30, 30, (0, 0), damage=14, kbx=14, kby=10, angle=14, stun=26
            )
            Projectile(
                owner.x + 20 * owner.facing,
                owner.y,
                owner.facing,
                speed=20,
                lifetime=65,
                hitbox=hb,
                angle=0,
                gravity=0.55,
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 10, 0, 20, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def teleport_dive(self):
        if self.used_up_special:
            return
        self.used_up_special = True
        self.start_attack(GodhunterTeleportDive(self))

    def side_charge(self):
        if self.used_side_special:
            return
        self.used_side_special = True
        self.start_attack(GodhunterSideCharge(self))

    def rising_cross(self):
        self.start_attack(GodhunterDownHeavy(self))

    def aerial_dive(self):
        self.start_attack(GodhunterDownHeavy(self))
