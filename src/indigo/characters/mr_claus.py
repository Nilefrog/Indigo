import math

import indigo.game.game as _game
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, Player
from indigo.game.rng import sim_rng
from indigo.GameSnake import Box, Particles, Screen, Stage, Zone


def claus_colour(owner):
    return PLAYER_COLOURS[owner.slot] if owner.slot is not None else (210, 230, 255)


class ClausSnowSpike:
    """A snow projectile that falls vertically from a random point above the stage."""

    def __init__(self, owner, x, y, colour, speed):
        self.owner, self.colour = owner, colour
        self.x, self.y = x, y
        self.speed = speed
        self.timer = 120
        self.hitbox = Hitbox(
            owner,
            22,
            34,
            (0, 0),
            damage=3,
            kbx=4,
            kby=9,
            angle=-90,
            stun=11,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.projectile = self

    def update(self, targets, tilemap):
        self.y += self.speed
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
            return
        self.timer -= 1
        if self.timer <= 0 or self.y > Stage.camera.y + Screen.height / 2 + 50:
            self.delete()

    def reflect(self, parrier):
        self.owner = parrier
        self.hitbox.owner = parrier

    def delete(self):
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)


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


class ClausSleighProjectile:
    """A launched sleigh that flies forward and can hit an opponent once."""

    def __init__(self, owner, x, y, direction, colour):
        self.owner = owner
        self.x, self.y = x, y
        self.vx = 18 * direction
        self.vy = -3
        self.life = 48
        self.done = False
        self.box = Box(
            68,
            26,
            (135, 95, 55),
            x,
            y,
            border=3,
            border_colour=colour,
            radius=7,
            fixed=False,
        )
        self.hitbox = Hitbox(
            owner,
            72,
            34,
            (0, 0),
            damage=9,
            kbx=15,
            kby=8,
            angle=18,
            stun=18,
            colour=colour,
        )
        self.hitbox.projectile = self
        self.hitbox.set_active(True)
        projectiles.append(self)

    def update(self, targets, tilemap):
        if self.done:
            return
        self.x += self.vx
        self.y += self.vy
        self.vy = min(self.vy + 0.12, 5)
        self.life -= 1
        self.box.go_to(self.x, self.y)
        direction = 1 if self.vx >= 0 else -1
        self.hitbox.place(self.x, self.y, direction)
        hit = self.hitbox.check(targets, direction)
        blocked = tilemap.is_solid(self.x + 34 * direction, self.y)
        if hit or blocked or self.life <= 0:
            self.delete()

    def reflect(self, parrier):
        self.owner = parrier
        self.hitbox.owner = parrier
        self.hitbox.already_hit = {parrier}
        self.vx = -self.vx

    def delete(self):
        if self.done:
            return
        self.done = True
        self.hitbox.delete()
        self.box.delete()
        if self in projectiles:
            projectiles.remove(self)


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
        if o.pressed("jump"):
            direction = -1 if o.held("left") else 1 if o.held("right") else self.facing
            ClausSleighProjectile(
                o, o.x + 24 * direction, o.y + 4, direction, claus_colour(o)
            )
            o.x_velocity = 2 * direction
            o.y_velocity = -4
            o.NoGravTimer = 0
            self.end(recovery=10)
            return

        # A captive can be thrown out of the sleigh; doing so ends the ride immediately.
        if (
            o.captive is not None
            and o.pressed("heavy")
            and (o.held("left") or o.held("right"))
        ):
            o.throw_captive()
            o.NoGravTimer = 12
            self.end(recovery=12)
            return

        old_x, old_y = o.x, o.y
        dx = int(o.held("right")) - int(o.held("left"))
        dy = int(o.held("down")) - int(o.held("up"))
        o.x += dx * 7
        o.y += dy * 7
        o.x_velocity = o.y_velocity = 0
        o.NoGravTimer = 3
        if _game.level.touching(o):
            o.x, o.y = old_x, old_y
        self.visual.x, self.visual.y = o.x, o.y
        self.timer -= 1
        if self.timer <= 0:
            o.NoGravTimer = 0
            self.end(recovery=12)

    def cancel(self):
        self.visual.delete()
        super().cancel()


class ClausProjectileDash(Move):
    """Snap-dash to a visible projectile and leave a damaging trail along the route."""

    def __init__(self, owner, target):
        super().__init__(owner)
        self.target = target
        self.state = "dash"
        self.chain = owner.claus_dash_chain + 1
        self.hit_targets = set()
        self.reached_target = False
        self.start = (owner.x, owner.y)
        self.destination = (target.x, target.y)
        dx = self.destination[0] - self.start[0]
        dy = self.destination[1] - self.start[1]
        self.distance = math.hypot(dx, dy)
        self.angle = math.degrees(math.atan2(-dy, dx))
        segments = max(1, math.ceil(self.distance / 12))
        self.path = [
            (
                self.start[0] + dx * (i / segments),
                self.start[1] + dy * (i / segments),
            )
            for i in range(1, segments + 1)
        ]
        self.index = 0
        self.timer = 4
        self.points_per_frame = max(1, math.ceil(len(self.path) / self.timer))
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 2

    def _add_trail(self, targets, x, y):
        knockback = 7 + self.chain * 2
        hb = self.add_hitbox(
            Hitbox(
                self.owner,
                58,
                34,
                (0, 0),
                damage=4,
                kbx=knockback,
                kby=knockback,
                angle=self.angle,
                stun=10,
                colour=claus_colour(self.owner),
            )
        )
        hb.set_active(True)
        hb.already_hit = self.hit_targets
        hb.place(x, y, 1)
        hb.check(targets, 1)

    def _consume_target(self):
        target = self.target
        if hasattr(target, "delete"):
            target.delete()
        elif hasattr(target, "hitbox"):
            target.hitbox.delete()
        if target in projectiles:
            projectiles.remove(target)

    def update(self, targets):
        o = self.owner
        if self.state != "dash":
            return
        if self.target not in projectiles:
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=4)
            return

        o.x_velocity = o.y_velocity = 0
        o.NoGravTimer = 2
        stop = min(len(self.path), self.index + self.points_per_frame)
        while self.index < stop:
            x, y = self.path[self.index]
            o.x, o.y = x, y
            self._add_trail(targets, x, y)
            if self.cancelled:
                return
            self.index += 1

        self.timer -= 1
        if self.index >= len(self.path) or self.timer <= 0:
            o.x, o.y = self.destination
            self._consume_target()
            o.claus_dash_chain = self.chain
            self.reached_target = True
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=4)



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
    STORM_WAVES = 5
    SNOW_PROJECTILES_PER_WAVE = 8
    STORM_INTERVAL = STORM_DURATION // STORM_WAVES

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
        self.storm_waves_remaining = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.claus_dash_chain = 0
        self.claus_dash_cooldown = 0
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
            self.storm_waves_remaining = self.STORM_WAVES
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

    def start_snowstorm(self):
        if self.storm_timer > 0:
            return False
        self.snow_charge = 0
        self.storm_timer = self.STORM_DURATION
        self.storm_spawn_timer = 1
        self.storm_waves_remaining = self.STORM_WAVES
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
        return True

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        if self.coyote_time == COYOTE_TIME and not was_grounded:
            self.used_sleigh = False
            self.claus_dash_chain = 0
        if self.claus_dash_cooldown > 0:
            self.claus_dash_cooldown -= 1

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
            if self.storm_spawn_timer <= 0 and self.storm_waves_remaining > 0:
                top = Stage.camera.y - Screen.height / 2 - 24
                for _ in range(self.SNOW_PROJECTILES_PER_WAVE):
                    x = Stage.camera.x + sim_rng.randint(
                        -Screen.width // 2 + 16, Screen.width // 2 - 16
                    )
                    y = top - sim_rng.randint(0, 150)
                    speed = sim_rng.randint(8, 12)
                    projectiles.append(
                        ClausSnowSpike(self, x, y, claus_colour(self), speed)
                    )
                self.storm_waves_remaining -= 1
                self.storm_spawn_timer = self.STORM_INTERVAL
                Particles.burst(
                    Stage.camera.x,
                    Stage.camera.y - Screen.height / 2 + 8,
                    count=12,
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
        self.storm_waves_remaining = 0
        for proj in projectiles[:]:
            if isinstance(proj, ClausSnowSpike) and proj.owner is self:
                proj.delete()

    def stop_sleigh_projectiles(self):
        for proj in projectiles[:]:
            if isinstance(proj, ClausSleighProjectile) and proj.owner is self:
                proj.delete()

    def reset_state(self):
        self.stop_storm()
        self.stop_sleigh_projectiles()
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
        self.claus_dash_chain = 0
        self.claus_dash_cooldown = 0
        self.buff_timer = 0
        self.power = self.knockback_power = 1.0

    def cleanup(self):
        self.stop_storm()
        self.stop_sleigh_projectiles()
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
            Attack(self, 60, 42, (32, 0), 3, 4, 8, 5, 12, 6, 12, 11, on_fire=fire)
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
        if self.used_sleigh:
            return
        self.used_sleigh = True
        self.claus_dash_chain = 0
        self.start_attack(ClausSleighRide(self, claus_colour(self)))

    def throw_captive(self):
        if self.captive is None:
            return False
        capture = self.captive.current_attack
        if not isinstance(capture, ClausSackCapture):
            self.captive = None
            return False
        capture.release(True)
        if self.coyote_time != COYOTE_TIME:
            self.x_velocity = self.y_velocity = 0
            self.NoGravTimer = 12
            self.actionableTimer = max(self.actionableTimer, 12)
            self.actionable = False
        return True

    def _projectile_path_clear(self, target_x, target_y):
        """Avoid dashing through walls or floors to reach a projectile."""
        level = _game.level
        if level is None:
            return True
        dx, dy = target_x - self.x, target_y - self.y
        distance = math.hypot(dx, dy)
        steps = max(1, math.ceil(distance / 8))
        for i in range(1, steps):
            fraction = i / steps
            x = self.x + dx * fraction
            y = self.y + dy * fraction
            if any(
                level.is_solid(x + ox, y + oy)
                for ox, oy in ((0, 0), (-8, 0), (8, 0), (0, -10), (0, 10))
            ):
                return False
        return True

    def side_heavy(self):
        if self.claus_dash_cooldown > 0:
            return
        held_direction = (
            -1 if self.held("left")
            else 1 if self.held("right")
            else self.facing
        )
        candidates = []
        for projectile in projectiles:
            if (
                not hasattr(projectile, "x")
                or not hasattr(projectile, "y")
                or getattr(projectile, "owner", None) is self
            ):
                continue
            dx = projectile.x - self.x
            dy = projectile.y - self.y
            distance = math.hypot(dx, dy)
            if not self._projectile_path_clear(projectile.x, projectile.y):
                continue
            direction_match = dx == 0 or (1 if dx > 0 else -1) == held_direction
            # Prefer the held direction, but a sufficiently closer projectile wins.
            score = distance * (0.78 if direction_match else 1.25)
            candidates.append((score, projectile))
        if not candidates:
            return
        target = min(candidates, key=lambda item: item[0])[1]
        self.claus_dash_cooldown = 12
        self.start_attack(ClausProjectileDash(self, target))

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
            if _game.level.is_solid(x, floor_y + 12):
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
