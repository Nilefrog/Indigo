from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Sound


class BlastBouncer(Move):
    """Shoot Downward, and Launch yourself upward"""

    def __init__(self, owner, sprite_name=None):
        super().__init__(owner)
        self.owner = owner
        self.sprite_name = sprite_name
        self._player_sprite_state = None
        self.state, self.timer = "startup", 12
        self.hold_frames = 0
        self.fall_frames = 0
        self.rise = self.add_hitbox(
            Hitbox(owner, 70, 150, (0, 75), damage=7, kbx=5, kby=25, angle=-90, stun=20)
        )
        Sound.play("BlastBouncePrepare")

    def _restore_player_sprite(self):
        if self._player_sprite_state is not None:
            self.owner._costumes, self.owner.name, self.owner.costume = (
                self._player_sprite_state
            )
            self._player_sprite_state = None

    def cancel(self):
        self._restore_player_sprite()
        super().cancel()

    def update(self, targets):
        o = self.owner
        if self.sprite_name:
            if self._player_sprite_state is None:
                self._player_sprite_state = (o._costumes, o.name, o.costume)
                o._costumes = o._load_costumes(self.sprite_name)
                o.name = self.sprite_name
                o.costume = 0
            if o.held("left"):
                o.direction = 270
            elif o.held("right"):
                o.direction = 90
            else:
                o.direction = 90 if self.facing > 0 else 270

        if self.state != "hold":
            self.timer -= 1
        for hb in self.hitboxes:
            hb.place(o.x, o.y, self.facing)

        if self.state == "startup":
            self.owner.y_velocity = 0
            self.owner.x_velocity = 0
            if self.timer <= 0:
                self.state, self.timer = "hold", 60

        elif self.state == "hold":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if o.held("heavy") and self.timer > 0:
                self.hold_frames += 1
                self.rise.zone.height = 150 + self.hold_frames * 2
                self.rise.offset = (0, 75 + self.hold_frames)
                self.timer -= 1
            else:
                self.state, self.timer = "rise", 7
                o.NoGravTimer = 12
                o.y_velocity = -9
                o.x_velocity = 5 * self.facing
                self.rise.set_active(True)
                Sound.play("BlastBounceFire")

        elif self.state == "rise":
            self.rise.check(targets, self.facing)
            if self.timer <= 0:
                self.state = "recovery"
                self.rise.set_active(False)
                o.x_velocity = 3 * self.facing
                self.owner.special_ammo -= 1

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class GroundSlam(Move):
    """Slam straight down. The moment you land, a jab-shaped hit goes off on BOTH sides."""

    def __init__(self, owner, sprite_name=None):
        super().__init__(owner)
        self.state, self.timer = "slam", 0
        self.fall_frames = 0
        self.sprite_name = sprite_name
        self._player_sprite_state = None
        owner.x_velocity = 0
        self.right = self.add_hitbox(
            Hitbox(owner, 40, 50, (25, -5), damage=7, kbx=13, kby=13, angle=80, stun=10)
        )
        self.left = self.add_hitbox(
            Hitbox(
                owner, 40, 50, (-25, -5), damage=7, kbx=13, kby=13, angle=80, stun=10
            )
        )
        self.left.already_hit = (
            self.right.already_hit
        )  # the same set, so someone standing in the middle is only hit once

    def _restore_player_sprite(self):
        if self._player_sprite_state is not None:
            self.owner._costumes, self.owner.name, self.owner.costume = (
                self._player_sprite_state
            )
            self._player_sprite_state = None

    def cancel(self):
        self._restore_player_sprite()
        super().cancel()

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
        if self.state == "startup" and self.timer <= 0:
            self.state, self.timer = "active", 4
            self.right.set_active(True)
            self.left.set_active(True)
        elif self.state == "active" and self.timer <= 0:
            self.state, self.timer = "recovery", 10
            self.right.set_active(False)
            self.left.set_active(False)
        elif self.state == "recovery" and self.timer <= 0:
            self.end()
            return

        if self.sprite_name:
            if self._player_sprite_state is None:
                self._player_sprite_state = (o._costumes, o.name, o.costume)
                o._costumes = o._load_costumes(self.sprite_name)
                o.name = self.sprite_name
                o.costume = 0
            if o.held("left"):
                o.direction = 270
            elif o.held("right"):
                o.direction = 90
            else:
                o.direction = 90 if self.facing > 0 else 270

        self.right.place(
            o.x, o.y, 1
        )  # facing 1 for both: the offsets already put them on opposite sides...
        self.left.place(o.x, o.y, 1)
        self.right.check(
            targets, 1
        )  # ...and this makes each one knock its victims AWAY from Ven
        self.left.check(targets, -1)



class VenBackBlast(Move):
    """A backward blast launch that can travel farther when the heavy button is held."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 22
        self.hold_frames = 0
        self.sprite_name = "ven_back_blast"
        self._player_sprite_state = None
        self.origin = (owner.x, owner.y)
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 54, 42, (0, 0), damage=7, kbx=18, kby=3, angle=0, stun=14)
        )
        self.hitbox.set_active(True)

        # Preserve the original Back Blast launch impulse and short gravity pause.
        owner.x_velocity = -11 * self.facing
        owner.y_velocity = -3
        owner.NoGravTimer = 8

    def _restore_player_sprite(self):
        if self._player_sprite_state is not None:
            self.owner._costumes, self.owner.name, self.owner.costume = (
                self._player_sprite_state
            )
            self._player_sprite_state = None

    def cancel(self):
        self._restore_player_sprite()
        super().cancel()

    def update(self, targets):
        o = self.owner
        if self._player_sprite_state is None:
            self._player_sprite_state = (o._costumes, o.name, o.costume)
            o._costumes = o._load_costumes(self.sprite_name)
            o.name = self.sprite_name
            o.costume = 0
        o.direction = 90 if self.facing > 0 else 270
        self.timer -= 1

        # Holding heavy extends the horizontal burst beyond its normal launch distance.
        if self.timer <= 14 and self.hold_frames < 12 and o.held("heavy"):
            self.hold_frames += 1
            o.x_velocity = -11 * self.facing
            o.NoGravTimer = 2

        if self.hitbox.active:
            self.hitbox.place(self.origin[0], self.origin[1], -self.facing)
            self.hitbox.check(targets, -self.facing)
            if self.cancelled:
                return
            if self.timer <= 17:
                self.hitbox.set_active(False)

        if self.timer <= 0:
            # Do not cancel the launch momentum: the original move let Ven carry on.
            self._restore_player_sprite()
            self.end(recovery=14)


class Ven(Player):
    sprite_name = "ven_idle"
    preview = "ven_idle"
    title = "Ven"
    blurb = "Gunslinger. Rifle shots and ammo-based specials."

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
        self.special_ammo = 2

    MAX_AMMO = 2

    def make_hud(self, x, y):  # one small box per bullet
        colour = PLAYER_COLOURS[self.slot]
        self.hud_sprites = [
            Box(
                14,
                28,
                colour,
                x - 15 + i * 30,
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(self.MAX_AMMO)
        ]

    def update_hud(self):  # solid while he has the bullet, faded once it's spent
        for i, bullet in enumerate(self.hud_sprites):
            bullet.alpha = 255 if i < self.special_ammo else 40

    def handle_movement(self, currentLevel):
        grounded = self.coyote_time == COYOTE_TIME
        if grounded:
            self.special_ammo = 2
        return super().handle_movement(currentLevel)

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
            if self.special_ammo > 0:  # every heavy costs a bullet
                if down:
                    self.rifle_shot()
                elif up:
                    self.blast_bouncer()
                elif side:
                    self.back_blast()
                else:
                    self.triple_shot()
        else:
            if down:
                if grounded:
                    self.Breaker()
                else:
                    self.ground_slam()
            elif up:
                self.Volley()
            elif side:
                self.Blast()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise a normal attack
                if not self.try_riposte(targets):
                    self.Punch()

    # ---------------- HEAVY ----------------

    def blast_bouncer(self):
        self.start_attack(BlastBouncer(self, sprite_name="ven_blast_bouncer"))

    def rifle_shot(self):
        self.start_attack(
            Attack(
                self,
                width=1000,
                height=10,
                offset=(500, 3),
                startup=14,
                active=4,
                recovery=10,
                damage=10,
                knockbackx=13,
                knockbacky=3,
                angle=10,
                stun=14,
                sprite_name="ven_rifle_shot",
                sprite_frames=28,
            )
        )
        self.special_ammo -= 1

    def throw_stone(
        self,
    ):  # (no longer on any input, side + heavy is the back blast now. Kept in case you want it elsewhere)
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

    def triple_shot(
        self,
    ):  # neutral + heavy: three bullets in a fan, one up, one straight, one down (15 degrees apart)
        def fire(owner):
            for fan in (15, 0, -15):
                bullet = Hitbox(
                    owner,
                    12,
                    12,
                    (0, 0),
                    damage=5,
                    kbx=7,
                    kby=4,
                    angle=15 + fan,
                    stun=8,
                )
                Projectile(
                    owner.x + 22 * owner.facing,
                    owner.y - 3,
                    owner.facing,
                    speed=14,
                    lifetime=40,
                    hitbox=bullet,
                    angle=fan,
                )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=10,
                active=0,
                recovery=16,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
                pose_sprite_name="ven_triple_shot",
                pose_frames=16,
            )
        )
        self.special_ammo -= 1

    def back_blast(self):  # side + heavy: blast backwards in a long, flat dash
        if self.special_ammo <= 0:
            return
        self.special_ammo -= 1
        Particles.burst(
            self.x,
            self.y,
            count=10,
            colour=[(220, 220, 220), (255, 200, 80)],
            direction=90 if self.facing > 0 else 270,
            spread=40,
            speed=(4, 9),
            life=(8, 16),
            size=(2, 4),
            gravity=0,
            drag=0.9,
        )
        self.start_attack(VenBackBlast(self))

    # ---------------- LIGHT ----------------

    def ground_slam(
        self,
    ):  # down + light (in the air): slam down, then a hit on both sides when you land
        self.start_attack(GroundSlam(self, sprite_name="ven_ground_slam"))

    def Breaker(
        self,
    ):  # down + light (grounded): Close Range High Damage High Stun Attack
        self.start_attack(
            Attack(
                self,
                width=20,
                height=20,
                offset=(25, -5),
                startup=8,
                active=4,
                recovery=17,
                damage=40,
                knockbackx=2,
                knockbacky=6,
                angle=80,
                stun=45,
                sprite_name="ven_breaker",
                sprite_frames=29,
            )
        )

    def Blast(self):  # side + light: Simple Sideways Hit, Fairly Verical
        self.start_attack(
            Attack(
                self,
                width=45,
                height=60,
                offset=(30, 0),
                startup=3,
                active=4,
                recovery=8,
                damage=5,
                knockbackx=14,
                knockbacky=9,
                angle=5,
                stun=10,
                sprite_name="ven_blast",
            )
        )

    def Punch(self):  # neutral + light: Punch the enemy.
        self.start_attack(
            Attack(
                self,
                width=60,
                height=40,
                offset=(40, 0),
                startup=3,
                active=4,
                recovery=2,
                damage=5,
                knockbackx=11,
                knockbacky=11,
                angle=25,
                stun=10,
                sprite_name="ven_punch",
            )
        )

    def Volley(self):  # up + light: upward blast, launches heavily upward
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
                knockbackx=7,
                knockbacky=14,
                angle=90,
                stun=12,
                sprite_name="ven_volley",
                sprite_frames=23,
            )
        )
