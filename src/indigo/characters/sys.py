import math

from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile, projectiles
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Screen, Stage


GLITCH_MAX = 5
GLITCH_DAMAGE_PER_STACK = 0.10
GLITCH_KNOCKBACK_PER_STACK = 0.10
GLITCH_COLOURS = (
    (90, 255, 235),
    (190, 90, 255),
    (255, 90, 190),
    (105, 170, 255),
    (235, 245, 255),
)


class GlitchStatus:
    """Persistent five-point Glitched status attached to an affected fighter."""

    def __init__(self, target):
        self.target = target
        self.stacks = 0
        self.done = False
        self.points = [
            Box(
                7,
                7,
                GLITCH_COLOURS[i],
                target.x,
                target.y - 30,
                border=1,
                border_colour=(20, 20, 35),
                radius=2,
                fixed=False,
            )
            for i in range(GLITCH_MAX)
        ]
        target._glitch_status = self
        target.glitch_stacks = 0
        target.glitch_attack_multiplier = 1.0
        target.glitch_knockback_multiplier = 1.0
        self.update()

    def add(self, amount=1):
        if self.done:
            return 0
        self.stacks = min(GLITCH_MAX, self.stacks + amount)
        self.target.glitch_stacks = self.stacks
        multiplier = 1.0 + self.stacks * GLITCH_DAMAGE_PER_STACK
        self.target.glitch_attack_multiplier = multiplier
        self.target.glitch_knockback_multiplier = (
            1.0 + self.stacks * GLITCH_KNOCKBACK_PER_STACK
        )
        self.update()
        return self.stacks

    def update(self):
        if self.done:
            return
        # Five fixed slots keep the whole meter centred, even with one or two stacks.
        for i, point in enumerate(self.points):
            point.go_to(self.target.x + (i - 2) * 9, self.target.y - 31)
            point.visible = i < self.stacks

    def delete(self):
        if self.done:
            return
        self.done = True
        for point in self.points:
            point.delete()
        if getattr(self.target, "_glitch_status", None) is self:
            self.target._glitch_status = None
            self.target.glitch_stacks = 0
            self.target.glitch_attack_multiplier = 1.0
            self.target.glitch_knockback_multiplier = 1.0


def _glitch_status_target(target):
    """Map Bodyguard/President's inactive proxy back to its shared-health owner."""
    owner = getattr(target, "owner", None)
    if owner is not None and getattr(owner, "inactive_partner", None) is target:
        return owner
    return target


def apply_glitch(target, amount=1):
    """Apply one Glitched stack, capped at five, and refresh its overhead points."""
    target = _glitch_status_target(target)
    if target is None:
        return 0
    status = getattr(target, "_glitch_status", None)
    if status is None or status.done:
        status = GlitchStatus(target)
    return status.add(amount)


def clear_glitch(target):
    status = getattr(target, "_glitch_status", None)
    if status is not None:
        status.delete()


class SysMultiHit(Move):
    """Short multi-box attack used for Sys's two-part V-shaped lights."""

    def __init__(self, owner, boxes, startup=4, active=4, recovery=9):
        super().__init__(owner)
        self.startup = startup
        self.active = active
        self.recovery = recovery
        self.total_frames = startup + active + recovery
        self.frame = 0
        shared_hits = set()
        self.strikes = []
        for width, height, offset, damage, kbx, kby, angle, stun, on_hit in boxes:
            strike = self.add_hitbox(
                Hitbox(
                    owner,
                    width,
                    height,
                    offset,
                    damage=damage,
                    kbx=kbx,
                    kby=kby,
                    angle=angle,
                    stun=stun,
                    colour=GLITCH_COLOURS[0],
                )
            )
            strike.on_hit = on_hit
            strike.already_hit = shared_hits
            self.strikes.append(strike)

    def update(self, targets):
        owner = self.owner
        if self.frame == self.startup:
            for strike in self.strikes:
                strike.set_active(True)
        if self.startup <= self.frame < self.startup + self.active:
            for strike in self.strikes:
                strike.place(owner.x, owner.y, self.facing)
                strike.check(targets, self.facing)
        elif self.frame == self.startup + self.active:
            for strike in self.strikes:
                strike.set_active(False)

        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class SysGlitchField(Projectile):
    """A stationary, independent field that pulses Glitched after Sys can move again."""

    def __init__(self, owner):
        self.creator = owner
        self.frame = 0
        self.pulse_frames = (0, 10, 20)
        self.field_x = owner.x + owner.facing * 72
        self.field_y = owner.y
        self.visual = Box(
            92,
            76,
            (100, 45, 190),
            self.field_x,
            self.field_y,
            alpha=65,
            border=3,
            border_colour=GLITCH_COLOURS[0],
            radius=8,
            fixed=False,
        )
        hitbox = Hitbox(
            owner,
            92,
            76,
            (0, 0),
            damage=0,
            kbx=0,
            kby=0,
            angle=90,
            stun=0,
            colour=GLITCH_COLOURS[1],
            hitstop=0,
        )
        super().__init__(
            self.field_x,
            self.field_y,
            owner.facing,
            speed=0,
            lifetime=31,
            hitbox=hitbox,
            pierce=True,
            ignore_tiles=True,
        )

    def update(self, targets, tilemap):
        if self.frame in self.pulse_frames:
            self.visual.alpha = 190
            self.hitbox.place(self.x, self.y, self.facing)
            field_rect = self.hitbox.zone._rect()
            pulse_hits = set()
            for target in targets:
                status_target = _glitch_status_target(target)
                if status_target in pulse_hits:
                    continue
                stats = getattr(status_target, "stats", None)
                if stats is not None and stats.invuln > 0:
                    continue
                if getattr(target, "parrying", False):
                    continue
                if target._hitbox_rect().colliderect(field_rect):
                    pulse_hits.add(status_target)
                    apply_glitch(status_target)
                    # A tiny lift, without hitstun or cancelling the target's move.
                    target.y_velocity = min(target.y_velocity, -1.0)
                    target.NoGravTimer = max(target.NoGravTimer, 2)
        elif self.visual is not None:
            self.visual.alpha = max(55, self.visual.alpha - 7)

        self.frame += 1
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.delete()

    def delete(self):
        if self in projectiles:
            projectiles.remove(self)
        self.hitbox.delete()
        if self.visual is not None:
            self.visual.delete()
            self.visual = None
        self.lifetime = 0


class SysGlitchFieldCast(Move):
    """Brief placement animation; the field itself persists independently."""

    def __init__(self, owner):
        super().__init__(owner)
        self.startup = 8
        self.total_frames = self.startup
        self.frame = 0
        self.placed = False

    def update(self, targets):
        self.frame += 1
        if not self.placed and self.frame >= self.startup:
            self.placed = True
            SysGlitchField(self.owner)
            self.end(recovery=0)


class SysScreenwipe(Move):
    """A camera-sized wipe whose effect depends on each victim's Glitched stacks."""

    def __init__(self, owner):
        super().__init__(owner)
        self.startup = 6
        # Keep the wipe visible as a sustained screen-wide event.
        self.active = 24
        self.recovery = 18
        self.total_frames = self.startup + self.active + self.recovery
        self.frame = 0
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                Screen.width + 24,
                Screen.height + 24,
                (0, 0),
                damage=2,
                kbx=0,
                kby=0,
                angle=90,
                stun=8,
                colour=(160, 85, 255),
                hitstop=0,
            )
        )
        self.hitbox.on_hit = self._resolve_target
        self.hitbox.on_parried = lambda target: clear_glitch(
            _glitch_status_target(target)
        )

    def _resolve_target(self, target):
        status_target = _glitch_status_target(target)
        stacks = min(
            GLITCH_MAX, max(0, int(getattr(status_target, "glitch_stacks", 0)))
        )
        if stacks <= 0:
            return

        # Screenwipe consumes the entire Glitched meter after reading its tier.
        clear_glitch(status_target)

        if stacks <= 2:
            # Strip horizontal momentum and give only a tiny upward nudge.
            target.x_velocity = 0
            target.y_velocity = -1.75
            target.NoGravTimer = 3
        elif stacks <= 4:
            dx = target.x - Stage.camera.x
            dy = target.y - Stage.camera.y
            distance = math.hypot(dx, dy)
            if distance == 0:
                dx, dy, distance = 0, -1, 1
            target.x_velocity = dx / distance * 10
            target.y_velocity = dy / distance * 10
            target.NoGravTimer = 0
        else:
            status_target.force_ko = True

    def update(self, targets):
        owner = self.owner
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

        if self.frame == self.startup:
            self.hitbox.set_active(True)

        if self.startup <= self.frame < self.startup + self.active:
            # Unmarked fighters are deliberately excluded from the wipe's collision test.
            self.hitbox.place(Stage.camera.x, Stage.camera.y, 1)
            seen_targets = set()
            for target in targets:
                status_target = _glitch_status_target(target)
                if status_target in seen_targets:
                    continue
                seen_targets.add(status_target)
                if getattr(status_target, "glitch_stacks", 0) > 0:
                    self.hitbox.check([status_target], 1)
        elif self.frame == self.startup + self.active:
            self.hitbox.set_active(False)

        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class SysPhase(Move):
    """Brief stall, visible directional phase, then a Glitched upward burst."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state = "stall"
        self.timer = 8
        self.flight_time = 45
        self.exit_time = 6
        self.dx = self.dy = 0
        self.circle = None
        self.previous_visible = owner.visible
        self.colour = (
            PLAYER_COLOURS[owner.slot]
            if owner.slot is not None and 0 <= owner.slot < len(PLAYER_COLOURS)
            else (190, 120, 255)
        )
        self.exit_hitbox = self.add_hitbox(
            Hitbox(
                owner,
                58,
                58,
                (0, 0),
                damage=5,
                kbx=7,
                kby=14,
                angle=88,
                stun=14,
                colour=GLITCH_COLOURS[1],
            )
        )
        self.exit_hitbox.on_hit = apply_glitch
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def _read_direction(self):
        owner = self.owner
        self.dx = int(owner.held("right")) - int(owner.held("left"))
        self.dy = int(owner.held("down")) - int(owner.held("up"))
        if self.dx == 0 and self.dy == 0:
            self.dx = self.facing
        length = math.hypot(self.dx, self.dy) or 1
        self.dx /= length
        self.dy /= length

    def _enter_phase(self):
        self._read_direction()
        self.state = "flight"
        self.timer = self.flight_time
        # Phase is a visual/movement state only; Sys remains fully hittable.
        self.owner._sys_intangible = False
        self.owner.visible = False
        self.circle = Box(
            38,
            38,
            self.colour,
            self.owner.x,
            self.owner.y,
            border=2,
            border_colour=self.colour,
            radius=19,
            fixed=False,
        )

    def _begin_exit(self):
        if self.state == "exit":
            return
        self.owner._sys_intangible = False
        self.owner.visible = self.previous_visible
        if self.circle is not None:
            self.circle.delete()
            self.circle = None
        self.owner.x_velocity = 0
        self.owner.y_velocity = 0
        self.owner.NoGravTimer = 0
        self.exit_hitbox.set_active(True)
        self.state = "exit"
        self.timer = self.exit_time

    def cancel(self):
        self.owner._sys_intangible = False
        self.owner.visible = self.previous_visible
        if self.circle is not None:
            self.circle.delete()
            self.circle = None
        super().cancel()

    def update(self, targets):
        owner = self.owner
        if self.state == "stall":
            owner.x_velocity = 0
            owner.y_velocity = 0
            owner.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self._enter_phase()
            return

        if self.state == "flight":
            owner._sys_intangible = False
            # Re-read the directional inputs every frame so all eight directions
            # (and direction changes mid-flight) remain available.
            self._read_direction()
            owner.x_velocity = self.dx * 10
            owner.y_velocity = self.dy * 10
            owner.NoGravTimer = 2
            if self.circle is not None:
                self.circle.go_to(owner.x, owner.y)

            # Neutral heavy cleanly exits the phase; it never cancels the move.
            neutral_heavy = owner.pressed("heavy")
            self.timer -= 1
            if neutral_heavy or self.timer <= 0:
                self._begin_exit()
            return

        if self.state == "exit":
            owner._sys_intangible = False
            self.exit_hitbox.place(owner.x, owner.y, self.facing)
            self.exit_hitbox.check(targets, self.facing)
            self.timer -= 1
            if self.timer <= 0:
                self.end(recovery=8)


class SysTrailSegment:
    """A short-lived, status-only square in the returning projectile's Glitched trail."""

    def __init__(self, owner, x, y, shared_hits):
        self.x, self.y = x, y
        self.life = 22
        self.done = False
        self.hitbox = Hitbox(
            owner,
            22,
            22,
            (0, 0),
            damage=0,
            kbx=0,
            kby=0,
            angle=0,
            stun=0,
            colour=GLITCH_COLOURS[2],
            hitstop=0,
        )
        self.hitbox.on_hit = apply_glitch
        # This is a status-only collision: test the hidden hitbox's rectangle
        # manually so touching the trail does not cancel movement or attacks.
        self.hitbox.already_hit = shared_hits
        self.visual = Box(
            10,
            10,
            GLITCH_COLOURS[2],
            x,
            y,
            alpha=105,
            border=1,
            border_colour=GLITCH_COLOURS[0],
            radius=2,
            fixed=False,
        )

    def update(self, targets):
        if self.done:
            return
        self.hitbox.place(self.x, self.y, 1)
        trail_rect = self.hitbox.zone._rect()
        for target in targets:
            status_target = _glitch_status_target(target)
            if status_target in self.hitbox.already_hit:
                continue
            target_stats = getattr(status_target, "stats", None)
            if target_stats is not None and target_stats.invuln > 0:
                continue
            if target._hitbox_rect().colliderect(trail_rect):
                self.hitbox.already_hit.add(status_target)
                apply_glitch(status_target)
        self.life -= 1
        self.visual.alpha = max(0, int(105 * self.life / 22))
        if self.life <= 0:
            self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        self.hitbox.delete()
        self.visual.delete()


class SysArcProjectile(Projectile):
    """Square no-gravity wave: slows to a stop, waits, then returns to the floor beneath Sys."""

    OUTBOUND_START_SPEED = 12.5
    DECELERATION = 0.28
    RETURN_SPEED = 13
    WAIT_FRAMES = 18
    TRAIL_INTERVAL = 3
    MAX_TRAIL_SEGMENTS = 80

    def __init__(self, owner, grounded):
        self.creator = owner
        self.grounded_throw = grounded
        self.motion_speed = self.OUTBOUND_START_SPEED
        self.state = "outbound"
        self.wait_timer = self.WAIT_FRAMES
        self.target_x = None
        self.target_y = None
        self.frame = 0
        self.trail_timer = 0
        self.trails = []
        self.trail_hits = set()
        self.main_done = False
        self.direction_x = 0 if grounded else owner.facing
        self.direction_y = -1 if grounded else 0

        hitbox = Hitbox(
            owner,
            26,
            26,
            (0, 0),
            damage=3,
            kbx=6,
            kby=6,
            angle=90 if grounded else 0,
            stun=9,
            colour=GLITCH_COLOURS[0],
        )
        hitbox.on_hit = apply_glitch
        start_x = owner.x + (0 if grounded else 22 * owner.facing)
        start_y = owner.y - 18
        super().__init__(
            start_x,
            start_y,
            owner.facing,
            speed=0,
            lifetime=240,
            hitbox=hitbox,
            pierce=True,
            angle=0,
            gravity=0,
            ignore_tiles=True,
        )
        self.visual = Box(
            24,
            24,
            GLITCH_COLOURS[1],
            self.x,
            self.y,
            border=3,
            border_colour=GLITCH_COLOURS[0],
            radius=2,
            fixed=False,
        )

    def _record_trail(self):
        self.trail_timer += 1
        if self.trail_timer < self.TRAIL_INTERVAL:
            return
        self.trail_timer = 0
        self.trails.append(
            SysTrailSegment(self.owner, self.x, self.y, self.trail_hits)
        )
        if len(self.trails) > self.MAX_TRAIL_SEGMENTS:
            oldest = self.trails.pop(0)
            oldest.delete()

    def _find_ground_target(self, tilemap):
        x = max(1, min(tilemap.width - 1, int(self.owner.x)))
        start_y = max(0, int(self.owner.y))
        for y in range(start_y, tilemap.height, 4):
            if tilemap.is_solid(x, y):
                top = (y // tilemap.tile_size) * tilemap.tile_size
                return self.owner.x, top - 14
        return self.owner.x, tilemap.height - 14

    def _redirect(self, tilemap):
        # Sample the ground beneath Sys NOW, not at the moment the projectile was thrown.
        self.target_x, self.target_y = self._find_ground_target(tilemap)
        self.state = "return"

    def _update_trails(self, targets):
        for trail in self.trails[:]:
            trail.update(targets)
            if trail.done:
                self.trails.remove(trail)

    def _remove(self):
        if self in projectiles:
            projectiles.remove(self)
        self.hitbox.delete()
        if self.visual is not None:
            self.visual.delete()
            self.visual = None
        for trail in self.trails:
            trail.delete()
        self.trails.clear()
        self.state = "gone"

    def update(self, targets, tilemap):
        if self.state == "gone":
            return

        arrived = False
        if not self.main_done:
            self.lifetime -= 1
            if self.state == "outbound":
                next_x = self.x + self.direction_x * self.motion_speed
                next_y = self.y + self.direction_y * self.motion_speed
                if not tilemap.is_solid(next_x, next_y):
                    self.x, self.y = next_x, next_y
                    self.motion_speed = max(0, self.motion_speed - self.DECELERATION)
                    self._record_trail()
                else:
                    self.motion_speed = 0

                if self.motion_speed <= 0:
                    self.state = "wait"
                    self.wait_timer = self.WAIT_FRAMES

            elif self.state == "wait":
                self.wait_timer -= 1
                if self.wait_timer <= 0:
                    self._redirect(tilemap)

            elif self.state == "return":
                dx = self.target_x - self.x
                dy = self.target_y - self.y
                distance = math.hypot(dx, dy)
                if distance <= self.RETURN_SPEED:
                    self.x, self.y = self.target_x, self.target_y
                    arrived = True
                elif distance > 0:
                    self.x += dx / distance * self.RETURN_SPEED
                    self.y += dy / distance * self.RETURN_SPEED
                self._record_trail()

            self.hitbox.place(self.x, self.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.visual is not None:
                self.visual.go_to(self.x, self.y)

            if arrived or self.lifetime <= 0:
                self.main_done = True
                self.state = "done"
                self.hitbox.set_active(False)
                if self.visual is not None:
                    self.visual.delete()
                    self.visual = None

        self._update_trails(targets)
        if self.main_done and not self.trails:
            self._remove()


class Sys(Player):
    title = "Sys"
    blurb = "A living system error."
    sprite_name = "player"
    preview = "player"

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
            currentLevel,
            name,
            x,
            y,
            size,
            spawnIcon,
            controls,
            pad,
            pad_controls,
            slot,
        )
        self.used_sys_phase = False
        self._sys_intangible = False

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        grounded = self.coyote_time == COYOTE_TIME
        if grounded and not was_grounded:
            self.used_sys_phase = False

    def _remove_owned_projectiles(self):
        for projectile in projectiles[:]:
            if isinstance(projectile, (SysArcProjectile, SysGlitchField)) and projectile.creator is self:
                projectile._remove()

    def reset_state(self):
        self._remove_owned_projectiles()
        self.used_sys_phase = False
        self._sys_intangible = False
        clear_glitch(self)
        super().reset_state()

    def cleanup(self):
        self._remove_owned_projectiles()
        self._sys_intangible = False
        clear_glitch(self)

    def attackChecks(self, targets=()):
        if not self.actionable or self.current_attack is not None:
            return
        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        down = self.held("down")
        up = self.held("up")
        side = self.held("left") or self.held("right")

        if light:
            if down:
                self.sys_down_light()
            elif up:
                self.sys_up_light()
            elif side:
                self.sys_side_light()
            else:
                self.sys_neutral_light()
        else:
            if down:
                self.sys_down_heavy()
            elif up:
                self.sys_up_heavy()
            elif side:
                self.sys_side_heavy()
            else:
                self.sys_neutral_heavy()

    # ---------------- LIGHT ----------------

    def sys_neutral_light(self):
        move = Attack(
            self,
            58,
            58,
            (0, 0),
            startup=3,
            active=4,
            recovery=9,
            damage=5,
            knockbackx=11,
            knockbacky=11,
            angle=0,
            stun=12,
            mode="radial",
        )
        move.hitbox.on_hit = apply_glitch
        self.start_attack(move)

    def sys_side_light(self):
        self.start_attack(
            Attack(
                self,
                46,
                46,
                (34, 0),
                startup=3,
                active=3,
                recovery=9,
                damage=5,
                knockbackx=13,
                knockbacky=4,
                angle=0,
                stun=11,
            )
        )

    def sys_up_light(self):
        self.start_attack(
            SysMultiHit(
                self,
                [
                    (30, 54, (-22, -28), 5, 8, 12, 48, 12, None),
                    (30, 54, (22, -28), 5, 8, 12, 132, 12, None),
                ],
                startup=4,
                active=4,
                recovery=10,
            )
        )

    def sys_down_light(self):
        def pogo(target):
            self.y_velocity = -14
            self.NoGravTimer = 0
            self.coyote_time = 0

        self.start_attack(
            SysMultiHit(
                self,
                [
                    (30, 54, (-22, 28), 5, 8, 15, -48, 13, pogo),
                    (30, 54, (22, 28), 5, 8, 15, -132, 13, pogo),
                ],
                startup=4,
                active=4,
                recovery=10,
            )
        )

    # ---------------- HEAVY ----------------

    def sys_neutral_heavy(self):
        self.start_attack(SysScreenwipe(self))

    def sys_side_heavy(self):
        self.start_attack(SysGlitchFieldCast(self))

    def sys_up_heavy(self):
        if self.used_sys_phase:
            return
        self.used_sys_phase = True
        self.start_attack(SysPhase(self))

    def sys_down_heavy(self):
        grounded = self.coyote_time == COYOTE_TIME

        def fire(owner):
            SysArcProjectile(owner, grounded)

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=0,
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
