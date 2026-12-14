import math

from indigo.Controls import PLAYER_COLOURS
from indigo.GameSnake import Box, Particles, Sound, Zone, Text, Stage, Screen
import indigo.game.game as _game
from indigo.characters.the_watcher import portal_transit
from indigo.game.combat.hitbox import _NoReflect
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.attack import Attack
from indigo.game.player import Player, COYOTE_TIME


class Blast:
    """An explosion. Hits everyone except its owner. mode="radial" throws victims away from the centre,
    mode="angle" throws them the way `facing` points (used by the shell, which is a directional shot).
    A parry blocks it for the parrier, but doesn't stun Bombhead or send it back."""

    def __init__(
        self,
        owner,
        x,
        y,
        size,
        damage,
        kbx,
        kby,
        stun,
        mode="radial",
        angle=45,
        facing=1,
        life=5,
    ):
        self.owner, self.x, self.y, self.facing = owner, x, y, facing
        self.life = self.max_life = life
        self.done = False
        self.hitbox = Hitbox(
            owner,
            size,
            size,
            (0, 0),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=angle,
            stun=stun,
            mode=mode,
        )
        self.hitbox.projectile = _NoReflect()
        self.hitbox.set_active(True)
        self.vis = Box(
            size, size, (255, 160, 50), x, y, alpha=150, radius=size / 2, fixed=False
        )
        Particles.burst(
            x,
            y,
            count=int(size / 4) + 10,
            colour=[(255, 210, 70), (255, 130, 30), (110, 110, 110)],
            speed=(2, 3 + size / 40),
            life=(12, 28),
            size=(3, 7),
            gravity=0.05,
            drag=0.95,
        )
        Sound.play("BlastBounceFire")

    def update(self, targets):
        victims = [
            p for p in _game.players if p is not self.owner
        ]  # ignores `targets`: a parried bomb changes owner
        self.hitbox.place(self.x, self.y, self.facing)
        self.hitbox.check(victims, self.facing)
        self.life -= 1
        self.vis.alpha = max(0, 150 * self.life / self.max_life)
        if self.life <= 0:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.hitbox.delete()
            self.vis.delete()


class Explosive:
    """A bomb-like object. Subclasses fill in step() (movement) and explode() (what the bang is).
    `home` is the Bombhead who made it (it lives in his effects list), `owner` is whoever it currently hurts people FOR,
    which only changes if someone parries it."""

    MAX_AGE = 600

    def __init__(self, owner, x, y, size, colour, border_colour="black"):
        self.home = self.owner = owner
        self.x, self.y, self.size = x, y, size
        self.vx = self.vy = 0
        self.age = 0
        self.done = False
        self.box = Box(
            size,
            size,
            colour,
            x,
            y,
            border=3,
            border_colour=border_colour,
            radius=size / 2,
            fixed=False,
        )
        self.zone = Zone(x, y, size + 4, size + 4)

    def step(self):
        pass

    def explode(self):
        pass

    def detonate(self):
        self.explode()
        self.delete()

    def fizzle(self):
        Particles.burst(
            self.x,
            self.y,
            count=6,
            colour=[(120, 120, 120), (200, 200, 200)],
            speed=(1, 3),
            life=(8, 16),
            size=(2, 3),
            gravity=-0.05,
        )
        self.delete()

    def reflect(self, parrier):
        """Parried: it now belongs to the parrier and heads back the way it came."""
        self.owner = parrier
        self.vx = -self.vx
        self.vy = min(self.vy, 0) - 2
        Particles.burst(
            self.x,
            self.y,
            count=30,
            colour=(100, 50, 255),
            speed=(4, 9),
            life=(20, 40),
            size=(3, 6),
            gravity=0,
            drag=0.98,
        )

    def update(self, targets):
        self.age += 1
        old_x, old_y = self.x, self.y
        self.step()
        if self.done:
            return
        if self.age > self.MAX_AGE:
            self.fizzle()
            return
        portal_transit(self, old_x, old_y, lambda x, y: not _game.level.is_solid(x, y))
        self.box.go_to(self.x, self.y)
        self.zone.x, self.zone.y = self.x, self.y
        for t in [p for p in _game.players if p is not self.owner]:
            if t.touching_zone(self.zone):
                if t.parrying:
                    self.reflect(t)
                    t.on_parry_success()
                else:
                    self.detonate()
                return

    def delete(self):
        if not self.done:
            self.done = True
            self.box.delete()
            self.zone.delete()


class Bomb(Explosive):
    """The thrown bomb: arcs, bounces ONCE, and goes off on the second bounce (floor or wall) or on touching an enemy."""

    def __init__(self, owner, x, y, direction):
        super().__init__(owner, x, y, 16, (45, 45, 55), border_colour=(255, 120, 30))
        self.vx, self.vy = 7 * direction, -4
        self.bounces = 0

    def bounce(self):
        self.bounces += 1
        if self.bounces >= 2:
            self.detonate()

    def step(self):
        half = self.size / 2
        self.vy = min(self.vy + 0.4, 14)
        nx = self.x + self.vx
        if _game.level.is_solid(nx + math.copysign(half, self.vx), self.y):
            self.vx = -self.vx * 0.5  # bounced off a wall (counts as a bounce)
            self.bounce()
            if self.done:
                return
        else:
            self.x = nx
        ny = self.y + self.vy
        if self.vy > 0 and _game.level.is_solid(self.x, ny + half):
            self.vy = -max(5, self.vy * 0.55)  # bounced off the floor
            self.bounce()
        elif self.vy < 0 and _game.level.is_solid(self.x, ny - half):
            self.vy = 0  # bonked its head: just stops rising
        else:
            self.y = ny

    def explode(self):
        # a fairly minor explosion (the centre sits a little low so victims are popped upward)
        self.home.effects.append(
            Blast(self.owner, self.x, self.y + 8, 90, damage=6, kbx=8, kby=9, stun=12)
        )


class Shell(Explosive):
    """The heavy side shot: really slow, flies straight, ONLY explodes on a person (walls and the floor just stop it)."""

    def __init__(self, owner, x, y, direction):
        super().__init__(owner, x, y, 24, (255, 120, 30), border_colour=(60, 20, 0))
        self.vx = 3.2 * direction
        self.MAX_AGE = 240

    def step(self):
        self.x += self.vx
        if _game.level.is_solid(self.x, self.y):
            self.fizzle()
        elif self.age % 4 == 0:
            Particles.burst(
                self.x - 8 * math.copysign(1, self.vx),
                self.y,
                count=1,
                colour=[(255, 200, 60), (160, 160, 160)],
                speed=(0.5, 1.5),
                life=(8, 14),
                size=(2, 3),
                gravity=0,
            )

    def explode(self):
        # major damage + knockback, thrown the way the shell was travelling
        self.home.effects.append(
            Blast(
                self.owner,
                self.x,
                self.y,
                140,
                damage=22,
                kbx=20,
                kby=11,
                stun=26,
                mode="angle",
                angle=30,
                facing=1 if self.vx >= 0 else -1,
            )
        )


class DroppedBomb(Explosive):
    """The heavy down bomb: falls from the top of the screen and goes off when it touches the ground or anybody."""

    def __init__(self, owner, x, y):
        super().__init__(owner, x, y, 30, (35, 35, 45), border_colour=(255, 60, 40))
        self.vy = 6
        self.MAX_AGE = 300

    def step(self):
        self.vy = min(self.vy + 0.5, 16)
        self.y += self.vy
        if _game.level.is_solid(self.x, self.y + self.size / 2):
            self.detonate()

    def explode(self):
        self.home.effects.append(
            Blast(
                self.owner, self.x, self.y + 10, 190, damage=17, kbx=15, kby=15, stun=22
            )
        )


class BombDash(Move):
    """side + light: dash a fair distance. Hit someone and they're knocked forward while Bombhead rockets up and away.
    Miss and he has a LONG recovery."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 8
        self.connected = False
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 56, 44, (28, 0), damage=7, kbx=13, kby=5, angle=20, stun=18)
        )
        self.hitbox.on_hit = self._landed

    def _landed(self, target):
        self.connected = True

    def update(self, targets):
        o = self.owner
        self.timer -= 1

        if self.state == "startup":  # hang for a moment, no gravity
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                self.state, self.timer = "dash", 18
                self.hitbox.set_active(True)

        elif self.state == "dash":
            o.x_velocity = 14 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:  # parried
                return
            if self.connected:  # victim goes forward, Bombhead goes up and away
                self.hitbox.set_active(False)
                o.x_velocity = -8 * self.facing
                o.y_velocity = -10
                o.NoGravTimer = 0
                self.end(recovery=8)
                return
            if self.timer <= 0:  # whiffed
                self.state, self.timer = "recovery", 32
                self.hitbox.set_active(False)
                o.x_velocity = 2 * self.facing

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class SlideKick(Move):
    """down + light: a low sliding kick that knocks people upward. aerial=True slams to the floor first, then slides."""

    def __init__(self, owner, aerial=False):
        super().__init__(owner)
        self.fall_frames = 0
        if aerial:
            self.state, self.timer = "slam", 0
            owner.x_velocity = 0
        else:
            self.state, self.timer = "startup", 6
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 54, 26, (30, 12), damage=8, kbx=4, kby=13, angle=80, stun=16)
        )

    def update(self, targets):
        o = self.owner

        if self.state == "slam":
            self.fall_frames += 1
            o.y_velocity = 16
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
                self.state, self.timer = "startup", 5
            return

        self.timer -= 1
        if self.state == "startup":
            o.x_velocity = 0
            if self.timer <= 0:
                self.state, self.timer = "slide", 16
                self.hitbox.set_active(True)
        elif self.state == "slide":
            o.x_velocity = (
                11 * self.facing
            )  # the ground's friction takes a little off every frame
            if self.timer <= 0:
                self.state, self.timer = "recovery", 14
                self.hitbox.set_active(False)
                o.x_velocity = 3 * self.facing
        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()
                return

        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class BlastLaunch(Move):
    """up + heavy: set off an explosion just in front of Bombhead's feet. It launches HIM up and away from the way he's facing
    (enough height to get back onto the stage), and hurts anyone standing in it. Twice per time on the floor."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 7
        owner.up_blasts -= 1

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        if self.state == "startup":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                o.effects.append(
                    Blast(
                        o,
                        o.x + 34 * self.facing,
                        o.y + 10,
                        100,
                        damage=6,
                        kbx=9,
                        kby=9,
                        stun=14,
                    )
                )
                o.x_velocity = -8 * self.facing
                o.y_velocity = -15
                o.NoGravTimer = 4
                self.state, self.timer = "recovery", 12
        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class Haymaker(Attack):
    """neutral + heavy: an enormous wind-up (you can see the sparks building), then one huge sideways hit.
    Getting hit during the wind-up cancels it, same as any other move."""

    def update(self, targets):
        if self.frame < self.startup and self.frame % 5 == 0:
            o = self.owner
            power = self.frame / self.startup
            Particles.burst(
                o.x + 14 * self.facing,
                o.y,
                count=1 + int(power * 3),
                colour=[(255, 140, 30), (255, 230, 80)],
                speed=(1, 2 + 4 * power),
                life=(8, 14),
                size=(2, 4),
                gravity=0,
            )
        super().update(targets)


class Bombhead(Player):
    sprite_name = "Bombhead"
    preview = "Bombhead"
    title = "Bombhead"
    blurb = "DEADMAN DANNY (30 seconds to live baby)"

    FUSE_SECONDS = 30
    FUSE_FRAMES = FUSE_SECONDS * 60  # (the game runs at 60 fps)
    MAX_UP_BLASTS = 1  # up + heavy uses between touching the floor
    BAR_WIDTH = 100
    # The fuse bar's colour as it drains: green -> gold -> yellow -> red   (fraction left, colour)
    FUSE_COLOURS = [
        (1.0, (80, 210, 90)),
        (0.66, (240, 175, 25)),
        (0.33, (255, 240, 60)),
        (0.0, (235, 50, 50)),
    ]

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
        self.fuse = self.FUSE_FRAMES  # frames left to live
        self.exploded = False
        self.up_blasts = self.MAX_UP_BLASTS
        self.effects = []  # bombs and explosions
        self.hud_tick = 0

    # ---------------- passive: the fuse ----------------

    def should_die(self):
        return self.exploded

    def on_enemy_death(self, dead):
        self.fuse = self.FUSE_FRAMES  # someone else died: fuse refilled

    def reset_state(self):
        super().reset_state()
        self.fuse = self.FUSE_FRAMES  # respawning refills it too
        self.exploded = False
        self.up_blasts = self.MAX_UP_BLASTS

    def self_destruct(self):
        # Everyone nearby gets hurt and thrown; Bombhead dies (the match loop sees should_die() and respawns him)
        self.effects.append(
            Blast(self, self.x, self.y, 320, damage=30, kbx=20, kby=20, stun=30, life=6)
        )
        self.exploded = True

    def handle_movement(self, currentLevel):
        if self.coyote_time == COYOTE_TIME:
            self.up_blasts = self.MAX_UP_BLASTS
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        if not self.exploded:
            self.fuse -= 1
            if self.fuse <= 0:
                self.self_destruct()
            elif self.fuse < 600 and self.fuse % 12 == 0:  # the last 10 seconds: smoke
                Particles.burst(
                    self.x,
                    self.y - 14,
                    count=2,
                    colour=[(120, 120, 120), (255, 150, 40)],
                    speed=(1, 3),
                    life=(10, 20),
                    size=(2, 4),
                    gravity=-0.05,
                )
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    # ---------------- HUD ----------------

    def make_hud(self, x, y):
        self.bar_left = x - self.BAR_WIDTH / 2
        back = Box(
            self.BAR_WIDTH,
            10,
            "black",
            x,
            y,
            alpha=120,
            border=2,
            border_colour="black",
        )
        self.fill = Box(self.BAR_WIDTH, 10, self.FUSE_COLOURS[0][1], x, y)
        self.label = Text("FUSE", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2)
        self.pips = [
            Box(
                10,
                10,
                (255, 150, 40),
                x + self.BAR_WIDTH / 2 + 14 + i * 14,
                y,
                border=2,
                border_colour="black",
                radius=5,
            )
            for i in range(self.MAX_UP_BLASTS)
        ]  # how many up + heavy blasts are left
        self.hud_sprites = [back, self.fill, self.label] + self.pips

    def fuse_colour(self, fraction):
        stops = self.FUSE_COLOURS
        for (hi_f, hi_c), (lo_f, lo_c) in zip(stops, stops[1:]):
            if fraction >= lo_f:
                t = (fraction - lo_f) / (hi_f - lo_f)
                return tuple(int(lo_c[i] + (hi_c[i] - lo_c[i]) * t) for i in range(3))
        return stops[-1][1]

    def update_hud(self):
        self.hud_tick += 1
        fraction = max(0, self.fuse / self.FUSE_FRAMES)
        width = max(1, self.BAR_WIDTH * fraction)
        self.fill.width = width
        self.fill.x = self.bar_left + width / 2
        self.fill.colour = self.fuse_colour(fraction)
        self.fill.alpha = (
            255 if self.fuse > 600 or (self.hud_tick // 6) % 2 else 120
        )  # flashes in the last 10 seconds
        self.label.text = f"FUSE  {max(0, math.ceil(self.fuse / 60))}s"
        for i, pip in enumerate(self.pips):
            pip.alpha = 255 if i < self.up_blasts else 40

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        grounded = self.coyote_time == COYOTE_TIME
        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")

        if heavy:
            if down:
                self.drop_bomb()
            elif up:
                self.blast_launch()
            elif side:
                self.shell()
            else:
                self.haymaker()
        else:
            if down:
                self.slide_kick(aerial=not grounded)
            elif up:
                self.upswing()
            elif side:
                self.bomb_dash()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise throw a bomb
                if not self.try_riposte(targets):
                    self.throw_bomb()

    # ---------------- HEAVY ----------------

    def blast_launch(
        self,
    ):  # up + heavy: explosion in front that launches him up and away (2 per floor touch)
        if self.up_blasts > 0:
            self.start_attack(BlastLaunch(self))

    def shell(
        self,
    ):  # side + heavy: really slow explosive round, only goes off on a person
        def fire(owner):
            owner.effects.append(
                Shell(owner, owner.x + 22 * owner.facing, owner.y - 2, owner.facing)
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=16,
                active=0,
                recovery=26,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def drop_bomb(
        self,
    ):  # down + heavy: a bomb falls in from the top of the screen, in front of him
        def fire(owner):
            x = max(40, min(_game.level.width - 40, owner.x + 80 * owner.facing))
            top = Stage.camera.y - Screen.height / 2 - 20
            owner.effects.append(DroppedBomb(owner, x, top))

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=14,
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

    def haymaker(self):  # neutral + heavy: crazy long wind-up, then a huge sideways hit
        self.start_attack(
            Haymaker(
                self,
                width=76,
                height=50,
                offset=(44, 0),
                startup=70,
                active=5,
                recovery=26,
                damage=30,
                knockbackx=24,
                knockbacky=7,
                angle=15,
                stun=24,
            )
        )

    # ---------------- LIGHT ----------------

    def upswing(self):  # up + light: simple upward swing (same shape as Ven's)
        self.start_attack(
            Attack(
                self,
                width=70,
                height=65,
                offset=(0, -25),
                startup=4,
                active=4,
                recovery=9,
                damage=5,
                knockbackx=5,
                knockbacky=11,
                angle=90,
                stun=12,
            )
        )

    def bomb_dash(self):  # side + light: dash at them (see BombDash)
        self.start_attack(BombDash(self))

    def slide_kick(
        self, aerial=False
    ):  # down + light: slide kick (in the air: slam down first)
        self.start_attack(SlideKick(self, aerial))

    def throw_bomb(
        self,
    ):  # neutral + light: lob a small bomb that bounces once, then goes off
        def fire(owner):
            owner.effects.append(
                Bomb(owner, owner.x + 16 * owner.facing, owner.y - 4, owner.facing)
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=8,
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
