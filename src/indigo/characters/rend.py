import math

import indigo.game.game as _game
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box


class FrenzyDive(Move):
    """Frenzy Dive: rise with an upward hit, then slam straight down until you touch the floor.
    If the slam connects with a *person*, Rend is thrown back and up slightly while the victim is spiked."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 6
        self.fall_frames = 0
        self.rise = self.add_hitbox(
            Hitbox(
                owner, 60, 100, (10, -25), damage=4, kbx=9, kby=10, angle=80, stun=12
            )
        )
        self.dive = self.add_hitbox(
            Hitbox(
                owner, 100, 50, (20, 25), damage=9, kbx=12, kby=25, angle=-75, stun=20
            )
        )

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        for hb in self.hitboxes:
            hb.place(o.x, o.y, self.facing)

        if self.state == "startup":
            if self.timer <= 0:
                self.state, self.timer = "rise", 12
                o.NoGravTimer = 12  # clean, controlled ascent
                o.y_velocity = -17
                o.x_velocity = 5 * self.facing
                self.rise.set_active(True)

        elif self.state == "rise":
            self.rise.check(targets, self.facing)
            if self.timer <= 0:
                self.state = "slam"
                self.rise.set_active(False)
                self.dive.set_active(True)
                o.x_velocity = 3 * self.facing

        elif self.state == "slam":
            self.fall_frames += 1
            o.y_velocity = 30
            if self.dive.check(targets, self.facing):
                # Hit something that isn't the floor: bounce back and up, victim already got spiked
                o.x_velocity = -6 * self.facing
                o.y_velocity = -7
                o.NoGravTimer = 0
                self.end(recovery=10)
                return
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
                self.dive.set_active(False)
                self.state, self.timer = "recovery", 12

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class Pierce(Move):
    """Pierce: spike below and in front of the player. Hits things on the same level, mostly things a bit below.
    aerial=True slams the owner to the ground first, and the spike only starts once they land."""

    def __init__(self, owner, aerial=False):
        super().__init__(owner)
        self.fall_frames = 0
        if aerial:
            self.state, self.timer = "slam", 0
            owner.x_velocity = 0
        else:
            self.state, self.timer = "startup", 10
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner, 100, 50, (35, 20), damage=10, kbx=10, kby=8, angle=82, stun=14
            )
        )
        self.fall_hitbox = None
        if aerial:
            # A small, weak hitbox around Rend while he descends.
            self.fall_hitbox = self.add_hitbox(
                Hitbox(
                    owner, 50, 50, (0, 0),
                    damage=1, kbx=1.5, kby=2, angle=90, stun=5
                )
            )
            self.fall_hitbox.set_active(True)

    def update(self, targets):
        o = self.owner

        if self.state == "slam":
            self.fall_frames += 1
            o.y_velocity = 16
            if self.fall_hitbox is not None:
                self.fall_hitbox.place(o.x, o.y, self.facing)
                self.fall_hitbox.check(targets, self.facing)
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
                if self.fall_hitbox is not None:
                    self.fall_hitbox.set_active(False)
                self.state, self.timer = "startup", 6
            return

        self.timer -= 1
        if self.state == "startup" and self.timer <= 0:
            self.state, self.timer = "active", 4
            self.hitbox.set_active(True)
        elif self.state == "active" and self.timer <= 0:
            self.state, self.timer = "recovery", 16
            self.hitbox.set_active(False)
        elif self.state == "recovery" and self.timer <= 0:
            self.end()
            return

        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class RendGrapple(Move):
    """Hook upward and outward. Pull fighters to Rend, or pull Rend to a wall and launch upward."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "throw", 42
        self.hook_x, self.hook_y = owner.x, owner.y - 8
        self.hook_y_velocity = -18
        self.hook_gravity = 1.5
        self.target = None
        self.anchor = None
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 16, 16, (0, 0), damage=2, kbx=3, kby=3, angle=45, stun=6)
        )
        self.hitbox.on_hit = self._connected
        self.hitbox.set_active(True)

    def _connected(self, target):
        self.target = target

    def update(self, targets):
        o = self.owner
        if self.state == "throw":
            self.timer -= 1
            old_hook_x, old_hook_y = self.hook_x, self.hook_y
            self.hook_x += 9 * self.facing
            self.hook_y += self.hook_y_velocity
            self.hook_y_velocity += self.hook_gravity
            self.hitbox.place(self.hook_x, self.hook_y, 1)
            self.hitbox.check(targets, self.facing)
            if self.target is not None:
                self.state, self.timer = "pull_enemy", 36
                self.hitbox.set_active(False)
            elif _game.level.is_solid(self.hook_x, self.hook_y):
                self.anchor = (old_hook_x, old_hook_y)
                self.state, self.timer = "pull_self", 45
                self.hitbox.set_active(False)
            elif self.timer <= 0:
                self.end(recovery=8)
        elif self.state == "pull_enemy":
            if self.target is None:
                self.end(recovery=8)
                return
            dx, dy = o.x - self.target.x, o.y - self.target.y
            distance = math.hypot(dx, dy) or 1
            self.target.x_velocity = dx / distance * 15
            self.target.y_velocity = dy / distance * 15
            self.timer -= 1
            if distance <= 32 or self.timer <= 0:
                self.end(recovery=10)
        elif self.state == "pull_self":
            dx, dy = self.anchor[0] - o.x, self.anchor[1] - o.y
            distance = math.hypot(dx, dy) or 1
            # Bias the pull strongly upward instead of pulling mostly horizontally.
            pull_x, pull_y = dx * 0.4, dy * 1.5
            pull_length = math.hypot(pull_x, pull_y) or 1
            o.x_velocity = pull_x / pull_length * 16
            o.y_velocity = pull_y / pull_length * 16
            o.NoGravTimer = 2
            self.timer -= 1
            if distance <= 28 or self.timer <= 0:
                o.x_velocity *= 0.35
                o.y_velocity = -14
                o.NoGravTimer = 0
                self.end(recovery=8)


class Consume(Move):
    """Consume: stand still and charge power (capped). Press heavy again to STORE the charge, or get hit and it's lost.
    Pressing neutral+heavy while a charge is stored (release=True) detonates it around Rend in every direction.
    The longer it was charged, the bigger, stronger and stunnier the burst."""

    MAX_CHARGE = 120  # frames (1.5 seconds at 60fps)

    def __init__(self, owner, release=False):
        super().__init__(owner)
        self.charge = 0
        self.hitbox = None
        if release:
            self.charge = owner.stored_charge
            owner.stored_charge = 0
            power = self.charge / self.MAX_CHARGE  # 0.0 -> 1.0
            size = int(80 + 160 * power)
            kb = 6 + 12 * power
            self.hitbox = self.add_hitbox(
                Hitbox(
                    owner,
                    size,
                    size,
                    (0, 0),
                    damage=4 + 12 * power,
                    kbx=kb,
                    kby=kb,
                    angle=0,
                    stun=int(10 + 20 * power),
                    mode="radial",
                )
            )
            self.state, self.timer = "windup", 5
        else:
            self.state, self.timer = "charge", 0

    def update(self, targets):
        o = self.owner

        if self.state == "charge":
            # `self.charge > 0` skips the very frame the move began, which still has that same press in it
            if self.charge > 0 and o.pressed("heavy"):
                o.stored_charge = self.charge
                self.end(recovery=6)
                return
            self.charge = min(self.charge + 1, self.MAX_CHARGE)
            return

        self.timer -= 1
        if self.state == "windup" and self.timer <= 0:
            self.state, self.timer = "burst", 20
            self.hitbox.set_active(True)
        elif self.state == "burst" and self.timer <= 0:
            self.state, self.timer = "recovery", 14
            self.hitbox.set_active(False)
        elif self.state == "recovery" and self.timer <= 0:
            self.end()
            return

        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class Rend(Player):
    title = "Rend"
    blurb = "Cursed Swordsman"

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
        self.stored_charge = 0  # Consume charge waiting to be released (in frames)

    BAR_WIDTH = 100

    def make_hud(self, x, y):  # a bar showing the charge Consume has stored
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
        self.fill = Box(
            1, 10, PLAYER_COLOURS[self.slot], self.bar_left, y
        )  # made after `back`, so it draws on top
        self.hud_sprites = [back, self.fill]

    def update_hud(self):
        move = self.current_attack
        charging = isinstance(move, Consume) and move.state == "charge"
        charge = (
            move.charge if charging else self.stored_charge
        )  # live while charging, then the stored amount once it's locked in
        self.fill.alpha = (
            140 if charging else 255
        )  # slightly see-through until it's stored
        width = max(1, self.BAR_WIDTH * charge / Consume.MAX_CHARGE)
        self.fill.width = width
        self.fill.x = (
            self.bar_left + width / 2
        )  # sprites sit by their centre, so slide it to keep the left edge still

    def reset_state(self):
        super().reset_state()
        self.stored_charge = 0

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
                self.pierce(aerial=not grounded)
            elif up:
                self.frenzy_dive()
            elif side:
                self.grapple()
            else:
                self.consume()
        else:
            if down:
                if grounded:
                    self.jab()
                else:
                    self.pogo()
            elif up:
                self.poke()
            elif side:
                self.slash()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise a normal stab
                if not self.try_riposte(targets):
                    self.stab()

    # ---------------- HEAVY ----------------

    def frenzy_dive(self):
        self.start_attack(FrenzyDive(self))

    def pierce(self, aerial=False):
        self.start_attack(Pierce(self, aerial))

    def consume(self):
        # Charge stored? release it. Otherwise start charging.
        self.start_attack(Consume(self, release=self.stored_charge > 0))

    def grapple(self):
        self.start_attack(RendGrapple(self))

    def throw_stone(self):
        # Inverse knockback: victims are dragged TOWARDS Rend instead of away
        def fire(owner):
            stone = Hitbox(
                owner,
                14,
                14,
                (0, 0),
                damage=3,
                kbx=6,
                kby=4,
                angle=15,
                stun=8,
                mode="pull",
            )
            Projectile(
                owner.x + 20 * owner.facing,
                owner.y,
                owner.facing,
                speed=12,
                lifetime=45,
                hitbox=stone,
            )

        # active=0 means the move itself never hits, it only spawns the stone
        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=6,
                active=0,
                recovery=12,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    # ---------------- LIGHT ----------------

    def jab(
        self,
    ):  # down + light (grounded): slow-ish, close range, launches almost straight up
        self.start_attack(
            Attack(
                self,
                width=40,
                height=50,
                offset=(25, -5),
                startup=8,
                active=4,
                recovery=10,
                damage=7,
                knockbackx=10,
                knockbacky=10,
                angle=80,
                stun=14,
            )
        )

    def slash(self):  # side + light: simple sideways hit, slightly up
        self.start_attack(
            Attack(
                self,
                width=60,
                height=40,
                offset=(40, 0),
                startup=3,
                active=4,
                recovery=8,
                damage=5,
                knockbackx=13,
                knockbacky=7,
                angle=25,
                stun=10,
            )
        )

    def stab(self):  # neutral + light: slash, but angled further up and +1 damage
        self.start_attack(
            Attack(
                self,
                width=60,
                height=40,
                offset=(40, 0),
                startup=3,
                active=4,
                recovery=2,
                damage=6,
                knockbackx=9,
                knockbacky=9,
                angle=55,
                stun=10,
            )
        )

    def poke(self):  # up + light: a broad upward slash in front of Rend
        self.start_attack(
            Attack(
                self,
                width=68,
                height=42,
                offset=(34, -22),
                startup=4,
                active=4,
                recovery=9,
                damage=5,
                knockbackx=10,
                knockbacky=11,
                angle=65,
                stun=12,
            )
        )

    def pogo(
        self,
    ):  # down + light (aerial): downward slash that bounces Rend upward if it hits someone
        def bounce(owner):
            owner.y_velocity = -10

        self.start_attack(
            Attack(
                self,
                width=40,
                height=45,
                offset=(0, 28),
                startup=3,
                active=10,
                recovery=8,
                damage=4,
                knockbackx=6,
                knockbacky=6,
                angle=-80,
                stun=10,
                on_connect=bounce,
            )
        )
