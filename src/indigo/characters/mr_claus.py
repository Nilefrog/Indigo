import math

from indigo.Controls import PLAYER_COLOURS
from indigo.GameSnake import Stage, Screen, Particles, Zone, Box
from indigo.game.rng import sim_rng
import indigo.game.game as _game
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.attack import Attack
from indigo.game.player import Player, COYOTE_TIME
from indigo.game.combat.projectile import Projectile, projectiles


def claus_colour(owner):
    return PLAYER_COLOURS[owner.slot] if owner.slot is not None else (210, 230, 255)


class ClausSnowSpike:
    """Small snow spikes fall onto airborne foes and rise beneath grounded foes."""

    def __init__(self, owner, target, colour):
        self.owner, self.target, self.colour = owner, target, colour
        self.grounded = target.coyote_time == COYOTE_TIME
        self.x = target.x + sim_rng.randint(-18, 18)
        self.y = (
            target.y + 38 if self.grounded else Stage.camera.y - Screen.height / 2 - 24
        )
        self.timer = 90
        self.hitbox = Hitbox(
            owner,
            22,
            34,
            (0, 0),
            damage=3,
            kbx=4,
            kby=7,
            angle=90 if self.grounded else -90,
            stun=11,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.projectile = self

    def update(self, targets, tilemap):
        if self.grounded and self.target in _game.players:
            self.x = self.target.x
        self.y += -9 if self.grounded else 9
        self.hitbox.place(self.x, self.y, 1)
        if self.hitbox.check(targets, 1):
            Particles.burst(
                self.x,
                self.y,
                count=5,
                colour=self.colour,
                speed=(1, 4),
                life=(8, 15),
                size=(2, 4),
                gravity=0.1,
            )
            self.delete()
            if self in projectiles:
                projectiles.remove(self)
            return
        self.timer -= 1
        if self.timer <= 0:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def reflect(self, parrier):
        self.owner = parrier
        self.hitbox.owner = parrier
        self.target = None
        self.grounded = not self.grounded

    def delete(self):
        self.hitbox.delete()


class ClausSleighDrop:
    """A falling sleigh that bursts into a radial volley of snowballs."""

    def __init__(self, owner, x, colour):
        self.owner, self.x, self.colour = owner, x, colour
        self.y = Stage.camera.y - Screen.height / 2 - 30
        self.vy = 10
        self.hitbox = Hitbox(
            owner,
            34,
            24,
            (0, 0),
            damage=4,
            kbx=5,
            kby=8,
            angle=-75,
            stun=12,
            colour=colour,
        )
        self.hitbox.set_active(True)

    def explode(self, targets):
        x, y = self.x, self.y
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        Particles.burst(
            x,
            y,
            count=28,
            colour=self.colour,
            speed=(3, 10),
            life=(12, 28),
            size=(2, 5),
            gravity=0.12,
            drag=0.94,
        )
        for degrees in range(0, 360, 36):
            a = math.radians(degrees)
            vx, vy = math.cos(a), math.sin(a)
            facing = 1 if vx >= 0 else -1
            angle = (
                math.degrees(math.atan2(-vy, abs(vx)))
                if abs(vx) > 0.001
                else (90 if vy < 0 else -90)
            )
            hb = Hitbox(
                self.owner,
                17,
                17,
                (0, 0),
                damage=2,
                kbx=4,
                kby=5,
                angle=angle,
                stun=9,
                colour=self.colour,
            )
            Projectile(
                x, y, facing, speed=8, lifetime=38, hitbox=hb, angle=angle, gravity=0.12
            )

    def update(self, targets, tilemap):
        self.y += self.vy
        self.vy += 0.32
        self.hitbox.place(self.x, self.y, 1)
        if self.hitbox.check(targets, 1) or tilemap.is_solid(self.x, self.y + 12):
            self.explode(targets)
        elif self.y > Stage.camera.y + Screen.height:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausGasCloud:
    """A lingering, weak damaging cloud from an enemy-opened present."""

    def __init__(self, owner, x, y, colour):
        self.owner = owner
        self.timer = 105
        self.hitbox = Hitbox(
            owner,
            100,
            66,
            (0, 0),
            damage=3,
            kbx=4,
            kby=5,
            angle=45,
            stun=10,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.zone.x, self.hitbox.zone.y = x, y

    def update(self, targets, tilemap):
        self.hitbox.check(targets, 1)
        self.timer -= 1
        if self.timer <= 0:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausPresent:
    """A present arms after three seconds and opens when a fighter walks over it."""

    def __init__(self, owner, x, y, colour):
        self.owner, self.x, self.y, self.colour = owner, x, y, colour
        self.timer = 180
        self.ready = False
        self.hitbox = Hitbox(
            owner,
            30,
            24,
            (0, 0),
            damage=0,
            kbx=0,
            kby=0,
            angle=0,
            stun=0,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.place(x, y, 1)

    def open(self, opener, targets):
        x, y = self.x, self.y
        self.delete()
        if self in projectiles:
            projectiles.remove(self)

        if opener is self.owner:
            reward = sim_rng.randrange(3)
            self.owner.buff_timer = 480
            if reward == 0:
                self.owner.health = max(0, self.owner.health - 24)
                _game.ui.feed.add("Mr Claus found a healing present!", self.colour)
            elif reward == 1:
                self.owner.power, self.owner.knockback_power = 1.25, 1.0
                _game.ui.feed.add("Mr Claus found a damage present!", self.colour)
            else:
                self.owner.power, self.owner.knockback_power = 1.0, 1.3
                _game.ui.feed.add("Mr Claus found a knockback present!", self.colour)
            return

        trap = sim_rng.randrange(3)
        if trap == 0:
            blast = Hitbox(
                self.owner,
                112,
                92,
                (0, 0),
                damage=9,
                kbx=10,
                kby=11,
                angle=45,
                stun=17,
                mode="radial",
                colour=self.colour,
            )
            blast.set_active(True)
            blast.place(x, y, 1)
            blast.check(targets, 1)
            blast.delete()
            Particles.burst(
                x,
                y,
                count=32,
                colour=self.colour,
                speed=(3, 11),
                life=(12, 26),
                size=(2, 5),
                gravity=0.12,
            )
        elif trap == 1:
            projectiles.append(ClausGasCloud(self.owner, x, y, self.colour))
            Particles.burst(
                x,
                y,
                count=20,
                colour=self.colour,
                speed=(1, 5),
                life=(20, 40),
                size=(3, 7),
                gravity=-0.02,
            )
        else:
            hb = Hitbox(
                self.owner,
                34,
                34,
                (0, 0),
                damage=12,
                kbx=12,
                kby=16,
                angle=90,
                stun=22,
                colour=self.colour,
            )
            Projectile(x, y, 1, speed=17, lifetime=55, hitbox=hb, angle=90, gravity=0.1)
            Particles.burst(
                x,
                y,
                count=14,
                colour=self.colour,
                speed=(2, 7),
                life=(10, 20),
                size=(2, 4),
                gravity=0.1,
            )

    def update(self, targets, tilemap):
        if not self.ready:
            self.timer -= 1
            if self.timer <= 0:
                self.ready = True
                Particles.burst(
                    self.x,
                    self.y,
                    count=12,
                    colour=self.colour,
                    speed=(1, 4),
                    life=(12, 22),
                    size=(2, 4),
                    gravity=0.1,
                )
        if not self.ready:
            return
        self.hitbox.place(self.x, self.y, 1)
        rect = self.hitbox.zone._rect()
        if self.owner in _game.players and self.owner._hitbox_rect().colliderect(rect):
            self.open(self.owner, targets)
            return
        for target in targets:
            if target._hitbox_rect().colliderect(rect):
                self.open(target, targets)
                return

    def delete(self):
        self.hitbox.delete()
        if getattr(self.owner, "present", None) is self:
            self.owner.present = None


class ClausChristmasTree:
    """Grows from the nearest floor point, even if summoned in mid-air."""

    def __init__(self, owner, x, floor_y, colour):
        self.owner, self.x, self.floor_y = owner, x, floor_y
        self.facing, self.colour = owner.facing, colour
        self.timer, self.height = 48, 8
        self.hitbox = Hitbox(
            owner,
            52,
            8,
            (0, 0),
            damage=7,
            kbx=7,
            kby=13,
            angle=90,
            stun=16,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.place()

    def place(self):
        self.hitbox.zone.width = 52
        self.hitbox.zone.height = self.height
        self.hitbox.zone.x = self.x
        self.hitbox.zone.y = self.floor_y - self.height / 2

    def update(self, targets, tilemap):
        self.height = min(160, self.height + 4)
        self.place()
        self.hitbox.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausHatCombo(Move):
    """Three quick hat swings: forward, overhead, then across the opposite side."""

    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 15
        self.swings = [
            self.add_hitbox(
                Hitbox(
                    owner,
                    58,
                    34,
                    (34, 2),
                    damage=4,
                    kbx=7,
                    kby=5,
                    angle=22,
                    stun=10,
                    colour=colour,
                )
            ),
            self.add_hitbox(
                Hitbox(
                    owner,
                    46,
                    58,
                    (0, -32),
                    damage=4,
                    kbx=5,
                    kby=8,
                    angle=90,
                    stun=10,
                    colour=colour,
                )
            ),
            self.add_hitbox(
                Hitbox(
                    owner,
                    58,
                    34,
                    (-34, 2),
                    damage=4,
                    kbx=7,
                    kby=5,
                    angle=158,
                    stun=10,
                    colour=colour,
                )
            ),
        ]
        for hb in self.swings:
            hb.set_active(False)

    def update(self, targets):
        o = self.owner
        phase = 0 if self.timer > 10 else 1 if self.timer > 5 else 2
        active = self.timer not in (11, 10, 6, 5)
        for i, hb in enumerate(self.swings):
            hb.place(o.x, o.y, self.facing)
            hb.set_active(active and i == phase)
            if active and i == phase:
                hb.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.end(recovery=8)


class ClausSleighRide(Move):
    """Short steerable flight in the sleigh. Recharges when Claus lands."""

    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 115
        self.visual = Zone(owner.x, owner.y, 72, 30, colour)
        self.visual.visible = True
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 3

    def update(self, targets):
        o = self.owner
        old_x, old_y = o.x, o.y
        dx = int(o.held("right")) - int(o.held("left"))
        dy = int(o.held("down")) - int(o.held("up"))
        o.x += dx * 7
        o.y += dy * 7
        o.x_velocity = o.y_velocity = 0
        o.NoGravTimer = 3
        if level.touching(o):
            o.x, o.y = old_x, old_y
        self.visual.x, self.visual.y = o.x, o.y
        self.timer -= 1
        if self.timer <= 0:
            o.NoGravTimer = 0
            self.end(recovery=12)

    def cancel(self):
        self.visual.delete()
        super().cancel()


class ClausSackCapture(Move):
    """Carries an opponent in the sack until Claus throws them or the timer expires."""

    def __init__(self, carrier, victim):
        super().__init__(victim)
        self.carrier = carrier
        self.timer = 105

    def update(self, targets):
        victim = self.owner
        if self.carrier not in _game.players or victim not in _game.players:
            self.release(False)
            return
        victim.x = self.carrier.x + 20 * self.carrier.facing
        victim.y = self.carrier.y - 6
        victim.x_velocity = victim.y_velocity = 0
        victim.NoGravTimer = 2
        self.timer -= 1
        if self.timer <= 0:
            self.release(True)

    def release(self, thrown=False):
        if self.finished:
            return
        victim, carrier = self.owner, self.carrier
        self.finished = True
        self.cancelled = True
        if victim.current_attack is self:
            victim.current_attack = None
        victim.actionableTimer = 0
        victim.actionable = True
        victim.NoGravTimer = 8 if thrown else 0
        victim.x_velocity = 13 * carrier.facing if thrown else 0
        victim.y_velocity = -4 if thrown else 0
        if getattr(carrier, "captive", None) is victim:
            carrier.captive = None

    def cancel(self):
        self.release(False)


class ClausSackGrab(Move):
    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 8
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                34,
                42,
                (28, 0),
                damage=2,
                kbx=2,
                kby=2,
                angle=15,
                stun=8,
                colour=colour,
            )
        )
        self.hitbox.set_active(True)
        self.hitbox.on_hit = self.capture

    def capture(self, target):
        if self.owner.captive is not None:
            return
        target.start_attack(ClausSackCapture(self.owner, target))
        self.owner.captive = target
        Particles.burst(
            target.x,
            target.y,
            count=12,
            colour=claus_colour(self.owner),
            speed=(2, 6),
            life=(12, 24),
            size=(2, 5),
            gravity=0.1,
        )

    def update(self, targets):
        self.hitbox.place(self.owner.x, self.owner.y, self.facing)
        self.hitbox.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.end(recovery=12)


class MrClaus(Player):
    title = "Mr Claus"
    blurb = "A festive fighter who builds snowstorms and uses presents and a sleigh."

    SNOW_CHARGE_MAX = 10
    STORM_DURATION = 360
    STORM_INTERVAL = 17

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
        self.snow_charge = 0
        self.storm_timer = self.storm_spawn_timer = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.present = None
        self.captive = None
        self.buff_timer = 0
        self.power = self.knockback_power = 1.0
        self.snow_hud = []

    def make_hud(self, x, y):
        colour = claus_colour(self)
        self.snow_hud = [
            Box(
                12,
                20,
                colour,
                x - 30 + i * 15,
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(5)
        ]
        self.hud_sprites = self.snow_hud

    def update_hud(self):
        filled = min(5, int(self.snow_charge / self.SNOW_CHARGE_MAX * 5 + 0.999))
        for i, box in enumerate(self.snow_hud):
            box.alpha = 255 if i < filled else 45

    def on_dealt_hit(self, damage, target):
        # One landed hit adds one charge, regardless of its damage.
        self.snow_charge = min(self.SNOW_CHARGE_MAX, self.snow_charge + 1)
        if self.snow_charge >= self.SNOW_CHARGE_MAX and self.storm_timer <= 0:
            self.snow_charge = 0
            self.storm_timer = self.STORM_DURATION
            self.storm_spawn_timer = 1
            Particles.burst(
                self.x,
                self.y,
                count=36,
                colour=claus_colour(self),
                speed=(2, 8),
                life=(20, 42),
                size=(2, 5),
                gravity=-0.03,
                drag=0.97,
            )
            _game.ui.feed.add("A snowstorm is rolling in!", claus_colour(self))

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        if self.coyote_time == COYOTE_TIME and not was_grounded:
            self.used_sleigh = False

        if self.cannon_timer > 0:
            self.cannon_timer -= 1
        if self.cannon_cooldown > 0:
            self.cannon_cooldown -= 1
        if self.buff_timer > 0:
            self.buff_timer -= 1
            if self.buff_timer == 0:
                self.power = self.knockback_power = 1.0

        if self.storm_timer > 0:
            self.storm_timer -= 1
            self.storm_spawn_timer -= 1
            targets = _game.others(self)
            if self.storm_spawn_timer <= 0 and targets:
                target = sim_rng.choice(targets)
                projectiles.append(ClausSnowSpike(self, target, claus_colour(self)))
                self.storm_spawn_timer = self.STORM_INTERVAL
                Particles.burst(
                    Stage.camera.x
                    + sim_rng.randint(-Screen.width // 2, Screen.width // 2),
                    Stage.camera.y - Screen.height / 2 + 8,
                    count=2,
                    colour=claus_colour(self),
                    speed=(1, 3),
                    life=(12, 24),
                    size=(2, 4),
                    gravity=0.08,
                )
            if self.storm_timer == 0:
                Particles.burst(
                    self.x,
                    self.y,
                    count=18,
                    colour=claus_colour(self),
                    speed=(2, 6),
                    life=(12, 26),
                    size=(2, 4),
                    gravity=0.1,
                )

    def stop_storm(self):
        self.storm_timer = self.storm_spawn_timer = 0
        for proj in projectiles[:]:
            if isinstance(proj, ClausSnowSpike) and proj.owner is self:
                proj.delete()
                projectiles.remove(proj)

    def reset_state(self):
        self.stop_storm()
        if self.captive is not None and isinstance(
            self.captive.current_attack, ClausSackCapture
        ):
            self.captive.current_attack.release(False)
        if self.present is not None:
            self.present.delete()
            if self.present in projectiles:
                projectiles.remove(self.present)
        self.captive = self.present = None
        super().reset_state()
        self.snow_charge = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.buff_timer = 0
        self.power = self.knockback_power = 1.0

    def cleanup(self):
        self.stop_storm()
        if self.captive is not None and isinstance(
            self.captive.current_attack, ClausSackCapture
        ):
            self.captive.current_attack.release(False)
        if self.present is not None:
            self.present.delete()
            if self.present in projectiles:
                projectiles.remove(self.present)
        self.captive = self.present = None

    def fire_snowball(self, angle=0, speed=11, damage=3, kbx=5, kby=5):
        colour = claus_colour(self)
        hb = Hitbox(
            self,
            18,
            18,
            (0, 0),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=angle,
            stun=10,
            colour=colour,
        )
        Projectile(
            self.x + 20 * self.facing,
            self.y,
            self.facing,
            speed=speed,
            lifetime=55,
            hitbox=hb,
            angle=angle,
            gravity=0.08,
        )

    def cannon(self):
        if self.cannon_cooldown > 0 or self.cannon_timer > 0:
            return
        if self.cannon_shots >= 5:
            for angle in (-28, -14, 0, 14, 28):
                self.fire_snowball(angle, speed=12, damage=4, kbx=7, kby=6)
            self.cannon_shots = 0
            self.cannon_cooldown = 150
            Particles.burst(
                self.x + 22 * self.facing,
                self.y,
                count=18,
                colour=claus_colour(self),
                speed=(2, 7),
                life=(10, 22),
                size=(2, 4),
                gravity=0.1,
            )
            return
        self.fire_snowball(speed=11, damage=2, kbx=4, kby=4)
        self.cannon_shots += 1
        self.cannon_timer = 8

    def up_light(self):
        self.start_attack(ClausHatCombo(self, claus_colour(self)))

    def side_light(self):
        def fire(owner):
            colour = claus_colour(owner)
            hb = Hitbox(
                owner,
                20,
                20,
                (0, 0),
                damage=3,
                kbx=5,
                kby=5,
                angle=20,
                stun=10,
                colour=colour,
            )
            Projectile(
                owner.x + 22 * owner.facing,
                owner.y - 2,
                owner.facing,
                speed=9,
                lifetime=42,
                hitbox=hb,
                angle=12,
                gravity=0.12,
            )

        self.start_attack(
            Attack(self, 60, 42, (32, 0), 3, 4, 8, 5, 8, 6, 18, 11, on_fire=fire)
        )

    def down_light(self):
        def fire(owner):
            projectiles.append(
                ClausSleighDrop(owner, owner.x + 50 * owner.facing, claus_colour(owner))
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 5, 0, 16, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def up_heavy(self):
        self.used_sleigh = True
        self.start_attack(ClausSleighRide(self, claus_colour(self)))

    def side_heavy(self):
        if self.captive is not None:
            capture = self.captive.current_attack
            if isinstance(capture, ClausSackCapture):
                capture.release(True)
                return
            self.captive = None
        self.start_attack(ClausSackGrab(self, claus_colour(self)))

    def down_heavy(self):
        if self.present is not None and self.present in projectiles:
            return
        self.present = ClausPresent(
            self, self.x + 42 * self.facing, self.y + 20, claus_colour(self)
        )
        projectiles.append(self.present)

    def christmas_tree(self):
        x = self.x + 54 * self.facing
        floor_y = self.y
        for _ in range(100):
            if level.is_solid(x, floor_y + 12):
                break
            floor_y += 8
        projectiles.append(ClausChristmasTree(self, x, floor_y, claus_colour(self)))

    def attackChecks(self, targets=()):
        if not self.actionable:
            return
        light, heavy = self.pressed("light"), self.pressed("heavy")
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")
        neutral = not down and not up and not side

        if heavy:
            if down:
                self.down_heavy()
            elif up:
                if not self.used_sleigh:
                    self.up_heavy()
            elif side:
                self.side_heavy()
            else:
                self.christmas_tree()
            return

        if neutral and self.held("light"):
            self.cannon()
            return
        if not light:
            return
        if down:
            self.down_light()
        elif up:
            self.up_light()
        elif side:
            self.side_light()
