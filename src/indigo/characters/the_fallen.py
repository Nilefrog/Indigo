import math

from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Text


class FallenArrow(Projectile):
    """A gravity-affected arrow whose launch direction follows its current trajectory."""

    def update(self, targets, tilemap):
        self.fall += self.gravity
        horizontal = self.speed * math.cos(math.radians(self.angle))
        vertical = -self.speed * math.sin(math.radians(self.angle)) + self.fall
        self.hitbox.angle = math.degrees(math.atan2(-vertical, max(0.001, horizontal)))
        # Projectile.update applies gravity itself, so undo this frame's preview.
        self.fall -= self.gravity
        super().update(targets, tilemap)


class FallenSkySword(Projectile):
    """The up-heavy projectile; striking a target or wall immediately starts the slam."""

    def __init__(self, *args, on_contact, **kwargs):
        self.on_contact = on_contact
        super().__init__(*args, **kwargs)

    def update(self, targets, tilemap):
        if self not in projectiles:
            return
        super().update(targets, tilemap)
        # Projectile.update removes the projectile on a successful hit or tile impact,
        # but leaves lifetime positive. Natural expiry must not trigger the slam early.
        if self not in projectiles and self.lifetime > 0:
            self.on_contact(self.x, self.y)


class FallenShieldProjectile(Projectile):
    """The shield kicked away when The Fallen spends an aerial jump."""

    def __init__(self, owner, facing):
        hitbox = Hitbox(
            owner, 58, 20, (0, 0), damage=5, kbx=11, kby=5,
            angle=18, stun=11, colour=(155, 170, 190)
        )
        super().__init__(
            owner.x + 18 * facing, owner.y + 12, facing,
            speed=15, lifetime=42, hitbox=hitbox, angle=12, gravity=0.24
        )
        self.visual = Box(
            62, 14, (155, 170, 190), self.x, self.y,
            border=3, border_colour=(55, 65, 85), radius=5, fixed=False
        )
        self.visual.direction = 90 if facing > 0 else 270

    def _remove(self):
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        if self.visual is not None:
            self.visual.delete()
            self.visual = None

    def update(self, targets, tilemap):
        super().update(targets, tilemap)
        if self in projectiles:
            self.visual.go_to(self.x, self.y)
            self.visual.direction = 90 if self.facing > 0 else 270
        elif self.visual is not None:
            self.visual.delete()
            self.visual = None


class FallenBladeWave(Projectile):
    """A travelling horizontal blade wave released after The Fallen's down-heavy slash."""

    def __init__(self, owner, facing):
        hitbox = Hitbox(
            owner, 48, 48, (0, 0), damage=5, kbx=15, kby=2,
            angle=0, stun=12, colour=(165, 180, 205)
        )
        super().__init__(
            owner.x + 24 * facing, owner.y, facing,
            speed=14.5, lifetime=46, hitbox=hitbox, angle=0, gravity=0
        )
        self.visual = Box(
            14, 60, (145, 165, 195), self.x, self.y,
            border=2, border_colour=(65, 80, 110), radius=4, fixed=False
        )
        self.visual.direction = 90 if facing > 0 else 270

    def _remove(self):
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        if self.visual is not None:
            self.visual.delete()
            self.visual = None

    def update(self, targets, tilemap):
        super().update(targets, tilemap)
        if self in projectiles:
            self.visual.go_to(self.x, self.y)
            self.visual.direction = 90 if self.facing > 0 else 270
        elif self.visual is not None:
            self.visual.delete()
            self.visual = None


class FallenSpear(Projectile):
    """A throwable lance that can stick in fighters, the floor, or become a one-way wall platform."""

    LENGTH = 104
    RECALL_SPEED = 34
    TARGET_PULL_SPEED = 24

    def __init__(self, owner):
        from indigo.game import game as _game

        self.fallen_owner = owner
        self.tilemap = _game.level
        self.mode = "flight"
        self.stuck_target = None
        self.platform_hitbox = None
        self.returning = False
        self.gravity_force = 0.22
        self.fall = 0
        self.x = owner.x + 22 * owner.facing
        self.y = owner.y - 5
        self.facing = owner.facing
        self.speed = 13
        self.lifetime = 240
        hb = Hitbox(
            owner, self.LENGTH, 14, (0, 0),
            damage=7, kbx=11, kby=4, angle=0, stun=14,
            colour=(155, 165, 180)
        )
        super().__init__(
            self.x, self.y, self.facing, self.speed, self.lifetime,
            hb, angle=0, gravity=self.gravity_force
        )
        self.visual = Box(
            self.LENGTH, 9, (150, 160, 175), self.x, self.y,
            border=2, border_colour=(55, 60, 75), radius=3, fixed=False
        )
        self.hitbox.on_hit = self._stick_in_target

    def _stick_in_target(self, target):
        if self.mode == "flight":
            self.stuck_target = target
            self.mode = "enemy"
            self.speed = 0
            self.gravity = 0
            self.fall = 0
            self.hitbox.set_active(False)

    def _make_platform(self):
        # The spear itself is the one-way platform; no map tiles are created or changed.
        half_length = self.LENGTH / 2
        half_height = 5
        # Align the one-way collision surface to whole pixels. Player hitboxes
        # use integer Rect edges, so this avoids fractional-height contact drift.
        self.platform_hitbox = (
            round(self.x - half_length),
            round(self.y - half_height),
            round(self.x + half_length),
            round(self.y + half_height),
        )
        self.mode = "platform"
        self.speed = self.gravity = self.fall = 0
        self.hitbox.set_active(False)

    def _remove_platform(self):
        self.platform_hitbox = None

    def recall(self):
        if self.mode in ("gone", "return"):
            return
        self._remove_platform()
        self.mode = "return"
        self.returning = True
        self.gravity = self.fall = 0
        if self.stuck_target is not None:
            # Re-anchor the spear to the target's current position before the pull begins.
            self.x = self.stuck_target.x - 28 * self.facing
            self.y = self.stuck_target.y
            self.stuck_target.x_velocity = 0
            self.stuck_target.y_velocity = 0
            self.stuck_target.NoGravTimer = 2
            self.visual.go_to(self.x, self.y)
        self.hitbox.owner = self.fallen_owner
        self.hitbox.damage = 4
        self.hitbox.kbx = 7
        self.hitbox.kby = 5
        self.hitbox.angle = 0
        self.hitbox.stun = 10
        self.hitbox.on_hit = None
        self.hitbox.set_active(True)
        self.hitbox.already_hit = (
            {self.stuck_target} if self.stuck_target is not None else set()
        )

    def reflect(self, parrier):
        if self.mode == "return":
            # A returning spear ignores parries and keeps coming home.
            return
        if self.mode != "flight":
            return
        self.facing = -self.facing
        self.speed = min(self.speed * 1.25, 22)
        self.hitbox.owner = parrier
        self.hitbox.already_hit = {parrier}

    def _remove(self):
        self._remove_platform()
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        if self.visual is not None:
            self.visual.delete()
            self.visual = None
        self.mode = "gone"
        if getattr(self.fallen_owner, "spear", None) is self:
            self.fallen_owner.spear = None

    def update(self, targets, tilemap):
        from indigo.game import game as _game

        if self.mode == "gone":
            return

        if self.mode == "enemy":
            if self.stuck_target not in targets and self.stuck_target not in _game.players:
                self.mode = "floor"
                self.stuck_target = None
            else:
                self.x = self.stuck_target.x - 28 * self.facing
                self.y = self.stuck_target.y
                self.visual.go_to(self.x, self.y)
                self.lifetime -= 1
                if self.lifetime <= 0:
                    self._remove()
            return

        if self.mode == "platform":
            # A wall-mounted platform lasts until its owner recalls it or is eliminated.
            self.visual.go_to(self.x, self.y)
            return

        if self.mode == "floor":
            self.visual.go_to(self.x, self.y)
            self.lifetime -= 1
            if self.lifetime <= 0:
                self._remove()
            return

        if self.mode == "return":
            owner = self.fallen_owner
            old_x, old_y = self.x, self.y
            dx, dy = owner.x - self.x, owner.y - self.y
            distance = math.hypot(dx, dy)
            travel = min(self.RECALL_SPEED, distance)

            if distance > 0:
                self.x += dx / distance * travel
                self.y += dy / distance * travel

            target = self.stuck_target
            if target is not None:
                # Keep the speared fighter fixed to the same offset from the spear.
                # Matching the spear's per-frame movement prevents the two from drifting apart.
                target.x = self.x + 28 * self.facing
                target.y = self.y
                target.NoGravTimer = 2

                if distance <= self.RECALL_SPEED:
                    target.x_velocity = 0
                    target.y_velocity = 0
                    target.NoGravTimer = 0
                else:
                    target.x_velocity = self.x - old_x
                    target.y_velocity = self.y - old_y

            self.hitbox.place(self.x, self.y, self.facing)
            self.hitbox.check(targets, self.facing)
            self.visual.go_to(self.x, self.y)

            if distance <= self.RECALL_SPEED:
                self._remove()
                return

            self.lifetime -= 1
            if self.lifetime <= 0:
                if target is not None:
                    target.x_velocity = 0
                    target.y_velocity = 0
                    target.NoGravTimer = 0
                self._remove()
            return

        # Outbound flight. Check the long lance tip against walls and its underside against the floor.
        old_x, old_y = self.x, self.y
        self.fall += self.gravity_force
        next_x = self.x + self.speed * self.facing
        next_y = self.y + self.fall
        wall = tilemap.is_solid(next_x + self.facing * (self.LENGTH / 2), next_y)
        floor = tilemap.is_solid(next_x, next_y + 10)
        if wall:
            # Stop with the spear's tip lodged at the wall face, leaving its length
            # extending outwards as a usable platform instead of buried in the wall.
            tile_size = tilemap.tile_size
            wall_probe_x = next_x + self.facing * (self.LENGTH / 2)
            wall_col = int(wall_probe_x // tile_size)
            if self.facing > 0:
                self.x = wall_col * tile_size - self.LENGTH / 2 + 1
            else:
                self.x = (wall_col + 1) * tile_size + self.LENGTH / 2 - 1
            self.y = next_y
            self._make_platform()
            self.visual.go_to(self.x, self.y)
            return
        if floor:
            self.x, self.y = next_x, old_y
            self.mode = "floor"
            self.speed = self.gravity = self.fall = 0
            self.hitbox.set_active(False)
            self.visual.go_to(self.x, self.y)
            return

        self.x, self.y = next_x, next_y
        self.hitbox.place(self.x, self.y, self.facing)
        self.hitbox.check(targets, self.facing)
        self.visual.go_to(self.x, self.y)
        if self.mode == "flight":
            self.lifetime -= 1
            if self.lifetime <= 0:
                self._remove()


class ShieldSurf(Move):
    """A controlled, slower shield ride with a low front contact hitbox."""

    SPEED = 10.5

    def __init__(self, owner):
        super().__init__(owner)
        if owner.held("left"):
            self.facing = -1
        elif owner.held("right"):
            self.facing = 1
        owner.facing = self.facing

        self.started = True
        self.shield = Box(
            70, 14, (150, 165, 185), owner.x, owner.y + 23,
            border=3, border_colour=(55, 65, 85), radius=5, fixed=False
        )
        self.surf_hitbox = self.add_hitbox(
            Hitbox(
                owner, 48, 20, (40, 22), damage=4, kbx=9, kby=3,
                angle=0, stun=10, colour=(125, 145, 175)
            )
        )
        self.surf_hitbox.set_active(True)
        owner.x_velocity = self.SPEED * self.facing

    def cancel(self):
        if self.shield is not None:
            self.shield.delete()
            self.shield = None
        super().cancel()

    def _head_jump(self, targets):
        owner = self.owner
        if owner.y_velocity < 0:
            return False

        player_rect = owner._hitbox_rect()
        player_bottom_offset = player_rect.bottom - owner.y
        for target in targets:
            if target is owner or target.y <= owner.y:
                continue
            target_rect = target._hitbox_rect()
            if player_rect.right <= target_rect.left or player_rect.left >= target_rect.right:
                continue

            # Treat the top of a nearby fighter as a temporary platform.
            vertical_gap = target_rect.top - player_rect.bottom
            if not -14 <= vertical_gap <= 25:
                continue

            owner.y = target_rect.top - player_bottom_offset
            owner.y_velocity = -owner.jump_velocity
            owner.coyote_time = 0
            owner.jump_charges = owner.max_jump_charges
            owner.jump_buffer = 0
            owner.NoGravTimer = 0
            return True
        return False

    def _kick_shield_away(self):
        owner = self.owner
        if self.shield is not None:
            self.shield.delete()
            self.shield = None
        FallenShieldProjectile(owner, self.facing)

    def update(self, targets):
        owner = self.owner

        if (
            owner.pressed("heavy")
            and (owner.held("left") or owner.held("right"))
            and not self.started
        ):
            self.end(recovery=5)
            return
        self.started = False

        owner.facing = self.facing
        owner.x_velocity = self.SPEED * self.facing
        if self.shield is not None:
            self.shield.go_to(owner.x, owner.y + 23)
            self.shield.direction = 90 if self.facing > 0 else 270

        self.surf_hitbox.place(owner.x, owner.y, self.facing)
        self.surf_hitbox.check(targets, self.facing)

        if not owner.pressed("jump"):
            return

        grounded = owner.coyote_time == COYOTE_TIME
        if grounded:
            # A normal floor jump, without interrupting the surf.
            owner.y_velocity = -owner.jump_velocity
            owner.coyote_time = 0
            owner.jump_buffer = 0
            owner.NoGravTimer = 0
            return

        if self._head_jump(targets):
            # Landing on another fighter's head behaves like a grounded jump.
            # The shield ride continues and all jump charges are restored.
            return

        # Kicking away from the shield is a separate surf dismount, not a
        # normal air jump, so it remains available after all jump charges are spent.
        owner.y_velocity = -(owner.jump_velocity + 2)
        owner.jump_buffer = 0
        owner.NoGravTimer = 0
        owner.used_shield_surf = True
        self._kick_shield_away()
        self.end(recovery=7)


class FallenSkyLeap(Move):
    """Throw a sword, hover briefly, teleport to it, then perform a downward finisher."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "throw", 36
        self.sword = None
        self.slam = self.add_hitbox(
            Hitbox(
                owner, 108, 54, (32, 30), damage=9,
                kbx=15, kby=28, angle=-75, stun=20
            )
        )
        self.slam.set_active(False)
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 3

        sword_hit = Hitbox(
            owner, 24, 24, (0, 0), damage=4, kbx=10, kby=2, angle=0, stun=10,
            colour=(185, 190, 205)
        )
        self.sword_target = None
        sword_hit.on_hit = self._on_sword_hit
        self.sword = FallenSkySword(
            owner.x + 12 * self.facing,
            owner.y - 10,
            self.facing,
            speed=18,
            lifetime=100,
            hitbox=sword_hit,
            angle=85,
            gravity=0.10,
            on_contact=self._on_sword_contact,
        )

    def cancel(self):
        if self.sword is not None and self.sword in projectiles:
            self.sword.hitbox.delete()
            projectiles.remove(self.sword)
        super().cancel()

    def _teleport_safely(self, target_x, target_y):
        owner = self.owner
        from indigo.game import game as _game

        tilemap = _game.level
        old_position = (owner.x, owner.y)
        if tilemap is None:
            owner.go_to(target_x, target_y)
            return True

        step = max(8, tilemap.tile_size // 4)
        max_radius = tilemap.tile_size * 6
        offsets = [(0, 0)]
        for radius in range(step, max_radius + step, step):
            for dx in range(-radius, radius + 1, step):
                offsets.append((dx, -radius))
                offsets.append((dx, radius))
            for dy in range(-radius + step, radius, step):
                offsets.append((-radius, dy))
                offsets.append((radius, dy))

        for dx, dy in offsets:
            owner.go_to(target_x + dx, target_y + dy)
            rect = owner._hitbox_rect()
            inside_map = (
                rect.left >= 0
                and rect.top >= 0
                and rect.right <= tilemap.width
                and rect.bottom <= tilemap.height
            )
            if (
                inside_map
                and not tilemap.touching(owner)
                and not tilemap.touching(owner, "QZ")
            ):
                return True

        # If the sword is surrounded by terrain or a blast-zone edge, do not teleport
        # into it. Keep the fighter at the previous safe location instead.
        owner.go_to(*old_position)
        return False

    def _begin_slam(self, sword_x=None, sword_y=None):
        if self.state != "throw":
            return
        if self.sword is not None:
            target_x = self.sword.x if sword_x is None else sword_x
            target_y = self.sword.y if sword_y is None else sword_y

            if self.sword_target is not None:
                # Lead the target by one frame of movement, then place the slam
                # hitbox over them when the downward attack begins moving.
                target = self.sword_target
                predicted_x = target.x + target.x_velocity
                predicted_y = target.y + target.y_velocity
                owner_x = predicted_x - 36 * self.facing
                owner_y = predicted_y - 66
                self._teleport_safely(owner_x, owner_y)
            else:
                # Wall/floor impacts keep the normal sword-position teleport.
                self._teleport_safely(target_x, target_y + 24)

            if self.sword in projectiles:
                self.sword.hitbox.delete()
                projectiles.remove(self.sword)
        self.sword_target = None
        self.slam.set_active(True)
        self.state, self.timer = "slam", 60
        self.owner.x_velocity = 4 * self.facing
        self.owner.y_velocity = 36
        self.owner.NoGravTimer = 2

    def _on_sword_hit(self, target):
        # Remember the fighter that was struck so the follow-up slam can be
        # positioned to intersect their knockback path.
        self.sword_target = target

    def _on_sword_contact(self, sword_x, sword_y):
        # Called in the same projectile update that detects a hit or wall impact.
        self._begin_slam(sword_x, sword_y)

    def update(self, targets):
        owner = self.owner
        if self.state == "throw":
            owner.x_velocity = 0
            owner.y_velocity = 0
            owner.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self._begin_slam()

        elif self.state == "slam":
            owner.x_velocity = 4 * self.facing
            owner.y_velocity = 36
            owner.NoGravTimer = 2
            self.slam.place(owner.x, owner.y, self.facing)
            if self.slam.check(targets, self.facing):
                owner.x_velocity = -8 * self.facing
                owner.y_velocity = -10
                owner.NoGravTimer = 0
                self.end(recovery=12)
                return
            self.timer -= 1
            if self.timer <= 0 or owner.coyote_time == COYOTE_TIME:
                self.slam.set_active(False)
                owner.NoGravTimer = 0
                self.end(recovery=12)


class TheFallen(Player):
    title = "The Fallen"
    blurb = "The last knight of a war."
    sprite_name = "player"
    preview = "player"
    eliminate_after_first_ko = True

    def __init__(self, currentLevel, name, x=None, y=None, size=100,
                 spawnIcon="p", controls=None, pad=None, pad_controls=None, slot=None):
        super().__init__(currentLevel, name, x, y, size, spawnIcon, controls, pad, pad_controls, slot)
        self.spear = None
        self.used_shield_surf = False
        self._knockback_immunity = 0
        self._known_kills = 0
        self.novissime_label = None

    def make_hud(self, x, y):
        self.novissime_label = Text(
            "novissime", x, y, 22, (185, 195, 215), outline=2
        )
        self.hud_sprites = [self.novissime_label]

    @property
    def damage_taken_multiplier(self):
        from indigo.game import game as _game
        extra_enemies = max(0, len(_game.players) - 3)
        return max(0.0, 0.75 - 0.10 * extra_enemies)

    @property
    def knockback_resistance(self):
        return 0.0 if self._knockback_immunity > 0 else 1.0

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        if self._knockback_immunity > 0:
            self._knockback_immunity -= 1
        if not was_grounded and self.coyote_time == COYOTE_TIME:
            self.used_shield_surf = False

    def on_parry_success(self):
        super().on_parry_success()
        self.health = max(0, self.health - 10)

    def on_enemy_death(self, dead):
        if self.stats.kills > self._known_kills:
            self._known_kills = self.stats.kills
            self.health = 0
            self._knockback_immunity = 180

    def reset_state(self):
        super().reset_state()
        self._knockback_immunity = 0
        self._known_kills = getattr(self, "stats", None).kills if getattr(self, "stats", None) else 0
        self.used_shield_surf = False
        if self.spear is not None:
            self.spear._remove()
            self.spear = None

    def attackChecks(self, targets=()):
        if not self.actionable or self.current_attack is not None:
            return
        heavy, light = self.pressed("heavy"), self.pressed("light")
        if not (heavy or light):
            return
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")

        if light:
            if down:
                self.down_slash()
            elif up:
                self.up_slash()
            elif side:
                self.side_slash()
            else:
                self.bow_shot()
            return

        if down:
            self.down_heavy()
        elif up:
            self.start_attack(FallenSkyLeap(self))
        elif side:
            if self.coyote_time != COYOTE_TIME and self.used_shield_surf:
                return
            self.used_shield_surf = True
            self.start_attack(ShieldSurf(self))
        else:
            if self.spear is not None and self.spear.mode != "gone":
                self.spear.recall()
                self.start_attack(
                    Attack(self, 1, 1, (0, 0), 1, 0, 6, 0, 0, 0, 0, 0)
                )
            else:
                def throw_spear(owner):
                    owner.spear = FallenSpear(owner)
                    # A small recoil gives the throw a little weight without becoming a launch.
                    owner.x_velocity = -2.5 * owner.facing
                    owner.y_velocity = -2.0
                    owner.NoGravTimer = 3

                self.start_attack(
                    Attack(
                        self, 1, 1, (0, 0), 6, 0, 10, 0, 0, 0, 0, 0,
                        on_fire=throw_spear,
                    )
                )

    def on_hit(self):
        if isinstance(self.current_attack, FallenSkyLeap):
            # The leap/teleport/slam is deliberately committed unless its slam hits someone.
            return
        super().on_hit()

    def on_parried(self, parrier):
        if isinstance(self.current_attack, FallenSkyLeap):
            return
        super().on_parried(parrier)

    def bow_shot(self):
        def fire(owner):
            hb = Hitbox(
                owner, 26, 9, (0, 0), damage=5, kbx=12, kby=8,
                angle=12, stun=12, colour=(185, 190, 205)
            )
            FallenArrow(
                owner.x + 18 * owner.facing, owner.y - 8, owner.facing,
                speed=20, lifetime=65, hitbox=hb, angle=12, gravity=0.20
            )
        self.start_attack(Attack(self, 1, 1, (0, 0), 5, 0, 12, 0, 0, 0, 0, 0, on_fire=fire))

    def side_slash(self):
        self.start_attack(Attack(
            self, 82, 36, (42, 0), 3, 5, 8, 5, 15, 5, 0, 11
        ))

    def up_slash(self):
        self.start_attack(Attack(
            self, 58, 104, (4, -52), 4, 5, 9, 6, 6, 16, 86, 13
        ))

    def down_slash(self):
        def pogo(owner):
            owner.y_velocity = -14
            owner.NoGravTimer = 0
        self.start_attack(Attack(
            self, 62, 82, (0, 42), 3, 5, 10, 6, 3, 23, -90, 14,
            on_connect=pogo
        ))

    def down_heavy(self):
        def fire(owner):
            FallenBladeWave(owner, owner.facing)

        self.start_attack(
            Attack(
                self, 96, 40, (48, 0),
                startup=5, active=4, recovery=14,
                damage=9, knockbackx=19, knockbacky=3,
                angle=0, stun=16, on_fire=fire
            )
        )

    def cleanup(self):
        if self.spear is not None:
            self.spear._remove()
            self.spear = None
