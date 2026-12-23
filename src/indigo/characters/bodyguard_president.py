import math

from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Sprite, Text


def _horizontal_input(player):
    if player.held("left"):
        return -1
    if player.held("right"):
        return 1
    return player.facing


class PartnerProxy(Sprite):
    """The inactive half of the team. It has its own position and knockback, but shares health/stats."""

    def __init__(self, owner, role, x, y):
        super().__init__("player", x, y, owner.size)
        self.owner = owner
        self.role = role
        # A generous catch/interaction area makes passing between the two bodies easier.
        self.set_hitbox(72, 72, 0, 0)
        self.x_velocity = 0
        self.y_velocity = 0
        self.gravity = owner.gravity
        self.NoGravTimer = 0
        self.actionableTimer = 0
        self.coyote_time = 0
        self.max_jump_charges = owner.max_jump_charges
        self.max_dash_charges = owner.max_dash_charges
        self.jump_charges = self.max_jump_charges
        self.dash_charges = self.max_dash_charges
        self.facing = owner.facing
        self.parrying = False
        self.parryTimer = 0
        self.parried_timer = 0
        self.force_ko = False
        self.knockback_resistance = 0.05
        self.visible = True

    @property
    def health(self):
        return self.owner.health

    @health.setter
    def health(self, value):
        self.owner.health = value

    @property
    def stats(self):
        return getattr(self.owner, "stats", None)

    @property
    def damage_taken_multiplier(self):
        return 2.0 if self.role == "President" else 0.5

    def on_hit(self):
        # Damage is shared, but being hit on the inactive body must not interrupt
        # an attack or movement belonging to the currently controlled body.
        pass

    def update_physics(self, level):
        was_grounded = self.coyote_time == COYOTE_TIME
        if self.NoGravTimer > 0:
            self.NoGravTimer -= 1
        else:
            self.y_velocity += self.gravity

        if self.actionableTimer > 0:
            self.actionableTimer -= 1

        old_x, old_y = self.x, self.y
        self.x += self.x_velocity
        if level.touching(self):
            self.x = old_x
            self.x_velocity = 0

        old_rect = self._hitbox_rect()
        self.y += self.y_velocity
        new_rect = self._hitbox_rect()
        platform_top = None
        if self.y_velocity > 0:
            ts = level.tile_size
            first_col = max(0, new_rect.left // ts)
            last_col = min(level.cols - 1, (new_rect.right - 1) // ts)
            first_row = max(0, old_rect.bottom // ts)
            last_row = min(level.rows - 1, new_rect.bottom // ts)
            for row in range(first_row, last_row + 1):
                for col in range(first_col, last_col + 1):
                    if level._cell(col, row) != "d":
                        continue
                    top = row * ts
                    overlaps = new_rect.right > col * ts and new_rect.left < (col + 1) * ts
                    crossed = old_rect.bottom <= top and new_rect.bottom >= top
                    if overlaps and crossed:
                        platform_top = top
                        break
                if platform_top is not None:
                    break

        if level.touching(self) or platform_top is not None:
            if platform_top is None:
                self.y = old_y
            else:
                bottom_offset = new_rect.bottom - self.y
                self.y = platform_top - bottom_offset
            if self.y_velocity >= 0:
                self.coyote_time = COYOTE_TIME
            self.y_velocity = 0
        else:
            self.coyote_time = max(0, self.coyote_time - 1)

        if self.coyote_time == COYOTE_TIME:
            self.jump_charges = self.max_jump_charges
            self.dash_charges = self.max_dash_charges
        elif was_grounded:
            self.jump_charges = self.max_jump_charges
            self.dash_charges = self.max_dash_charges

        friction = 1.0 if self.coyote_time > 0 else 0.2
        if self.x_velocity > 0:
            self.x_velocity = max(0, self.x_velocity - friction)
        elif self.x_velocity < 0:
            self.x_velocity = min(0, self.x_velocity + friction)

        self.direction = 90 if self.facing > 0 else 270


class PartnerProjectile(Projectile):
    """A president's bill, nickel, or flag. It can be caught and thrown by either half of the team."""

    def __init__(self, owner, kind, x, y, speed, angle, gravity):
        self.kind = kind
        self.creator = owner
        self.held_by = None
        self.last_holder_role = owner.active_body
        self.pass_count = 0
        self.flag_grabs = 0
        self.pending_hit = False
        self.mode = "flight"
        self.burst_timer = 0
        self.catchable = True

        damage, kbx, kby, hit_angle, stun = self._hit_values()
        hb = Hitbox(
            owner, 24 if kind != "flag" else 44, 18 if kind != "flag" else 28,
            (0, 0), damage=damage, kbx=kbx, kby=kby, angle=hit_angle, stun=stun
        )
        # The three presidential projectiles should float for much longer than ordinary throws.
        slow_gravity = {"bill": 0.035, "nickel": 0.028, "flag": 0.032}[kind]
        super().__init__(
            x, y, owner.facing, speed * 0.88, 180, hb,
            angle=angle, gravity=slow_gravity
        )
        visual_data = {
            "bill": (48, 26, (220, 205, 155), "BILL", 4),
            "nickel": (25, 25, (190, 195, 205), "5¢", 12),
            "flag": (48, 34, (65, 105, 175), "FLAG", 4),
        }
        visual_w, visual_h, visual_colour, visual_label, radius = visual_data[kind]
        self.visual = Box(
            visual_w, visual_h, visual_colour, self.x, self.y,
            border=2, border_colour=(35, 40, 55), radius=radius, fixed=False
        )
        self.visual_label = Text(
            visual_label, self.x, self.y, 12 if kind != "nickel" else 16,
            (35, 35, 45), outline=1, fixed=False
        )
        self.hitbox.on_hit = self._mark_hit
        self._update_visual()

    def _hit_values(self):
        # Every successful catch strengthens the next throw, regardless of which body catches it.
        passes = self.pass_count
        if self.kind == "bill":
            return 7, 12 + passes * 4, 7 + passes * 3, 15, 13
        if self.kind == "nickel":
            strength = 11 + passes * 5
            return 6 + passes * 2, strength, strength, 70, 12
        strength = 8 + passes * 4
        return 4 + passes, strength, strength, 0, 10 + passes

    def _mark_hit(self, target):
        self.pending_hit = True

    def catch(self, catcher):
        if self.held_by is not None or not self.catchable or self.owner is not catcher:
            return False

        self.pass_count += 1
        self.last_holder_role = catcher.active_body
        self.held_by = catcher
        self.speed = 0
        self.gravity = 0
        self.fall = 0
        self.hitbox.set_active(False)
        self._update_visual()

        if self.kind == "flag":
            self.flag_grabs += 1
            self._flag_burst()
        return True

    def throw(self, owner, speed, angle, facing):
        self.held_by = None
        self.last_holder_role = owner.active_body
        self.facing = facing
        self.speed = speed * 0.88
        self.angle = angle
        self.gravity = {"bill": 0.035, "nickel": 0.028, "flag": 0.032}[self.kind]
        self.fall = 0
        self.lifetime = 180
        self.mode = "flight"
        self.pending_hit = False
        self.hitbox.owner = owner
        self.hitbox.damage, self.hitbox.kbx, self.hitbox.kby, self.hitbox.angle, self.hitbox.stun = self._hit_values()
        self.hitbox.already_hit.clear()
        self.hitbox.set_active(True)
        if angle >= 80:
            self.x, self.y = owner.x, owner.y - 24
        elif angle <= -80:
            self.x, self.y = owner.x, owner.y + 24
        else:
            self.x, self.y = owner.x + 24 * facing, owner.y - 6
        self._update_visual()

    def _update_visual(self):
        if self.visual is None:
            return
        self.visual.go_to(self.x, self.y)
        self.visual_label.go_to(self.x, self.y)
        self.visual.visible = self.visual_label.visible = self.mode != "gone"

    def _touches_top_blast_zone(self, tilemap):
        rect = self.hitbox.zone._rect()
        tile_size = tilemap.tile_size
        first_col = rect.left // tile_size
        last_col = (rect.right - 1) // tile_size
        first_row = rect.top // tile_size
        last_row = (rect.bottom - 1) // tile_size
        for row in range(first_row, last_row + 1):
            for col in range(first_col, last_col + 1):
                if tilemap._cell(col, row) == "Q":
                    return True
        return False

    def _delete_visual(self):
        if self.visual is not None:
            self.visual.delete()
            self.visual = None
        if self.visual_label is not None:
            self.visual_label.delete()
            self.visual_label = None

    def reflect(self, parrier):
        if self.mode == "burst":
            return
        super().reflect(parrier)
        self.held_by = None
        self.last_holder_role = None

    def _remove(self):
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        self._delete_visual()
        self.mode = "gone"

    def _flag_burst(self):
        strength = 10 + self.flag_grabs * 4 + self.pass_count * 2
        damage = 3 + self.flag_grabs
        Particles.burst(
            self.x, self.y, count=18, colour=[(220, 220, 235), (120, 155, 210)],
            speed=(3, 8), life=(10, 22), size=(2, 4), gravity=0.15
        )
        for facing, angle in (
            (1, 0), (-1, 0), (1, 45), (-1, 45),
            (1, -45), (-1, -45), (1, 90), (1, -90)
        ):
            hb = Hitbox(
                self.owner, 18, 18, (0, 0), damage=damage, kbx=strength,
                kby=strength, angle=angle, stun=11 + self.flag_grabs
            )
            Projectile(
                self.x, self.y, facing, speed=10 + self.flag_grabs * 1.5,
                lifetime=34, hitbox=hb, angle=angle, gravity=0.04
            )

    def _explode_bill(self):
        self.hitbox.delete()
        self._delete_visual()
        size = 96 + self.pass_count * 30
        strength = 12 + self.pass_count * 4
        damage = 8 + self.pass_count * 2
        self.hitbox = Hitbox(
            self.owner, size, size, (0, 0), damage=damage,
            kbx=strength, kby=strength, angle=0,
            stun=15 + self.pass_count * 2, mode="radial"
        )
        self.hitbox.projectile = self
        self.hitbox.set_active(True)
        self.mode = "burst"
        self.speed = self.gravity = self.fall = 0
        self.burst_timer = 5
        Particles.burst(
            self.x, self.y, count=30 + self.pass_count * 5,
            colour=[(220, 220, 235), (255, 190, 85)],
            speed=(3, 10 + self.pass_count), life=(12, 25),
            size=(2, 5), gravity=0.18
        )

    def update(self, targets, tilemap):
        if self.mode == "gone":
            return
        if self.held_by is not None:
            self.x = self.held_by.x + 20 * self.held_by.facing
            self.y = self.held_by.y - 8
            self.facing = self.held_by.facing
            self._update_visual()
            return

        if self.mode == "burst":
            self.hitbox.place(self.x, self.y, self.facing)
            self.hitbox.check(targets, self.facing)
            self.burst_timer -= 1
            if self.burst_timer <= 0:
                self._remove()
            return

        old_x, old_y = self.x, self.y
        self.fall += self.gravity
        self.x += self.speed * math.cos(math.radians(self.angle)) * self.facing
        attempted_y = old_y - self.speed * math.sin(math.radians(self.angle)) + self.fall

        wall_hit = tilemap.is_solid(self.x, old_y)
        vertical_tile_hit = tilemap.is_solid(self.x, attempted_y)
        if not wall_hit and not vertical_tile_hit:
            self.y = attempted_y

        if wall_hit or vertical_tile_hit:
            self.x, self.y = old_x, old_y
            self._update_visual()
            if self.kind == "bill":
                self._explode_bill()
            elif self.kind == "flag":
                self._flag_burst()
                self._remove()
            else:
                self._remove()
            return

        self._update_visual()
        self.hitbox.place(self.x, self.y, self.facing)
        if self.kind == "nickel" and self._touches_top_blast_zone(tilemap):
            self._remove()
            return
        self.hitbox.check(targets, self.facing)
        if self.pending_hit:
            self.pending_hit = False
            if self.kind == "bill":
                self._explode_bill()
            elif self.kind == "flag":
                self._flag_burst()
                self._remove()
            else:
                self._remove()
            return

        self.lifetime -= 1
        if self.lifetime <= 0:
            self._remove()


class PartnerGrab(Move):
    """Cap'n Rex-style short lunge that catches the team's bill, nickel, or flag."""

    STARTUP, LUNGE, RECOVERY = 3, 8, 6

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.caught = False
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 30, 30, (22, 0), damage=0, kbx=0, kby=0,
                   angle=0, stun=0, colour=(140, 170, 220))
        )

    def update(self, targets):
        owner = self.owner
        current_frame = self.frame
        self.frame += 1
        self.hitbox.place(owner.x, owner.y, self.facing)

        if not self.caught and self.STARTUP <= current_frame < self.STARTUP + self.LUNGE:
            self.hitbox.set_active(True)
            owner.x_velocity = 7 * self.facing
            reach = owner._hitbox_rect().inflate(18, 8).union(self.hitbox.zone._rect())

            for obj in projectiles[:]:
                if not isinstance(obj, PartnerProjectile) or obj.owner is not owner:
                    continue
                if obj.held_by is not None or obj.mode != "flight":
                    continue
                if obj.hitbox.zone._rect().colliderect(reach) and obj.catch(owner):
                    owner.held_object = obj
                    self.caught = True
                    owner.x_velocity = 0
                    self.frame = self.STARTUP + self.LUNGE
                    break
        else:
            self.hitbox.set_active(False)

        if self.frame >= self.STARTUP + self.LUNGE + self.RECOVERY:
            self.end()


class PartnerDash(Move):
    """The bodyguard's once-per-airtime horizontal rush, empowered by passing the president."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 3
        self.boosted = False
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 72, 38, (28, 0), damage=7, kbx=13, kby=4, angle=0, stun=14, colour=(100, 135, 195))
        )
        owner.x_velocity = 0
        owner.y_velocity = 0

    def update(self, targets):
        owner = self.owner
        if self.state == "startup":
            owner.x_velocity = 0
            owner.y_velocity = 0
            owner.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "dash", 17
                self.hitbox.set_active(True)

        elif self.state == "dash":
            owner.x_velocity = (27 if self.boosted else 19) * self.facing
            owner.y_velocity = 0
            owner.NoGravTimer = 2
            if owner.coyote_time != COYOTE_TIME:
                owner.used_guard_dash = True

            partner = owner.partner
            if partner.role == "President" and owner._hitbox_rect().colliderect(partner._hitbox_rect()):
                self.boosted = True
                self.hitbox.zone.width = 112
                self.hitbox.zone.height = 52
                self.hitbox.kbx = 19
                self.hitbox.kby = 8
                self.hitbox.zone.colour = (160, 105, 255)

            self.hitbox.place(owner.x, owner.y, self.facing)
            self.hitbox.check(targets, self.facing)
            self.timer -= 1
            if self.timer <= 0:
                self.hitbox.set_active(False)
                owner.x_velocity *= 0.35
                owner.NoGravTimer = 0
                self.end(recovery=10)


class PartnerLaunch(Move):
    """An upward bodyguard launch. Passing the president detonates a brief square burst around him."""

    def __init__(self, owner, horizontal=0):
        super().__init__(owner)
        self.timer = 18
        self.horizontal = horizontal
        self.burst_timer = 0
        self.passed_partner = False
        self.burst = self.add_hitbox(
            Hitbox(
                owner, 140, 140, (0, 0), damage=9,
                kbx=15, kby=15, angle=45, stun=16,
                colour=(160, 105, 255)
            )
        )
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 64, 92, (0, -50), damage=8, kbx=6, kby=17, angle=82, stun=16)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 8 * horizontal
        owner.y_velocity = -19
        owner.NoGravTimer = 12

    def update(self, targets):
        owner = self.owner
        owner.x_velocity = 8 * self.horizontal
        if self.timer > 0:
            owner.y_velocity = -15 if self.timer > 10 else -10
            owner.NoGravTimer = 2
            partner = owner.partner
            if (
                partner.role == "President"
                and not self.passed_partner
                and owner._hitbox_rect().colliderect(partner._hitbox_rect())
            ):
                self.passed_partner = True
                self.burst_timer = 5
                self.burst.zone.x = partner.x
                self.burst.zone.y = partner.y
                self.burst.set_active(True)

            self.hitbox.place(owner.x, owner.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.burst_timer > 0:
                # Keep the burst at the exact point where the Bodyguard crossed the President.
                self.burst.check(targets, self.facing)
                self.burst_timer -= 1
                if self.burst_timer <= 0:
                    self.burst.set_active(False)
            self.timer -= 1
        else:
            self.hitbox.set_active(False)
            self.burst.set_active(False)
            owner.NoGravTimer = 0
            self.end(recovery=10)


class PartnerCrater(Move):
    """Charge briefly, dive, then make a floor burst. Passing the president enlarges that burst."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "charge", 7
        self.fall_frames = 0
        self.amplified = False
        self.floor_timer = 0
        self.horizontal = 0
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 74, 62, (0, 40), damage=9, kbx=5, kby=20, angle=-90, stun=17, colour=(115, 145, 210))
        )
        self.floor = self.add_hitbox(
            Hitbox(owner, 150, 66, (0, 25), damage=6, kbx=11, kby=12, angle=65, stun=14, colour=(110, 140, 210))
        )
        owner.x_velocity = 0
        owner.y_velocity = -6
        owner.NoGravTimer = 6

    def update(self, targets):
        owner = self.owner
        partner = owner.partner

        if self.state == "charge":
            owner.x_velocity = 0
            owner.y_velocity = 0
            owner.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state = "slam"
                self.hitbox.set_active(True)
                if owner.held("left"):
                    self.horizontal = -1
                elif owner.held("right"):
                    self.horizontal = 1

        elif self.state == "slam":
            self.fall_frames += 1
            owner.x_velocity = self.horizontal * 7
            owner.y_velocity = 24
            owner.NoGravTimer = 2
            if partner.role == "President" and owner._hitbox_rect().colliderect(partner._hitbox_rect()):
                self.amplified = True

            if self.hitbox.check(targets, self.facing):
                owner.x_velocity = -8 * self.facing
                owner.y_velocity = -9
                owner.NoGravTimer = 0
                self.end(recovery=12)
                return

            if owner.coyote_time == COYOTE_TIME or self.fall_frames > 100:
                self.hitbox.set_active(False)
                if partner.role == "President" and owner._hitbox_rect().colliderect(partner._hitbox_rect()):
                    self.amplified = True
                self.state, self.floor_timer = "floor", 6
                self.floor.zone.width = 220 if self.amplified else 150
                self.floor.zone.height = 90 if self.amplified else 66
                self.floor.offset = (0, 24)
                self.floor.set_active(True)

        elif self.state == "floor":
            owner.x_velocity *= 0.65
            self.floor.place(owner.x, owner.y, self.facing)
            self.floor.check(targets, self.facing)
            self.floor_timer -= 1
            if self.floor_timer <= 0:
                self.floor.set_active(False)
                self.end(recovery=12)


class BodyguardPresident(Player):
    title = "Bodyguard and President"
    blurb = "Two bodies, one health pool. Protect the President—or put him in danger."
    sprite_name = "player"
    preview = "player"

    def __init__(self, currentLevel, name, x=None, y=None, size=100,
                 spawnIcon="p", controls=None, pad=None, pad_controls=None, slot=None):
        super().__init__(currentLevel, name, x, y, size, spawnIcon, controls, pad, pad_controls, slot)
        self.active_body = "Bodyguard"
        self.partner = PartnerProxy(self, "President", self.x + 54, self.y)
        self.held_object = None
        self.used_guard_dash = False
        self.used_guard_up = False
        self.used_shield_surf = False
        self.role_label = None

    @property
    def damage_taken_multiplier(self):
        return 0.5 if self.active_body == "Bodyguard" else 2.0

    @property
    def inactive_partner(self):
        return self.partner

    def make_hud(self, x, y):
        self.role_label = Text("BODYGUARD ACTIVE", x, y, 18, "white", outline=2)
        self.hud_sprites = [self.role_label]

    def update_hud(self):
        if self.role_label is not None:
            self.role_label.text = f"{self.active_body.upper()} ACTIVE"
            self.role_label.colour = (125, 165, 225) if self.active_body == "Bodyguard" else (220, 190, 105)

    def _swap(self):
        partner = self.partner
        old = (
            self.x, self.y, self.x_velocity, self.y_velocity,
            self.coyote_time, self.facing, self.jump_charges, self.dash_charges,
            self.actionableTimer,
        )
        partner_state = (
            partner.x, partner.y, partner.x_velocity, partner.y_velocity,
            partner.coyote_time, partner.facing, partner.jump_charges, partner.dash_charges,
            partner.actionableTimer,
        )
        self.go_to(partner_state[0], partner_state[1])
        self.x_velocity, self.y_velocity = partner_state[2], partner_state[3]
        self.coyote_time, self.facing = partner_state[4], partner_state[5]
        self.jump_charges, self.dash_charges = partner_state[6], partner_state[7]

        partner.go_to(old[0], old[1])
        partner.x_velocity, partner.y_velocity = old[2], old[3]
        partner.coyote_time, partner.facing = old[4], old[5]
        partner.jump_charges, partner.dash_charges = old[6], old[7]
        partner.actionableTimer = old[8]
        self.active_body, partner.role = partner.role, self.active_body
        self.direction = 90 if self.facing > 0 else 270
        partner.direction = 90 if partner.facing > 0 else 270
        self.actionableTimer = max(4, partner_state[8])
        self.actionable = False

    def _throw_held(self, direction):
        obj = self.held_object
        if obj is None:
            return
        self.held_object = None
        if direction == "up":
            obj.throw(self, 14, 90, self.facing)
        elif direction == "down":
            obj.throw(self, 13, -90, self.facing)
        elif direction == "side":
            obj.throw(self, 18, 0, _horizontal_input(self))
        else:
            obj.throw(self, 10, 0, self.facing)

    def _light(self, direction):
        if self.held_object is not None:
            self.start_attack(
                Attack(self, 1, 1, (0, 0), 2, 0, 8, 0, 0, 0, 0, 0,
                       on_fire=lambda owner: owner._throw_held(direction))
            )
            return

        if direction == "neutral":
            self.start_attack(PartnerGrab(self))
            return

        weak = self.active_body == "President"
        damage = 2 if weak else 5
        scale = 0.52 if weak else 1.0

        if direction == "side":
            self.start_attack(Attack(
                self, 68, 34, (36, 0), 3, 4, 8, damage,
                12 * scale, 4 * scale, 0, 10,
                sprite_name=None
            ))
        elif direction == "up":
            self.start_attack(Attack(
                self, 46, 70, (0, -35), 3, 4, 8, damage,
                4 * scale, 13 * scale, 82, 10
            ))
        elif direction == "down":
            def pogo(owner):
                owner.y_velocity = -12
                owner.NoGravTimer = 0
            self.start_attack(Attack(
                self, 54, 72, (0, 38), 3, 5, 9, damage,
                3 * scale, 15 * scale, -88, 12,
                on_connect=pogo
            ))

    def _president_heavy(self, direction):
        if direction == "side":
            self.start_attack(Attack(
                self, 1, 1, (0, 0), 7, 0, 12, 0, 0, 0, 0, 0,
                on_fire=lambda owner: PartnerProjectile(
                    owner, "bill", owner.x + 20 * owner.facing,
                    owner.y - 8, 8, 0, 0.28
                )
            ))
        elif direction == "up":
            nickel = getattr(self, "nickel", None)
            if nickel is not None and nickel in projectiles and nickel.mode == "flight":
                self.start_attack(PartnerTeleport(self, nickel))
            else:
                self.start_attack(Attack(
                    self, 1, 1, (0, 0), 5, 0, 10, 0, 0, 0, 0, 0,
                    on_fire=lambda owner: setattr(
                        owner, "nickel",
                        PartnerProjectile(owner, "nickel", owner.x, owner.y - 24, 11, 75, 0.38)
                    )
                ))
        elif direction == "down":
            self.start_attack(Attack(
                self, 1, 1, (0, 0), 6, 0, 12, 0, 0, 0, 0, 0,
                on_fire=lambda owner: PartnerProjectile(
                    owner, "flag", owner.x + 20 * owner.facing,
                    owner.y - 5, 9, 0, 0.2
                )
            ))

    def attackChecks(self, targets=()):
        if not self.actionable or self.current_attack is not None:
            return
        heavy, light = self.pressed("heavy"), self.pressed("light")
        if not (heavy or light):
            return

        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")
        direction = "down" if down else "up" if up else "side" if side else "neutral"

        if heavy:
            if direction == "neutral":
                self._swap()
            elif self.active_body == "President":
                self._president_heavy(direction)
            elif direction == "side":
                grounded = self.coyote_time == COYOTE_TIME
                if grounded or not self.used_guard_dash:
                    if not grounded:
                        self.used_guard_dash = True
                    self.start_attack(PartnerDash(self))
            elif direction == "up":
                if not self.used_guard_up:
                    self.used_guard_up = True
                    horizontal = -1 if self.held("left") else 1 if self.held("right") else 0
                    self.start_attack(PartnerLaunch(self, horizontal))
            else:
                self.start_attack(PartnerCrater(self))
        else:
            self._light(direction)

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        landed = not was_grounded and self.coyote_time == COYOTE_TIME
        if landed:
            self.used_guard_dash = False
            self.used_guard_up = False
            self.used_shield_surf = False
        self.partner.update_physics(currentLevel)

    def should_die(self):
        if super().should_die():
            return True
        from indigo.game.game import level
        return level is not None and (
            level.touching(self.partner, "Z") or level.touching(self.partner, "Q")
        )

    def reset_state(self):
        if self.held_object is not None:
            self.held_object._remove()
            self.held_object = None
        super().reset_state()
        self.active_body = "Bodyguard"
        self.partner.role = "President"
        self.partner.x_velocity = self.partner.y_velocity = 0
        self.partner.NoGravTimer = 0
        self.partner.coyote_time = 0
        self.partner.actionableTimer = 0
        self.partner.jump_charges = self.partner.max_jump_charges
        self.partner.dash_charges = self.partner.max_dash_charges
        self.partner.knockback_resistance = 0.05
        self.partner.facing = -self.facing
        try:
            from indigo.game import game as _game
            if _game.level is not None:
                px, py = _game.level.find(self.spawnIcon)[0]
                self.go_to(px, py)
                self.partner.go_to(px + 54 * self.facing, py)
        except (AttributeError, IndexError):
            self.partner.go_to(self.x + 54 * self.facing, self.y)
        self.used_guard_dash = False
        self.used_guard_up = False
        self.used_shield_surf = False
        if hasattr(self, "nickel"):
            self.nickel = None

    def on_hit(self):
        super().on_hit()

    def cleanup(self):
        if self.held_object is not None:
            self.held_object._remove()
            self.held_object = None
        if self.partner is not None:
            self.partner.delete()
            self.partner = None
        # Player.delete_hud() owns role_label because it is stored in hud_sprites.
        self.role_label = None


class PartnerTeleport(Move):
    """President's second up-heavy press: consume the airborne nickel and blink to it."""

    def __init__(self, owner, nickel):
        super().__init__(owner)
        self.nickel = nickel
        self.timer = 5
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 8

    def update(self, targets):
        owner = self.owner
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 2
        self.timer -= 1
        if self.timer <= 0:
            if self.nickel in projectiles:
                owner.go_to(self.nickel.x, self.nickel.y)
                self.nickel._remove()
            owner.x_velocity = 0
            owner.y_velocity = -5
            owner.NoGravTimer = 2
            self.end(recovery=8)
