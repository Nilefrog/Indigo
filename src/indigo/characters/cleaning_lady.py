import math

from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, Player
from indigo.game.rng import sim_rng
from indigo.GameSnake import Box, Text


class Lunge(Move):
    """Mop Lunge: hang in place, dash a short way with a high-stun hit, then a LONG recovery where you just fall.
    Works on the ground too, but it's at its most dangerous (and most punishable) in the air."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 14
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 50, 44, (24, 0), damage=7, kbx=14, kby=6, angle=15, stun=25)
        )

    def update(self, targets):
        o = self.owner
        self.timer -= 1

        if self.state == "startup":  # stall: no gravity, no speed
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                self.state, self.timer = "dash", 30
                self.hitbox.set_active(True)

        elif self.state == "dash":  # short, flat, fast
            o.x_velocity = 20 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                self.state, self.timer = "recovery", 20
                self.hitbox.set_active(False)
                o.x_velocity = 3 * self.facing

        elif self.state == "recovery":  # gravity is back, and so is nothing else
            if self.timer <= 0:
                self.end()
                return

        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class PoleGrapple(Move):
    """Throw a pole straight up. If it hits someone, you are pulled swiftly to where they are."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 8
        self.target = None
        self.projectile = None

    def _connected(self, target):
        self.target = target

    def update(self, targets):
        o = self.owner

        if self.state == "startup":
            # Hold position while the pole is being prepared.
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                pole = Hitbox(
                    o, 40, 70, (0, 0), damage=5, kbx=1, kby=3, angle=90, stun=24
                )
                pole.on_hit = self._connected
                self.projectile = Projectile(
                    o.x + 8 * self.facing,
                    o.y - 45,
                    self.facing,
                    speed=30,
                    lifetime=16,
                    hitbox=pole,
                    angle=90,
                )
                self.state = "flight"

        elif self.state == "flight":
            # Don't let gravity or leftover momentum carry her offstage during the cast.
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            if self.target is not None:
                self.state, self.timer = "pull", 28
            elif self.projectile not in projectiles:
                self.state, self.timer = "miss_pull", 14

        elif self.state == "miss_pull":
            self.timer -= 1
            dx = self.projectile.x - o.x
            dy = self.projectile.y - o.y
            dist = math.hypot(dx, dy) or 1
            if dist < 12 or self.timer <= 0:
                o.x_velocity *= 0.25
                o.y_velocity = min(o.y_velocity, -4)
                self.end(recovery=0)
            else:
                speed = min(8.5, dist)
                o.x_velocity = dx / dist * speed
                o.y_velocity = dy / dist * speed
                o.NoGravTimer = 2

        elif self.state == "pull":
            self.timer -= 1
            dx, dy = self.target.x - o.x, self.target.y - o.y
            dist = math.hypot(dx, dy) or 1
            if dist < 18:
                o.x = self.target.x
                o.y = self.target.y
                o.x_velocity *= 0.25
                o.y_velocity *= 0.25
                self.state, self.timer = "recovery", 10
            elif self.timer <= 0:
                # Never snap to a distant target: that can pull her straight past the blast zone.
                o.x_velocity *= 0.2
                o.y_velocity *= 0.2
                self.state, self.timer = "recovery", 10
            else:
                o.x_velocity = dx / dist * 10
                o.y_velocity = dy / dist * 10
                o.NoGravTimer = 2

        elif self.state == "recovery":
            self.timer -= 1
            if self.timer <= 0:
                self.end()


class CleaningLady(Player):
    title = "Cleaning Lady"
    blurb = "Long poles, a squirt bottle, and a trash bag that fills as she fights."

    TRASH_MAX = 100  # how much trash fills the bag
    TRASH_PER_DAMAGE = 3  # every point of damage she deals adds this much trash (so a full bag takes a while)
    BAR_WIDTH = 100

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
        self.trash = 0
        self.no_trash_timer = (
            0  # frames after emptying the bag where hits don't fill it straight back up
        )
        self.deny_timer = (
            0  # flashes the bar when you try to empty a bag that isn't full
        )
        self.hud_tick = 0
        self.used_up_special = False

    # ---------------- passive: the trash bag ----------------

    def on_dealt_hit(self, damage, target):
        if self.no_trash_timer == 0:
            self.trash = min(
                self.TRASH_MAX, self.trash + damage * self.TRASH_PER_DAMAGE
            )

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        if self.no_trash_timer > 0:
            self.no_trash_timer -= 1
        if self.deny_timer > 0:
            self.deny_timer -= 1
        super().handle_movement(currentLevel)
        grounded = self.coyote_time == COYOTE_TIME
        if grounded and not was_grounded:
            self.used_up_special = False

    def reset_state(self):
        super().reset_state()
        self.trash = 0
        self.used_up_special = False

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
        self.fill = Box(1, 10, (140, 105, 60), self.bar_left, y)
        self.label = Text(
            "TRASH BAG", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2
        )
        self.hud_sprites = [back, self.fill, self.label]

    def update_hud(self):
        self.hud_tick += 1
        full = self.trash >= self.TRASH_MAX
        width = max(1, self.BAR_WIDTH * self.trash / self.TRASH_MAX)
        self.fill.width = width
        self.fill.x = self.bar_left + width / 2
        if self.deny_timer > 0:
            self.fill.colour, self.fill.alpha = (
                (230, 60, 60),
                255,
            )  # red flash: "not full yet!"
        elif full:
            self.fill.colour = (255, 210, 70)  # gold, and pulsing
            self.fill.alpha = 255 if (self.hud_tick // 8) % 2 else 150
        else:
            self.fill.colour, self.fill.alpha = (140, 105, 60), 255
        self.label.text = "FULL!  DOWN + HEAVY" if full else "TRASH BAG"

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
                self.trash_bag()
            elif up:
                self.pole_grapple()
            elif side:
                self.lunge()
            else:
                self.squirt()
        else:
            if down:
                if grounded:
                    self.soap()
                else:
                    self.stick_down()
            elif up:
                self.pole_up()
            elif side:
                self.pole_side()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise the dashing sweep
                if not self.try_riposte(targets):
                    self.sweep_dash()

    # ---------------- sprays (shared by the squirt bottle and the trash bag) ----------------

    def spray(self, owner, angles, speed, lifetime, gravity, damage, kbx, kby, stun):
        """One little projectile per angle. speed is a (min, max) pair so no two droplets are quite the same."""
        for fan in angles:
            drop = Hitbox(
                owner,
                10,
                10,
                (0, 0),
                damage=damage,
                kbx=kbx,
                kby=kby,
                angle=30,
                stun=stun,
            )
            Projectile(
                owner.x + 18 * owner.facing,
                owner.y - 2,
                owner.facing,
                speed=speed[0] + sim_rng.random() * (speed[1] - speed[0]),
                lifetime=lifetime,
                hitbox=drop,
                angle=fan,
                gravity=gravity,
            )

    # ---------------- HEAVY ----------------

    def squirt(
        self,
    ):  # neutral + heavy: 7 small droplets, short range, they fall almost straight down
        def fire(owner):
            self.spray(
                owner,
                angles=[24, 16, 8, 0, -8, -16, -24],
                speed=(5, 7),
                lifetime=20,
                gravity=0.3,
                damage=2,
                kbx=3,
                kby=4,
                stun=6,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=8,
                active=0,
                recovery=22,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def lunge(self):  # side + heavy: the mop lunge (see Lunge)
        self.start_attack(Lunge(self))

    def pole_grapple(
        self,
    ):  # up + heavy: once per time between touching the floor
        if self.used_up_special:
            return
        self.used_up_special = True
        self.start_attack(PoleGrapple(self))

    def trash_bag(
        self,
    ):  # down + heavy: only works with a FULL bag. A much bigger squirt: 10 droplets, further, much harder
        if self.trash < self.TRASH_MAX:
            self.deny_timer = 20
            return

        def fire(owner):
            owner.trash = 0
            owner.no_trash_timer = (
                60  # so the burst's own hits don't instantly refill the bag
            )
            self.spray(
                owner,
                angles=[-20 + i * 70 / 9 for i in range(10)],
                speed=(9, 12),
                lifetime=40,
                gravity=0.12,
                damage=20,
                kbx=17,
                kby=8,
                stun=14,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=14,
                active=0,
                recovery=30,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    # ---------------- LIGHT ----------------

    def pole_side(self):  # side + light: a long thin pole straight out
        self.start_attack(
            Attack(
                self,
                width=110,
                height=12,
                offset=(64, 0),
                startup=7,
                active=4,
                recovery=7,
                damage=6,
                knockbackx=10,
                knockbacky=6,
                angle=20,
                stun=12,
            )
        )

    def pole_up(
        self,
    ):  # up + light: a long thin pole directly above her (no sideways offset)
        self.start_attack(
            Attack(
                self,
                width=12,
                height=130,
                offset=(0, -68),
                startup=7,
                active=4,
                recovery=7,
                damage=6,
                knockbackx=4,
                knockbacky=12,
                angle=90,
                stun=12,
            )
        )

    def sweep_dash(
        self,
    ):  # neutral + light: step forward a little and swing a much shorter sweep
        self.start_attack(
            Attack(
                self,
                width=34,
                height=34,
                offset=(26, 0),
                startup=4,
                active=4,
                recovery=8,
                damage=4,
                knockbackx=8,
                knockbacky=7,
                angle=35,
                stun=9,
            )
        )
        self.x_velocity = 6 * self.facing

    def soap(self):  # down + light (grounded): throw soap, very fast but weak
        def fire(owner):
            bar = Hitbox(
                owner, 12, 12, (0, 0), damage=2, kbx=3, kby=3, angle=20, stun=6
            )

            def make_slippery(target):
                target.soap_slick_timer = max(target.soap_slick_timer, 180)

            bar.on_hit = make_slippery
            Projectile(
                owner.x + 18 * owner.facing,
                owner.y,
                owner.facing,
                speed=22,
                lifetime=28,
                hitbox=bar,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=8,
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

    def stick_down(
        self,
    ):  # down + light (in the air): a downward pogo that restores her jumps on hit
        def bounce(owner):
            owner.y_velocity = -13
            owner.NoGravTimer = 0
            owner.jump_charges = owner.max_jump_charges

        self.start_attack(
            Attack(
                self,
                width=16,
                height=96,
                offset=(0, 58),
                startup=6,
                active=7,
                recovery=10,
                damage=7,
                knockbackx=3,
                knockbacky=20,
                angle=-88,
                stun=15,
                on_connect=bounce,
            )
        )
