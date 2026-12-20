import math

import pygame

import indigo.game.game as _game
from indigo import MatchSystem as ms
from indigo.characters.the_watcher import floor_below
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.attack import Attack
from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.game.combat.projectile import Projectile
from indigo.game.player import COYOTE_TIME, Player
from indigo.GameSnake import Box, Particles, Text


class SliceBleed:
    """A small damage-over-time effect from Slice's knife. It deliberately bypasses on_dealt_hit,
    so its ticks never build Slice's three-hit meter."""

    DAMAGE = 1
    INTERVAL = 20
    TICKS = 3

    def __init__(self, owner, target, damage=None):
        self.owner, self.target = owner, target
        self.damage = self.DAMAGE if damage is None else damage
        self.timer = self.INTERVAL
        self.ticks_left = self.TICKS
        self.done = False

    def update(self, targets):
        if self.done:
            return
        if self.target not in targets:
            self.delete()
            return

        self.timer -= 1
        if self.timer > 0:
            return

        stats = getattr(self.target, "stats", None)
        if stats is None or getattr(stats, "invuln", 0) <= 0:
            self.target.health += self.damage
            # Keep damage / KO credit accurate without invoking the character-hit passive.
            ms.record_hit(self.owner, self.target, self.damage)
            from indigo.game.training import training_on_hit

            training_on_hit(self.owner, self.target, self.damage)

        self.ticks_left -= 1
        if self.ticks_left <= 0:
            self.delete()
        else:
            self.timer = self.INTERVAL

    def delete(self):
        self.done = True



class SliceDashEcho:
    """After a delay, replay Slice's dash path as one travelling horizontal hitbox."""

    def __init__(self, owner, path, facing):
        self.owner = owner
        self.path = list(path)
        self.facing = facing
        self.delay = 12
        self.index = 0
        self.done = not self.path
        self.hitbox = Hitbox(
            owner, 46, 34, (0, 0), damage=6, kbx=18, kby=3, angle=0, stun=13
        )
        self.hitbox.set_active(False)

    def update(self, targets):
        if self.done:
            return
        if self.delay > 0:
            self.delay -= 1
            return
        if self.index >= len(self.path):
            self.delete()
            return
        x, y = self.path[self.index]
        self.hitbox.set_active(True)
        self.hitbox.place(x, y, self.facing)
        self.hitbox.check(targets, self.facing)
        self.index += 1
        if self.index >= len(self.path):
            self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        self.hitbox.delete()


class SliceSideDash(Move):
    """Side-heavy: briefly stalls, then dashes forward. A full Down-B charge leaves a delayed echo."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state = "stall"
        self.started_grounded = owner.coyote_time == COYOTE_TIME
        self.timer = 5
        self.dash_timer = 13
        self.path = [(owner.x, owner.y)]
        self.full_charge = owner.slice_charge >= owner.CHARGE_MAX
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 74, 42, (39, 0), damage=7, kbx=15, kby=4, angle=8, stun=14)
        )
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        if self.state == "stall":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            o._refresh_grounded_during_slice_move(self.started_grounded)
            self.timer -= 1
            if self.timer <= 0:
                self.state = "dash"
                self.hitbox.set_active(True)

        if self.state == "dash":
            o.x_velocity = 22 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            o._refresh_grounded_during_slice_move(self.started_grounded)
            self.path.append((o.x, o.y))
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.dash_timer -= 1
            if self.dash_timer <= 0:
                self.hitbox.set_active(False)
                o.x_velocity = 0
                o.y_velocity = 0
                o.NoGravTimer = 0
                if self.full_charge:
                    o.effects.append(SliceDashEcho(o, self.path, self.facing))
                self.end(recovery=10)


class SliceChargedGroundSlide(Move):
    """Full-charge grounded down-light becomes a long low slide that stops on contact."""

    def __init__(self, owner):
        super().__init__(owner)
        self.started_grounded = owner.coyote_time == COYOTE_TIME
        self.timer = 20
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 76, 30, (38, 9), damage=8, kbx=14, kby=18, angle=55, stun=13)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 19 * self.facing
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        o.x_velocity = 19 * self.facing
        o.y_velocity = 0
        o.NoGravTimer = 2
        o._refresh_grounded_during_slice_move(self.started_grounded)
        self.hitbox.place(o.x, o.y, self.facing)
        hit = self.hitbox.check(targets, self.facing)
        if self.cancelled:
            return
        self.timer -= 1
        if hit or self.timer <= 0:
            self.hitbox.set_active(False)
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=8)


class SliceGroundStab(Move):
    """Grounded down-light: a small ground stab, then a delayed vertical column at the same spot."""

    def __init__(self, owner):
        super().__init__(owner)
        self.origin = (owner.x, owner.y)
        self.state, self.timer = "startup", 5
        self.warning_frame = 0
        self.stab = self.add_hitbox(
            Hitbox(owner, 32, 30, (20, 7), damage=3, kbx=4, kby=4, angle=25, stun=7)
        )
        self.column = self.add_hitbox(
            Hitbox(
                owner, 32, 245, (0, -132), damage=7, kbx=5, kby=13, angle=90, stun=13
            )
        )

    def update(self, targets):
        if self.state == "startup":
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "stab", 3
                self.stab.set_active(True)

        elif self.state == "stab":
            self.stab.place(self.origin[0], self.origin[1], self.facing)
            self.stab.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.stab.set_active(False)
                self.state, self.timer = "delay", 60
                # Release movement during the wind-up. The column remains locked
                # to the original stab location while Slice can walk away.
                self.owner.actionableTimer = 0
                self.owner.actionable = True
                self.warning_frame = 0
                # Mark the exact floor position where the delayed column will erupt.
                Particles.burst(
                    self.origin[0],
                    self.origin[1] + 16,
                    count=22,
                    colour=[(220, 235, 255), (150, 195, 255), (255, 255, 255)],
                    direction=0,
                    spread=150,
                    speed=(2, 5),
                    life=(12, 24),
                    size=(2, 4),
                    gravity=0.12,
                )

        elif self.state == "delay":
            self.timer -= 1
            self.warning_frame += 1
            if self.warning_frame % 8 == 0:
                Particles.burst(
                    self.origin[0],
                    self.origin[1] + 16,
                    count=7,
                    colour=[(170, 210, 255), (235, 245, 255)],
                    direction=0,
                    spread=135,
                    speed=(1, 3),
                    life=(8, 15),
                    size=(2, 3),
                    gravity=0.08,
                )
            if self.timer <= 0:
                self.state, self.timer = "column", 7
                self.column.set_active(True)
                Particles.burst(
                    self.origin[0],
                    self.origin[1] + 16,
                    count=28,
                    colour=[(210, 230, 255), (145, 185, 255), (255, 255, 255)],
                    direction=0,
                    spread=160,
                    speed=(2, 7),
                    life=(10, 22),
                    size=(2, 4),
                    gravity=0.18,
                )

        elif self.state == "column":
            self.column.place(self.origin[0], self.origin[1], 1)
            self.column.check(targets, 1)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.column.set_active(False)
                self.state, self.timer = "recovery", 12

        elif self.state == "recovery":
            self.timer -= 1
            if self.timer <= 0:
                self.end()


class SliceCrosscut(Move):
    """Side-heavy: a forward slash and an upward slash active at the same time."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 6
        self.side = self.add_hitbox(
            Hitbox(owner, 52, 88, (43, 4), damage=7, kbx=13, kby=7, angle=25, stun=14)
        )
        self.up = self.add_hitbox(
            Hitbox(owner, 88, 52, (5, -49), damage=7, kbx=7, kby=18, angle=90, stun=15)
        )
        # A target caught in the overlap should only be hit once by the crosscut.
        self.up.already_hit = self.side.already_hit

    def update(self, targets):
        o = self.owner
        if self.state == "startup":
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "active", 5
                self.side.set_active(True)
                self.up.set_active(True)

        elif self.state == "active":
            self.side.place(o.x, o.y, self.facing)
            self.up.place(o.x, o.y, self.facing)
            self.side.check(targets, self.facing)
            if self.cancelled:
                return
            self.up.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.side.set_active(False)
                self.up.set_active(False)
                self.state, self.timer = "recovery", 14

        elif self.state == "recovery":
            self.timer -= 1
            if self.timer <= 0:
                self.end()


class SliceUpHeavy(Move):
    """Up-heavy: rise with a close hitbox, hang briefly, then dash horizontally."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "rise", 9
        self.charged = owner.slice_charge >= owner.CHARGE_MAX
        self.dragged_targets = set()
        self.dash_direction = owner.facing
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 62, 72, (0, -4), damage=7, kbx=8, kby=13, angle=80, stun=15)
        )
        self.dash_hitbox = self.add_hitbox(
            Hitbox(
                owner,
                92 if self.charged else 72,
                46 if self.charged else 42,
                (44 if self.charged else 30, 0),
                damage=8,
                kbx=16 if self.charged else 13,
                kby=7,
                angle=8 if self.charged else 20,
                stun=16 if self.charged else 14,
            )
        )
        self.dash_hitbox.on_hit = lambda target: self.dragged_targets.add(target)
        self.hitbox.set_active(True)
        owner.x_velocity = 0
        owner.y_velocity = -20
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner

        if self.state == "rise":
            o.x_velocity = 0
            o.y_velocity = -20
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "hang", 8
                o.y_velocity = 0

        elif self.state == "hang":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.hitbox.set_active(False)
                self.dash_hitbox.set_active(True)
                if o.held("left"):
                    self.dash_direction = -1
                elif o.held("right"):
                    self.dash_direction = 1
                self.state, self.timer = "dash", 18 if self.charged else 9

        elif self.state == "dash":
            dash_speed = 25 if self.charged else 18
            o.x_velocity = dash_speed * self.dash_direction
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.dash_hitbox.place(o.x, o.y, self.dash_direction)
            self.dash_hitbox.check(targets, self.dash_direction)
            if self.cancelled:
                return
            if self.charged:
                for target in tuple(self.dragged_targets):
                    if target not in targets:
                        self.dragged_targets.discard(target)
                        continue
                    target.x = o.x + 42 * self.dash_direction
                    target.y = o.y
                    target.x_velocity = o.x_velocity
                    target.y_velocity = 0
                    target.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.dash_hitbox.set_active(False)
                o.x_velocity = 0
                o.y_velocity = 0
                o.NoGravTimer = 0
                for target in self.dragged_targets:
                    target.x_velocity = 14 * self.dash_direction
                    target.y_velocity = -2
                    target.NoGravTimer = 0
                self.end(recovery=14)


class SliceOrbitDash(Move):
    """Neutral-heavy: stall in place, choose a direction, then dash through it.
    A connected dash can be repeated; a miss leaves Slice falling until landing."""

    DASH_DISTANCE = 216
    STEP = 8
    HITBOX_SIZE = 26
    TRAIL_LINGER = 7
    AIM_RADIUS = 43

    def __init__(self, owner):
        super().__init__(owner)
        self.state = "aim"
        self.started_grounded = owner.coyote_time == COYOTE_TIME
        self.full_charge = owner.slice_charge >= owner.CHARGE_MAX
        self.direction = (float(self.facing), 0.0)
        self.just_started = True
        self.dash_hitboxes = []
        self.dash_landed = False
        self.linger_timer = 0

        colour = PLAYER_COLOURS[(owner.slot or 0) % len(PLAYER_COLOURS)]
        self.marker = Box(
            12,
            12,
            colour,
            owner.x + self.facing * self.AIM_RADIUS,
            owner.y,
            border=2,
            border_colour="white",
            radius=6,
            fixed=False,
        )

        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def _read_direction(self):
        """Convert the held horizontal/vertical inputs into one of eight normalized directions."""
        o = self.owner
        dx = int(o.held("right")) - int(o.held("left"))
        dy = int(o.held("down")) - int(o.held("up"))

        if dx == 0 and dy == 0:
            return

        length = math.hypot(dx, dy)
        self.direction = (dx / length, dy / length)

    def _place_marker(self):
        if self.marker is None:
            return
        dx, dy = self.direction
        self.marker.go_to(
            self.owner.x + dx * self.AIM_RADIUS, self.owner.y + dy * self.AIM_RADIUS
        )

    def _clear_dash_hitboxes(self):
        for hb in self.dash_hitboxes:
            hb.delete()
            if hb in self.hitboxes:
                self.hitboxes.remove(hb)
        self.dash_hitboxes.clear()

    def _dash(self, targets):
        o = self.owner
        dx, dy = self.direction
        start_x, start_y = o.x, o.y
        end_x, end_y = start_x, start_y
        current_level = _game.level

        # Move in small collision-checked steps so the dash cannot pass through walls.
        for distance in range(self.STEP, self.DASH_DISTANCE + 1, self.STEP):
            next_x = start_x + dx * distance
            next_y = start_y + dy * distance
            old_x, old_y = o.x, o.y
            o.x, o.y = next_x, next_y
            if current_level is not None and current_level.touching(o):
                o.x, o.y = old_x, old_y
                break
            end_x, end_y = next_x, next_y

        travelled = math.hypot(end_x - start_x, end_y - start_y)
        angle = (
            math.degrees(math.atan2(-(end_y - start_y), end_x - start_x))
            if travelled
            else math.degrees(math.atan2(-dy, dx))
        )
        segment_count = max(1, math.ceil(travelled / 12))
        shared_hits = set()

        # Check trail segments from the start outward. The first hit stops the dash.
        self.dash_landed = False
        hit_x, hit_y = end_x, end_y
        for i in range(segment_count + 1):
            fraction = i / segment_count
            x = start_x + (end_x - start_x) * fraction
            y = start_y + (end_y - start_y) * fraction
            hb = Hitbox(
                o,
                self.HITBOX_SIZE,
                self.HITBOX_SIZE,
                (0, 0),
                damage=10,
                kbx=15,
                kby=13,
                angle=angle,
                stun=19,
            )
            hb.already_hit = shared_hits
            hb.on_hit = lambda target, owner=o: owner.effects.append(
                SliceBleed(owner, target)
            )
            hb.set_active(True)
            hb.place(x, y, 1)
            self.dash_hitboxes.append(hb)
            self.hitboxes.append(hb)
            if hb.check(targets, 1):
                self.dash_landed = True
                hit_x, hit_y = x, y
                break
            if self.cancelled:
                return

        # A hit cuts movement short at the first point of contact.
        o.x, o.y = hit_x, hit_y
        o.x_velocity = 0
        o.y_velocity = 0
        o.NoGravTimer = 0
        o._refresh_grounded_during_slice_move(self.started_grounded)
        self.linger_timer = self.TRAIL_LINGER
        self.state = "linger"
        if self.marker is not None:
            self.marker.visible = False

    def update(self, targets):
        o = self.owner

        if self.state == "aim":
            # Hold Slice still in the air while the player chooses a direction.
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            o._refresh_grounded_during_slice_move(self.started_grounded)
            self._read_direction()
            self._place_marker()

            if self.just_started:
                self.just_started = False
            elif o.pressed("parry"):
                # Parry exits the entire neutral-heavy chain and returns control to Slice.
                o.NoGravTimer = 0
                self.end()
                return
            elif o.pressed("heavy"):
                self._dash(targets)

        elif self.state == "linger":
            # Keep checking the whole dash trail for a few frames after movement stops.
            for hb in self.dash_hitboxes:
                self.dash_landed = hb.check(targets, 1) or self.dash_landed
                if self.cancelled:
                    return

            self.linger_timer -= 1
            if self.linger_timer <= 0:
                self._clear_dash_hitboxes()
                if self.dash_landed:
                    # A confirmed hit ends this use of Neutral Heavy. The player
                    # can press Neutral Heavy again to start a fresh dash.
                    o.NoGravTimer = 0
                    o.side_heavy_used = False
                    if self.marker is not None:
                        self.marker.delete()
                        self.marker = None
                    self.end(recovery=6)
                else:
                    o.NoGravTimer = 0
                    if self.marker is not None:
                        self.marker.delete()
                        self.marker = None
                    if self.full_charge:
                        o.neutral_heavy_locked = True
                        self.end(recovery=0)
                    else:
                        self.state = "missed"

        elif self.state == "missed":
            # A miss cannot be repeated until Slice lands. Full Down-B charge removes
            # the extra miss endlag, but the attempt does not refund any charge.
            if o.coyote_time == COYOTE_TIME:
                self.end(recovery=0 if self.full_charge else 8)

    def cancel(self):
        if self.marker is not None:
            self.marker.delete()
            self.marker = None
        self._clear_dash_hitboxes()
        super().cancel()


class SliceGroundWave:
    """A low blade wave that follows the floor and erupts upward when an opponent is above it."""

    SPEED = 11
    LIFE = 70

    def __init__(self, owner):
        self.owner = owner
        self.facing = owner.facing
        self.x = owner.x + 24 * self.facing
        self.life = self.LIFE
        self.done = False
        self.floor_y = floor_below(self.x, owner.y + 12, limit=100)
        if self.floor_y is None:
            self.done = True
            self.visual = None
            self.hitbox = None
            return
        self.y = self.floor_y - 8
        self.visual = Box(
            48,
            14,
            (150, 205, 255),
            self.x,
            self.y,
            border=2,
            border_colour=(235, 245, 255),
            radius=7,
            fixed=False,
        )
        self.hitbox = Hitbox(
            owner,
            54,
            100,
            (0, -48),
            damage=10,
            kbx=11,
            kby=16,
            angle=74,
            stun=18,
            colour=(150, 205, 255),
        )
        self.hitbox.set_active(False)

    def update(self, targets):
        if self.done:
            return
        next_x = self.x + self.SPEED * self.facing
        next_floor = floor_below(next_x, self.floor_y + 4, limit=90)
        # A missing floor means the wave reached a ledge. A wall also stops it.
        if (
            next_floor is None
            or _game.level.is_solid(next_x, next_floor - 24)
            or abs(next_floor - self.floor_y) > _game.level.tile_size
        ):
            self.delete()
            return
        self.x, self.floor_y = next_x, next_floor
        self.y = self.floor_y - 8
        self.visual.go_to(self.x, self.y)

        trigger = pygame.Rect(round(self.x - 36), round(self.floor_y - 112), 72, 110)
        above = any(target._hitbox_rect().colliderect(trigger) for target in targets)
        self.hitbox.set_active(above)
        if above:
            self.hitbox.place(self.x, self.floor_y - 8, self.facing)
            if self.hitbox.check(targets, self.facing):
                self.delete()
                return

        self.life -= 1
        if self.life <= 0:
            self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        if self.visual is not None:
            self.visual.delete()
            self.visual = None
        if self.hitbox is not None:
            self.hitbox.delete()
            self.hitbox = None


class Slice(Player):
    sprite_name = "player"  # placeholder until Slice's character art is added
    preview = "player"
    title = "Slice"
    blurb = "A blade fighter who builds a charged Down Heavy by landing hits."

    CHARGE_MAX = 7
    BAR_SIZE = 16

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
        self.slice_charge = 0
        self.slice_up_heavy_used = False
        self.side_heavy_used = False
        self.neutral_heavy_locked = False
        self.deny_timer = 0
        self.hud_tick = 0
        self.effects = []

    # ---------------- passive: three landed hits charge Down Heavy ----------------

    def on_dealt_hit(self, damage, target):
        self.slice_charge = min(self.CHARGE_MAX, self.slice_charge + 1)

    def _refresh_grounded_during_slice_move(self, started_grounded):
        """Keep a floor dash grounded while gravity is locked, but not after leaving a ledge."""
        if not started_grounded or _game.level is None:
            return

        foot_y = self.y + 13
        floor_y = floor_below(self.x, foot_y, limit=20)
        if floor_y is not None and abs(floor_y - foot_y) <= 12:
            self.coyote_time = COYOTE_TIME

    def handle_movement(self, currentLevel):
        if self.deny_timer > 0:
            self.deny_timer -= 1
        super().handle_movement(currentLevel)

        grounded = self.coyote_time == COYOTE_TIME
        if grounded:
            self.slice_up_heavy_used = False
            self.side_heavy_used = False
            self.neutral_heavy_locked = False

    # ---------------- bleed effect housekeeping ----------------

    def update_attack(self, targets):
        super().update_attack(targets)
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def clear_effects(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    def reset_state(self):
        self.clear_effects()
        self.slice_charge = 0
        self.deny_timer = 0
        self.slice_up_heavy_used = False
        self.side_heavy_used = False
        self.neutral_heavy_locked = False
        super().reset_state()

    def cleanup(self):
        self.clear_effects()

    # ---------------- HUD ----------------

    def make_hud(self, x, y):
        colour = PLAYER_COLOURS[self.slot]
        self.meter_segments = []
        for i in range(self.CHARGE_MAX):
            segment_x = x - ((self.CHARGE_MAX - 1) * 22) / 2 + i * 22
            segment = Box(
                self.BAR_SIZE,
                self.BAR_SIZE,
                (105, 105, 105),
                segment_x,
                y,
                border=2,
                border_colour="black",
                radius=0,
            )
            self.meter_segments.append(segment)
        self.meter_label = Text("DOWN B", x, y - 19, 15, colour, outline=2)
        self.hud_sprites = self.meter_segments + [self.meter_label]

    def update_hud(self):
        self.hud_tick += 1
        grounded = self.coyote_time == COYOTE_TIME
        full = self.slice_charge >= self.CHARGE_MAX
        ready = self.slice_charge >= self.CHARGE_MAX
        shape = 0 if grounded else self.BAR_SIZE / 2
        for i, segment in enumerate(self.meter_segments):
            segment.visible = True
            segment.radius = shape
            if self.deny_timer > 0:
                segment.colour = (235, 65, 65)
                segment.alpha = 255
            elif i < self.slice_charge:
                segment.colour = PLAYER_COLOURS[self.slot]
                segment.alpha = 255 if not full or (self.hud_tick // 8) % 2 else 150
            else:
                segment.colour = (105, 105, 105)
                segment.alpha = 100
        self.meter_label.text = "DOWN B READY" if ready else "DOWN B"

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
                self.slice_down_b(grounded)
            elif up:
                self.slice_up_heavy()
            elif side:
                self.side_heavy()
            else:
                self.orbit_dash()
        else:
            if down:
                if grounded:
                    self.ground_stab()
                else:
                    self.dive_slice()
            elif up:
                self.rising_slash()
            elif side:
                self.side_slash()
            else:
                if not self.try_riposte(targets):
                    self.knife()

    # ---------------- HEAVY ----------------

    def orbit_dash(self):
        if self.neutral_heavy_locked:
            return
        self.start_attack(SliceOrbitDash(self))

    def crosscut(self):
        self.start_attack(SliceCrosscut(self))

    def side_heavy(self):
        if self.side_heavy_used:
            return
        self.side_heavy_used = True
        self.start_attack(SliceSideDash(self))

    def slice_up_heavy(self):
        # Slice gets one Up Heavy before he must touch the ground again.
        if self.slice_up_heavy_used:
            return
        self.slice_up_heavy_used = True
        self.start_attack(SliceUpHeavy(self))

    def slice_down_b(self, grounded):
        required = self.CHARGE_MAX
        if self.slice_charge < required:
            self.deny_timer = 20
            return
        self.slice_charge = 0
        if grounded:
            self.start_attack(
                Attack(
                    self,
                    width=220,
                    height=150,
                    offset=(0, -105),
                    startup=5,
                    active=8,
                    recovery=22,
                    damage=19,
                    knockbackx=16,
                    knockbacky=52,
                    angle=90,
                    stun=26,
                )
            )
        else:
            # Launch immediately when the aerial Down B is started, rather than
            # waiting for startup or the attack's recovery to finish.
            self.x_velocity = 0
            self.y_velocity = -17
            self.NoGravTimer = 0
            self.start_attack(
                Attack(
                    self,
                    width=220,
                    height=150,
                    offset=(0, 105),
                    startup=6,
                    active=8,
                    recovery=26,
                    damage=19,
                    knockbackx=16,
                    knockbacky=52,
                    angle=-90,
                    stun=26,
                )
            )

    # ---------------- LIGHT ----------------

    def knife(self):
        def fire(owner):
            knife_hit = Hitbox(
                owner, 18, 12, (0, 0), damage=4, kbx=8, kby=5, angle=16, stun=9
            )
            bleed_damage = 7 if self.slice_charge >= self.CHARGE_MAX else 1
            knife_hit.on_hit = lambda target, damage=bleed_damage: owner.effects.append(
                SliceBleed(owner, target, damage=damage)
            )
            Projectile(
                owner.x + 20 * owner.facing,
                owner.y - 3,
                owner.facing,
                speed=19,
                lifetime=48,
                hitbox=knife_hit,
                angle=4,
                gravity=0.08,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=5,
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

    def side_slash(self):
        self.start_attack(
            Attack(
                self,
                width=58,
                height=36,
                offset=(32, 0),
                startup=3,
                active=4,
                recovery=8,
                damage=5,
                knockbackx=10,
                knockbacky=6,
                angle=24,
                stun=10,
            )
        )

    def rising_slash(self):
        self.start_attack(
            Attack(
                self,
                width=52,
                height=86,
                offset=(10, -42),
                startup=4,
                active=5,
                recovery=9,
                damage=6,
                knockbackx=6,
                knockbacky=12,
                angle=90,
                stun=12,
            )
        )

    def ground_stab(self):
        if self.slice_charge >= self.CHARGE_MAX:
            self.start_attack(SliceChargedGroundSlide(self))
            return

        def lunge(owner):
            owner.x_velocity = 9 * owner.facing

        self.start_attack(
            Attack(
                self,
                width=76,
                height=24,
                offset=(30, 14),
                startup=2,
                active=6,
                recovery=10,
                damage=6,
                knockbackx=9,
                knockbacky=18,
                angle=82,
                stun=13,
                on_fire=lunge,
            )
        )

    def dive_slice(self):
        def bounce(owner):
            owner.y_velocity = -12
            owner.NoGravTimer = 0

        self.start_attack(
            Attack(
                self,
                width=56,
                height=52,
                offset=(0, 30),
                startup=3,
                active=10,
                recovery=10,
                damage=6,
                knockbackx=7,
                knockbacky=12,
                angle=-82,
                stun=12,
                on_connect=bounce,
            )
        )
