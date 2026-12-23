import math

import indigo.game.game as _game
from indigo import MatchSystem as ms
from indigo.GameSnake import Particles, Screen, Sound, Zone, random_number


class _NoReflect:
    """Goes in a hitbox's `projectile` slot when a parry should NOT reflect or stun anything (shockwaves)."""

    def reflect(self, parrier):
        pass


# Hitbox - one damaging rectangle (owns the knockback maths, and what happens when it's parried)

HITSTOP_MIN_DAMAGE = 8  # hits weaker than this don't freeze the game at all
HITSTOP_DIVISOR = 3  # frames frozen = damage / this
HITSTOP_MAX = 30  # never freeze for longer than this many frames
BLOOD = [
    "darkred",
    (150, 0, 0),
    (200, 10, 10),
]  # every blood particle picks one of these
BLOOD_PER_DAMAGE = 1.5  # blood particles = 4 + damage * this
BLOOD_MAX = 70


class Hitbox:  # Damaging Hitboxes
    """
    mode decides which way a victim is launched:
      "angle"  - fixed angle, mirrored by the attacker's facing (0 = forward, 90 = up, negative = down/spike)
      "radial" - straight away from the centre of this hitbox (explosions)
      "pull"   - horizontally TOWARDS the owner, vertical part still comes from angle (inverse knockback)
    """

    def __init__(
        self,
        owner,
        width,
        height,
        offset,
        damage,
        kbx,
        kby,
        angle,
        stun,
        mode="angle",
        colour="red",
        hitstop=None,
    ):
        self.owner = owner
        self.offset = offset
        self.damage, self.kbx, self.kby, self.angle, self.stun = (
            damage,
            kbx,
            kby,
            angle,
            stun,
        )
        self.mode = mode
        self.hitstop = hitstop  # frames to freeze the game on hit. None = worked out from damage, 0 = never
        self.zone = Zone(0, 0, width, height, colour)
        self.already_hit = set()
        self.active = False
        self.projectile = (
            None  # set by Projectile, so a parry knows to reflect instead of stun
        )
        self.on_hit = None  # optional function(target), called whenever this hitbox lands a hit (not a parried one)
        self.on_parried = None  # optional function(target), called when this hitbox is parried
        self._ghosts = []  # see-through copies of this hitbox that have gone through a portal
        self._deleted = False

    def set_active(self, on):
        if on and not self.active:
            self.already_hit.clear()  # a re-activated box can hit again
        self.active = on
        self.zone.visible = on
        if not on:
            self._hide_ghosts()

    def _hide_ghosts(self):
        for g in self._ghosts:
            g.visible = False

    def place(self, x, y, facing):
        self.zone.x = x + self.offset[0] * facing
        self.zone.y = y + self.offset[1]

    def check(self, targets, facing):
        """Returns True if this call landed at least one hit."""
        if not self.active:
            return False
        boxes = [(self.zone._rect(), None)]
        if (
            self.projectile is None
        ):  # melee only: projectiles teleport as a whole instead
            from indigo.characters.the_watcher import portal_slices

            boxes += portal_slices(self.zone._rect(), self.owner.x)
        while len(self._ghosts) < len(boxes) - 1:
            self._ghosts.append(Zone(0, 0, 1, 1, self.zone.colour))
        for i, g in enumerate(
            self._ghosts
        ):  # show the slice that came out of the other portal
            if i + 1 < len(boxes):
                r = boxes[i + 1][0]
                g.x, g.y, g.width, g.height = r.centerx, r.centery, r.width, r.height
                g.visible = True
            else:
                g.visible = False
        landed = False
        for t in targets:
            if self._deleted:  # a parry can cancel the whole move mid-loop
                break
            # Sys's phase move is fully intangible: don't consume this hitbox's
            # one-hit allowance while the fighter is phased.
            if getattr(t, "_sys_intangible", False):
                continue
            if t in self.already_hit:
                continue
            for rect, centre in boxes:
                if t._hitbox_rect().colliderect(rect):
                    self.already_hit.add(t)
                    if self.hit(t, facing, centre):
                        landed = True
                    break
        return landed

    def hit(self, target, facing, centre=None):
        t_stats = getattr(target, "stats", None)
        if (
            t_stats is not None and t_stats.invuln > 0
        ):  # respawn shield: nothing touches you
            return False
        if target.parrying:
            # Parry Colour Burst
            Particles.burst(
                target.x,
                target.y,
                count=70,
                colour=(100, 50, 255),
                speed=(10, 12),
                life=(30, 60),
                size=(3, 7),
                gravity=0,
                drag=0.98,
            )
            if self.projectile:
                self.projectile.reflect(
                    target
                )  # parried projectile: sent back at the thrower
            else:
                self.owner.on_parried(
                    target
                )  # parried melee: attacker is stunned and left open
            target.on_parry_success()
            Screen.parry_flash()
            Screen.hitstop(5)  # a short freeze-frame impact on every successful parry
            if self.on_parried:
                self.on_parried(target)
            return False
        hitsfx = ["Dmg", "Dmg2", "Dmg3"]
        Sound.play(hitsfx[random_number(0, 2)])
        dealt = (
            self.damage
            * _game.match.rules.damage_mult
            * getattr(self.owner, "power", 1)
            * getattr(self.owner, "glitch_attack_multiplier", 1.0)
            * getattr(target, "damage_taken_multiplier", 1.0)
        )  # Damage Rate, attack power, Glitched attacker bonus, and target vulnerability
        target.health += dealt
        ms.record_hit(
            self.owner, target, dealt
        )  # stats + remembers who hit you last (for kill credit)
        from indigo.game.training import training_on_hit

        training_on_hit(
            self.owner, target, dealt
        )  # combo counter (does nothing outside training)
        scale = (target.health / 200) + 1
        a = math.radians(self.angle)
        if not self.projectile:
            self.owner.dash_charges = max(
                self.owner.dash_charges, 1
            )  # (max, so a character with 2 dashes keeps them)
            self.owner.jump_charges = max(self.owner.jump_charges, 1)

        if self.mode == "radial":
            cx, cy = centre if centre else (self.zone.x, self.zone.y)
            dx = target.x - cx
            dy = target.y - cy
            dist = math.hypot(dx, dy) or 1  # `or 1` avoids dividing by zero
            vx, vy = dx / dist, dy / dist
            # Explosions always pop victims upward at least a little, even below the centre.
            vy = min(vy, -0.35)
            direction_length = math.hypot(vx, vy) or 1
            vx, vy = vx / direction_length, vy / direction_length
        elif self.mode == "pull":
            toward_owner = 1 if self.owner.x > target.x else -1
            vx, vy = math.cos(a) * toward_owner, -math.sin(a)
        else:
            vx, vy = math.cos(a) * facing, -math.sin(a)

        target.on_hit()  # cancels whatever the victim was doing (first, it releases the move's lock)
        knockback_scale = (
            getattr(self.owner, "knockback_power", 1.0)
            * getattr(self.owner, "glitch_knockback_multiplier", 1.0)
        )
        knockback_resistance = getattr(target, "knockback_resistance", 1.0)
        target.x_velocity = (
            vx * self.kbx * scale * knockback_scale * knockback_resistance
        )
        target.y_velocity = (
            vy * self.kby * scale * knockback_scale * knockback_resistance
        )
        target.actionableTimer = self.stun
        target.NoGravTimer = 0

        self.hit_effects(target)
        self.owner.on_dealt_hit(
            self.damage, target
        )  # lets a character react to landing ANY hit (Cleaning Lady fills her trash bag)
        if self.on_hit:
            self.on_hit(target)
        return True

    def hitstop_frames(self):
        if self.hitstop is not None:
            Sound.play("Heavy Hitter")
            return self.hitstop
        if self.damage < HITSTOP_MIN_DAMAGE:
            return 0
        Sound.play("Heavy Hitter")
        return min(HITSTOP_MAX, round(self.damage / HITSTOP_DIVISOR))

    def hit_effects(self, target):
        # Blood sprays the way the victim is being launched (GameSnake angles: 0 = up, 90 = right)
        vx, vy = target.x_velocity, target.y_velocity
        direction = (
            None if abs(vx) + abs(vy) < 0.1 else math.degrees(math.atan2(vx, -vy)) % 360
        )
        amount = min(BLOOD_MAX, int(4 + self.damage * BLOOD_PER_DAMAGE))
        Particles.burst(
            target.x,
            target.y,
            count=amount,
            colour=BLOOD,
            direction=direction,
            spread=70,
            speed=(3, 9),
            life=(15, 35),
            size=(2, 4),
            gravity=0.3,
        )
        Particles.burst(
            target.x,
            target.y,
            count=amount // 3,
            colour=BLOOD,  # a smaller mist going every direction
            speed=(1, 3),
            life=(10, 20),
            size=(1, 3),
            gravity=0.1,
        )

        frames = self.hitstop_frames()
        if frames > 0:
            Screen.hitstop(frames)

    def delete(self):
        if not self._deleted:
            self._deleted = True
            self.zone.delete()
            for g in self._ghosts:
                g.delete()
