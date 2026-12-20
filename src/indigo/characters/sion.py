import math

from indigo import MatchSystem as ms
from indigo.characters.the_watcher import player_fits
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import BLOOD, Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Screen, Text, Zone

SION_MAX_PAIN = (
    200  # the most "Pain Trade" damage bonus he can hold. A full bar = the bat jumps
)
SION_HEAL_BUDGET = (
    50  # the most damage he can heal away per stock (stops infinite healing)
)
SION_POWER_PER_PAIN = (
    0.02  # each point of bonus = +1% damage on everything he hits (full bar = x2)
)
SION_BAT_JUMPS = 4  # air jumps he has while the bar is full
SION_MAX_RISES = 1  # up + heavy uses between touching the floor
SION_BLOOD = (170, 0, 50)  # the colour of his hitboxes


def pain_colour(amount):
    """White at 0, getting redder the more damage is being traded for power."""
    if amount <= 0:
        return (255, 255, 255)
    fade = 1 - min(1, amount / SION_MAX_PAIN)
    return (255, int(255 * fade), int(255 * fade))


class PainTrade(Move):
    """Neutral + heavy. A number floats above him: left / right changes it (hold to go faster), heavy again locks it in,
    parry cancels. Positive = he takes that much damage and gains attack power. Zero makes no change.
    Being hit while choosing cancels it with nothing applied."""

    TIMEOUT = 360  # frames before it cancels itself

    def __init__(self, owner):
        super().__init__(owner)
        self.age = 0
        self.amount = 0
        self.hold = 0
        self.number = Text(
            "0", owner.x, owner.y - 66, 30, "white", outline=3, fixed=False
        )

    def update(self, targets):
        o = self.owner
        self.age += 1
        o.x_velocity = 0
        if o.coyote_time != COYOTE_TIME:  # in the air he hangs still while he decides
            o.y_velocity = 0
            o.NoGravTimer = 2

        direction = (1 if o.held("right") else 0) - (1 if o.held("left") else 0)
        step = 0
        if direction == 0:
            self.hold = 0
        else:
            self.hold += 1
            if self.hold == 1:
                step = 1  # a tap = 1
            elif self.hold > 30 and self.hold % 3 == 0:
                step = 5  # held a while = fast
            elif self.hold > 10 and self.hold % 3 == 0:
                step = 1  # held = steady
        low, high = o.pain_limits()
        self.amount = max(low, min(high, self.amount + direction * step))

        self.number.text = f"+{self.amount}" if self.amount > 0 else str(self.amount)
        self.number.colour = pain_colour(self.amount)
        self.number.go_to(o.x, o.y - 66)

        if self.age > 1 and o.pressed(
            "heavy"
        ):  # (age > 1 so the press that started the move doesn't also lock it)
            o.apply_pain(self.amount)
            if isinstance(o, Sion):
                o.start_pain_bond()
            self.end(recovery=14)
        elif o.pressed("parry") or self.age >= self.TIMEOUT:
            self.end(recovery=8)  # cancelled, nothing applied

    def cancel(self):
        if self.number is not None:
            self.number.delete()
            self.number = None
            self.owner.NoGravTimer = 0
        super().cancel()


class BatTeleport(Move):
    """Side + heavy. He vanishes, three bats appear on the path ahead, then he reappears at the end of it."""

    STARTUP = 8
    VANISHED = 10
    DISTANCE = 230
    BATS = 3

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.start = (owner.x, owner.y)
        self.distance = 0
        shared = set()  # the same set for all three, so one victim is only hit once
        self.bats = []
        for i in range(self.BATS):
            bat = self.add_hitbox(
                Hitbox(
                    owner,
                    44,
                    36,
                    (0, 0),
                    damage=4,
                    kbx=5,
                    kby=6,
                    angle=45,
                    stun=12,
                    colour=SION_BLOOD,
                )
            )
            bat.already_hit = shared
            self.bats.append(bat)

    def update(self, targets):
        o = self.owner
        self.frame += 1
        o.hold_still()

        if self.frame == self.STARTUP:  # vanish, and the bats appear along the route
            o.vanished = True
            self.distance = self.find_distance()
            for i, bat in enumerate(self.bats):
                bat.offset = (
                    self.distance * (i + 1) / (self.BATS + 1),
                    -4 if i % 2 else 4,
                )
                bat.set_active(True)
                bat.place(self.start[0], self.start[1], self.facing)
                Particles.burst(
                    bat.zone.x,
                    bat.zone.y,
                    count=10,
                    colour=[(60, 0, 20), SION_BLOOD, (20, 20, 20)],
                    speed=(1, 4),
                    life=(10, 20),
                    size=(2, 4),
                    gravity=0,
                    drag=0.95,
                )
        elif self.frame > self.STARTUP:
            for bat in self.bats:
                bat.check(targets, self.facing)

        if (
            self.frame >= self.STARTUP + self.VANISHED
        ):  # reappear at the end of the path
            o.go_to(self.start[0] + self.distance * self.facing, self.start[1])
            o.vanished = False
            Particles.burst(
                o.x,
                o.y,
                count=14,
                colour=[(60, 0, 20), SION_BLOOD],
                speed=(2, 6),
                life=(10, 22),
                size=(2, 4),
                gravity=0,
                drag=0.94,
            )
            self.end(recovery=16)

    def find_distance(self):
        """The furthest he can go (up to DISTANCE) without ending up inside a wall."""
        o = self.owner
        for dist in range(self.DISTANCE, 0, -10):
            if player_fits(o, o.x + dist * self.facing, o.y):
                return dist
        return 0

    def cancel(self):
        self.owner.vanished = False  # hit while vanished: he's back, where he started
        self.owner.NoGravTimer = 0
        super().cancel()


class ShadowRise(Move):
    """Up + heavy. A hitbox forms above him and gravity stops pulling on him. A moment later he teleports into it."""

    HEIGHT = 300
    DELAY = 20

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.spot = (owner.x, owner.y - self.HEIGHT)
        self.box = self.add_hitbox(
            Hitbox(
                owner,
                70,
                70,
                (0, 0),
                damage=7,
                kbx=5,
                kby=34,
                angle=90,
                stun=18,
                colour=SION_BLOOD,
            )
        )
        # Keep the original vertical hitbox directly above Sion, and add the
        # long horizontal slash at the same height with upward knockback.
        self.slash = self.add_hitbox(
            Hitbox(
                owner,
                420,
                14,
                (0, 0),
                damage=7,
                kbx=5,
                kby=11,
                angle=75,
                stun=20,
                colour=SION_BLOOD,
            )
        )
        self.slash.already_hit = self.box.already_hit
        self.box.place(self.spot[0], self.spot[1], 1)
        self.slash.place(self.spot[0], self.spot[1], 1)
        self.box.set_active(True)
        self.slash.set_active(True)
        owner.rises -= 1
        owner.hold_still()

    def update(self, targets):
        o = self.owner
        self.frame += 1
        o.hold_still()
        self.box.check(targets, self.facing)
        self.slash.check(targets, self.facing)

        if self.frame >= self.DELAY:
            for rise in range(
                self.HEIGHT, 0, -10
            ):  # as high as he fits (a ceiling can stop him short)
                if player_fits(o, o.x, o.y - rise):
                    o.go_to(o.x, o.y - rise)
                    break
            Particles.burst(
                o.x,
                o.y,
                count=14,
                colour=[(60, 0, 20), SION_BLOOD],
                speed=(2, 6),
                life=(10, 22),
                size=(2, 4),
                gravity=0,
                drag=0.94,
            )
            self.end(recovery=10)

    def cancel(self):
        self.owner.NoGravTimer = 0
        super().cancel()


class SionDive(Move):
    """Down + light: dive diagonally forward, spike an opponent, then pogo upward on hit."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 24
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                58,
                66,
                (24, 24),
                damage=7,
                kbx=8,
                kby=20,
                angle=-86,
                stun=18,
                colour=SION_BLOOD,
            )
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 9 * self.facing
        owner.y_velocity = 12
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        o.x_velocity = 9 * self.facing
        o.y_velocity = 13
        o.NoGravTimer = 2
        self.hitbox.place(o.x, o.y, self.facing)
        if self.hitbox.check(targets, self.facing):
            if self.cancelled:
                return
            o.x_velocity = 4 * self.facing
            o.y_velocity = -15
            o.NoGravTimer = 0
            self.end(recovery=8)
            return
        self.timer -= 1
        if o.coyote_time == COYOTE_TIME or self.timer <= 0:
            self.end(recovery=12)


class SionChargedSlash(Move):
    """Neutral light: hold light to charge a heavy sideways slash with a slight upward launch."""

    MAX_CHARGE = 42
    ACTIVE_FRAMES = 5

    def __init__(self, owner):
        super().__init__(owner)
        self.phase = "charge"
        self.charge = 0
        self.timer = 0
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                76,
                48,
                (42, 0),
                damage=7,
                kbx=14,
                kby=20,
                angle=18,
                stun=15,
                colour=SION_BLOOD,
            )
        )
        self.glow = Zone(owner.x, owner.y, 36, 54, SION_BLOOD, "CHARGING")
        self.glow.visible = True
        self.hitbox.set_active(False)

    def update(self, targets):
        o = self.owner
        if self.phase == "charge":
            self.charge = min(self.MAX_CHARGE, self.charge + 1)
            o.x_velocity *= 0.65
            self.glow.x, self.glow.y = o.x, o.y
            self.glow.width = 34 + self.charge * 0.7
            self.glow.height = 48 + self.charge * 0.8
            if self.charge % 7 == 0:
                Particles.burst(
                    o.x + 18 * self.facing,
                    o.y,
                    count=5,
                    colour=SION_BLOOD,
                    direction=90 if self.facing > 0 else 270,
                    spread=55,
                    speed=(1, 4),
                    life=(8, 15),
                    size=(2, 3),
                    gravity=0,
                )
            if not o.held("light") or self.charge >= self.MAX_CHARGE:
                fraction = self.charge / self.MAX_CHARGE
                self.hitbox.damage = 7 + round(3 * fraction)
                self.hitbox.kbx = 9 + 7 * fraction
                self.hitbox.kby = 13 + 4 * fraction
                self.phase = "active"
                self.timer = self.ACTIVE_FRAMES
                self.hitbox.set_active(True)

        elif self.phase == "active":
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.end(recovery=12)

    def cancel(self):
        self.glow.delete()
        super().cancel()


class SlashLine:
    """What his down light leaves behind: a moment after the hit, a big thin sideways hitbox appears where the victim is.
    Lives in Sion.effects, so it still goes off even though the move that made it has finished."""

    DELAY = 14
    ACTIVE = 6

    def __init__(self, owner, victim):
        self.owner, self.victim = owner, victim
        self.facing = owner.facing
        self.timer = self.DELAY
        self.life = self.ACTIVE
        self.hitbox = None
        self.done = False

    def update(self, targets):
        if self.hitbox is None:
            self.timer -= 1
            if self.timer > 0:
                return
            self.hitbox = Hitbox(
                self.owner,
                420,
                14,
                (0, 0),
                damage=7,
                kbx=5,
                kby=11,
                angle=75,
                stun=20,
                colour=SION_BLOOD,
            )
            self.hitbox.place(self.victim.x, self.victim.y, self.facing)
            self.hitbox.set_active(True)
            Particles.burst(
                self.victim.x,
                self.victim.y,
                count=16,
                colour=[SION_BLOOD, (255, 255, 255)],
                direction=90,
                spread=10,
                speed=(6, 12),
                life=(6, 12),
                size=(2, 3),
                gravity=0,
                drag=0.9,
            )
            return
        self.hitbox.check(targets, self.facing)
        self.life -= 1
        if self.life <= 0:
            self.delete()

    def delete(self):
        if self.hitbox is not None:
            self.hitbox.delete()
            self.hitbox = None
        self.done = True


class Sion(Player):
    title = "Sion"
    blurb = "Vampire. Pays in blood for power."

    BAR_WIDTH = 100

    # Lets the match hide him while he's vanished (the match code shows every player again each frame, so this overrides that)
    vanished = False
    _shown = True

    @property
    def visible(self):
        return self._shown and not self.vanished

    @visible.setter
    def visible(self, value):
        self._shown = value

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
        self.pain = (
            0  # the Pain Trade damage bonus he currently holds (0 - SION_MAX_PAIN)
        )
        self.heal_left = (
            SION_HEAL_BUDGET  # how much more he is allowed to heal this stock
        )
        self.rises = SION_MAX_RISES
        self.effects = []
        self.bond_timer = 0
        self.knockback_resistance = 1.0
        self.bond_aura = Zone(self.x, self.y, 46, 62, SION_BLOOD, "PAIN BOND")
        self.bond_aura.visible = False

    def clear_pain_bond(self):
        self.bond_timer = 0
        self.knockback_resistance = 1.0
        self.bond_aura.visible = False

    def start_pain_bond(self):
        self.bond_timer = 7 * Screen.fps
        self.knockback_resistance = 1.0
        self.bond_aura.visible = True
        Particles.burst(
            self.x,
            self.y,
            count=22,
            colour=[SION_BLOOD, (255, 80, 120)],
            speed=(2, 6),
            life=(14, 28),
            size=(2, 4),
            gravity=0,
        )

    # ---------------- Pain Trade ----------------

    @property
    def power(self):  # read by Hitbox.hit: multiplies everything he deals
        return 1 + self.pain * SION_POWER_PER_PAIN

    def pain_limits(self):
        """(lowest, highest) amount of damage he can trade for power, limited by the remaining meter."""
        return 0, int(SION_MAX_PAIN - self.pain)

    def apply_pain(self, amount):
        if amount > 0:
            self.health += amount
            self.pain = min(SION_MAX_PAIN, self.pain + amount)
            Particles.burst(
                self.x,
                self.y,
                count=10 + amount // 3,
                colour=BLOOD,
                speed=(2, 7),
                life=(15, 30),
                size=(2, 4),
                gravity=0.1,
            )
            if self.pain >= SION_MAX_PAIN:  # full bar: bat form, extra jumps
                self.max_jump_charges = SION_BAT_JUMPS
                self.jump_charges = SION_BAT_JUMPS

    def hold_still(self):
        self.x_velocity = 0
        self.y_velocity = 0
        self.NoGravTimer = 2

    # ---------------- housekeeping ----------------

    def handle_movement(self, currentLevel):
        if self.bond_timer > 0:
            self.bond_timer -= 1
            if self.bond_timer == 0:
                self.clear_pain_bond()
        if self.coyote_time == COYOTE_TIME:
            self.rises = SION_MAX_RISES
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        if self.bond_timer > 0:
            self.bond_aura.visible = True
            self.bond_aura.x, self.bond_aura.y = self.x, self.y
            pulse = math.sin(ms.State.frame / 6) * 5
            self.bond_aura.width = 46 + pulse
            self.bond_aura.height = 62 + pulse
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def clear_effects(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    def reset_state(self):
        self.clear_pain_bond()
        self.vanished = False
        self.pain = 0
        self.heal_left = SION_HEAL_BUDGET
        self.rises = SION_MAX_RISES
        self.max_jump_charges = 1  # before super(), which refills jumps up to this
        self.clear_effects()
        super().reset_state()

    def cleanup(self):
        self.clear_effects()
        self.clear_pain_bond()
        self.bond_aura.delete()
        self.vanished = False

    # ---------------- HUD ----------------

    def make_hud(
        self, x, y
    ):  # a bar of the damage bonus, with a lighter section previewing the number he's choosing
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
        self.fill = Box(1, 10, SION_BLOOD, self.bar_left, y)
        self.preview = Box(1, 10, "white", self.bar_left, y, alpha=0)
        self.label = Text("PAIN", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2)
        self.hud_sprites = [back, self.fill, self.preview, self.label]

    def _set_bar(
        self, box, start, end
    ):  # start / end are 0-1 fractions of the bar; sprites sit by their centre
        width = self.BAR_WIDTH * (end - start)
        if width < 1:
            box.alpha = 0
            return
        box.width = width
        box.x = self.bar_left + self.BAR_WIDTH * start + width / 2

    def update_hud(self):
        frac = self.pain / SION_MAX_PAIN
        self.fill.alpha = 255
        self.fill.colour = (
            int(130 + 125 * frac),
            int(20 * (1 - frac)),
            int(40 * (1 - frac)),
        )
        self._set_bar(self.fill, 0, frac)
        move = self.current_attack
        pending = move.amount if isinstance(move, PainTrade) and move.amount > 0 else 0
        self.preview.alpha = 150
        self._set_bar(self.preview, frac, frac + pending / SION_MAX_PAIN)
        self.label.text = (
            "PAIN  MAX" if self.pain >= SION_MAX_PAIN else f"PAIN  +{int(self.pain)}%"
        )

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
                self.blood_fountain()
            elif up:
                if self.rises > 0 or grounded:
                    self.shadow_rise()
            elif side:
                self.bat_teleport()
            else:
                self.pain_trade()
        else:
            if down:
                self.dive_slice()
            elif up:
                self.low_slice()
            elif side:
                self.slash()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise charge the new slash.
                if not self.try_riposte(targets):
                    self.charged_slash()

    # ---------------- HEAVY ----------------

    def pain_trade(
        self,
    ):  # neutral + heavy: pick a number, press heavy again to lock it in
        if self.pain >= SION_MAX_PAIN:
            return
        if isinstance(self, Sion):
            self.clear_pain_bond()
        self.start_attack(PainTrade(self))

    def bat_teleport(
        self,
    ):  # side + heavy: vanish, three bats on the path, reappear ahead
        self.start_attack(BatTeleport(self))

    def blood_fountain(
        self,
    ):  # down + heavy: six blood drops spurt up and out, then rain down. Long recovery
        def fire(owner):
            for side in (1, -1):
                for angle, speed in ((50, 8), (68, 9), (84, 9)):
                    drop = Hitbox(
                        owner,
                        16,
                        16,
                        (0, 0),
                        damage=4,
                        kbx=5,
                        kby=5,
                        angle=20,
                        stun=10,
                        colour=SION_BLOOD,
                    )
                    Projectile(
                        owner.x,
                        owner.y - 10,
                        owner.facing * side,
                        speed=speed,
                        lifetime=90,
                        hitbox=drop,
                        angle=angle,
                        gravity=0.35,
                    )
            Particles.burst(
                owner.x,
                owner.y - 10,
                count=18,
                colour=BLOOD,
                direction=0,
                spread=70,
                speed=(4, 9),
                life=(15, 30),
                size=(2, 4),
                gravity=0.3,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=10,
                active=0,
                recovery=45,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def shadow_rise(
        self,
    ):  # up + heavy: hitbox above him, no gravity, then he teleports into it
        self.start_attack(ShadowRise(self))

    # ---------------- LIGHT ----------------

    def dive_slice(self):
        self.start_attack(SionDive(self))

    def charged_slash(self):
        self.start_attack(SionChargedSlash(self))

    def hook_slash(
        self,
    ):  # retained for Casino's borrowed move pool
        self.start_attack(
            Attack(
                self,
                width=50,
                height=45,
                offset=(62, 0),
                startup=6,
                active=4,
                recovery=10,
                damage=4,
                knockbackx=7,
                knockbacky=4,
                angle=30,
                stun=12,
                mode="pull",
            )
        )

    def slash(self):  # side + light: a normal side slash
        self.start_attack(
            Attack(
                self,
                width=60,
                height=40,
                offset=(40, 0),
                startup=4,
                active=4,
                recovery=9,
                damage=6,
                knockbackx=11,
                knockbacky=6,
                angle=25,
                stun=10,
            )
        )

    def low_slice(
        self,
    ):  # up + light: a wide horizontal slice that launches upward
        attack = Attack(
            self,
            width=50,
            height=34,
            offset=(48, 8),
            startup=7,
            active=4,
            recovery=12,
            damage=4,
            knockbackx=2,
            knockbacky=2,
            angle=20,
            stun=22,
        )
        attack.hitbox.on_hit = lambda victim: self.effects.append(
            SlashLine(self, victim)
        )
        self.start_attack(attack)

    def upper_slice(self):  # up + light: a simple slice upward
        self.start_attack(
            Attack(
                self,
                width=55,
                height=70,
                offset=(15, -35),
                startup=4,
                active=4,
                recovery=9,
                damage=6,
                knockbackx=5,
                knockbacky=11,
                angle=90,
                stun=12,
            )
        )
