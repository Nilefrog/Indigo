import math

from indigo.GameSnake import Particles, Stage, Screen, Text
import indigo.game.game as _game
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.attack import Attack
from indigo.game.player import Player, COYOTE_TIME, RIPOSTE_RANGE_X, RIPOSTE_RANGE_Y
from indigo.game.combat.projectile import Projectile, projectiles


class GodhunterSpike:
    """A thrown spike that can hit while travelling, then erupts upward on landing."""

    def __init__(self, owner, x, y, vx, vy):
        self.owner, self.x, self.y = owner, x, y
        self.vx, self.vy = vx, vy
        self.age = 0
        self.erupting = False
        self.hitbox = Hitbox(
            owner, 24, 24, (0, 0), damage=4, kbx=5, kby=4, angle=18, stun=12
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
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 78, 42, (38, 0), damage=9, kbx=17, kby=6, angle=12, stun=18)
        )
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
            self.distance += 1
            self.timer += 1
        else:
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 0
            self.hitbox.set_active(False)
            self.end(recovery=10)


class GodhunterDownHeavy(Move):
    """Rise, then make a wide horizontal strike on the way down."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "windup", 6
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 116, 48, (0, 20), damage=11, kbx=15, kby=8, angle=8, stun=20)
        )
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        if self.state == "windup":
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "rise", 12
                o.y_velocity = -15
                o.NoGravTimer = 2
        elif self.state == "rise":
            o.y_velocity = -15
            o.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "fall", 50
                o.y_velocity = 13
                o.NoGravTimer = 0
                self.hitbox.set_active(True)
        else:
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if o.coyote_time == COYOTE_TIME or self.timer <= 0:
                self.hitbox.set_active(False)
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

    def on_hit(self):
        super().on_hit()
        self.hits_taken += 1
        if self.hits_taken >= self.MAX_HITS:
            self.force_ko = True

    def reset_state(self):
        super().reset_state()
        self.hits_taken = 0
        self.used_up_special = False
        self.used_side_special = False

    def should_die(self):
        return self.hits_taken >= self.MAX_HITS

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
                if not self.used_up_special:
                    self.used_up_special = True
                    self.teleport_dive()
            elif side:
                if not self.used_side_special:
                    self.used_side_special = True
                    self.side_charge()
            else:
                self.heavy_bolt()

    # ---------------- LIGHT ----------------

    def up_slash(self):
        self.start_attack(Attack(self, 52, 86, (8, -42), 4, 5, 9, 6, 6, 12, 90, 12))

    def side_slash(self):
        self.start_attack(Attack(self, 68, 38, (34, 0), 3, 4, 8, 5, 10, 6, 20, 10))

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
        def fire(owner):
            hb = Hitbox(owner, 22, 22, (0, 0), damage=4, kbx=4, kby=4, angle=0, stun=14)

            def pull(target):
                dx, dy = owner.x - target.x, owner.y - target.y
                dist = math.hypot(dx, dy) or 1
                target.x_velocity = dx / dist * 12
                target.y_velocity = dy / dist * 12

            hb.on_hit = pull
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
        def bounce(owner):
            owner.y_velocity = -13
            owner.NoGravTimer = 0
            for fan in (-24, -8, 8, 24):
                hb = Hitbox(
                    owner, 14, 14, (0, 0), damage=3, kbx=3, kby=7, angle=88, stun=10
                )
                Projectile(
                    owner.x,
                    owner.y + 8,
                    owner.facing,
                    speed=5,
                    lifetime=24,
                    hitbox=hb,
                    angle=fan,
                    gravity=0.16,
                )

        self.start_attack(
            Attack(
                self, 58, 48, (0, 28), 3, 8, 10, 6, 7, 12, -82, 12, on_connect=bounce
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
        self.start_attack(GodhunterTeleportDive(self))

    def side_charge(self):
        self.start_attack(GodhunterSideCharge(self))

    def rising_cross(self):
        self.start_attack(GodhunterDownHeavy(self))

    def aerial_dive(self):
        self.start_attack(GodhunterAerialDownHeavy(self))
