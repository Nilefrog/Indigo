import math

from indigo.Controls import PLAYER_COLOURS
from indigo.GameSnake import Particles, Box, Screen, Text, Stage
import indigo.game.game as _game
from indigo.game.combat.hitbox import Hitbox, _NoReflect
from indigo.game.combat.move import Move
from indigo.game.combat.attack import Attack
from indigo.game.player import Player, COYOTE_TIME
from indigo.game.combat.projectile import Projectile, projectiles

BARREL_RESPAWN_SECONDS = (
    8  # how long until it falls back in after destruction / leaving the stage
)


class Shockwave:
    """Two flat hitboxes on the ground, one each side of a point. Everything it hits is thrown outwards AND upwards."""

    def __init__(self, owner, x, y, big):
        self.x, self.y = x, y
        if big:
            w, h, damage, kbx, kby, stun, self.life = 170, 56, 14, 13, 15, 24, 8
        else:
            w, h, damage, kbx, kby, stun, self.life = 70, 36, 5, 7, 8, 12, 6
        off_y = 15 - h / 2  # sits on the floor, level with the bottom of the barrel
        self.right = Hitbox(
            owner,
            w,
            h,
            (w / 2 - 10, off_y),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=65,
            stun=stun,
        )
        self.left = Hitbox(
            owner,
            w,
            h,
            (-(w / 2 - 10), off_y),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=65,
            stun=stun,
        )
        self.left.already_hit = (
            self.right.already_hit
        )  # someone standing in the middle is only hit once
        for hb in (self.right, self.left):
            hb.projectile = owner.barrel
            hb.set_active(True)
        self.done = False
        Particles.burst(
            x,
            y + 15,
            count=28 if big else 10,
            colour=[(210, 200, 180), (160, 150, 130)],
            direction=0,
            spread=150,
            speed=(2, 7 if big else 4),
            life=(10, 22),
            size=(2, 4),
            gravity=0.2,
        )

    def update(self, targets):
        self.right.place(self.x, self.y, 1)
        self.left.place(self.x, self.y, 1)
        self.right.check(
            targets, 1
        )  # facing 1 / -1: each side knocks its victims AWAY from the middle
        self.left.check(targets, -1)
        self.life -= 1
        if self.life <= 0:
            self.delete()

    def delete(self):
        self.right.delete()
        self.left.delete()
        self.done = True


class Barrel:
    """Rex's barrel. Nobody but Rex can touch it: enemy attacks only ever look at players, so they pass straight through.
    mode:  idle | jump | thrown | hop | slam | ship"""

    W, H = 26, 30
    GRAVITY = 0.4

    def __init__(self, owner, x, y):
        self.owner = owner
        self.spawn = (x, y)
        colour = PLAYER_COLOURS[
            (owner.slot or 0) % len(PLAYER_COLOURS)
        ]  # matches its player's colour
        self.box = Box(
            self.W,
            self.H,
            colour,
            x,
            y,
            border=3,
            border_colour="black",
            radius=5,
            fixed=False,
        )
        self.vx = self.vy = 0
        self.dir = 1
        self.mode = "idle"
        self.grounded = False
        self.held = False
        self.jump_locked = False  # jumped while being carried: can't jump again until it has been thrown
        self.up_locked = False  # caught it with the up special: can't up-special again until it has been thrown
        self.slam_big = False
        self.health = 3
        self.respawn_timer = 0
        self.timer_text = None
        self.waves = []
        self.health_bar_back = Box(
            34,
            6,
            "black",
            x,
            y - 23,
            alpha=190,
            border=1,
            border_colour="black",
            radius=2,
            fixed=False,
        )
        self.health_bar_fill = Box(28, 3, (100, 225, 135), x, y - 23, fixed=False)
        # contact damage while it's flying around. projectile=self means a parry bounces the barrel back instead of stunning Rex
        self.hit_jump = Hitbox(
            owner, 30, 34, (0, 0), damage=1, kbx=2, kby=18, angle=90, stun=15
        )
        self.hit_throw = Hitbox(
            owner, 32, 36, (0, 0), damage=8, kbx=9, kby=7, angle=30, stun=14
        )
        self.hit_throw.on_hit = self._throw_connected
        for hb in (self.hit_jump, self.hit_throw):
            hb.projectile = self

    # ---------------- asking about it ----------------

    def rect(self):
        return self.box._hitbox_rect()

    def _update_health_bar(self):
        visible = self.respawn_timer <= 0 and self.health > 0
        self.health_bar_back.visible = visible
        self.health_bar_fill.visible = visible
        if not visible:
            return
        x = self.box.x
        y = self.box.y - self.H / 2 - 8
        self.health_bar_back.go_to(x, y)
        width = 28 * self.health / 3
        self.health_bar_fill.width = max(1, width)
        self.health_bar_fill.go_to(x - 14 + width / 2, y)

    def can_grab(self):
        return (
            not self.held
            and self.respawn_timer == 0
            and self.mode in ("idle", "jump", "thrown")
        )

    def can_jump(self):
        return (
            not self.held
            and self.respawn_timer == 0
            and self.mode == "idle"
            and self.grounded
        )

    # ---------------- things Rex can make it do ----------------

    def grab(self):
        self.held = True
        self.mode = "idle"
        self.vx = self.vy = 0

    def release(self, vx=0, vy=0, mode="idle", direction=None):
        self.held = False
        self.jump_locked = False  # leaving Rex's hands (thrown, dropped, slammed...) unlocks its jump...
        self.up_locked = False  # ...and his up special
        self.vx, self.vy, self.mode = vx, vy, mode
        if direction is not None:
            self.dir = direction

    def drop(self):
        if self.held:
            self.release()

    def throw(self, direction):
        o = self.owner
        self.box.go_to(o.x + 18 * direction, o.y - 8)
        self.release(13 * direction, -5, "thrown", direction)

    def jump(self):
        self.vy = -12
        self.mode = "jump"
        self.grounded = False

    def slam(self):
        """Airborne: plunge straight down, small shockwave. On the ground: hop up first, then a BIG shockwave."""
        if self.held or self.respawn_timer > 0 or self.mode in ("hop", "slam", "ship"):
            return False
        if self.grounded:
            self.mode, self.vy, self.slam_big = "hop", -9, True
            self.grounded = False
        else:
            self.mode, self.slam_big = "slam", False
        self.vx = 0
        return True

    def make_wave(self, big):
        self.waves.append(Shockwave(self.owner, self.box.x, self.box.y, big))

    def reflect(self, parrier):  # each parry damages the barrel; the third destroys it
        self.health -= 1
        if self.health <= 0:
            self._fell_off(destroyed=True)
            return
        self.dir = -self.dir
        self.vx, self.vy, self.mode = 6 * self.dir, -6, "idle"
        self._update_health_bar()

    def _throw_connected(
        self, target
    ):  # a thrown barrel stops dead when it hits someone
        self.vx *= 0.2
        self.mode = "idle"

    # ---------------- every frame ----------------

    def update(self, targets):
        o = self.owner
        for wave in self.waves[:]:
            wave.update(targets)
            if wave.done:
                self.waves.remove(wave)

        if self.respawn_timer > 0:
            self._tick_respawn()
            return
        if (
            self.mode == "ship"
        ):  # the Ship moves it around (but if that drags it fully into the ground, it's destroyed)
            if self._buried():
                self._fell_off(destroyed=True)
            self._update_health_bar()
            return
        if self.held:
            self.box.go_to(o.x, o.y - 30)
            self.vx = self.vy = 0
            self.grounded = False
            self.hit_jump.set_active(False)
            self.hit_throw.set_active(False)
            self._update_health_bar()
            return

        self._physics()
        self.hit_jump.set_active(self.mode == "jump")
        self.hit_throw.set_active(self.mode == "thrown")
        for hb in (self.hit_jump, self.hit_throw):
            hb.place(self.box.x, self.box.y, 1)
        self.hit_jump.check(targets, 1)
        self.hit_throw.check(targets, self.dir)

        if self._buried():
            self._fell_off(destroyed=True)
        elif _game.level.touching(self.box, "Z"):
            self._fell_off()
        self._update_health_bar()

    def _physics(self):
        b = self.box
        old_x, old_y = b.x, b.y

        if self.mode == "slam":
            self.vy = 22
        else:
            self.vy = min(self.vy + self.GRAVITY, 20)
        if (
            self.mode == "hop" and self.vy >= 0
        ):  # reached the top of the hop: now slam it down
            self.mode = "slam"

        b.x += self.vx
        if _game.level.touching(b):
            b.x = old_x
            self.vx = -self.vx * 0.3
        b.y += self.vy
        landed = False
        if _game.level.touching(b):
            b.y = old_y
            landed = self.vy > 0
            self.vy = 0
            self.grounded = landed
        else:
            self.grounded = False

        friction = 0.9 if self.grounded else 0.05
        if self.vx > 0:
            self.vx = max(0, self.vx - friction)
        elif self.vx < 0:
            self.vx = min(0, self.vx + friction)

        if landed:
            if self.mode == "slam":
                self.make_wave(self.slam_big)
            if self.mode in ("jump", "thrown", "slam", "hop"):
                self.mode = "idle"

    def _buried(self):
        """True if the barrel is completely inside solid terrain (it can't get out of there by itself)."""
        r = self.rect()
        points = [
            (r.left + 2, r.top + 2),
            (r.right - 2, r.top + 2),
            (r.left + 2, r.bottom - 2),
            (r.right - 2, r.bottom - 2),
            r.center,
        ]
        return all(_game.level.is_solid(x, y) for x, y in points)

    def _fell_off(self, destroyed=False):
        if destroyed:  # a little puff of splinters where it was
            Particles.burst(
                self.box.x,
                self.box.y,
                count=14,
                colour=[(120, 80, 45), (200, 160, 100)],
                speed=(2, 6),
                life=(12, 25),
                size=(2, 4),
                gravity=0.2,
            )
        self.respawn_timer = BARREL_RESPAWN_SECONDS * Screen.fps
        self.box.visible = False
        self.health_bar_back.visible = False
        self.health_bar_fill.visible = False
        self.vx = self.vy = 0
        self.mode = "idle"
        self.grounded = False
        colour = PLAYER_COLOURS[(self.owner.slot or 0) % len(PLAYER_COLOURS)]
        self.timer_text = Text("", 0, 36, 40, colour, outline=3)

    def _tick_respawn(self):
        self.respawn_timer -= 1
        if self.timer_text is None:
            self.timer_text = Text(
                "",
                0,
                36,
                40,
                PLAYER_COLOURS[(self.owner.slot or 0) % len(PLAYER_COLOURS)],
                outline=3,
            )
        screen_x = (
            self.spawn[0] - Stage.camera.x + Screen.width / 2
        )  # where on screen it will drop in
        self.timer_text.go_to(max(60, min(Screen.width - 60, screen_x)), 36)
        self.timer_text.text = f"BARREL  {self.respawn_timer / Screen.fps:.1f}"
        if self.respawn_timer <= 0:
            self.timer_text.delete()
            self.timer_text = None
            self.box.go_to(
                self.spawn[0], max(48, Stage.camera.y - Screen.height / 2 + 10)
            )  # from the top of the screen
            self.box.visible = True
            self.health = 3
            self.vx = self.vy = 0
            self.mode = "idle"
            self._update_health_bar()

    def delete(self):
        self.box.delete()
        self.health_bar_back.delete()
        self.health_bar_fill.delete()
        self.hit_jump.delete()
        self.hit_throw.delete()
        for wave in self.waves:
            wave.delete()
        if self.timer_text is not None:
            self.timer_text.delete()


class Ship:
    """A big projectile that sails across the whole screen at the height Rex launched it from. It can carry the barrel."""

    SPEED = 13

    def __init__(self, owner, y, direction, barrel=None):
        left = Stage.camera.x - Screen.width / 2
        right = Stage.camera.x + Screen.width / 2
        start = left - 120 if direction > 0 else right + 120
        distance = Screen.width + 240
        hull = Hitbox(
            owner, 170, 64, (0, 0), damage=10, kbx=17, kby=6, angle=20, stun=22
        )
        self.projectile = Projectile(
            start,
            y,
            direction,
            speed=self.SPEED,
            lifetime=int(distance / self.SPEED) + 2,
            hitbox=hull,
            pierce=True,
            ignore_tiles=True,
        )
        self.vis = Box(
            170,
            56,
            (120, 80, 45),
            start,
            y,
            border=4,
            border_colour=PLAYER_COLOURS[(owner.slot or 0) % len(PLAYER_COLOURS)],
            radius=10,
            fixed=False,
        )
        self.barrel = barrel
        self.done = False

    def _unload(self, p):
        b = self.barrel
        self.barrel = None
        b.release(
            3 * p.facing, -4, "thrown", p.facing
        )  # hops off the ship, carrying a little of its momentum

    def update(self, targets):
        p = self.projectile
        if (
            self.barrel is not None and self.barrel.respawn_timer > 0
        ):  # it was destroyed on the way: nothing left to carry
            self.barrel = None
        if p not in projectiles:  # sailed off the end of the screen
            if self.barrel is not None:
                self._unload(p)
            self.vis.delete()
            self.done = True
            return
        lead = (
            p.speed * p.facing
        )  # ships update before projectiles do, so draw it one step ahead to stay lined up
        self.vis.go_to(p.x + lead, p.y)
        if self.barrel is not None:
            self.barrel.box.go_to(p.x + lead, p.y - 45)
            self.barrel._update_health_bar()
            if (
                p.x - Stage.camera.x
            ) * p.facing >= 0:  # reached the middle of the screen: the barrel gets off
                self._unload(p)

    def delete(self):
        self.vis.delete()


class RexLunge(Move):
    """A small lunge with a weak jab. If the barrel is within reach the lunge stops and Rex picks it up."""

    STARTUP, LUNGE, RECOVERY = 3, 8, 6

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.picked = False
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 30, 30, (22, 0), damage=4, kbx=7, kby=6, angle=35, stun=9)
        )

    def update(self, targets):
        o, b, f = self.owner, self.owner.barrel, self.frame
        self.frame += 1
        self.hitbox.place(o.x, o.y, self.facing)

        if not self.picked and b.can_grab():
            reach = o._hitbox_rect().inflate(18, 8).union(self.hitbox.zone._rect())
            if b.rect().colliderect(reach):
                b.grab()
                self.picked = True
                if hasattr(o, "ship_cooldown"):
                    o.ship_cooldown = 0
                o.x_velocity = 0
                self.frame = max(
                    self.frame, self.STARTUP + self.LUNGE
                )  # skip the rest of the lunge, keep the recovery

        if not self.picked and self.STARTUP <= f < self.STARTUP + self.LUNGE:
            self.hitbox.set_active(True)
            o.x_velocity = 7 * self.facing
            self.hitbox.check(targets, self.facing)
        else:
            self.hitbox.set_active(False)

        if self.frame >= self.STARTUP + self.LUNGE + self.RECOVERY:
            self.end()


class Tentacles(Move):
    """Three tentacles burst up in front of Rex one after another. Long recovery, spikes UP very hard."""

    START, STAGGER, ACTIVE, TOTAL = 10, 4, 10, 60

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.tents = [
            self.add_hitbox(
                Hitbox(
                    owner,
                    18,
                    20,
                    (34 + 30 * i, 0),
                    damage=7,
                    kbx=2,
                    kby=14,
                    angle=88,
                    stun=24,
                )
            )
            for i in range(3)
        ]

    def update(self, targets):
        o = self.owner
        for i, tent in enumerate(self.tents):
            age = self.frame - (self.START + i * self.STAGGER)
            if 0 <= age < self.ACTIVE:
                tent.set_active(True)
                height = min(90, 30 + 20 * age)  # it grows up out of the floor
                tent.zone.height = height
                tent.offset = (tent.offset[0], 12 - height / 2)
            else:
                tent.set_active(False)
            tent.place(o.x, o.y, self.facing)
            tent.check(targets, self.facing)
        self.frame += 1
        if self.frame >= self.TOTAL:
            self.end()


class BarrelDash(Move):
    """Dash hard at the barrel. If Rex is carrying it he throws it straight up first, waits a moment, THEN dashes to it and
    catches it again. Having done that, he can't up-special again until he has thrown the barrel."""

    def __init__(self, owner, throw_first):
        super().__init__(owner)
        self.catch = throw_first  # carrying it = it gets caught again at the end (and the up special is used up until it's thrown)
        self.state, self.timer = ("throw", 6) if throw_first else ("dash", 30)

    def update(self, targets):
        o, b = self.owner, self.owner.barrel
        self.timer -= 1

        if self.state == "throw":
            o.x_velocity = 0
            o.y_velocity = 0
            if self.timer <= 0:
                b.release(0, -17, "jump")
                self.state, self.timer = "wait", 18

        elif self.state == "wait":
            o.x_velocity = 0
            o.y_velocity = 0
            if self.timer <= 0:
                self.state, self.timer = "dash", 30

        elif self.state == "dash":
            dx, dy = b.box.x - o.x, b.box.y - o.y
            dist = math.hypot(dx, dy) or 1
            if dist < 24 or self.timer <= 0 or b.respawn_timer > 0:
                o.x_velocity *= 0.3
                o.y_velocity = 0
                if (
                    self.catch and dist < 40 and b.can_grab()
                ):  # made it: catch the barrel
                    b.grab()
                    b.up_locked = True
                    if hasattr(o, "ship_cooldown"):
                        o.ship_cooldown = 0
                self.state, self.timer = "recovery", 8
            else:
                o.x_velocity = dx / dist * 18
                o.y_velocity = dy / dist * 18
                o.NoGravTimer = 2

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class BarrelSlamHeld(Move):
    """Slam to the ground WITH the barrel. A big shockwave goes off where you land and the barrel is left there."""

    def __init__(self, owner):
        super().__init__(owner)
        self.fall_frames = 0
        self.timer = 0
        if (
            owner.coyote_time == COYOTE_TIME
        ):  # on the ground: hop up first, same as the barrel does
            self.state = "hop"
            owner.y_velocity = -9
        else:
            self.state = "slam"

    def update(self, targets):
        o, b = self.owner, self.owner.barrel
        if self.state == "hop":
            self.fall_frames += 1
            if o.y_velocity >= 0 or self.fall_frames > 30:
                self.state, self.fall_frames = "slam", 0
        elif self.state == "slam":
            self.fall_frames += 1
            o.x_velocity = 0
            o.y_velocity = 18
            if o.coyote_time == COYOTE_TIME or self.fall_frames > 120:
                b.release()
                b.box.go_to(o.x, o.y - 3)
                b.make_wave(True)
                self.state, self.timer = "recovery", 14
        elif self.state == "recovery":
            self.timer -= 1
            if self.timer <= 0:
                self.end()


class CaptnRex(Player):
    title = "Cap'n Rex"
    blurb = "Cutlass, tentacles, and a trusty barrel he throws, rides and slams."

    SHIP_COOLDOWN = 300  # five seconds after launching the ship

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
        spots = currentLevel.find("b")  # the barrel starts where the stage has a "b"
        bx, by = spots[0] if spots else (self.x, self.y)
        self.barrel = Barrel(self, bx, by)
        self.effects = []  # ships in the air
        self.ship_cooldown = 0

    # ---------------- passive: the barrel ----------------

    def handle_movement(self, currentLevel):
        if self.ship_cooldown > 0:
            self.ship_cooldown -= 1
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        self.barrel.update(targets)
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def on_hit(self):
        super().on_hit()
        self.barrel.drop()  # knocked out of his hands

    def reset_state(self):
        super().reset_state()
        self.ship_cooldown = 0
        self.barrel.drop()

    def cleanup(self):
        self.barrel.delete()
        for effect in self.effects:
            effect.delete()
        self.effects = []

    def make_hud(self, x, y):
        self.hud_tick = 0  # counts frames, so the THROW warning can blink
        self.hud_icon = Box(
            16,
            18,
            PLAYER_COLOURS[self.slot],
            x - 70,
            y,
            border=2,
            border_colour="black",
            radius=3,
        )
        self.hud_label = Text("BARREL", x, y, 16, (255, 255, 255), outline=2)
        self.hud_sprites = [self.hud_icon, self.hud_label]

    def update_hud(self):
        b = self.barrel
        self.hud_tick += 1
        if b.respawn_timer > 0:
            text, colour = (
                f"BARREL BACK IN {b.respawn_timer / Screen.fps:.1f}s",
                (255, 170, 60),
            )
        elif b.held:
            jump_ready, up_ready = not b.jump_locked, not b.up_locked
            if jump_ready and up_ready:
                text, colour = "JUMP/UP", (110, 220, 130)  # green: both
            elif jump_ready:
                text, colour = "JUMP", (255, 210, 70)  # gold: only the jump
            elif up_ready:
                text, colour = "UP", (170, 90, 255)  # purple: only the up special
            else:
                text = "THROW"  # nothing left: blink red / dark red
                colour = (240, 60, 60) if (self.hud_tick // 8) % 2 else (120, 0, 0)
        else:
            text, colour = "BARREL", (255, 255, 255)
        self.hud_label.text, self.hud_label.colour = text, colour
        self.hud_icon.x = self.hud_label.x - self.hud_label.width / 2 - 14
        self.hud_icon.alpha = 70 if b.respawn_timer > 0 else 255

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        jumpward = (self.barrel.held and self.jump_charges == 0) and (
            self.jump_buffer == 4
        )
        if not (heavy or light or jumpward):
            return

        grounded = self.coyote_time == COYOTE_TIME
        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")
        if jumpward:
            self.barrel_jump()
            return
        if heavy:
            if down:
                self.barrel_slam()
            elif up:
                self.barrel_dash()
            elif side:
                self.ship()
            else:
                self.barrel_jump()
        else:
            if self.barrel.held:
                # While carrying it, each light direction gives the barrel a different throw.
                if down:
                    self.throw_barrel(0, 12)  # straight down
                elif up:
                    self.throw_barrel(0, -13)  # straight up
                elif side:
                    self.throw_barrel(13 * self.facing, -5)  # normal forward throw
                else:
                    self.throw_barrel(
                        7 * self.facing, -2
                    )  # a short, gentle forward toss
            elif down:
                if grounded:
                    self.tentacles()
                else:
                    self.cutlass_down()
            elif up:
                self.cutlass_up()
            elif side:
                self.blade_wave()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise lunge for the barrel.
                if not self.try_riposte(targets):
                    self.lunge_grab()

    # ---------------- HEAVY (all about the barrel) ----------------

    def barrel_jump(
        self,
    ):  # neutral + heavy: the barrel jumps. Holding it? Rex jumps WITH it (once, until it's thrown)
        b = self.barrel
        if b.held:
            if b.jump_locked:
                return

            def fire(owner):
                owner.y_velocity = -13
                owner.NoGravTimer = 0
                b.jump_locked = True
        else:
            if not b.can_jump():
                return

            def fire(owner):
                b.jump()

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=3,
                active=0,
                recovery=4,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def barrel_slam(
        self,
    ):  # down + heavy: slam the barrel (or slam WITH it). Shockwaves always launch upward
        b = self.barrel
        if b.held:
            self.start_attack(BarrelSlamHeld(self))
            return
        if b.respawn_timer > 0 or b.mode in ("hop", "slam", "ship"):
            return

        def fire(owner):
            b.slam()

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=5,
                active=0,
                recovery=10,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def barrel_dash(
        self,
    ):  # up + heavy: dash to the barrel (carrying it? throw it up, dash after a moment, catch it, up special used until thrown)
        b = self.barrel
        if b.held and b.up_locked:  # already used it on this barrel
            return
        if not b.held and (b.respawn_timer > 0 or b.mode == "ship"):
            return
        self.start_attack(BarrelDash(self, b.held))

    def ship(
        self,
    ):  # side + heavy: a ship crosses the screen at Rex's height. Holding the barrel? It rides along
        if getattr(self, "ship_cooldown", 0) > 0:
            return
        direction, y, b = (
            self.facing,
            self.y,
            self.barrel,
        )  # y is captured NOW: the height he was at when he started

        def fire(owner):
            aboard = b if b.held else None
            if aboard:
                aboard.release(0, 0, "ship")
            if isinstance(owner, CaptnRex):
                owner.ship_cooldown = CaptnRex.SHIP_COOLDOWN
            owner.effects.append(Ship(owner, y, direction, aboard))

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=24,
                active=0,
                recovery=14,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    # ---------------- LIGHT ----------------

    def lunge_grab(
        self,
    ):  # neutral + light: small lunge that stops (and picks the barrel up) if it's in reach
        self.start_attack(RexLunge(self))

    def throw_barrel(
        self, vx=None, vy=None
    ):  # directional light while carrying the barrel; no arguments keeps the normal throw for borrowed moves
        def fire(owner):
            if owner.barrel.held:
                if vx is None or vy is None:
                    owner.barrel.throw(owner.facing)
                else:
                    owner.barrel.box.go_to(owner.x + 18 * owner.facing, owner.y - 8)
                    owner.barrel.release(vx, vy, "thrown", owner.facing)

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=4,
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

    def cutlass_up(self):  # up + light: upward cutlass swing
        self.start_attack(
            Attack(
                self,
                width=56,
                height=84,
                offset=(12, -42),
                startup=5,
                active=4,
                recovery=10,
                damage=6,
                knockbackx=7,
                knockbacky=12,
                angle=82,
                stun=12,
            )
        )

    def blade_wave(
        self,
    ):  # side + light (barrel not in hand): a wave of blade energy flies out
        def fire(owner):
            wave = Hitbox(
                owner, 22, 46, (0, 0), damage=5, kbx=8, kby=6, angle=25, stun=10
            )
            Projectile(
                owner.x + 24 * owner.facing,
                owner.y - 2,
                owner.facing,
                speed=14,
                lifetime=10,
                hitbox=wave,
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

    def tentacles(
        self,
    ):  # down + light (grounded): three tentacles in front, long recovery, big upward spike
        self.start_attack(Tentacles(self))

    def cutlass_down(self):  # down + light (in the air): cutlass swung downward
        self.start_attack(
            Attack(
                self,
                width=46,
                height=54,
                offset=(8, 34),
                startup=5,
                active=6,
                recovery=9,
                damage=6,
                knockbackx=5,
                knockbacky=9,
                angle=-70,
                stun=12,
            )
        )
