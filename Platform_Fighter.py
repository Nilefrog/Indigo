import asyncio
import math
import os
import random
import time
import zlib
from types import SimpleNamespace

import pygame

import MatchSystem as ms  # rules, lives, stats, crowns, match screens
import Network  # online play: lobby server + client
from Controls import *  # per-player key / button layouts + saved settings
from GameSnake import *
from Menus import *  # main menu, settings, character select, pause
from OnlineMenus import online_menu
from Remote import Remote  # phones used as controllers over the local Wi-Fi

# Set the Screen Size and FPS
Screen.size(1280, 720)
Screen.fps = 60

# Allows the Screen to be Moved and Altered
Screen.set_resizable(True)

# LEVEL LAYOUTS AND LOADING
default_stage = """
QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx1xxx2xbx3xxx4xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx000000000000000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx00000000000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx000000000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx0000000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx00000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ
"""
twin_islands = """
QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxbxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxx1xxxxxx2xxxxxxxxxxxxxxxxxxxxxxxxx3xxxxxx4xxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxx000000000000000xxxxxxxxxxxxxxxxxx000000000000000xxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxx00000000000xxxxxxxxxxxxxxxxxxxxxx00000000000xxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxx00000000xxxxxxxxxxxxxxxxxxxxxxxxx000000000xxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxx000000xxxxxxxxxxxxxxxxxxxxxxxxxxx0000000xxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxx0000xxxxxxxxxxxxxxxxxxxxxxxxxxxxx00000xxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ
"""
invertigo = """
QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxx000000000000xxxxx1xxx2xbx3xxx4xxxxxx000000000000000xxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
Zxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx000000000000000xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxZ
ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ
"""

default_legend = {
    "0": "ground",
    "#": "wall",
}


# ---------------- extra stages ----------------
# Stage Builder thingy for when im lazzzyyy
def make_stage(cols, rows, platforms, spawns, barrel):
    grid = [["x"] * cols for _ in range(rows)]
    for c in range(cols):
        grid[0][c], grid[rows - 1][c] = "Q", "Z"
    for r in range(1, rows):
        grid[r][0] = grid[r][cols - 1] = "Z"
    for c, r, w, h in platforms:
        for rr in range(r, r + h):
            for cc in range(c, c + w):
                grid[rr][cc] = "0"
    for i, (c, r) in enumerate(spawns):
        grid[r][c] = str(i + 1)
    grid[barrel[1]][barrel[0]] = "b"
    return "\n".join("".join(row) for row in grid)


# Every stage the map select screen offers. layout = the stage, legend = which tile picture each character uses.
MAPS = [
    {
        "name": "Sky Isles",
        "blurb": "The classic. Open sky and one big drifting platform.",
        "layout": default_stage,
    },
    {"name": "Twin Isles", "blurb": "Two side by side islands", "layout": twin_islands},
    {
        "name": "Invertigo",
        "blurb": "Two islands and one tiny platform in the middle.",
        "layout": invertigo,
    },
]
allLevels = {i + 1: m["layout"] for i, m in enumerate(MAPS)}
allLegends = {i + 1: default_legend for i in range(len(MAPS))}


def load_level(level_num, LevelList, LegendList):
    global level

    legend = LegendList[level_num]
    layout = LevelList[level_num]
    level = TileMap(layout, legend, tile_size=32, solid="0#")


P1_CONTROLS = {
    "left": "a",
    "right": "d",
    "up": "w",
    "down": "s",
    "jump": "space",
    "dash": "left shift",
    "parry": "q",
    "heavy": "h",
    "light": "j",
}

P2_CONTROLS = {
    "left": "left",
    "right": "right",
    "up": "up",
    "down": "down",
    "jump": "right shift",
    "dash": "right ctrl",
    "parry": "/",
    "heavy": ".",
    "light": ",",
}

# Controller bindings (shared by every controller). Names: a b x y  lb rb  lt rt  start back  l3 r3
# "left" "right" "up" "down" mean left stick OR d-pad. A binding can be one name or a tuple of names.
# Buttons are named by POSITION, so "a" is the bottom face button (Cross on PlayStation).
PAD_CONTROLS = {
    "left": "left",
    "right": "right",
    "up": "up",
    "down": "down",
    "jump": "a",
    "dash": "rt",
    "parry": "lt",
    "heavy": "y",
    "light": "x",
}

# Every player slot gets its OWN copy of these, which the Settings menu can change. Players 3 and 4 have no keyboard keys by default
# (they are controller players until you bind some in Settings > Controls), and the choices are saved to settings.json.
settings = Settings(default_keys=[P1_CONTROLS, P2_CONTROLS], default_pad=PAD_CONTROLS)
settings.apply()

# Everything that can change how a fight plays out. Online, players must have identical copies or the fights would drift apart.
_HERE = os.path.dirname(os.path.abspath(__file__))
ONLINE_BUILD = Network.build_id(
    [
        os.path.join(_HERE, f)
        for f in ("Platform_Fighter.py", "GameSnake.py", "MatchSystem.py")
    ]
)

# The random numbers that affect gameplay (e.g. how fast a droplet is thrown). Seeded identically for everyone online.
# (random_float() is still fine for particles and sounds, which only change how things LOOK.)
sim_rng = random.Random()

# ==========================================================
# MOVEMENT TUNING
# ==========================================================

# How many frames you can still jump after leaving the ground. It's also how the game knows you're standing on
# something: touching the floor sets coyote_time to COYOTE_TIME, and "exactly COYOTE_TIME" means "grounded this frame".
COYOTE_TIME = 15

# ==========================================================
# PARRY / RIPOSTE TUNING
# ==========================================================

PARRY_STUN = (
    180  # frames an attacker is stunned (and open to a riposte) after being parried
)
RIPOSTE_RANGE_X = 80  # how close you must be to a parried player for neutral+light to become a riposte
RIPOSTE_RANGE_Y = 45

# ==========================================================
# VFX
# ==========================================================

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

# CLASSES

# ==========================================================
# COMBAT BUILDING BLOCKS
#   Hitbox     - one damaging rectangle (owns the knockback maths, and what happens when it's parried)
#   Move       - base class for anything that can sit in player.current_attack
#   Attack     - the simple "startup / active / recovery" move (one hitbox)
#   Projectile - a hitbox that travels on its own
# ==========================================================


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
            return False
        hitsfx = ["Dmg", "Dmg2", "Dmg3"]
        Sound.play(hitsfx[random_number(0, 2)])
        dealt = (
            self.damage * match.rules.damage_mult * getattr(self.owner, "power", 1)
        )  # the Damage Rate rule, and the owner's attack power (Sion's Pain Trade)
        target.health += dealt
        ms.record_hit(
            self.owner, target, dealt
        )  # stats + remembers who hit you last (for kill credit)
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
        elif self.mode == "pull":
            toward_owner = 1 if self.owner.x > target.x else -1
            vx, vy = math.cos(a) * toward_owner, -math.sin(a)
        else:
            vx, vy = math.cos(a) * facing, -math.sin(a)

        target.on_hit()  # cancels whatever the victim was doing (first, it releases the move's lock)
        knockback_scale = getattr(self.owner, "knockback_power", 1.0)
        knockback_resistance = getattr(target, "knockback_resistance", 1.0)
        target.x_velocity = vx * self.kbx * scale * knockback_scale * knockback_resistance
        target.y_velocity = vy * self.kby * scale * knockback_scale * knockback_resistance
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


class Move:
    """Base class for anything that can be stored in Player.current_attack.
    Needs: update(targets), cancel(), .finished and .total_frames (the lock applied by start_attack)."""

    total_frames = (
        10**6
    )  # variable-length moves lock the owner "forever" and free them with end()

    def __init__(self, owner):
        self.owner = owner
        self.facing = (
            owner.facing
        )  # snapshot, so holding left/right mid-move can't flip it
        self.finished = False
        self.cancelled = False
        self.hitboxes = []

    def add_hitbox(self, hitbox):
        self.hitboxes.append(hitbox)
        return hitbox

    def update(self, targets):
        pass

    def end(self, recovery=0):
        """Finish the move. recovery = extra frames the owner stays locked afterwards."""
        if not self.cancelled:  # a cancelled move (parried, hit...) must not overwrite the stun that cancelled it
            self.owner.actionableTimer = recovery
        self.finished = True
        self.cancel()

    def cancel(self):
        self.cancelled = True
        for hb in self.hitboxes:
            hb.delete()


class Attack(Move):
    """The simple move: startup -> active -> recovery, with a single hitbox.
    on_fire(owner)    - called once on the first active frame (recoil, spawning projectiles...)
    on_connect(owner) - called whenever the hitbox lands a hit (pogo bounce...)
    hitstop           - frames to freeze the game when it lands (None = worked out from damage, 0 = never)
    active=0 gives a move that never hits, handy for throws that only spawn a projectile."""

    def __init__(
        self,
        owner,
        width,
        height,
        offset,
        startup,
        active,
        recovery,
        damage,
        knockbackx,
        knockbacky,
        angle,
        stun,
        mode="angle",
        on_fire=None,
        on_connect=None,
        hitstop=None,
        sprite_name=None,
        pose_sprite_name=None,
        pose_frames=0,
        sprite_frames=None,
        on_end=None,
    ):
        super().__init__(owner)
        self.startup, self.active, self.recovery = startup, active, recovery
        self.total_frames = startup + active + recovery
        self.frame = 0
        self.on_fire = on_fire
        self.on_connect = on_connect
        self.on_end = on_end
        self.sprite_name = sprite_name
        self.sprite_frames = sprite_frames
        if sprite_frames is not None:
            # Keep the move alive long enough for the requested visual tail.
            self.total_frames = max(self.total_frames, sprite_frames)
        self._player_sprite_state = None
        self.pose_sprite_name, self.pose_frames = pose_sprite_name, pose_frames
        self.pose_visual = None
        self._pose_was_visible = None
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                width,
                height,
                offset,
                damage,
                knockbackx,
                knockbacky,
                angle,
                stun,
                mode,
                hitstop=hitstop,
            )
        )

    def is_active(self):
        return self.startup <= self.frame < self.startup + self.active

    def _restore_player_sprite(self):
        if self._player_sprite_state is not None:
            self.owner._costumes, self.owner.name, self.owner.costume = (
                self._player_sprite_state
            )
            self._player_sprite_state = None

    def cancel(self):
        self._restore_player_sprite()
        if self.pose_visual is not None:
            self.pose_visual.delete()
            self.pose_visual = None
        if self._pose_was_visible is not None:
            self.owner.visible = self._pose_was_visible
            self._pose_was_visible = None
        super().cancel()

    def update(self, targets):
        o = self.owner
        if self.frame == self.startup and self.on_fire:
            self.on_fire(o)

        active_now = self.is_active()
        self.hitbox.set_active(active_now)
        self.hitbox.place(o.x, o.y, self.facing)

        # Optional full-character pose, shown over the player during a move.
        pose_now = (
            self.pose_sprite_name is not None
            and self.startup <= self.frame < self.startup + self.pose_frames
        )
        if pose_now:
            if self.pose_visual is None:
                self._pose_was_visible = o.visible
                self.pose_visual = Sprite(self.pose_sprite_name, o.x, o.y, o.size)
                self.pose_visual.rotate_mode = "flip"
            o.visible = False
            self.pose_visual.go_to(o.x, o.y)
            self.pose_visual.direction = 90 if self.facing > 0 else 270
        elif self.pose_visual is not None:
            self.pose_visual.delete()
            self.pose_visual = None
            if self._pose_was_visible is not None:
                o.visible = self._pose_was_visible
                self._pose_was_visible = None

        # Swap the player's own image during active frames by default.
        # sprite_frames optionally keeps the replacement visible for a set
        # number of frames, including startup/recovery and a short visual tail.
        sprite_now = self.sprite_name is not None and (
            active_now
            if self.sprite_frames is None
            else self.frame < self.sprite_frames
        )
        if sprite_now:
            if self._player_sprite_state is None:
                self._player_sprite_state = (o._costumes, o.name, o.costume)
                o._costumes = o._load_costumes(self.sprite_name)
                o.name = self.sprite_name
                o.costume = 0

            # Movement is locked during an attack, so update the visual facing
            # directly from horizontal input without changing the hitbox's snapshot.
            if o.held("left"):
                o.direction = 270
            elif o.held("right"):
                o.direction = 90
            else:
                o.direction = 90 if self.facing > 0 else 270
        else:
            self._restore_player_sprite()

        if self.hitbox.check(targets, self.facing) and self.on_connect:
            self.on_connect(o)

        self.frame += 1
        if self.frame >= self.total_frames:
            self.finished = True
            self.cancel()
            if self.on_end:
                self.on_end(o)


projectiles = []

# Areas where gravity is different (Angellica's gravity zone). Each one has .scale and .contains(player).
gravity_fields = []


def gravity_scale(player):
    """How strongly gravity pulls this player right now (1 = normal). Overlapping fields don't stack: the weakest one wins."""
    return min([f.scale for f in gravity_fields if f.contains(player)], default=1)


class Projectile:  # Player Attack Projectiles
    def __init__(
        self,
        x,
        y,
        facing,
        speed,
        lifetime,
        hitbox,
        pierce=False,
        angle=0,
        gravity=0,
        ignore_tiles=False,
    ):
        self.x, self.y, self.facing = x, y, facing
        self.speed, self.lifetime = speed, lifetime
        self.angle = angle  # degrees away from straight ahead: 0 = forward, 90 = straight up, negative = down
        self.gravity = gravity  # pulls it down a bit more every frame, so shots can arc
        self.fall = 0
        self.ignore_tiles = (
            ignore_tiles  # True = flies straight through walls and the floor
        )
        self.portal_travel = not ignore_tiles  # Rex's ship ignores portals
        self.hitbox = hitbox
        self.hitbox.projectile = self
        self.pierce = pierce  # False = disappears on its first hit
        hitbox.set_active(True)
        projectiles.append(self)

    @property
    def owner(self):  # whoever it currently belongs to (changes when reflected)
        return self.hitbox.owner

    def reflect(self, parrier):
        """Parried! Send it back the way it came, faster, and make it the parrier's projectile."""
        self.facing = -self.facing
        self.speed = min(self.speed * 1.5, 24)  # capped so it can't skip over a player
        self.lifetime = max(self.lifetime, 45)
        self.hitbox.owner = parrier
        self.hitbox.already_hit = {parrier}
        # the old owner can be hit again, the parrier can't

    def update(self, targets, tilemap):
        old_x, old_y = self.x, self.y
        a = math.radians(self.angle)
        self.fall += self.gravity
        self.x += self.speed * math.cos(a) * self.facing
        self.y += -self.speed * math.sin(a) + self.fall
        if self.portal_travel:
            portal_transit(self, old_x, old_y, lambda x, y: not tilemap.is_solid(x, y))
        self.lifetime -= 1
        self.hitbox.place(self.x, self.y, self.facing)

        landed = self.hitbox.check(targets, self.facing)
        if (
            self.lifetime <= 0
            or (not self.ignore_tiles and tilemap.is_solid(self.x, self.y))
            or (landed and not self.pierce)
        ):
            self.hitbox.delete()
            projectiles.remove(self)


# ==========================================================
# PLAYER
# ==========================================================


class Player(Sprite):  # Generalised Player, Superclass for each Character
    # What the character select screen shows. Every character overrides these, so a new character just works there.
    title = "Fighter"  # the name shown on screen
    blurb = ""  # a short one line description
    sprite_name = "player"  # sprite used by this fighter during a match
    preview = "player"  # sprite used on the character-select screen
    preview_size = 300  # how big to draw it there (a percentage, like Sprite.size)
    remote = None  # the id of the phone driving this player (see Remote.py), or None
    force_ko = False  # set by effects that knock a player out directly (Casino's big flip). step_game collects it, respawn clears it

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
        super().__init__(self.sprite_name, x, y, size)
        self.rotate_mode = "flip"
        self.controls = (
            controls  # a keyboard controls dictionary, or None for no keyboard input
        )
        self.net = None  # online: a NetInput that replaces the keyboard / controller
        self.pad = pad  # which controller slot drives this player (0 = first), or None
        self.pad_controls = (
            pad_controls or PAD_CONTROLS
        )  # this player's controller layout
        self.slot = slot  # which player they are (0 = P1 ... 3 = P4)
        self.spawnIcon = spawnIcon
        self.max_speed = 7
        self.walk_acceleration = 3
        self.air_acceleration = 0.5
        self.walk_decceleration = 1
        self.air_decceleration = 0.2
        self.gravity = 0.4
        self.NoGravTimer = 0
        self.x_velocity = 0
        self.y_velocity = 0
        self.jump_velocity = 8
        self.jump_charges = 0
        self.max_jump_charges = 1
        self.jump_buffer = 0
        self.coyote_time = 0
        self.dash_charges = 0
        self.max_dash_charges = 1
        self.dash_speed = 10
        self.actionable = True
        self.actionableTimer = 0
        self.is_dashing = False
        self.dash_timer = 0
        self.parrying = False
        self.parryTimer = 0
        self.parryCooldown = 0
        self.parried_timer = 0  # >0 = just got parried, wide open to a riposte
        self.facing = 1
        self.current_attack = None
        self.health = 0
        self.soap_slick_timer = 0

        self.set_hitbox(20, 25, 0, 0)  # every player gets the same hitbox

        px, py = currentLevel.find(spawnIcon)[0]
        self.go_to(px, py)

    # ---------------- input ----------------
    # Everything reads input through these, so no code mentions a specific key.
    # Actions: left right up down jump dash parry heavy light

    # A player can use the keyboard, a controller, or both at once.

    # An action can be unbound (None) in the Settings menu, in which case it simply never happens.

    def held(self, action):
        if self.net is not None:
            return self.net.held(action)
        if self.remote is not None and Remote.held(self.remote, action):  # a phone
            return True
        key = self.controls.get(action) if self.controls is not None else None
        if key and Keyboard.held(key):
            return True
        button = self.pad_controls.get(action)
        return (
            self.pad is not None
            and button is not None
            and Gamepad.held(self.pad, button)
        )

    def pressed(self, action):
        if self.net is not None:
            return self.net.pressed(action)
        if self.remote is not None and Remote.pressed(self.remote, action):
            return True
        key = self.controls.get(action) if self.controls is not None else None
        if key and Keyboard.pressed(key):
            return True
        button = self.pad_controls.get(action)
        return (
            self.pad is not None
            and button is not None
            and Gamepad.pressed(self.pad, button)
        )

    # ---------------- movement ----------------

    def handle_movement(self, currentLevel: TileMap):
        old_y = self.y
        if self.soap_slick_timer > 0:
            self.soap_slick_timer -= 1
        old_x = self.x

        # Decrementing Movement Related Timers
        if self.jump_buffer > 0:
            self.jump_buffer -= 1
        if self.coyote_time > 0:
            self.coyote_time -= 1
        if self.actionableTimer > 0:
            self.actionableTimer -= 1
        if self.NoGravTimer > 0:
            self.NoGravTimer -= 1
        if self.parried_timer > 0:
            self.parried_timer -= 1

        if self.dash_timer > 0:
            self.dash_timer -= 1
        if self.dash_timer == 0:
            self.is_dashing = False
        else:
            self.is_dashing = True

        if self.parryCooldown > 0:
            self.parryCooldown -= 1
        if self.parryTimer > 0:
            self.parryTimer -= 1
        if self.parryTimer == 0:
            self.parrying = False
        else:
            self.parrying = True

        if self.actionableTimer == 0:  # actionability check
            self.actionable = True
        else:
            self.actionable = False

        if self.NoGravTimer == 0:  # account for gravity
            self.y_velocity += self.gravity * gravity_scale(self)
        if self.pressed("jump"):
            self.jump_buffer = 5

        if self.actionable:
            if self.held("left"):
                self.facing = -1
            if self.held("right"):
                self.facing = 1

            # Jump Logic
            if (
                self.jump_buffer != 0
                and self.jump_charges > 0
                and self.coyote_time == 0
            ):
                self.jump_charges -= 1
                self.y_velocity = -(self.jump_velocity + 2)
                self.jump_buffer = 0
            elif self.jump_buffer != 0 and self.coyote_time != 0:
                self.y_velocity = -self.jump_velocity
                self.jump_buffer = 0
                self.coyote_time = 0

            # Walk Logic
            if (
                self.coyote_time == COYOTE_TIME - 1
            ):  # A Grounded Check (one frame has already counted down)
                if self.held("left"):
                    if self.x_velocity > -self.max_speed:
                        self.x_velocity -= self.walk_acceleration
                        if self.x_velocity < -self.max_speed:
                            self.x_velocity = -self.max_speed

                if self.held("right"):
                    if self.x_velocity < self.max_speed:
                        self.x_velocity += self.walk_acceleration
                        if self.x_velocity > self.max_speed:
                            self.x_velocity = self.max_speed
            else:  # Arial Movement Options
                if self.held("left"):
                    if self.x_velocity > -self.max_speed:
                        self.x_velocity -= self.air_acceleration
                        if self.x_velocity < -self.max_speed:
                            self.x_velocity = -self.max_speed

                if self.held("right"):
                    if self.x_velocity < self.max_speed:
                        self.x_velocity += self.air_acceleration
                        if self.x_velocity > self.max_speed:
                            self.x_velocity = self.max_speed

                if self.pressed("dash") and self.dash_charges > 0:
                    self.dash_charges -= 1
                    currentInputDir = 0
                    if self.held("left"):
                        currentInputDir -= 1
                    if self.held("right"):
                        currentInputDir += 1
                    if currentInputDir == 0:
                        if self.x_velocity > 0:
                            currentInputDir = 1
                        elif self.x_velocity < 0:
                            currentInputDir = -1
                        else:
                            currentInputDir = (
                                1 * self.facing
                            )  # Move in last direction facing for if you just dash without moving like a fool
                    self.x_velocity = self.dash_speed * currentInputDir
                    self.actionableTimer = 10
                    self.dash_timer = 10
                    self.NoGravTimer = 10
                    self.y_velocity = 0

            if self.pressed("parry") and self.parryCooldown == 0:
                # Parry Colour Burst
                Particles.burst(
                    self.x,
                    self.y,
                    count=70,
                    colour=(0, 255, 255),
                    speed=(3, 12),
                    life=(10, 20),
                    size=(3, 7),
                    gravity=0,
                    drag=0.98,
                )
                self.actionableTimer = 30
                self.parryTimer = 20
                self.x_velocity = 0
                self.y_velocity = 0
                self.NoGravTimer = 20
                self.parryCooldown = 50

        if self.coyote_time == COYOTE_TIME - 1:  # Friction Sepreate of actionability
            # Calculate Ground Friction
            if self.x_velocity > 0:
                self.x_velocity -= self.walk_decceleration * (0.25 if self.soap_slick_timer > 0 else 1.0)
                if self.x_velocity < 0:
                    self.x_velocity = 0
            if self.x_velocity < 0:
                self.x_velocity += self.walk_decceleration * (0.25 if self.soap_slick_timer > 0 else 1.0)
                if self.x_velocity > 0:
                    self.x_velocity = 0
        else:
            # Calculate Air Friction
            if self.x_velocity > 0:
                self.x_velocity -= self.air_decceleration * (0.25 if self.soap_slick_timer > 0 else 1.0)
                if self.x_velocity < 0:
                    self.x_velocity = 0
            if self.x_velocity < 0:
                self.x_velocity += self.air_decceleration * (0.25 if self.soap_slick_timer > 0 else 1.0)
                if self.x_velocity > 0:
                    self.x_velocity = 0

        self.x += self.x_velocity
        if currentLevel.touching(self):
            self.x = old_x
            self.x_velocity = 0

        self.y += self.y_velocity
        if currentLevel.touching(self):
            self.coyote_time = COYOTE_TIME
            self.y = old_y
            if not self.y_velocity < 0:
                self.dash_charges = self.max_dash_charges
                self.jump_charges = self.max_jump_charges
            self.y_velocity = 0

    # ---------------- attacks ----------------

    def attackChecks(self, targets=()):
        pass  # characters override this; targets = every other player

    def start_attack(self, attack):
        if self.current_attack is not None:  # can't start one mid-swing
            attack.cancel()  # throw away the hitboxes the refused move just built
            return
        self.current_attack = attack
        self.actionableTimer = attack.total_frames  # locks movement for the whole move
        self.actionable = False

    def update_attack(self, targets):
        attack = self.current_attack
        if attack:
            attack.update(targets)
            # The move may have been cancelled during its own update (parried), so check it's still ours
            if attack.finished and self.current_attack is attack:
                self.current_attack = None

    def cancel_attack(self):
        if self.current_attack:
            self.current_attack.cancel()
            self.current_attack = None
            self.actionableTimer = 0  # the move was holding the lock, so let go of it
            self.NoGravTimer = 0

    # ---------------- HUD ----------------
    # Characters override these to draw extra UI next to their damage counter.
    # x, y is the centre of that player's HUD column. Anything you put in hud_sprites is deleted for you when the match ends.

    def make_hud(self, x, y):
        self.hud_sprites = []

    def update_hud(self):
        pass

    def cleanup(self):
        """Called when the match ends, before the player is deleted. Characters override it to delete anything extra they made."""
        pass

    def delete_hud(self):
        for sprite in self.hud_sprites:
            sprite.delete()
        self.hud_sprites = []

    def reset_state(self):
        """Back to a clean slate (used when respawning)."""
        self.cancel_attack()
        self.actionableTimer = 0
        self.NoGravTimer = 0
        self.parryTimer = 0
        self.parried_timer = 0
        self.dash_timer = 0
        self.x_velocity = 0
        self.y_velocity = 0
        self.dash_charges = self.max_dash_charges
        self.jump_charges = self.max_jump_charges
        self.force_ko = False

    # ---------------- getting hit / parrying ----------------

    def on_hit(self):
        # Being hit interrupts whatever you were doing (including charging Consume) and closes any riposte window
        self.cancel_attack()
        self.parried_timer = 0

    def on_parried(self, parrier):
        """Your attack was parried: it's cancelled, you're stunned for a while and open to a riposte."""
        self.cancel_attack()
        self.actionableTimer = PARRY_STUN
        self.parried_timer = PARRY_STUN
        self.NoGravTimer = 0
        direction = 1 if self.x > parrier.x else -1
        self.x_velocity = direction * 4  # small shove away from the parrier

    def on_dealt_hit(self, damage, target):
        """You landed a hit (not a parried one). Characters override this."""
        pass

    def should_die(self):
        """Return True to be sent back to the spawn point this frame (Bombhead's fuse running out). Characters override this."""
        return False

    def on_enemy_death(self, dead):
        """Another player just died / respawned. Characters override this (Bombhead's fuse refills)."""
        pass

    def on_parry_success(self):
        """You parried something: skip the rest of the parry's endlag so you can punish straight away."""
        self.actionableTimer = 0
        self.dash_charges = self.max_dash_charges
        self.jump_charges = self.max_jump_charges
        self.NoGravTimer = 0
        print("Parried!")
        if getattr(self, "stats", None) is not None:
            self.stats.parries += 1

    def try_riposte(self, targets):
        """Neutral light attack next to a parried player = riposte. Returns True if one was started."""
        near = [
            t
            for t in targets
            if t.parried_timer > 0
            and abs(t.x - self.x) <= RIPOSTE_RANGE_X
            and abs(t.y - self.y) <= RIPOSTE_RANGE_Y
        ]
        if not near:
            return False
        victim = min(near, key=lambda t: abs(t.x - self.x))
        self.facing = (
            1 if victim.x >= self.x else -1
        )  # turn to face them before the move snapshots facing
        # Quick to start, very slow to finish (finding the weak point), huge damage, barely any knockback
        self.start_attack(
            Attack(
                self,
                width=90,
                height=70,
                offset=(35, 0),
                startup=3,
                active=3,
                recovery=35,
                damage=35,
                knockbackx=3,
                knockbacky=3,
                angle=45,
                stun=30,
                sprite_name="ven_riposte",
            )
        )
        return True


# Dummies <3 (theyre gonna get murdered)

DUMMY_BEHAVIOURS = ["Stand Still", "Walk", "Jump", "Parry Loop", "Parry on Attack"]
DUMMY_REACTION = 14  # frames the "Parry on Attack" dummy needs to notice a nearby attack before it parries


class Dummy(Player):
    """A training partner. 'Stand Still' does nothing. Every other behaviour just presses buttons through the normal
    held() / pressed() functions (see think()), so the dummy moves, jumps, dashes and parries by exactly the same rules as a player."""

    def __init__(
        self, currentLevel, name, x=None, y=None, size=100, spawnIcon="e", slot=None
    ):
        super().__init__(
            currentLevel, name, x, y, size, spawnIcon, controls=None, slot=slot
        )
        self.behaviour = DUMMY_BEHAVIOURS[0]
        self.want_held, self.want_pressed = set(), set()
        self.react = 0

    def think(self, foes):
        """Decides this frame's buttons. Called once per frame, before step_game."""
        f = ms.State.frame
        b = self.behaviour
        self.want_held, self.want_pressed = set(), set()
        if b == "Walk":
            self.want_held.add("left" if (f // 30) % 2 == 0 else "right")
        elif b == "Jump" and f % 75 == 0:
            self.want_pressed.add("jump")
        elif b == "Parry Loop" and f % 60 == 0:
            self.want_pressed.add("parry")
        if b == "Parry on Attack":
            threat = any(
                o.current_attack is not None
                and abs(o.x - self.x) < 150
                and abs(o.y - self.y) < 110
                for o in foes
            )
            self.react = self.react + 1 if threat else 0
            if self.react == DUMMY_REACTION:
                self.want_pressed.add("parry")
        else:
            self.react = 0

    def held(self, action):
        return action in self.want_held

    def pressed(self, action):
        return action in self.want_pressed


# ==========================================================
# CHARACTER: VEN- special moves (multi-stage, so they get their own classes)
# ==========================================================
class BlastBouncer(Move):
    """Shoot Downward, and Launch yourself upward"""

    def __init__(self, owner, sprite_name=None):
        super().__init__(owner)
        self.owner = owner
        self.sprite_name = sprite_name
        self._player_sprite_state = None
        self.state, self.timer = "startup", 20
        self.hold_frames = 0
        self.max_hold_frames = 60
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

        self.timer -= 1
        for hb in self.hitboxes:
            hb.place(o.x, o.y, self.facing)

        if self.state == "startup":
            self.owner.y_velocity = 0
            self.owner.x_velocity = 0
            if self.timer <= 0:
                self.state, self.timer = "hold", self.max_hold_frames

        elif self.state == "hold":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if o.held("heavy") and self.hold_frames < self.max_hold_frames:
                self.hold_frames += 1
                height = 150 + self.hold_frames * 2
                self.rise.zone.height = height
                self.rise.offset = (0, height / 2)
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
            Hitbox(owner, 40, 50, (25, -5), damage=7, kbx=10, kby=10, angle=80, stun=14)
        )
        self.left = self.add_hitbox(
            Hitbox(
                owner, 40, 50, (-25, -5), damage=7, kbx=10, kby=10, angle=80, stun=14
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


# ==========================================================
# CHARACTER: VEN
# ==========================================================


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
                    damage=4,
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

    def back_blast(
        self,
    ):  # side + heavy: fire behind you and launch yourself the other way, fairly hard and fairly flat
        def launch(owner):
            owner.x_velocity = -11 * owner.facing
            owner.y_velocity = -3
            owner.NoGravTimer = (
                8  # a few frames of no gravity keeps the launch sideways
            )
            Particles.burst(
                owner.x,
                owner.y,
                count=10,
                colour=[(220, 220, 220), (255, 200, 80)],
                direction=90 if owner.facing > 0 else 270,
                spread=40,
                speed=(4, 9),
                life=(8, 16),
                size=(2, 4),
                gravity=0,
                drag=0.9,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=4,
                active=0,
                recovery=14,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=launch,
                sprite_name="ven_back_blast",
                sprite_frames=22,
            )
        )
        self.special_ammo -= 1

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
                stun=60,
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
                knockbackx=11,
                knockbacky=7,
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
                damage=3,
                knockbackx=9,
                knockbacky=9,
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
                knockbackx=5,
                knockbacky=11,
                angle=90,
                stun=12,
                sprite_name="ven_volley",
                sprite_frames=23,
            )
        )


# ==========================================================
# CHARACTER: REND - special moves (multi-stage, so they get their own classes)
# ==========================================================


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
                owner, 100, 50, (35, 20), damage=10, kbx=10, kby=20, angle=82, stun=18
            )
        )

    def update(self, targets):
        o = self.owner

        if self.state == "slam":
            self.fall_frames += 1
            o.y_velocity = 16
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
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


# ==========================================================
# CHARACTER: REND
# ==========================================================


class RendGrapple(Move):
    """Throw a hook upward and outward. Terrain pulls Rend to the anchor; enemies are pulled to Rend."""

    MAX_TRAVEL = 48
    PULL_SPEED = 16

    def __init__(self, owner):
        super().__init__(owner)
        self.state = "throw"
        self.timer = self.MAX_TRAVEL
        self.hook_x, self.hook_y = owner.x + 12 * owner.facing, owner.y - 8
        self.vx, self.vy = 7 * owner.facing, -7
        self.anchor = self.target = None
        self.rope = Box(4, 1, (190, 190, 210), owner.x, owner.y, fixed=False)
        self.hook = Box(12, 12, (210, 220, 240), self.hook_x, self.hook_y,
                        border=2, border_colour=(70, 70, 90), radius=5, fixed=False)
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 2

    def _finish(self, upward=False):
        o = self.owner
        o.NoGravTimer = 0
        if upward:
            o.x_velocity = 3 * self.facing
            o.y_velocity = -11
        self.end(recovery=8)

    def update(self, targets):
        o = self.owner
        if self.state == "throw":
            self.hook_x += self.vx
            self.hook_y += self.vy
            self.vy += 0.22
            self.timer -= 1
            self.hook.go_to(self.hook_x, self.hook_y)
            dx, dy = self.hook_x - o.x, self.hook_y - o.y
            self.rope.go_to((o.x + self.hook_x) / 2, (o.y + self.hook_y) / 2)
            self.rope.width = max(1, math.hypot(dx, dy))
            self.rope.height = 3
            for target in targets:
                if target._hitbox_rect().collidepoint(self.hook_x, self.hook_y):
                    self.target = target
                    self.state = "pull_enemy"
                    break
            if self.state == "throw" and level.is_solid(self.hook_x, self.hook_y):
                self.anchor = (self.hook_x, self.hook_y)
                self.state = "pull_wall"
            elif self.state == "throw" and self.timer <= 0:
                self._finish()
                return

        elif self.state == "pull_enemy":
            target = self.target
            if target not in targets:
                self._finish()
                return
            dx, dy = o.x - target.x, o.y - target.y
            distance = math.hypot(dx, dy) or 1
            target.x_velocity = dx / distance * self.PULL_SPEED
            target.y_velocity = dy / distance * self.PULL_SPEED
            target.NoGravTimer = max(target.NoGravTimer, 2)
            if distance <= 34:
                self._finish()
                return

        elif self.state == "pull_wall":
            ax, ay = self.anchor
            dx, dy = ax - o.x, ay - o.y
            distance = math.hypot(dx, dy) or 1
            old_x, old_y = o.x, o.y
            o.x += dx / distance * self.PULL_SPEED
            o.y += dy / distance * self.PULL_SPEED
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            if level.touching(o):
                o.x, o.y = old_x, old_y
                self._finish(upward=True)
                return
            if distance <= 22:
                self._finish(upward=True)
                return

    def cancel(self):
        self.rope.delete()
        self.hook.delete()
        self.owner.NoGravTimer = 0
        super().cancel()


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
        # Legacy projectile retained for Casino's borrowed move pool.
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

    def poke(self):  # up + light: upward slash, launches upward
        self.start_attack(
            Attack(
                self,
                width=45,
                height=70,
                offset=(15, -35),
                startup=4,
                active=4,
                recovery=9,
                damage=5,
                knockbackx=11,
                knockbacky=11,
                angle=90,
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


# ==========================================================
# CHARACTER: CLEANING LADY - special moves (multi-stage, so they get their own classes)
# ==========================================================


class Lunge(Move):
    """Mop Lunge: hang in place, dash a short way with a high-stun hit, then a LONG recovery where you just fall.
    Works on the ground too, but it's at its most dangerous (and most punishable) in the air."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 14
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 50, 44, (24, 0), damage=7, kbx=5, kby=4, angle=15, stun=50)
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
            o.x_velocity = 13 * self.facing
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


# ==========================================================
# CHARACTER: CLEANING LADY
# ==========================================================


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

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        grounded = self.coyote_time == COYOTE_TIME
        if grounded and not was_grounded:
            self.used_up_special = False

    def reset_state(self):
        super().reset_state()
        self.trash = 0
        self.used_up_special = False

    # ---------------- passive: the trash bag ----------------

    def on_dealt_hit(self, damage, target):
        if self.no_trash_timer == 0:
            self.trash = min(
                self.TRASH_MAX, self.trash + damage * self.TRASH_PER_DAMAGE
            )

    def handle_movement(self, currentLevel):
        if self.no_trash_timer > 0:
            self.no_trash_timer -= 1
        if self.deny_timer > 0:
            self.deny_timer -= 1
        return super().handle_movement(currentLevel)

    def reset_state(self):
        super().reset_state()
        self.trash = 0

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
            bar.on_hit = lambda target: setattr(target, "soap_slick_timer", 180)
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

    def stick_down(self):  # down + light (in the air): a downward pogo that restores her jumps on hit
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


# ==========================================================
# CHARACTER: CAP'N REX - the barrel, its effects, and special moves
# ==========================================================

BARREL_RESPAWN_SECONDS = (
    8  # how long the barrel takes to fall back in after it is destroyed or leaves the stage
)


class _NoReflect:
    """Goes in a hitbox's `projectile` slot when a parry should NOT reflect or stun anything (shockwaves)."""

    def reflect(self, parrier):
        pass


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
        barrel = getattr(owner, "barrel", None)
        for hb in (self.right, self.left):
            # Parrying a barrel shockwave damages the barrel instead of stunning Rex.
            hb.projectile = barrel if barrel is not None else _NoReflect()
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
            34, 6, "black", x, y - 23, alpha=190, border=1,
            border_colour="black", radius=2, fixed=False
        )
        self.health_bar_fill = Box(
            28, 3, (100, 225, 135), x, y - 23, fixed=False
        )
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
        elif level.touching(self.box, "Z"):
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
        if level.touching(b):
            b.x = old_x
            self.vx = -self.vx * 0.3
        b.y += self.vy
        landed = False
        if level.touching(b):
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
        return all(level.is_solid(x, y) for x, y in points)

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


# ==========================================================
# CHARACTER: CAP'N REX
# ==========================================================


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
                    self.throw_barrel(7 * self.facing, -2)  # a short, gentle forward toss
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
                    owner.barrel.box.go_to(
                        owner.x + 18 * owner.facing, owner.y - 8
                    )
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


# ==========================================================
# CHARACTER: BOMBHEAD - explosions, bombs and special moves
#   Blast      - one explosion: a hitbox that lives for a few frames, plus a see-through fireball so you can see its size
#   Explosive  - base for anything Bombhead throws that goes bang on contact (Bomb, Shell, DroppedBomb)
#   Everything Bombhead makes lives in his `effects` list, which he updates every frame (like Cap'n Rex's ships).
# ==========================================================


class Blast:
    """An explosion. Hits everyone except its owner. mode="radial" throws victims away from the centre,
    mode="angle" throws them the way `facing` points (used by the shell, which is a directional shot).
    A parry blocks it for the parrier, but doesn't stun Bombhead or send it back."""

    def __init__(
        self,
        owner,
        x,
        y,
        size,
        damage,
        kbx,
        kby,
        stun,
        mode="radial",
        angle=45,
        facing=1,
        life=5,
    ):
        self.owner, self.x, self.y, self.facing = owner, x, y, facing
        self.life = self.max_life = life
        self.done = False
        self.hitbox = Hitbox(
            owner,
            size,
            size,
            (0, 0),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=angle,
            stun=stun,
            mode=mode,
        )
        self.hitbox.projectile = _NoReflect()
        self.hitbox.set_active(True)
        self.vis = Box(
            size, size, (255, 160, 50), x, y, alpha=150, radius=size / 2, fixed=False
        )
        Particles.burst(
            x,
            y,
            count=int(size / 4) + 10,
            colour=[(255, 210, 70), (255, 130, 30), (110, 110, 110)],
            speed=(2, 3 + size / 40),
            life=(12, 28),
            size=(3, 7),
            gravity=0.05,
            drag=0.95,
        )
        Sound.play("BlastBounceFire")

    def update(self, targets):
        victims = [
            p for p in players if p is not self.owner
        ]  # ignores `targets`: a parried bomb changes owner
        self.hitbox.place(self.x, self.y, self.facing)
        self.hitbox.check(victims, self.facing)
        self.life -= 1
        self.vis.alpha = max(0, 150 * self.life / self.max_life)
        if self.life <= 0:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.hitbox.delete()
            self.vis.delete()


class Explosive:
    """A bomb-like object. Subclasses fill in step() (movement) and explode() (what the bang is).
    `home` is the Bombhead who made it (it lives in his effects list), `owner` is whoever it currently hurts people FOR,
    which only changes if someone parries it."""

    MAX_AGE = 600

    def __init__(self, owner, x, y, size, colour, border_colour="black"):
        self.home = self.owner = owner
        self.x, self.y, self.size = x, y, size
        self.vx = self.vy = 0
        self.age = 0
        self.done = False
        self.box = Box(
            size,
            size,
            colour,
            x,
            y,
            border=3,
            border_colour=border_colour,
            radius=size / 2,
            fixed=False,
        )
        self.zone = Zone(x, y, size + 4, size + 4)

    def step(self):
        pass

    def explode(self):
        pass

    def detonate(self):
        self.explode()
        self.delete()

    def fizzle(self):
        Particles.burst(
            self.x,
            self.y,
            count=6,
            colour=[(120, 120, 120), (200, 200, 200)],
            speed=(1, 3),
            life=(8, 16),
            size=(2, 3),
            gravity=-0.05,
        )
        self.delete()

    def reflect(self, parrier):
        """Parried: it now belongs to the parrier and heads back the way it came."""
        self.owner = parrier
        self.vx = -self.vx
        self.vy = min(self.vy, 0) - 2
        Particles.burst(
            self.x,
            self.y,
            count=30,
            colour=(100, 50, 255),
            speed=(4, 9),
            life=(20, 40),
            size=(3, 6),
            gravity=0,
            drag=0.98,
        )

    def update(self, targets):
        self.age += 1
        old_x, old_y = self.x, self.y
        self.step()
        if self.done:
            return
        if self.age > self.MAX_AGE:
            self.fizzle()
            return
        portal_transit(self, old_x, old_y, lambda x, y: not level.is_solid(x, y))
        self.box.go_to(self.x, self.y)
        self.zone.x, self.zone.y = self.x, self.y
        for t in [p for p in players if p is not self.owner]:
            if t.touching_zone(self.zone):
                if t.parrying:
                    self.reflect(t)
                    t.on_parry_success()
                else:
                    self.detonate()
                return

    def delete(self):
        if not self.done:
            self.done = True
            self.box.delete()
            self.zone.delete()


class Bomb(Explosive):
    """The thrown bomb: arcs, bounces ONCE, and goes off on the second bounce (floor or wall) or on touching an enemy."""

    def __init__(self, owner, x, y, direction):
        super().__init__(owner, x, y, 16, (45, 45, 55), border_colour=(255, 120, 30))
        self.vx, self.vy = 7 * direction, -4
        self.bounces = 0

    def bounce(self):
        self.bounces += 1
        if self.bounces >= 2:
            self.detonate()

    def step(self):
        half = self.size / 2
        self.vy = min(self.vy + 0.4, 14)
        nx = self.x + self.vx
        if level.is_solid(nx + math.copysign(half, self.vx), self.y):
            self.vx = -self.vx * 0.5  # bounced off a wall (counts as a bounce)
            self.bounce()
            if self.done:
                return
        else:
            self.x = nx
        ny = self.y + self.vy
        if self.vy > 0 and level.is_solid(self.x, ny + half):
            self.vy = -max(5, self.vy * 0.55)  # bounced off the floor
            self.bounce()
        elif self.vy < 0 and level.is_solid(self.x, ny - half):
            self.vy = 0  # bonked its head: just stops rising
        else:
            self.y = ny

    def explode(self):
        # a fairly minor explosion (the centre sits a little low so victims are popped upward)
        self.home.effects.append(
            Blast(self.owner, self.x, self.y + 8, 90, damage=6, kbx=8, kby=9, stun=12)
        )


class Shell(Explosive):
    """The heavy side shot: really slow, flies straight, ONLY explodes on a person (walls and the floor just stop it)."""

    def __init__(self, owner, x, y, direction):
        super().__init__(owner, x, y, 24, (255, 120, 30), border_colour=(60, 20, 0))
        self.vx = 3.2 * direction
        self.MAX_AGE = 240

    def step(self):
        self.x += self.vx
        if level.is_solid(self.x, self.y):
            self.fizzle()
        elif self.age % 4 == 0:
            Particles.burst(
                self.x - 8 * math.copysign(1, self.vx),
                self.y,
                count=1,
                colour=[(255, 200, 60), (160, 160, 160)],
                speed=(0.5, 1.5),
                life=(8, 14),
                size=(2, 3),
                gravity=0,
            )

    def explode(self):
        # major damage + knockback, thrown the way the shell was travelling
        self.home.effects.append(
            Blast(
                self.owner,
                self.x,
                self.y,
                140,
                damage=22,
                kbx=20,
                kby=11,
                stun=26,
                mode="angle",
                angle=30,
                facing=1 if self.vx >= 0 else -1,
            )
        )


class DroppedBomb(Explosive):
    """The heavy down bomb: falls from the top of the screen and goes off when it touches the ground or anybody."""

    def __init__(self, owner, x, y):
        super().__init__(owner, x, y, 30, (35, 35, 45), border_colour=(255, 60, 40))
        self.vy = 6
        self.MAX_AGE = 300

    def step(self):
        self.vy = min(self.vy + 0.5, 16)
        self.y += self.vy
        if level.is_solid(self.x, self.y + self.size / 2):
            self.detonate()

    def explode(self):
        self.home.effects.append(
            Blast(
                self.owner, self.x, self.y + 10, 190, damage=17, kbx=15, kby=15, stun=22
            )
        )


class BombDash(Move):
    """side + light: dash a fair distance. Hit someone and they're knocked forward while Bombhead rockets up and away.
    Miss and he has a LONG recovery."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 8
        self.connected = False
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 56, 44, (28, 0), damage=7, kbx=13, kby=5, angle=20, stun=18)
        )
        self.hitbox.on_hit = self._landed

    def _landed(self, target):
        self.connected = True

    def update(self, targets):
        o = self.owner
        self.timer -= 1

        if self.state == "startup":  # hang for a moment, no gravity
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                self.state, self.timer = "dash", 18
                self.hitbox.set_active(True)

        elif self.state == "dash":
            o.x_velocity = 14 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:  # parried
                return
            if self.connected:  # victim goes forward, Bombhead goes up and away
                self.hitbox.set_active(False)
                o.x_velocity = -8 * self.facing
                o.y_velocity = -10
                o.NoGravTimer = 0
                self.end(recovery=8)
                return
            if self.timer <= 0:  # whiffed
                self.state, self.timer = "recovery", 32
                self.hitbox.set_active(False)
                o.x_velocity = 2 * self.facing

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class SlideKick(Move):
    """down + light: a low sliding kick that knocks people upward. aerial=True slams to the floor first, then slides."""

    def __init__(self, owner, aerial=False):
        super().__init__(owner)
        self.fall_frames = 0
        if aerial:
            self.state, self.timer = "slam", 0
            owner.x_velocity = 0
        else:
            self.state, self.timer = "startup", 6
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 54, 26, (30, 12), damage=8, kbx=4, kby=13, angle=80, stun=16)
        )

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
        if self.state == "startup":
            o.x_velocity = 0
            if self.timer <= 0:
                self.state, self.timer = "slide", 16
                self.hitbox.set_active(True)
        elif self.state == "slide":
            o.x_velocity = (
                11 * self.facing
            )  # the ground's friction takes a little off every frame
            if self.timer <= 0:
                self.state, self.timer = "recovery", 14
                self.hitbox.set_active(False)
                o.x_velocity = 3 * self.facing
        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()
                return

        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class BlastLaunch(Move):
    """up + heavy: set off an explosion just in front of Bombhead's feet. It launches HIM up and away from the way he's facing
    (enough height to get back onto the stage), and hurts anyone standing in it. Twice per time on the floor."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 7
        owner.up_blasts -= 1

    def update(self, targets):
        o = self.owner
        self.timer -= 1
        if self.state == "startup":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                o.effects.append(
                    Blast(
                        o,
                        o.x + 34 * self.facing,
                        o.y + 10,
                        100,
                        damage=6,
                        kbx=9,
                        kby=9,
                        stun=14,
                    )
                )
                o.x_velocity = -8 * self.facing
                o.y_velocity = -15
                o.NoGravTimer = 4
                self.state, self.timer = "recovery", 12
        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


class Haymaker(Attack):
    """neutral + heavy: an enormous wind-up (you can see the sparks building), then one huge sideways hit.
    Getting hit during the wind-up cancels it, same as any other move."""

    def update(self, targets):
        if self.frame < self.startup and self.frame % 5 == 0:
            o = self.owner
            power = self.frame / self.startup
            Particles.burst(
                o.x + 14 * self.facing,
                o.y,
                count=1 + int(power * 3),
                colour=[(255, 140, 30), (255, 230, 80)],
                speed=(1, 2 + 4 * power),
                life=(8, 14),
                size=(2, 4),
                gravity=0,
            )
        super().update(targets)


# ==========================================================
# CHARACTER: BOMBHEAD
# ==========================================================


class Bombhead(Player):
    sprite_name = "Bombhead"
    preview = "Bombhead"
    title = "Bombhead"
    blurb = "DEADMAN DANNY (30 seconds to live baby)"

    FUSE_SECONDS = 30
    FUSE_FRAMES = FUSE_SECONDS * 60  # (the game runs at 60 fps)
    MAX_UP_BLASTS = 1  # up + heavy uses between touching the floor
    BAR_WIDTH = 100
    # The fuse bar's colour as it drains: green -> gold -> yellow -> red   (fraction left, colour)
    FUSE_COLOURS = [
        (1.0, (80, 210, 90)),
        (0.66, (240, 175, 25)),
        (0.33, (255, 240, 60)),
        (0.0, (235, 50, 50)),
    ]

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
        self.fuse = self.FUSE_FRAMES  # frames left to live
        self.exploded = False
        self.up_blasts = self.MAX_UP_BLASTS
        self.effects = []  # bombs and explosions
        self.hud_tick = 0

    # ---------------- passive: the fuse ----------------

    def should_die(self):
        return self.exploded

    def on_enemy_death(self, dead):
        self.fuse = self.FUSE_FRAMES  # someone else died: fuse refilled

    def reset_state(self):
        super().reset_state()
        self.fuse = self.FUSE_FRAMES  # respawning refills it too
        self.exploded = False
        self.up_blasts = self.MAX_UP_BLASTS

    def self_destruct(self):
        # Everyone nearby gets hurt and thrown; Bombhead dies (the match loop sees should_die() and respawns him)
        self.effects.append(
            Blast(self, self.x, self.y, 320, damage=30, kbx=20, kby=20, stun=30, life=6)
        )
        self.exploded = True

    def handle_movement(self, currentLevel):
        if self.coyote_time == COYOTE_TIME:
            self.up_blasts = self.MAX_UP_BLASTS
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        if not self.exploded:
            self.fuse -= 1
            if self.fuse <= 0:
                self.self_destruct()
            elif self.fuse < 600 and self.fuse % 12 == 0:  # the last 10 seconds: smoke
                Particles.burst(
                    self.x,
                    self.y - 14,
                    count=2,
                    colour=[(120, 120, 120), (255, 150, 40)],
                    speed=(1, 3),
                    life=(10, 20),
                    size=(2, 4),
                    gravity=-0.05,
                )
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    # ---------------- HUD ----------------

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
        self.fill = Box(self.BAR_WIDTH, 10, self.FUSE_COLOURS[0][1], x, y)
        self.label = Text("FUSE", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2)
        self.pips = [
            Box(
                10,
                10,
                (255, 150, 40),
                x + self.BAR_WIDTH / 2 + 14 + i * 14,
                y,
                border=2,
                border_colour="black",
                radius=5,
            )
            for i in range(self.MAX_UP_BLASTS)
        ]  # how many up + heavy blasts are left
        self.hud_sprites = [back, self.fill, self.label] + self.pips

    def fuse_colour(self, fraction):
        stops = self.FUSE_COLOURS
        for (hi_f, hi_c), (lo_f, lo_c) in zip(stops, stops[1:]):
            if fraction >= lo_f:
                t = (fraction - lo_f) / (hi_f - lo_f)
                return tuple(int(lo_c[i] + (hi_c[i] - lo_c[i]) * t) for i in range(3))
        return stops[-1][1]

    def update_hud(self):
        self.hud_tick += 1
        fraction = max(0, self.fuse / self.FUSE_FRAMES)
        width = max(1, self.BAR_WIDTH * fraction)
        self.fill.width = width
        self.fill.x = self.bar_left + width / 2
        self.fill.colour = self.fuse_colour(fraction)
        self.fill.alpha = (
            255 if self.fuse > 600 or (self.hud_tick // 6) % 2 else 120
        )  # flashes in the last 10 seconds
        self.label.text = f"FUSE  {max(0, math.ceil(self.fuse / 60))}s"
        for i, pip in enumerate(self.pips):
            pip.alpha = 255 if i < self.up_blasts else 40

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
                self.drop_bomb()
            elif up:
                self.blast_launch()
            elif side:
                self.shell()
            else:
                self.haymaker()
        else:
            if down:
                self.slide_kick(aerial=not grounded)
            elif up:
                self.upswing()
            elif side:
                self.bomb_dash()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise throw a bomb
                if not self.try_riposte(targets):
                    self.throw_bomb()

    # ---------------- HEAVY ----------------

    def blast_launch(
        self,
    ):  # up + heavy: explosion in front that launches him up and away (2 per floor touch)
        if self.up_blasts > 0:
            self.start_attack(BlastLaunch(self))

    def shell(
        self,
    ):  # side + heavy: really slow explosive round, only goes off on a person
        def fire(owner):
            owner.effects.append(
                Shell(owner, owner.x + 22 * owner.facing, owner.y - 2, owner.facing)
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=16,
                active=0,
                recovery=26,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    def drop_bomb(
        self,
    ):  # down + heavy: a bomb falls in from the top of the screen, in front of him
        def fire(owner):
            x = max(40, min(level.width - 40, owner.x + 80 * owner.facing))
            top = Stage.camera.y - Screen.height / 2 - 20
            owner.effects.append(DroppedBomb(owner, x, top))

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=14,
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

    def haymaker(self):  # neutral + heavy: crazy long wind-up, then a huge sideways hit
        self.start_attack(
            Haymaker(
                self,
                width=76,
                height=50,
                offset=(44, 0),
                startup=70,
                active=5,
                recovery=26,
                damage=30,
                knockbackx=24,
                knockbacky=7,
                angle=15,
                stun=24,
            )
        )

    # ---------------- LIGHT ----------------

    def upswing(self):  # up + light: simple upward swing (same shape as Ven's)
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
                knockbackx=5,
                knockbacky=11,
                angle=90,
                stun=12,
            )
        )

    def bomb_dash(self):  # side + light: dash at them (see BombDash)
        self.start_attack(BombDash(self))

    def slide_kick(
        self, aerial=False
    ):  # down + light: slide kick (in the air: slam down first)
        self.start_attack(SlideKick(self, aerial))

    def throw_bomb(
        self,
    ):  # neutral + light: lob a small bomb that bounces once, then goes off
        def fire(owner):
            owner.effects.append(
                Bomb(owner, owner.x + 16 * owner.facing, owner.y - 4, owner.facing)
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


# ==========================================================
# CHARACTER: ANGELLICA - light constructs and special moves
#   GravityField - a big box where everybody falls slower (registered in gravity_fields, which Player.handle_movement reads)
#   LightPillar  - a full-height column of light that lingers and ticks damage
#   Starball     - the three-bar heavy: slides to a stop, charges, then a long growing explosion
#   Orb          - one of the three neutral-light orbs: hovers, tracks, locks on, pauses, fires
#   WingBurst / GrabSlam / AscendSurge - multi-stage moves
#   Everything she summons lives in her `effects` list, which she updates every frame (like Bombhead and Cap'n Rex).
# ==========================================================


class GravityField:
    """Inside the box, gravity is multiplied by `scale` for EVERY player (Angellica included)."""

    def __init__(self, owner, x, y, size=380, scale=0.3, life=480):
        self.owner, self.x, self.y, self.size, self.scale, self.life = (
            owner,
            x,
            y,
            size,
            scale,
            life,
        )
        self.done = False
        self.vis = Box(
            size,
            size,
            (150, 200, 255),
            x,
            y,
            alpha=45,
            border=3,
            border_colour=(190, 225, 255),
            radius=24,
            fixed=False,
        )
        gravity_fields.append(self)

    def contains(self, player):
        half = self.size / 2
        return abs(player.x - self.x) <= half and abs(player.y - self.y) <= half

    def update(self, targets):
        self.life -= 1
        if self.life < 60:  # flickers when it's about to end
            self.vis.alpha = 45 if (self.life // 5) % 2 else 15
        if self.life % 8 == 0:  # little motes drifting upward
            half = int(self.size / 2)
            Particles.burst(
                self.x + random_number(-half, half),
                self.y + random_number(-half, half),
                count=1,
                colour=(200, 230, 255),
                direction=0,
                spread=20,
                speed=(0.5, 1.5),
                life=(30, 50),
                size=(2, 3),
                gravity=-0.02,
            )
        if self.life <= 0:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            if self in gravity_fields:
                gravity_fields.remove(self)
            self.vis.delete()


class LightPillar:
    """A column from the top of the stage to the bottom. A thin warning first, then it lingers and hits again every few frames."""

    WIDTH, WARN, ACTIVE, REARM = 90, 18, 56, 14

    def __init__(self, owner, x, facing):
        self.owner, self.x, self.facing = owner, x, facing
        self.y = level.height / 2
        self.t = 0
        self.done = False
        self.hitbox = Hitbox(
            owner,
            self.WIDTH,
            level.height,
            (0, 0),
            damage=7,
            kbx=4,
            kby=8,
            angle=80,
            stun=10,
            colour=(255, 245, 190),
        )
        self.hitbox.projectile = (
            _NoReflect()
        )  # a parry blocks it but doesn't stun Angellica
        self.vis = Box(
            20, level.height, (255, 245, 190), x, self.y, alpha=40, fixed=False
        )

    def update(self, targets):
        self.t += 1
        if self.t <= self.WARN:
            self.vis.width = 20 + (self.WIDTH - 20) * self.t / self.WARN
            return
        if self.t == self.WARN + 1:
            self.vis.width, self.vis.alpha = self.WIDTH, 110
            Sound.play("BlastBounceFire")
        if (
            self.t - self.WARN - 1
        ) % self.REARM == 0:  # switch off and on again so it can hit everyone once more
            self.hitbox.set_active(False)
            self.hitbox.set_active(True)
        self.hitbox.place(self.x, self.y, 1)
        self.hitbox.check([p for p in players if p is not self.owner], self.facing)
        if self.t > self.WARN + self.ACTIVE - 10:
            self.vis.alpha = max(0, self.vis.alpha - 8)
        if self.t >= self.WARN + self.ACTIVE:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.hitbox.delete()
            self.vis.delete()


class Starball:
    """The three-bar heavy. Slides out, slows to a stop (no gravity), charges for a moment, then explodes in a big
    growing blast that lingers and hits again every few frames, with a harder final pulse."""

    BOOM_FRAMES, CHARGE_FRAMES, REARM = 200, 22, 14

    def __init__(self, owner, x, y, direction):
        self.owner, self.x, self.y = owner, x, y
        self.vx = 11 * direction
        self.state, self.t = "fly", 0
        self.done = False
        self.box = Box(
            26,
            26,
            (255, 240, 170),
            x,
            y,
            border=3,
            border_colour="white",
            radius=13,
            fixed=False,
        )
        self.hitbox = Hitbox(
            owner,
            10,
            10,
            (0, 0),
            damage=15,
            kbx=11,
            kby=11,
            angle=45,
            stun=10,
            mode="radial",
            colour=(255, 240, 170),
        )
        self.hitbox.projectile = _NoReflect()
        self.final = False

    def update(self, targets):
        self.t += 1
        if self.state == "fly":
            self.vx *= 0.93
            nx = self.x + self.vx
            if level.is_solid(nx + math.copysign(13, self.vx), self.y):
                self.vx = 0  # hit a wall: stops dead
            else:
                self.x = nx
            if abs(self.vx) < 0.4 or self.t > 240:
                self.state, self.t = "charge", 0

        elif self.state == "charge":  # pulses so you know it's about to go
            self.box.width = self.box.height = 26 + (self.t % 6) * 2
            if self.t >= self.CHARGE_FRAMES:
                self.state, self.t = "boom", 0
                self.hitbox.set_active(True)
                Sound.play("BlastBounceFire")

        elif self.state == "boom":
            progress = self.t / self.BOOM_FRAMES
            size = 40 + 400 * progress
            self.hitbox.zone.width = self.hitbox.zone.height = size
            self.box.width = self.box.height = size
            self.box.radius = size / 2
            self.box.alpha = 160 * (1 - progress * 0.7)
            if self.t % 3 == 0:
                Particles.burst(
                    self.x,
                    self.y,
                    count=3,
                    colour=[(255, 240, 170), (255, 255, 255), (190, 225, 255)],
                    speed=(1, 2 + size / 60),
                    life=(10, 20),
                    size=(2, 5),
                    gravity=0,
                )
            if (
                self.t == self.BOOM_FRAMES - 8 and not self.final
            ):  # the last pulse hits much harder
                self.final = True
                (
                    self.hitbox.damage,
                    self.hitbox.kbx,
                    self.hitbox.kby,
                    self.hitbox.stun,
                ) = 12, 16, 16, 22
                self.hitbox.set_active(False)
                self.hitbox.set_active(True)
            elif self.t % self.REARM == 1:
                self.hitbox.set_active(False)
                self.hitbox.set_active(True)
            self.hitbox.place(self.x, self.y, 1)
            self.hitbox.check([p for p in players if p is not self.owner], 1)
            if self.t >= self.BOOM_FRAMES:
                self.delete()
                return
        self.box.go_to(self.x, self.y)

    def delete(self):
        if not self.done:
            self.done = True
            self.hitbox.delete()
            self.box.delete()


class Orb:
    """Hovers above Angellica and follows her, turning to face the nearest enemy. Then it LOCKS (goes red and stops),
    waits a moment, and shoots quickly along the line it locked. If Angellica is hit before it fires, it pops."""

    TRACK, LOCK = 40, 14

    def __init__(self, owner, ox, oy, extra_delay):
        self.owner, self.ox, self.oy, self.extra = owner, ox, oy, extra_delay
        self.x, self.y = owner.x + ox, owner.y + oy
        self.aim = (owner.facing, 0)
        self.state, self.t = "track", 0
        self.done = False
        self.box = Box(
            14,
            14,
            (255, 240, 170),
            self.x,
            self.y,
            border=2,
            border_colour="white",
            radius=7,
            fixed=False,
        )

    def nearest_aim(self):
        foes = [p for p in players if p is not self.owner]
        if not foes:
            return self.aim
        t = min(foes, key=lambda p: math.hypot(p.x - self.x, p.y - self.y))
        dx, dy = t.x - self.x, t.y - self.y
        dist = math.hypot(dx, dy) or 1
        return (dx / dist, dy / dist)

    def update(self, targets):
        self.t += 1
        o = self.owner
        if self.state == "track":
            self.x, self.y = o.x + self.ox, o.y + self.oy
            self.aim = self.nearest_aim()
            if self.t % 6 == 0:  # a little spark shows where it's looking
                Particles.burst(
                    self.x + self.aim[0] * 14,
                    self.y + self.aim[1] * 14,
                    count=1,
                    colour=(255, 255, 255),
                    speed=(0.2, 0.6),
                    life=(4, 8),
                    size=(2, 2),
                    gravity=0,
                )
            if self.t >= self.TRACK:
                self.state, self.t = "lock", 0
                self.box.colour = (255, 90, 90)
        elif self.state == "lock":
            if self.t >= self.LOCK + self.extra:
                self.fire()
                return
        self.box.go_to(self.x, self.y)

    def fire(self):
        o = self.owner
        dx, dy = self.aim
        facing = 1 if dx >= 0 else -1
        angle = math.degrees(
            math.atan2(-dy, abs(dx))
        )  # Projectile angles: 0 = straight ahead, 90 = up, negative = down
        hb = Hitbox(
            o,
            14,
            14,
            (0, 0),
            damage=4,
            kbx=6,
            kby=5,
            angle=20,
            stun=10,
            colour=(255, 240, 170),
        )

        def landed(target):
            if hb.owner is o:  # (a parried orb that comes back doesn't refill HER bar)
                o.light_hit(target)

        hb.on_hit = landed
        Projectile(
            self.x, self.y, facing, speed=17, lifetime=45, hitbox=hb, angle=angle
        )
        self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.box.delete()


class WingBurst(Move):
    """down + light: wings shoot out of both sides at once."""

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.right = self.add_hitbox(
            Hitbox(
                owner,
                80,
                36,
                (50, -6),
                damage=6,
                kbx=11,
                kby=8,
                angle=30,
                stun=12,
                colour=(255, 245, 210),
            )
        )
        self.left = self.add_hitbox(
            Hitbox(
                owner,
                80,
                36,
                (-50, -6),
                damage=6,
                kbx=11,
                kby=8,
                angle=30,
                stun=12,
                colour=(255, 245, 210),
            )
        )
        self.left.already_hit = (
            self.right.already_hit
        )  # someone in the middle is only hit once
        for hb in (self.right, self.left):
            hb.on_hit = owner.light_hit

    def update(self, targets):
        o = self.owner
        self.frame += 1
        on = 6 <= self.frame < 12
        self.right.set_active(on)
        self.left.set_active(on)
        self.right.place(
            o.x, o.y, 1
        )  # facing 1 for both: the offsets already put them on opposite sides...
        self.left.place(o.x, o.y, 1)
        self.right.check(
            targets, 1
        )  # ...and this knocks each victim AWAY from Angellica
        self.left.check(targets, -1)
        if self.cancelled:
            return
        if self.frame >= 22:
            self.end()


class GrabSlam(Move):
    """side + light: dash forward. Catch someone and she hops up (carrying them forward), then slams down:
    the landing sends out a wide hit around her. Miss and she has a long recovery."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 8
        self.target = None
        self.fall_frames = 0
        self.grab = self.add_hitbox(
            Hitbox(
                owner,
                48,
                40,
                (28, 0),
                damage=3,
                kbx=0,
                kby=0,
                angle=0,
                stun=0,
                colour=(255, 245, 210),
            )
        )
        self.grab.on_hit = self._grabbed
        self.slam = self.add_hitbox(
            Hitbox(
                owner,
                150,
                56,
                (0, 12),
                damage=14,
                kbx=12,
                kby=14,
                angle=60,
                stun=24,
                mode="radial",
                colour=(255, 245, 210),
            )
        )
        self.slam.on_hit = owner.light_hit

    def _grabbed(self, target):
        if self.target is None:
            self.target = target
            self.owner.light_hit(target)

    def hold(self):  # keep the caught player pinned to her, helpless
        o, t = self.owner, self.target
        t.actionableTimer = 20
        t.NoGravTimer = 2
        t.x_velocity = t.y_velocity = 0
        tx, ty = o.x + 24 * self.facing, o.y + 4
        if level.is_solid(tx, ty):
            tx, ty = o.x, o.y
        t.x, t.y = tx, ty

    def update(self, targets):
        o = self.owner
        self.timer -= 1

        if self.state == "startup":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            if self.timer <= 0:
                self.state, self.timer = "dash", 14
                self.grab.set_active(True)

        elif self.state == "dash":
            o.x_velocity = 13 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.grab.place(o.x, o.y, self.facing)
            self.grab.check(targets, self.facing)
            if self.cancelled:  # parried
                return
            if self.target is not None:  # caught someone: hop up and forward
                self.grab.set_active(False)
                self.state, self.timer = "rise", 16
                o.x_velocity = 5 * self.facing
                o.y_velocity = -9
                o.NoGravTimer = 0
                self.hold()
            elif self.timer <= 0:  # whiffed: long recovery
                self.state, self.timer = "recovery", 26
                self.grab.set_active(False)
                o.x_velocity = 2 * self.facing

        elif self.state == "rise":
            self.hold()
            o.x_velocity = 5 * self.facing
            if self.timer <= 0:
                self.state = "slam"

        elif self.state == "slam":
            self.hold()
            self.fall_frames += 1
            o.y_velocity = 18
            o.x_velocity = 3 * self.facing
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
                t = self.target
                self.target = None  # let go BEFORE the slam hitbox, so cancel() doesn't undo its stun
                t.actionableTimer = 0
                t.NoGravTimer = 0
                o.x_velocity = 0
                self.state, self.timer = "impact", 5
                self.slam.set_active(True)
                Particles.burst(
                    o.x,
                    o.y + 14,
                    count=24,
                    colour=[(255, 245, 210), (190, 225, 255)],
                    direction=0,
                    spread=160,
                    speed=(2, 6),
                    life=(10, 20),
                    size=(2, 4),
                    gravity=0.2,
                )
                Sound.play("Heavy Hitter")
            else:
                return

        elif self.state == "impact":
            if self.timer <= 0:
                self.state, self.timer = "recovery", 18
                self.slam.set_active(False)

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()
                return

        if (
            self.state == "impact" and self.slam.active
        ):  # the slam's hits (including the landing frame itself)
            self.slam.place(o.x, o.y, 1)
            self.slam.check(targets, 1)

    def cancel(self):
        t = self.target
        if t is not None:  # she got hit mid-carry: drop them
            self.target = None
            t.actionableTimer = 0
            t.NoGravTimer = 0
        super().cancel()


class AscendSurge(Move):
    """up + heavy: a short prepare, then she surges upward with a hitbox around her.
    Hold left or right during the prepare to tilt the surge a little that way."""

    MAX_TILT = 25  # degrees away from straight up

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "startup", 16
        self.tilt = 0
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                64,
                64,
                (0, 0),
                damage=9,
                kbx=8,
                kby=11,
                angle=80,
                stun=16,
                mode="radial",
                colour=(255, 245, 210),
            )
        )
        self.hitbox.on_hit = owner.light_hit
        owner.surges -= 1

    def update(self, targets):
        o = self.owner
        self.timer -= 1

        if self.state == "startup":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            steer = (1 if o.held("right") else 0) - (1 if o.held("left") else 0)
            if steer:
                self.tilt = steer * self.MAX_TILT  # the last direction you held wins
            a = math.radians(self.tilt)
            Particles.burst(
                o.x + 22 * math.sin(a),
                o.y - 22 * math.cos(a),
                count=1,
                colour=(255, 255, 255),
                direction=self.tilt,
                spread=10,
                speed=(1, 2),
                life=(6, 10),
                size=(2, 3),
                gravity=0,
            )
            if self.timer <= 0:
                self.state, self.timer = "surge", 16
                self.hitbox.set_active(True)
                Sound.play("BlastBounceFire")

        elif self.state == "surge":
            a = math.radians(self.tilt)
            o.x_velocity = 14 * math.sin(a)
            o.y_velocity = -14 * math.cos(a)
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            if self.timer <= 0:
                self.state, self.timer = "recovery", 14
                self.hitbox.set_active(False)
                o.x_velocity *= 0.4
                o.y_velocity *= 0.3
                o.NoGravTimer = 0

        elif self.state == "recovery":
            if self.timer <= 0:
                self.end()


# ==========================================================
# CHARACTER: ANGELLICA
# ==========================================================


class Angellica(Player):
    sprite_name = "Angellica"
    preview = "Angellica"
    title = "Angellica"
    blurb = "Low gravity angel that uses light as a resource."

    MAX_LIGHT = 3
    MAX_SURGES = 1  # up + heavy uses between touching the floor
    SEG_W, SEG_GAP = 30, 4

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
        self.gravity = 0.28  # passive: reduced gravity...
        self.max_dash_charges = 2  # ...and two air dashes
        self.light = self.MAX_LIGHT
        self.surges = self.MAX_SURGES
        self.regain_lock = 0  # frames after a refill where hits can't refill again (so 3 orbs landing together = 1 bar)
        self.deny_timer = 0  # flashes the bar red when you can't afford a move
        self.field = None  # her current gravity field (a new one replaces it)
        self.effects = []
        self.hud_tick = 0

    # ---------------- passive: the light bar ----------------

    def light_hit(self, target):
        """Called by every hitbox of an attack that does NOT cost light. Hitting someone while she's airborne refills a bar."""
        airborne = self.coyote_time != COYOTE_TIME
        if airborne and self.regain_lock == 0 and self.light < self.MAX_LIGHT:
            self.light += 1
            self.regain_lock = 30
            Particles.burst(
                self.x,
                self.y,
                count=12,
                colour=[(255, 240, 170), (255, 255, 255)],
                speed=(2, 5),
                life=(10, 20),
                size=(2, 4),
                gravity=-0.05,
            )

    def spend(self, amount):
        if self.light < amount:
            self.deny_timer = 20
            return False
        self.light -= amount
        return True

    def free(
        self, move
    ):  # tags a move as "costs no light", so landing it in the air refills a bar
        for hb in move.hitboxes:
            hb.on_hit = self.light_hit
        return move

    def clear_orbs(self):
        for effect in self.effects:
            if isinstance(effect, Orb):
                effect.delete()

    def on_hit(self):
        super().on_hit()
        self.clear_orbs()  # orbs that haven't fired yet pop when she's hit

    def reset_state(self):
        super().reset_state()
        self.light = self.MAX_LIGHT
        self.surges = self.MAX_SURGES
        self.regain_lock = 0
        self.clear_orbs()

    def handle_movement(self, currentLevel):
        if self.deny_timer > 0:
            self.deny_timer -= 1
        if self.coyote_time == COYOTE_TIME:
            self.surges = self.MAX_SURGES
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        if self.regain_lock > 0:
            self.regain_lock -= 1
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()

    # ---------------- HUD ----------------

    def make_hud(self, x, y):
        total = self.MAX_LIGHT * self.SEG_W + (self.MAX_LIGHT - 1) * self.SEG_GAP
        left = x - total / 2 + self.SEG_W / 2
        self.segs = [
            Box(
                self.SEG_W,
                10,
                (255, 235, 140),
                left + i * (self.SEG_W + self.SEG_GAP),
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(self.MAX_LIGHT)
        ]
        self.label = Text("LIGHT", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2)
        self.hud_sprites = self.segs + [self.label]

    def update_hud(self):
        self.hud_tick += 1
        for i, seg in enumerate(self.segs):
            if i < self.light:
                seg.colour, seg.alpha = (255, 235, 140), 255
            elif self.deny_timer > 0:
                seg.colour, seg.alpha = (
                    (230, 60, 60),
                    255,
                )  # red flash: "can't afford that!"
            else:
                seg.colour, seg.alpha = (255, 235, 140), 40

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")

        if heavy:
            if down:
                self.light_pillar()
            elif up:
                self.ascend()
            elif side:
                self.starball()
            else:
                self.gravity_zone()
        else:
            if down:
                self.wings()
            elif up:
                self.column()
            elif side:
                self.grab_slam()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise summon the orbs
                if not self.try_riposte(targets):
                    self.orbs()

    # ---------------- HEAVY ----------------

    def gravity_zone(
        self,
    ):  # neutral + heavy (1 bar): a big area where everyone falls slower
        if not self.spend(1):
            return

        def fire(owner):
            if owner.field is not None:
                owner.field.delete()  # only one at a time
            owner.field = GravityField(owner, owner.x, owner.y)
            owner.effects.append(owner.field)

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=12,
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

    def light_pillar(
        self,
    ):  # down + heavy (1 bar): a full-height column of light in front of her that lingers
        if not self.spend(1):
            return

        def fire(owner):
            x = max(60, min(level.width - 60, owner.x + 100 * owner.facing))
            owner.effects.append(LightPillar(owner, x, owner.facing))

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=12,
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

    def ascend(
        self,
    ):  # up + heavy (free, but once per floor touch): prepare, then surge up (see AscendSurge)
        if self.surges > 0:
            self.start_attack(AscendSurge(self))

    def starball(
        self,
    ):  # side + heavy (all 3 bars): a ball that coasts to a stop, then a long growing explosion
        if not self.spend(self.MAX_LIGHT):
            return

        def fire(owner):
            owner.effects.append(
                Starball(owner, owner.x + 20 * owner.facing, owner.y - 2, owner.facing)
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=14,
                active=0,
                recovery=24,
                damage=0,
                knockbackx=0,
                knockbacky=0,
                angle=0,
                stun=0,
                on_fire=fire,
            )
        )

    # ---------------- LIGHT ----------------

    def wings(self):  # down + light: wings out on both sides
        self.start_attack(WingBurst(self))

    def column(self):  # up + light: a column straight up
        self.start_attack(
            self.free(
                Attack(
                    self,
                    width=34,
                    height=250,
                    offset=(0, -135),
                    startup=8,
                    active=6,
                    recovery=12,
                    damage=7,
                    knockbackx=3,
                    knockbacky=13,
                    angle=90,
                    stun=14,
                )
            )
        )

    def grab_slam(self):  # side + light: dash grab into a slam
        self.start_attack(GrabSlam(self))

    def orbs(
        self,
    ):  # neutral + light: three orbs rise, track, lock on, pause, then fire
        def fire(owner):
            for ox, oy, delay in ((-34, -44, 0), (0, -62, 6), (34, -44, 12)):
                owner.effects.append(Orb(owner, ox, oy, delay))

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


# ==========================================================
# CHARACTER: THE WATCHER - portals, tentacles and special moves
#   (paste this whole block ABOVE the "All character list" / CHARACTERS dict, then add
#    "The Watcher": Watcher   to CHARACTERS. The other edits are listed in the chat message.)
#
#   Portal      - one doorway (a tall thin box standing in the world)
#   PortalSet   - one Watcher's pair of portals (slot 0 = portal 1, slot 1 = portal 2)
#   portal_transit() - moves anything that crosses one portal out of the other
#   portal_slices()  - the bits of a melee hitbox that have poked THROUGH a portal
#   SpikeTentacle / TentacleBarrage / TentacleLift - multi-stage moves
#   TentacleBall - the side-heavy projectile with four tentacles
# ==========================================================

PORTAL_COLOURS = [(60, 140, 255), (255, 150, 40)]  # portal 1 = blue, portal 2 = orange
portal_sets = []  # every Watcher's PortalSet (only sets with BOTH portals out do anything)


class Portal:
    W, H = 22, 96

    def __init__(self, index, x, y):
        self.index, self.x, self.y = index, x, y
        self.box = Box(
            self.W,
            self.H,
            PORTAL_COLOURS[index],
            x,
            y,
            alpha=170,
            border=3,
            border_colour="white",
            radius=11,
            fixed=False,
        )

    def delete(self):
        self.box.delete()


class PortalSet:
    def __init__(self, owner):
        self.owner = owner
        self.slots = [None, None]

    def place(self, index, x, y):
        self.slots[index] = Portal(index, x, y)
        Particles.burst(
            x,
            y,
            count=18,
            colour=PORTAL_COLOURS[index],
            speed=(2, 5),
            life=(10, 22),
            size=(2, 4),
            gravity=0,
        )

    def remove(self, index):
        portal = self.slots[index]
        if portal is not None:
            Particles.burst(
                portal.x,
                portal.y,
                count=18,
                colour=PORTAL_COLOURS[index],
                speed=(2, 5),
                life=(10, 22),
                size=(2, 4),
                gravity=0,
            )
            portal.delete()
            self.slots[index] = None

    def clear(self):
        self.remove(0)
        self.remove(1)

    def ambient(self):  # a little shimmer so you can see where they are
        for portal in self.slots:
            if portal is not None:
                Particles.burst(
                    portal.x,
                    portal.y + random_number(-40, 40),
                    count=1,
                    colour=PORTAL_COLOURS[portal.index],
                    speed=(0.3, 1),
                    life=(10, 20),
                    size=(2, 3),
                    gravity=0,
                )


def portal_transit(obj, old_x, old_y, fits):
    """Anything with .x and .y that moved from (old_x, old_y) to where it is now: if that path crossed a portal, it comes out
    of the other one, carrying on in the same direction. `fits(x, y)` says whether the exit is clear (a blocked portal does nothing).
    Checking the whole path (not just the end point) means fast things can't skip over a portal."""
    for pset in portal_sets:
        a, b = pset.slots
        if a is None or b is None:
            continue
        for src, dst in ((a, b), (b, a)):
            before, after = old_x - src.x, obj.x - src.x
            if (
                before == 0 or before * after > 0
            ):  # started on the line, or never crossed it
                continue
            t = before / (before - after)
            cross_y = old_y + (obj.y - old_y) * t
            if abs(cross_y - src.y) > Portal.H / 2:  # went over or under the portal
                continue
            direction = 1 if before < 0 else -1
            new_x = (
                dst.x + direction * max(abs(after), 1)
            )  # however far it had gone past the first portal, it is that far out of the second
            new_y = obj.y + (dst.y - src.y)
            if not fits(new_x, new_y):
                continue
            for portal in (src, dst):
                Particles.burst(
                    portal.x,
                    obj.y,
                    count=8,
                    colour=PORTAL_COLOURS[portal.index],
                    speed=(1, 4),
                    life=(8, 16),
                    size=(2, 3),
                    gravity=0,
                )
            obj.x, obj.y = new_x, new_y
            return True
    return False


def player_fits(player, x, y):
    old = player.x, player.y
    player.x, player.y = x, y
    clear = not level.touching(player)
    player.x, player.y = old
    return clear


def portal_slices(rect, origin_x):
    """For a melee hitbox rect that overlaps a portal: ONLY the part past the portal (away from the attacker, origin_x)
    is copied out of the other portal. Returns a list of (rect, centre)."""
    out = []
    for pset in portal_sets:
        a, b = pset.slots
        if a is None or b is None:
            continue
        for src, dst in ((a, b), (b, a)):
            top = max(rect.top, int(src.y - Portal.H / 2))
            bottom = min(rect.bottom, int(src.y + Portal.H / 2))
            sx = int(src.x)
            if bottom <= top or not (rect.left < sx < rect.right):
                continue
            left, right = (sx, rect.right) if origin_x < src.x else (rect.left, sx)
            piece = rect.copy()
            piece.update(left, top, max(1, right - left), bottom - top)
            piece = piece.move(int(dst.x - src.x), int(dst.y - src.y))
            out.append((piece, piece.center))
    return out


def floor_below(x, y, limit=240):
    """The y of the top of the first solid tile under (x, y), or None if there isn't one close enough."""
    ts = level.tile_size
    yy = y
    while yy < y + limit:
        if level.is_solid(x, yy):
            return int(yy // ts) * ts
        yy += 8
    return None


# ---------------- moves ----------------


class SpikeTentacle(Move):
    """A tentacle that bursts out of nowhere in front of the Watcher and grows along one axis.
    up=True : rises out of the FLOOR just in front of him and spikes UP.
    up=False: drops out of THIN AIR above and in front of him and spikes DOWN."""

    def __init__(self, owner, up):
        super().__init__(owner)
        self.up = up
        self.frame = 0
        self.x = owner.x + 70 * self.facing
        if level.is_solid(
            self.x, owner.y
        ):  # a wall in the way: come up right under him instead
            self.x = owner.x
        if up:
            self.startup, self.active, self.recovery = 12, 12, 16
            floor = floor_below(self.x, owner.y)
            self.anchor = floor if floor is not None else owner.y + 13
            self.hitbox = self.add_hitbox(
                Hitbox(
                    owner, 32, 24, (0, 0), damage=8, kbx=3, kby=14, angle=88, stun=20
                )
            )
        else:
            self.startup, self.active, self.recovery = 14, 10, 14
            self.anchor = owner.y - 55
            self.hitbox = self.add_hitbox(
                Hitbox(
                    owner, 30, 24, (0, 0), damage=7, kbx=3, kby=13, angle=-80, stun=18
                )
            )
        self.total_frames = self.startup + self.active + self.recovery

    def update(self, targets):
        age = self.frame - self.startup
        if self.frame == 3:  # a little warning where it will appear
            Particles.burst(
                self.x,
                self.anchor,
                count=8,
                colour=[(150, 70, 200), (90, 40, 130)],
                speed=(1, 3),
                life=(10, 18),
                size=(2, 3),
                gravity=0.05,
            )
        if 0 <= age < self.active:
            height = min(220, 36 + 30 * age)  # much taller tentacle reach
            self.hitbox.set_active(True)
            self.hitbox.zone.height = height
            self.hitbox.zone.x = self.x
            self.hitbox.zone.y = (
                self.anchor - height / 2 if self.up else self.anchor + height / 2
            )
            self.hitbox.check(targets, self.facing)
        else:
            self.hitbox.set_active(False)
        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class TentacleBarrage(Move):
    """side + light: after a long wind-up, three tentacles lash out horizontally, one above the other."""

    START, ACTIVE, TOTAL = 8, 8, 32
    ROWS = (-22, 0, 22)

    def __init__(self, owner):
        super().__init__(owner)
        self.total_frames = self.TOTAL
        self.frame = 0
        shared = set()  # a victim is only hit by one of the three
        self.tents = []
        for dy in self.ROWS:
            hb = self.add_hitbox(
                Hitbox(
                    owner, 20, 16, (30, dy), damage=5, kbx=11, kby=6, angle=20, stun=12
                )
            )
            hb.already_hit = shared
            self.tents.append(hb)

    def update(self, targets):
        o = self.owner
        age = self.frame - self.START
        on = 0 <= age < self.ACTIVE
        length = min(150, 40 + 30 * age) if on else 0
        for hb in self.tents:  # switch them ALL on before any of them checks (they share one "already hit" set)
            hb.set_active(on)
            if on:
                hb.zone.width = length
                hb.offset = (14 + length / 2, hb.offset[1])
            hb.place(o.x, o.y, self.facing)
        for hb in self.tents:
            hb.check(targets, self.facing)
        self.frame += 1
        if self.frame >= self.TOTAL:
            self.end()


class TentacleLift(Move):
    """up + heavy: a tentacle pushes up from beneath him and shoves him skyward (a recovery move)."""

    STARTUP, ACTIVE, RECOVERY = 5, 12, 8

    def __init__(self, owner):
        super().__init__(owner)
        self.total_frames = self.STARTUP + self.ACTIVE + self.RECOVERY
        self.frame = 0
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 20, 20, (0, 24), damage=4, kbx=2, kby=8, angle=-80, stun=10)
        )
        owner.lifts -= 1

    def update(self, targets):
        o = self.owner
        age = self.frame - self.STARTUP
        if age < 0:  # hang for a moment while it gathers
            o.y_velocity = 0
            o.NoGravTimer = 2
        elif age == 0:
            o.y_velocity = -13
            o.NoGravTimer = 6
        if 0 <= age < self.ACTIVE:
            height = min(80, 24 + 14 * age)
            self.hitbox.set_active(True)
            self.hitbox.zone.height = height
            self.hitbox.offset = (
                0,
                14 + height / 2,
            )  # hangs below his feet, growing downward
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
        else:
            self.hitbox.set_active(False)
        self.frame += 1
        if self.frame >= self.total_frames:
            self.end()


class TentacleBall:
    """side + heavy: a ball that sails out; shortly after it's thrown, four tentacles strike out of it (up, down, left, right),
    hold for a moment, and retract. It goes through portals like any other projectile."""

    STRIKE_AT, EXTEND, HOLD, RETRACT = 14, 6, 8, 8
    LENGTH, THICK = 95, 14

    def __init__(self, owner, x, y, direction):
        self.owner, self.x, self.y, self.facing = owner, x, y, direction
        self.vx, self.vy = 11 * direction, -1
        self.t = 0
        self.done = False
        self.box = Box(
            18,
            18,
            (150, 70, 200),
            x,
            y,
            border=3,
            border_colour="black",
            radius=9,
            fixed=False,
        )
        self.body = Hitbox(
            owner, 18, 18, (0, 0), damage=3, kbx=8, kby=7, angle=25, stun=8
        )
        self.body.projectile = (
            _NoReflect()
        )  # a parry blocks it, but doesn't stun the Watcher
        self.body.set_active(True)
        shared = set()  # one victim, one tentacle hit
        self.arms = []  # (hitbox, direction x, direction y, facing used for knockback)
        for (dx, dy), face, angle, kbx, kby in [
            ((1, 0), 1, 25, 13, 9),
            ((-1, 0), -1, 25, 13, 9),
            ((0, -1), 1, 90, 4, 14),
            ((0, 1), 1, -80, 4, 13),
        ]:
            hb = Hitbox(
                owner,
                self.THICK,
                self.THICK,
                (0, 0),
                damage=6,
                kbx=kbx,
                kby=kby,
                angle=angle,
                stun=12,
            )
            hb.projectile = _NoReflect()
            hb.already_hit = shared
            self.arms.append((hb, dx, dy, face))

    def reach(self):
        age = self.t - self.STRIKE_AT
        if age < 0:
            return 0
        if age < self.EXTEND:
            return self.LENGTH * (age + 1) / self.EXTEND
        if age < self.EXTEND + self.HOLD:
            return self.LENGTH
        return self.LENGTH * (1 - (age - self.EXTEND - self.HOLD + 1) / self.RETRACT)

    def update(self, targets):
        self.t += 1
        old_x, old_y = self.x, self.y
        self.vy = min(self.vy + 0.15, 8)
        self.vx *= 0.97
        nx = self.x + self.vx
        if level.is_solid(nx + math.copysign(9, self.vx), self.y):
            self.vx = 0
        else:
            self.x = nx
        ny = self.y + self.vy
        if level.is_solid(self.x, ny + (9 if self.vy > 0 else -9)):
            self.vy = 0
        else:
            self.y = ny
        portal_transit(self, old_x, old_y, lambda x, y: not level.is_solid(x, y))
        self.box.go_to(self.x, self.y)

        victims = [p for p in players if p is not self.owner]
        self.body.place(self.x, self.y, 1)
        self.body.check(victims, self.facing)

        reach = max(0, self.reach())
        for (
            hb,
            dx,
            dy,
            face,
        ) in self.arms:  # on first, THEN check (they share a hit set)
            hb.set_active(reach > 0)
            if reach > 0:
                hb.zone.width, hb.zone.height = (
                    (reach, self.THICK) if dx else (self.THICK, reach)
                )
                hb.zone.x = self.x + dx * (9 + reach / 2)
                hb.zone.y = self.y + dy * (9 + reach / 2)
        for hb, dx, dy, face in self.arms:
            hb.check(victims, face)

        if self.t - self.STRIKE_AT >= self.EXTEND + self.HOLD + self.RETRACT:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.body.delete()
            for hb, _, _, _ in self.arms:
                hb.delete()
            self.box.delete()


# ==========================================================
# CHARACTER: THE WATCHER
# ==========================================================


class Watcher(Player):
    title = "The Watcher"
    blurb = "Portal magician. also fuck doorman"

    PORTAL_COOLDOWN = (
        45  # frames before a portal that was just retrieved can be placed again
    )
    MAX_LIFTS = 1  # up + heavy uses between touching the floor
    SEG_W, SEG_GAP = 40, 6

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
        self.portals = PortalSet(self)
        portal_sets.append(self.portals)
        self.portal_cd = [0, 0]
        self.deny_timer = 0
        self.lifts = self.MAX_LIFTS
        self.effects = []
        self.tick = 0

    # ---------------- portals ----------------

    def portal_spot(self):
        """Where a portal goes: in front of him, standing on the floor level of his feet, pulled back if a wall is in the way."""
        y = self.y + 13 - Portal.H / 2
        for dist in (90, 70, 50, 30, 0):
            x = self.x + dist * self.facing
            blocked = any(
                level.is_solid(x + dx, y + dy)
                for dx in (-Portal.W / 2, 0, Portal.W / 2)
                for dy in (-Portal.H / 2 + 2, 0, Portal.H / 2 - 2)
            )
            if not blocked:
                return x, y
        return self.x, y

    def toggle_portal(self, index):
        if self.portals.slots[index] is not None:  # already out: retrieve it
            self.portals.remove(index)
            self.portal_cd[index] = self.PORTAL_COOLDOWN
        elif self.portal_cd[index] == 0:
            x, y = self.portal_spot()
            self.portals.place(index, x, y)
        else:
            self.deny_timer = 20

    def handle_movement(self, currentLevel):
        for i in range(2):
            if self.portal_cd[i] > 0:
                self.portal_cd[i] -= 1
        if self.deny_timer > 0:
            self.deny_timer -= 1
        if self.coyote_time == COYOTE_TIME:
            self.lifts = self.MAX_LIFTS
        return super().handle_movement(currentLevel)

    def update_attack(self, targets):
        super().update_attack(targets)
        self.tick += 1
        if self.tick % 10 == 0:
            self.portals.ambient()
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def reset_state(self):
        super().reset_state()
        self.portals.clear()
        self.portal_cd = [0, 0]
        self.lifts = self.MAX_LIFTS

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()
        self.portals.clear()
        if self.portals in portal_sets:
            portal_sets.remove(self.portals)

    # ---------------- HUD ----------------

    def make_hud(self, x, y):  # two boxes: portal 1 (blue) and portal 2 (orange)
        total = 2 * self.SEG_W + self.SEG_GAP
        left = x - total / 2 + self.SEG_W / 2
        self.segs = [
            Box(
                self.SEG_W,
                10,
                PORTAL_COLOURS[i],
                left + i * (self.SEG_W + self.SEG_GAP),
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(2)
        ]
        self.label = Text(
            "PORTALS", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2
        )
        self.hud_sprites = self.segs + [self.label]

    def update_hud(self):
        for i, seg in enumerate(self.segs):
            if self.portals.slots[i] is not None:  # solid: this portal is out
                seg.colour, seg.alpha = PORTAL_COLOURS[i], 255
            elif self.portal_cd[i] > 0:  # grey: just retrieved, recharging
                seg.colour, seg.alpha = (120, 120, 120), 160
            elif self.deny_timer > 0:
                seg.colour, seg.alpha = (230, 60, 60), 255
            else:  # faded: ready to place
                seg.colour, seg.alpha = PORTAL_COLOURS[i], 40

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")

        if heavy:
            if down:
                self.portal_two()
            elif up:
                self.tentacle_lift()
            elif side:
                self.tentacle_ball()
            else:
                self.portal_one()
        else:
            if down:
                self.sky_tentacle()
            elif up:
                self.big_swipe()
            elif side:
                self.tentacle_barrage()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise a tentacle out of the floor
                if not self.try_riposte(targets):
                    self.floor_tentacle()

    # ---------------- HEAVY ----------------

    def _portal_move(self, index):
        if self.portals.slots[index] is None and self.portal_cd[index] > 0:
            self.deny_timer = 20  # still recharging
            return

        def fire(owner):
            owner.toggle_portal(index)

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=6,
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

    def portal_one(
        self,
    ):  # neutral + heavy: place portal 1, or retrieve it if it's already out
        self._portal_move(0)

    def portal_two(
        self,
    ):  # down + heavy: place portal 2, or retrieve it if it's already out
        self._portal_move(1)

    def tentacle_lift(
        self,
    ):  # up + heavy: a tentacle under him shoves him upward (once per floor touch)
        if self.lifts > 0:
            self.start_attack(TentacleLift(self))

    def tentacle_ball(
        self,
    ):  # side + heavy: throw a ball that sprouts four tentacles shortly after
        def fire(owner):
            owner.effects.append(
                TentacleBall(
                    owner, owner.x + 20 * owner.facing, owner.y - 4, owner.facing
                )
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=12,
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

    # ---------------- LIGHT ----------------

    def big_swipe(
        self,
    ):  # up + light: a big box a little in front of and above him, launches upward
        self.start_attack(
            Attack(
                self,
                width=90,
                height=110,
                offset=(25, -55),
                startup=8,
                active=5,
                recovery=12,
                damage=7,
                knockbackx=4,
                knockbacky=13,
                angle=90,
                stun=14,
            )
        )

    def tentacle_barrage(
        self,
    ):  # side + light: three tentacles lash out sideways after a long startup
        self.start_attack(TentacleBarrage(self))

    def floor_tentacle(
        self,
    ):  # neutral + light: a tentacle bursts out of the floor just ahead, spikes upward
        self.start_attack(SpikeTentacle(self, up=True))

    def sky_tentacle(
        self,
    ):  # down + light: a tentacle from thin air above and ahead, spikes downward
        self.start_attack(SpikeTentacle(self, up=False))


# ==========================================================
# CHARACTER: SION - special moves (multi-stage, so they get their own classes)
# ==========================================================

# ---------------- Sion tuning ----------------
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
    """White at 0 (and for healing), getting redder the more damage is being traded for."""
    if amount <= 0:
        return (255, 255, 255)
    fade = 1 - min(1, amount / SION_MAX_PAIN)
    return (255, int(255 * fade), int(255 * fade))


class PainTrade(Move):
    """Neutral + heavy. A number floats above him: left / right changes it (hold to go faster), heavy again locks it in.
    The amount can only be non-negative: Sion takes damage to gain attack power. Being hit or parrying cancels it."""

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
        self.box.place(self.spot[0], self.spot[1], 1)
        self.box.set_active(True)
        owner.rises -= 1
        owner.hold_still()

    def update(self, targets):
        o = self.owner
        self.frame += 1
        o.hold_still()
        self.box.check(targets, self.facing)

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
            Hitbox(owner, 58, 66, (24, 24), damage=7, kbx=8, kby=20, angle=-86,
                   stun=18, colour=SION_BLOOD)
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
            Hitbox(owner, 76, 48, (42, 0), damage=7, kbx=9, kby=13, angle=18,
                   stun=15, colour=SION_BLOOD)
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
                    o.x + 18 * self.facing, o.y, count=5, colour=SION_BLOOD,
                    direction=90 if self.facing > 0 else 270, spread=55,
                    speed=(1, 4), life=(8, 15), size=(2, 3), gravity=0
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
            self.x, self.y, count=22, colour=[SION_BLOOD, (255, 80, 120)],
            speed=(2, 6), life=(14, 28), size=(2, 4), gravity=0
        )

    # ---------------- Pain Trade ----------------

    @property
    def power(self):  # read by Hitbox.hit: multiplies everything he deals
        return 1 + self.pain * SION_POWER_PER_PAIN

    def pain_limits(self):
        """Return the allowed non-negative Pain Trade range, capped by the remaining bar space."""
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
        # Negative values are no longer accepted: Pain Trade cannot heal Sion.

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
                self.upper_slice()
            elif side:
                self.low_slice()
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
    ):  # down + light: a low slice ahead. If it connects, a wide thin hitbox appears on the victim a moment later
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


# ==========================================================
# CHARACTER: CASINO - coins, gambles and other people's moves
#   FloatText   - a word that drifts up and fades (HEADS / TAILS / JACKPOT)
#   CoinFlip    - down + heavy while the meter isn't full: flip one coin (heads = +1 coin, tails = the meter resets)
#   BigGamble   - down + heavy with a FULL meter: starts the BigFlip
#   BigFlip     - the flip that pauses the whole match (see step_game). Heads: pick someone to KO. Tails: Casino is KO'd.
#   CasinoSlam  - down + light: slam to the floor, then a random hitbox that hugs the ground
#   CasinoDash  - up + heavy: a delayed dash you can aim any way, leaving a trail. 1 in 10 is a JACKPOT
#
#   Everything random uses sim_rng (never random_float), so online matches stay in step.
#   Neutral + heavy borrows a move from the other characters. It calls THEIR move methods with Casino as `self`,
#   so the hitboxes belong to Casino. See Casino.wild_card / Casino.__getattr__.
# ==========================================================

CASINO_COINS = 3  # coins on the meter
CASINO_GOLD = (255, 205, 60)  # heads
CASINO_SILVER = (200, 208, 220)  # tails
CASINO_JACKPOT_ODDS = 10  # the up + heavy dash is a jackpot 1 time in this many

gamble = SimpleNamespace(
    flip=None
)  # the BigFlip that is currently pausing the match, or None


class FloatText:
    """A word that drifts upwards in the world and disappears. Lives in Casino.effects."""

    def __init__(self, x, y, text, colour, life=45, size=28):
        self.x, self.y, self.life = x, y, life
        self.vis = Text(text, x, y, size, colour, outline=3, fixed=False)
        self.done = False

    def update(self, targets):
        self.y -= 0.8
        self.vis.go_to(self.x, self.y)
        self.life -= 1
        if self.life <= 0:
            self.delete()

    def delete(self):
        if not self.done:
            self.done = True
            self.vis.delete()


class CoinFlip(Move):
    """Down + heavy (meter not full). Heads adds a coin to the meter, tails empties it."""

    STARTUP, RECOVERY = 12, 14

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0

    def update(self, targets):
        o = self.owner
        self.frame += 1
        if self.frame == self.STARTUP:
            if sim_rng.random() < 0.5:
                o.coins = min(CASINO_COINS, o.coins + 1)
                o.effects.append(FloatText(o.x, o.y - 30, "HEADS", CASINO_GOLD))
                Particles.burst(
                    o.x,
                    o.y - 10,
                    count=14,
                    colour=[CASINO_GOLD, (255, 240, 170)],
                    speed=(2, 5),
                    life=(12, 24),
                    size=(2, 4),
                    gravity=0.05,
                )
            else:
                o.coins = 0
                o.effects.append(FloatText(o.x, o.y - 30, "TAILS", CASINO_SILVER))
                Particles.burst(
                    o.x,
                    o.y - 10,
                    count=14,
                    colour=[CASINO_SILVER, (120, 125, 135)],
                    speed=(2, 5),
                    life=(12, 24),
                    size=(2, 4),
                    gravity=0.2,
                )
        if self.frame >= self.STARTUP + self.RECOVERY:
            self.end()


class BigGamble(Move):
    """Down + heavy with a full meter: a short wind-up, then the whole match stops for the BigFlip."""

    STARTUP = 16

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0

    def update(self, targets):
        self.frame += 1
        if self.frame == self.STARTUP:
            gamble.flip = BigFlip(self.owner)
            self.end(recovery=20)


class BigFlip:
    """A giant coin in the middle of the screen. While it exists, step_game does nothing else (the match is paused).
        flip -> the coin spins (the result was already decided with sim_rng the moment this was made)
        show -> HEADS / TAILS is announced
        pick -> heads only: Casino chooses who dies. Left / right changes the choice, light or heavy confirms.
                (If Casino dithers, a random enemy is chosen, so nobody can stall an online match forever.)
    Tails: Casino is knocked out. Either way the coin meter empties afterwards."""

    SIZE = 220
    FLIP_FRAMES = 110
    SHOW_FRAMES = 50
    PICK_FRAMES = 600
    EDGE = (150, 100, 10)

    def __init__(self, owner):
        self.owner = owner
        self.heads = sim_rng.random() < 0.5
        self.half_turns = (
            10 if self.heads else 11
        )  # an even number of half turns lands on heads
        self.phase, self.t = "flip", 0
        self.index = 0
        self.done = False
        cx, cy = Screen.width / 2, Screen.height / 2
        self.cx, self.cy = cx, cy
        self.dim = Box(Screen.width, Screen.height, "black", cx, cy, alpha=150)
        self.coin = Box(
            self.SIZE,
            self.SIZE,
            CASINO_GOLD,
            cx,
            cy,
            border=10,
            border_colour=self.EDGE,
            radius=self.SIZE / 2,
        )
        self.mark = Text("H", cx, cy, 150, self.EDGE, bold=True)
        self.title = Text("ALL IN", cx, 80, 72, CASINO_GOLD, outline=4)
        self.sub = Text("", cx, Screen.height - 90, 34, "white", outline=3)
        self.ring = None
        Sound.play("Heavy Hitter")

    def update(self):
        o = self.owner
        self.t += 1

        if self.phase == "flip":
            p = min(1, self.t / self.FLIP_FRAMES)
            ease = 1 - (1 - p) ** 2  # fast at first, slowing as it lands
            c = math.cos(math.pi * self.half_turns * ease)
            self.coin.width = max(6, self.SIZE * abs(c))
            self.coin.colour = CASINO_GOLD if c >= 0 else CASINO_SILVER
            self.mark.text = "H" if c >= 0 else "T"
            self.mark.visible = self.coin.width > 60
            y = self.cy - 150 * math.sin(math.pi * p)  # up and back down
            self.coin.go_to(self.cx, y)
            self.mark.go_to(self.cx, y)
            self.sub.text = "FLIPPING..."
            if self.t >= self.FLIP_FRAMES:
                self.phase, self.t = "show", 0
                self.title.text = "HEADS!" if self.heads else "TAILS!"
                self.title.colour = CASINO_GOLD if self.heads else (230, 70, 70)
                self.sub.text = "Pick someone to KO" if self.heads else "Casino loses"
                Particles.burst(
                    self.cx,
                    self.cy,
                    count=40,
                    colour=[CASINO_GOLD, (255, 240, 170)]
                    if self.heads
                    else [CASINO_SILVER, (230, 70, 70)],
                    speed=(3, 9),
                    life=(20, 45),
                    size=(3, 6),
                    gravity=0.1,
                    fixed=True,
                )

        elif self.phase == "show":
            if self.t >= self.SHOW_FRAMES:
                if not self.heads:
                    self._finish(kill=o)
                    return
                if not [p for p in players if p is not o]:  # nobody to pick
                    self._finish()
                    return
                self.phase, self.t = "pick", 0
                self.dim.alpha = 50  # let the players be seen
                self.coin.visible = self.mark.visible = False
                self.title.text = "PICK A VICTIM"
                self.ring = Box(
                    64,
                    64,
                    CASINO_GOLD,
                    0,
                    0,
                    alpha=60,
                    border=4,
                    border_colour=CASINO_GOLD,
                    radius=8,
                    fixed=False,
                )

        elif self.phase == "pick":
            foes = [p for p in players if p is not o]
            if not foes:
                self._finish()
                return
            self.index %= len(foes)
            if o.pressed("left"):
                self.index = (self.index - 1) % len(foes)
            if o.pressed("right"):
                self.index = (self.index + 1) % len(foes)
            victim = foes[self.index]
            self.ring.go_to(victim.x, victim.y)
            left = max(0, math.ceil((self.PICK_FRAMES - self.t) / 60))
            self.sub.text = f"P{victim.slot + 1}      LEFT / RIGHT: choose     LIGHT or HEAVY: confirm     ({left}s)"
            if o.pressed("light") or o.pressed("heavy"):
                self._finish(kill=victim)
            elif self.t >= self.PICK_FRAMES:
                self._finish(kill=foes[sim_rng.randrange(len(foes))])

    def _finish(self, kill=None):
        o = self.owner
        o.coins = 0
        if kill is not None:
            kill.force_ko = True  # step_game knocks them out this same frame
            if (
                kill is not o
                and getattr(kill, "stats", None) is not None
                and getattr(o, "stats", None) is not None
            ):
                kill.stats.last_attacker = o.stats  # so Casino gets the kill credit
                kill.stats.last_attacker_frame = ms.State.frame
            Particles.burst(
                kill.x,
                kill.y,
                count=40,
                colour=[CASINO_GOLD, (255, 255, 255)],
                speed=(3, 10),
                life=(20, 40),
                size=(3, 6),
                gravity=0.1,
            )
            o.effects.append(
                FloatText(
                    kill.x, kill.y - 30, "BUSTED", (230, 70, 70), life=70, size=34
                )
            )
        self.delete()

    def delete(self):
        if self.done:
            return
        self.done = True
        for sprite in (self.dim, self.coin, self.mark, self.title, self.sub, self.ring):
            if sprite is not None:
                sprite.delete()
        if gamble.flip is self:
            gamble.flip = None


class CasinoSlam(Move):
    """Down + light: slam down to the floor (if airborne), then a hitbox of random size appears, generally flat and low."""

    def __init__(self, owner):
        super().__init__(owner)
        self.fall_frames = 0
        grounded = owner.coyote_time == COYOTE_TIME
        self.state, self.timer = ("startup", 6) if grounded else ("slam", 0)
        if not grounded:
            owner.x_velocity = 0
        width = sim_rng.randint(50, 170)
        height = int(
            14 + 56 * sim_rng.random() ** 2.5
        )  # squared-ish towards 0, so mostly low and sometimes tall
        ox = sim_rng.randint(-20, 60)
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                width,
                height,
                (ox, 12 - height / 2),
                damage=6,
                kbx=8,
                kby=10,
                angle=65,
                stun=14,
                colour=CASINO_GOLD,
            )
        )

    def update(self, targets):
        o = self.owner
        if self.state == "slam":
            self.fall_frames += 1
            o.y_velocity = 16
            if (
                o.coyote_time == COYOTE_TIME or self.fall_frames > 120
            ):  # landed (or safety timeout)
                self.state, self.timer = "startup", 6
            return

        self.timer -= 1
        if self.state == "startup" and self.timer <= 0:
            self.state, self.timer = "active", 5
            self.hitbox.set_active(True)
        elif self.state == "active" and self.timer <= 0:
            self.state, self.timer = "recovery", 14
            self.hitbox.set_active(False)
        elif self.state == "recovery" and self.timer <= 0:
            self.end()
            return
        self.hitbox.place(o.x, o.y, self.facing)
        self.hitbox.check(targets, self.facing)


class CasinoDash(Move):
    """Up + heavy. A delay while a hitbox forms around Casino, then he dashes the way you are holding when it goes off
    (hold nothing = straight up, any of the 8 directions works, so release up and hold down to dive).
    1 in 10 dashes is a JACKPOT: faster, further, much stronger. The dash leaves a trail of lingering hitboxes behind."""

    DELAY = 14
    TRAIL_LIFE = 12
    RECOVERY = 12

    def __init__(self, owner):
        super().__init__(owner)
        self.frame = 0
        self.state = "delay"
        self.dir = (0, -1)
        self.jackpot = False
        self.speed, self.dash_frames = 15, 12
        self.hit_facing = 1
        self.timer = 0
        self.body = self.add_hitbox(
            Hitbox(
                owner,
                56,
                56,
                (0, 0),
                damage=9,
                kbx=12,
                kby=12,
                angle=45,
                stun=16,
                colour=CASINO_GOLD,
            )
        )
        self.trail = []  # [hitbox, frames left]

    def _aim(self):
        o = self.owner
        dx = (1 if o.held("right") else 0) - (1 if o.held("left") else 0)
        dy = (1 if o.held("down") else 0) - (1 if o.held("up") else 0)
        if dx == 0 and dy == 0:
            return 0.0, -1.0  # no input: straight up
        length = math.hypot(dx, dy)
        return dx / length, dy / length

    def _launch(self):
        o = self.owner
        self.dir = self._aim()
        dx, dy = self.dir
        self.jackpot = sim_rng.randrange(CASINO_JACKPOT_ODDS) == 0
        if self.jackpot:
            self.speed, self.dash_frames = 28, 16
            self.body.damage, self.body.kbx, self.body.kby, self.body.stun = (
                22,
                26,
                26,
                30,
            )
            o.effects.append(
                FloatText(o.x, o.y - 34, "JACKPOT!", CASINO_GOLD, life=70, size=36)
            )
            Particles.burst(
                o.x,
                o.y,
                count=40,
                colour=[CASINO_GOLD, (255, 255, 255)],
                speed=(3, 10),
                life=(15, 35),
                size=(3, 6),
                gravity=0,
                drag=0.95,
            )
        self.hit_facing = 1 if dx >= 0 else -1
        self.body.angle = math.degrees(
            math.atan2(-dy, abs(dx))
        )  # knock them the way he's travelling
        self.state, self.timer = "dash", self.dash_frames
        self.body.set_active(True)
        o.NoGravTimer = 2

    def _drop_trail(self):
        o = self.owner
        power = 2 if self.jackpot else 1
        box = self.add_hitbox(
            Hitbox(
                o,
                44,
                44,
                (0, 0),
                damage=4 * power,
                kbx=5 * power,
                kby=6 * power,
                angle=60,
                stun=10,
                mode="radial",
                colour=CASINO_GOLD,
            )
        )
        box.place(o.x, o.y, 1)
        box.set_active(True)
        self.trail.append([box, self.TRAIL_LIFE])

    def _tick_trail(self, targets):
        for entry in self.trail[:]:
            box, life = entry
            box.check(targets, 1)
            entry[1] -= 1
            if entry[1] <= 0:
                box.delete()
                self.trail.remove(entry)

    def update(self, targets):
        o = self.owner
        self.frame += 1

        if self.state == "delay":
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.body.place(o.x, o.y, 1)
            Particles.burst(
                o.x,
                o.y,
                count=1,
                colour=CASINO_GOLD,
                speed=(1, 2),
                life=(6, 10),
                size=(2, 3),
                gravity=0,
            )
            if self.frame >= self.DELAY:
                self._launch()

        elif self.state == "dash":
            dx, dy = self.dir
            o.x_velocity = dx * self.speed
            o.y_velocity = dy * self.speed
            o.NoGravTimer = 2
            self.body.place(o.x, o.y, 1)
            self.body.check(targets, self.hit_facing)
            if self.cancelled:  # parried mid-dash
                return
            if self.timer % 2 == 0:
                self._drop_trail()
            self.timer -= 1
            if self.timer <= 0:
                self.body.set_active(False)
                o.x_velocity *= 0.3
                o.y_velocity *= 0.3
                o.NoGravTimer = 0
                self.state, self.timer = "recovery", self.RECOVERY

        elif self.state == "recovery":
            self.timer -= 1
            if self.timer <= 0:
                self._tick_trail(targets)
                self.end()
                return

        self._tick_trail(targets)


class CasinoSnowstorm(Move):
    """Casino borrows Mr Claus's snowstorm: five waves of falling snow projectiles."""
    WAVES = 5
    PROJECTILES_PER_WAVE = 8
    INTERVAL = 72
    def __init__(self, owner):
        super().__init__(owner)
        self.age = 0
        self.wave = 0
    def update(self, targets):
        if self.age % self.INTERVAL == 0 and self.wave < self.WAVES:
            top = Stage.camera.y - Screen.height / 2 - 24
            colour = claus_colour(self.owner)
            for _ in range(self.PROJECTILES_PER_WAVE):
                x = Stage.camera.x + sim_rng.randint(-Screen.width // 2 + 16, Screen.width // 2 - 16)
                y = top - sim_rng.randint(0, 150)
                projectiles.append(ClausSnowSpike(self.owner, x, y, colour, sim_rng.randint(8, 12)))
            self.wave += 1
        self.age += 1
        if self.wave >= self.WAVES and self.age >= self.WAVES * self.INTERVAL:
            self.end(recovery=8)


class Casino(Player):
    sprite_name = "Casino"
    preview = "Casino"
    title = "Casino"
    blurb = "Gambler. Everything is a coin flip. Win big or die trying."

    BAR_SPACING = 30

    # Sion's moves hide and show the fighter and scale damage, so Casino answers to the same names when he borrows them
    vanished = False
    _shown = True

    @property
    def visible(self):
        return self._shown and not self.vanished

    @visible.setter
    def visible(self, value):
        self._shown = value

    @property
    def power(
        self,
    ):  # read by Hitbox.hit: multiplies everything he deals (only changes if he borrows Pain Trade)
        return 1 + self.pain * SION_POWER_PER_PAIN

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
        self.coins = 0  # the coin meter (0 - 3)
        self.up_specials = 2
        self.was_grounded = self.coyote_time == COYOTE_TIME
        self.effects = []
        self.hud_tick = 0
        self.tick = 0
        # ---- state the borrowed moves expect to find on their owner ----
        self.special_ammo = Ven.MAX_AMMO
        self.stored_charge = 0
        self.trash = 0
        self.no_trash_timer = 0
        self.deny_timer = 0
        self.up_blasts = Bombhead.MAX_UP_BLASTS
        self.exploded = False
        self.light = Angellica.MAX_LIGHT
        self.surges = Angellica.MAX_SURGES
        self.regain_lock = 0
        self.field = None
        self.lifts = Watcher.MAX_LIFTS
        self.portal_cd = [0, 0]
        self.pain = 0
        self.heal_left = SION_HEAL_BUDGET
        self.rises = SION_MAX_RISES
        self._barrel = None  # Rex's barrel and Watcher's portals only exist once one of their moves has been borrowed
        self._portals = None
        self.slice_charge = 3
        self.slice_up_heavy_used = False
        self.used_up_special = False
        self.used_side_special = False
        self.hits_taken = 0
        self.snow_charge = 0
        self.storm_timer = self.storm_spawn_timer = self.storm_waves_remaining = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.present = None
        self.captive = None
        self.buff_timer = 0
        self.knockback_power = 1.0
        self.claus_dash_cooldown = 0
        self.projectile_dash_count = 0

    # ---------------- borrowing other characters' moves ----------------

    BORROW_FROM = (
        Ven,
        Rend,
        CleaningLady,
        CaptnRex,
        Bombhead,
        Angellica,
        Watcher,
        Sion,
    )

    def __getattr__(self, name):
        # Only called when normal lookup fails. A borrowed move's helpers (Cleaning Lady's spray, Angellica's spend, Sion's hold_still...)
        # (and their constants, like TRASH_MAX) live on the other character's class, so find them there and bind them to Casino. Lookups are by name, and the names
        # that are shared between characters (slash, throw_stone) are only ever called through the move tables, never through here.
        if not name.startswith("__"):
            for cls in self.BORROW_FROM:
                if name in cls.__dict__:
                    attr = cls.__dict__[name]
                    return (
                        attr.__get__(self, type(self))
                        if hasattr(attr, "__get__")
                        else attr
                    )  # methods get bound, constants (TRASH_MAX...) are returned as they are
        raise AttributeError(f"'Casino' object has no attribute '{name}'")

    @property
    def barrel(self):  # Rex's barrel, made the first time a barrel move is borrowed
        if self._barrel is None:
            spots = level.find("b")
            bx, by = spots[0] if spots else (self.x, self.y)
            self._barrel = Barrel(self, bx, by)
        return self._barrel

    @property
    def portals(self):  # the Watcher's portal pair, made the first time one is borrowed
        if self._portals is None:
            self._portals = PortalSet(self)
            portal_sets.append(self._portals)
        return self._portals

    def _stock_up(self):
        """Borrowed moves cost ammo / light / trash / charges for their real owners. Casino pays none of it."""
        self.special_ammo = Ven.MAX_AMMO
        self.up_blasts = Bombhead.MAX_UP_BLASTS
        self.light = Angellica.MAX_LIGHT
        self.surges = Angellica.MAX_SURGES
        self.trash = CleaningLady.TRASH_MAX
        self.lifts = Watcher.MAX_LIFTS
        self.rises = SION_MAX_RISES
        self.portal_cd = [0, 0]
        self.deny_timer = 0
        self.slice_charge = 3
        self.slice_up_heavy_used = False
        self.used_up_special = False
        self.used_side_special = False
        self.hits_taken = 0
        self.snow_charge = 0
        self.storm_timer = self.storm_spawn_timer = self.storm_waves_remaining = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.claus_dash_cooldown = 0
        self.projectile_dash_count = 0

    def _borrowed_moves(self):
        g = self.coyote_time == COYOTE_TIME
        moves = [
            # Ven
            (Ven, "triple_shot", {}),
            (Ven, "rifle_shot", {}),
            (Ven, "blast_bouncer", {}),
            (Ven, "back_blast", {}),
            (Ven, "Punch", {}),
            (Ven, "Volley", {}),
            (Ven, "Breaker", {}),
            (Ven, "ground_slam", {}),
            (Ven, "Blast", {}),
            # Rend
            (Rend, "consume", {}),
            (Rend, "frenzy_dive", {}),
            (Rend, "pierce", {"aerial": not g}),
            (Rend, "grapple", {}),
            (Rend, "stab", {}),
            (Rend, "poke", {}),
            (Rend, "jab", {}),
            (Rend, "pogo", {}),
            (Rend, "slash", {}),
            # Cleaning Lady
            (CleaningLady, "squirt", {}),
            (CleaningLady, "pole_grapple", {}),
            (CleaningLady, "trash_bag", {}),
            (CleaningLady, "lunge", {}),
            (CleaningLady, "sweep_dash", {}),
            (CleaningLady, "pole_up", {}),
            (CleaningLady, "soap", {}),
            (CleaningLady, "stick_down", {}),
            (CleaningLady, "pole_side", {}),
            # Cap'n Rex
            (CaptnRex, "barrel_jump", {}),
            (CaptnRex, "barrel_dash", {}),
            (CaptnRex, "barrel_slam", {}),
            (CaptnRex, "ship", {}),
            (CaptnRex, "lunge_grab", {}),
            (CaptnRex, "cutlass_up", {}),
            (CaptnRex, "tentacles", {}),
            (CaptnRex, "cutlass_down", {}),
            (CaptnRex, "blade_wave", {}),
            # Bombhead (self_destruct is handled by _fuse_blast)
            (Bombhead, "haymaker", {}),
            (Bombhead, "blast_launch", {}),
            (Bombhead, "drop_bomb", {}),
            (Bombhead, "shell", {}),
            (Bombhead, "throw_bomb", {}),
            (Bombhead, "upswing", {}),
            (Bombhead, "slide_kick", {"aerial": not g}),
            (Bombhead, "bomb_dash", {}),
            (Bombhead, "self_destruct", {}),
            # Angellica
            (Angellica, "gravity_zone", {}),
            (Angellica, "ascend", {}),
            (Angellica, "light_pillar", {}),
            (Angellica, "starball", {}),
            (Angellica, "orbs", {}),
            (Angellica, "column", {}),
            (Angellica, "wings", {}),
            (Angellica, "grab_slam", {}),
            # The Watcher
            (Watcher, "portal_one", {}),
            (Watcher, "tentacle_lift", {}),
            (Watcher, "portal_two", {}),
            (Watcher, "tentacle_ball", {}),
            (Watcher, "floor_tentacle", {}),
            (Watcher, "big_swipe", {}),
            (Watcher, "sky_tentacle", {}),
            (Watcher, "tentacle_barrage", {}),
            # Sion
            (Sion, "pain_trade", {}),
            (Sion, "shadow_rise", {}),
            (Sion, "blood_fountain", {}),
            (Sion, "bat_teleport", {}),
            (Sion, "hook_slash", {}),
            (Sion, "upper_slice", {}),
            (Sion, "low_slice", {}),
            (Sion, "slash", {}),
            # Slice
            (Slice, "orbit_dash", {}),
            (Slice, "crosscut", {}),
            (Slice, "slice_up_heavy", {}),
            (Slice, "slice_down_b", {"grounded": g}),
            (Slice, "knife", {}),
            (Slice, "side_slash", {}),
            (Slice, "rising_slash", {}),
            (Slice, "ground_stab", {}),
            (Slice, "dive_slice", {}),
            # Godhunter
            (Godhunter, "up_slash", {}),
            (Godhunter, "side_slash", {}),
            (Godhunter, "spike_burst", {}),
            (Godhunter, "pull_shot", {}),
            (Godhunter, "dive_slash", {}),
            (Godhunter, "heavy_bolt", {}),
            (Godhunter, "teleport_dive", {}),
            (Godhunter, "side_charge", {}),
            (Godhunter, "rising_cross", {}),
            (Godhunter, "aerial_dive", {}),
            # Mr Claus
            (MrClaus, "start_snowstorm", {}),
            (MrClaus, "cannon", {}),
            (MrClaus, "up_light", {}),
            (MrClaus, "side_light", {}),
            (MrClaus, "down_light", {}),
            (MrClaus, "up_heavy", {}),
            (MrClaus, "side_heavy", {}),
            (MrClaus, "down_heavy", {}),
            (MrClaus, "christmas_tree", {}),
            # Casino's own other moves
            (Casino, "coin_throw", {}),
            (Casino, "wide_roll", {}),
            (Casino, "high_roll", {}),
            (Casino, "low_roll", {}),
            (Casino, "wild_punch", {}),
            (Casino, "coin_dash", {}),
        ]
        if (
            self._barrel is not None and self._barrel.held
        ):  # throwing a barrel he isn't holding would do nothing
            moves.append((CaptnRex, "throw_barrel", {}))
        return moves

    def _fuse_blast(self):
        """Bombhead's self destruct, on a short fuse: a huge explosion hurts everyone nearby, and Casino goes up with it."""

        def fire(owner):
            owner.self_destruct()

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=24,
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
        Particles.burst(
            self.x,
            self.y - 14,
            count=12,
            colour=[(120, 120, 120), (255, 150, 40)],
            speed=(1, 3),
            life=(10, 20),
            size=(2, 4),
            gravity=-0.05,
        )

    @staticmethod
    def _plain_costume(move):
        """Other characters' moves swap in their own character's sprites while they play. Casino keeps his own look."""
        if hasattr(move, "sprite_name"):
            move.sprite_name = None
        if hasattr(move, "pose_sprite_name"):
            move.pose_sprite_name = None

    # ---------------- passive: the coin meter ----------------

    def on_hit(self):
        super().on_hit()
        if self._barrel is not None:
            self._barrel.drop()  # knocked out of his hands
        self.clear_orbs()  # (Angellica's) orbs that haven't fired pop when he's hit

    def reset_state(self):
        self.vanished = False
        self.coins = 0
        self.special_ammo = Ven.MAX_AMMO
        self.stored_charge = 0
        self.trash = 0
        self.no_trash_timer = 0
        self.up_blasts = Bombhead.MAX_UP_BLASTS
        self.exploded = False
        self.light = Angellica.MAX_LIGHT
        self.surges = Angellica.MAX_SURGES
        self.regain_lock = 0
        self.lifts = Watcher.MAX_LIFTS
        self.portal_cd = [0, 0]
        self.pain = 0
        self.slice_charge = 3
        self.slice_up_heavy_used = False
        self.used_up_special = False
        self.used_side_special = False
        self.hits_taken = 0
        self.snow_charge = 0
        self.storm_timer = self.storm_spawn_timer = self.storm_waves_remaining = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.claus_dash_cooldown = 0
        self.projectile_dash_count = 0
        self.heal_left = SION_HEAL_BUDGET
        self.rises = SION_MAX_RISES
        self.max_jump_charges = 1  # before super(), which refills jumps up to this
        self.clear_orbs()
        if self.present is not None and self.present in projectiles:
            self.present.delete()
        self.present = None
        if self.captive is not None and isinstance(self.captive.current_attack, ClausSackCapture):
            self.captive.current_attack.release(False)
        self.captive = None
        if self._barrel is not None:
            self._barrel.drop()
        if self._portals is not None:
            self._portals.clear()
        super().reset_state()
        self.up_specials = 2
        self.was_grounded = self.coyote_time == COYOTE_TIME

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        grounded = self.coyote_time == COYOTE_TIME
        if grounded and not was_grounded:
            self.up_specials = 2
            self.slice_up_heavy_used = False
            self.used_up_special = False
            self.used_side_special = False
            self.used_sleigh = False
            self.projectile_dash_count = 0
        if self.claus_dash_cooldown > 0:
            self.claus_dash_cooldown -= 1
        self.was_grounded = grounded

    def should_die(self):
        return (
            self.exploded
        )  # Bombhead's self destruct (the BigFlip uses force_ko instead)

    def update_attack(self, targets):
        super().update_attack(targets)
        self.tick += 1
        if self._barrel is not None:
            self._barrel.update(targets)
        if self._portals is not None and self.tick % 10 == 0:
            self._portals.ambient()
        for effect in self.effects[:]:
            effect.update(targets)
            if effect.done:
                self.effects.remove(effect)

    def cleanup(self):
        for effect in self.effects:
            effect.delete()
        self.effects.clear()
        if self._barrel is not None:
            self._barrel.delete()
            self._barrel = None
        if self._portals is not None:
            self._portals.clear()
            if self._portals in portal_sets:
                portal_sets.remove(self._portals)
            self._portals = None
        if self.present is not None and self.present in projectiles:
            self.present.delete()
        self.present = None
        if self.captive is not None and isinstance(self.captive.current_attack, ClausSackCapture):
            self.captive.current_attack.release(False)
        self.captive = None
        self.vanished = False
        if gamble.flip is not None and gamble.flip.owner is self:
            gamble.flip.delete()

    # ---------------- HUD ----------------

    def make_hud(self, x, y):  # three coins
        self.coin_icons = [
            Box(
                22,
                22,
                CASINO_GOLD,
                x + (i - 1) * self.BAR_SPACING,
                y,
                border=3,
                border_colour=BigFlip.EDGE,
                radius=11,
            )
            for i in range(CASINO_COINS)
        ]
        self.label = Text("COINS", x, y - 17, 16, PLAYER_COLOURS[self.slot], outline=2)
        self.hud_sprites = self.coin_icons + [self.label]

    def update_hud(self):
        self.hud_tick += 1
        full = self.coins >= CASINO_COINS
        for i, icon in enumerate(self.coin_icons):
            if i < self.coins:
                icon.alpha = (
                    255 if not full or (self.hud_tick // 8) % 2 else 160
                )  # pulses when the meter is full
            else:
                icon.alpha = 40
        self.label.text = "FULL!  DOWN + HEAVY" if full else "COINS"

    # ---------------- input ----------------

    def attackChecks(self, targets=()):
        if not self.actionable:
            return

        heavy = self.pressed("heavy")
        light = self.pressed("light")
        if not (heavy or light):
            return

        down = self.held("down")
        side = self.held("left") or self.held("right")
        up = self.held("up")

        if heavy:
            if down:
                self.coin_toss()
            elif up:
                self.coin_dash()
            elif side:
                self.wild_punch()
            else:
                self.wild_card()
        else:
            if down:
                self.low_roll()
            elif up:
                self.high_roll()
            elif side:
                self.wide_roll()
            else:
                # Neutral light: riposte if someone nearby was just parried, otherwise throw a coin
                if not self.try_riposte(targets):
                    self.coin_throw()

    # ---------------- HEAVY ----------------

    def start_snowstorm(self):
        self.start_attack(CasinoSnowstorm(self))

    def coin_toss(
        self,
    ):  # down + heavy: flip a coin for the meter. With a FULL meter: pause the match for the big flip instead
        if self.coins >= CASINO_COINS:
            self.start_attack(BigGamble(self))
        else:
            self.start_attack(CoinFlip(self))

    def wild_card(
        self,
    ):  # neutral + heavy: a random move from any character (Casino's own, apart from this one, included)
        self._stock_up()
        pool = self._borrowed_moves()
        for _ in range(12):  # some moves refuse (no barrel to jump...), so draw again
            cls, name, kwargs = pool[sim_rng.randrange(len(pool))]
            if name == "self_destruct":
                self._fuse_blast()
            else:
                getattr(cls, name)(self, **kwargs)
            if self.current_attack is not None:
                self._plain_costume(self.current_attack)
                return

    def wild_punch(
        self,
    ):  # side + heavy: a heavy sideways punch with a random hesitation AND a random wind-up
        delay = sim_rng.randint(0, 30)
        windup = sim_rng.randint(6, 40)
        self.start_attack(
            Attack(
                self,
                width=70,
                height=46,
                offset=(46, 0),
                startup=delay + windup,
                active=5,
                recovery=24,
                damage=20,
                knockbackx=22,
                knockbacky=7,
                angle=15,
                stun=22,
            )
        )

    def coin_dash(
        self,
    ):  # up + heavy: delayed, aimable dash with a trail (see CasinoDash)
        if self.up_specials <= 0:
            return
        self.up_specials -= 1
        self.start_attack(CasinoDash(self))

    # ---------------- LIGHT ----------------

    def coin_throw(
        self,
    ):  # neutral + light: a coin that knocks forward half the time and backward the other half
        def fire(owner):
            forward = sim_rng.random() < 0.5
            coin = Hitbox(
                owner,
                14,
                14,
                (0, 0),
                damage=4,
                kbx=8,
                kby=5,
                angle=25 if forward else 155,
                stun=10,
                colour=CASINO_GOLD if forward else CASINO_SILVER,
            )  # gold = forward, silver = backward
            Projectile(
                owner.x + 20 * owner.facing,
                owner.y - 2,
                owner.facing,
                speed=15,
                lifetime=32,
                hitbox=coin,
            )

        self.start_attack(
            Attack(
                self,
                1,
                1,
                (0, 0),
                startup=7,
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

    def wide_roll(
        self,
    ):  # side + light: a hit to the side with a random length and height
        w = sim_rng.randint(30, 150)
        h = sim_rng.randint(14, 80)
        self.start_attack(
            Attack(
                self,
                width=w,
                height=h,
                offset=(w / 2 + 8, sim_rng.randint(-10, 10)),
                startup=4,
                active=4,
                recovery=8,
                damage=5,
                knockbackx=10,
                knockbacky=6,
                angle=25,
                stun=10,
            )
        )

    def high_roll(self):  # up + light: the same, but biased to be tall rather than wide
        w = sim_rng.randint(20, 70)
        h = sim_rng.randint(70, 190)
        self.start_attack(
            Attack(
                self,
                width=w,
                height=h,
                offset=(sim_rng.randint(-8, 8), 10 - h / 2),
                startup=4,
                active=4,
                recovery=9,
                damage=5,
                knockbackx=4,
                knockbacky=11,
                angle=80,
                stun=12,
            )
        )

    def low_roll(
        self,
    ):  # down + light: slam to the ground, then a random hitbox close to the floor
        self.start_attack(CasinoSlam(self))


# ==========================================================
# CHARACTER: SLICE - hit-built charge, delayed strikes and directional dashes
# ==========================================================


class SliceBleed:
    """A small damage-over-time effect from Slice's knife. It deliberately bypasses on_dealt_hit,
    so its ticks never build Slice's three-hit meter."""

    DAMAGE = 1
    INTERVAL = 20
    TICKS = 3

    def __init__(self, owner, target):
        self.owner, self.target = owner, target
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
            self.target.health += self.DAMAGE
            # Keep damage / KO credit accurate without invoking the character-hit passive.
            ms.record_hit(self.owner, self.target, self.DAMAGE)
            training_on_hit(self.owner, self.target, self.DAMAGE)

        self.ticks_left -= 1
        if self.ticks_left <= 0:
            self.delete()
        else:
            self.timer = self.INTERVAL

    def delete(self):
        self.done = True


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
        self.dash_direction = owner.facing
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 62, 72, (0, -4), damage=7, kbx=8, kby=13, angle=80, stun=15)
        )
        self.dash_hitbox = self.add_hitbox(
            Hitbox(owner, 72, 42, (30, 0), damage=8, kbx=13, kby=7, angle=20, stun=14)
        )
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
                self.state, self.timer = "dash", 9

        elif self.state == "dash":
            o.x_velocity = 18 * self.dash_direction
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.dash_hitbox.place(o.x, o.y, self.dash_direction)
            self.dash_hitbox.check(targets, self.dash_direction)
            if self.cancelled:
                return
            self.timer -= 1
            if self.timer <= 0:
                self.dash_hitbox.set_active(False)
                o.x_velocity = 0
                o.y_velocity = 0
                o.NoGravTimer = 0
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
        current_level = globals().get("level")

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
                    if self.marker is not None:
                        self.marker.delete()
                        self.marker = None
                    self.end(recovery=6)
                else:
                    self.state = "missed"
                    o.NoGravTimer = 0
                    if self.marker is not None:
                        self.marker.delete()
                        self.marker = None

        elif self.state == "missed":
            # A miss cannot be repeated until Slice lands.
            if o.coyote_time == COYOTE_TIME:
                self.end(recovery=8)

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
            48, 14, (150, 205, 255), self.x, self.y,
            border=2, border_colour=(235, 245, 255), radius=7, fixed=False
        )
        self.hitbox = Hitbox(
            owner, 54, 100, (0, -48), damage=10, kbx=11, kby=16,
            angle=74, stun=18, colour=(150, 205, 255)
        )
        self.hitbox.set_active(False)

    def update(self, targets):
        if self.done:
            return
        next_x = self.x + self.SPEED * self.facing
        next_floor = floor_below(next_x, self.floor_y + 4, limit=90)
        # A missing floor means the wave reached a ledge. A wall also stops it.
        if next_floor is None or level.is_solid(next_x, next_floor - 24):
            self.delete()
            return
        if abs(next_floor - self.floor_y) > level.tile_size:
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

    CHARGE_MAX = 3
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
        self.was_grounded = self.coyote_time == COYOTE_TIME
        self.slice_up_heavy_used = False
        self.deny_timer = 0
        self.hud_tick = 0
        self.effects = []

    # ---------------- passive: three landed hits charge Down Heavy ----------------

    def on_dealt_hit(self, damage, target):
        self.slice_charge = min(self.CHARGE_MAX, self.slice_charge + 1)

    def handle_movement(self, currentLevel):
        if self.deny_timer > 0:
            self.deny_timer -= 1
        super().handle_movement(currentLevel)

        grounded = self.coyote_time == COYOTE_TIME
        if grounded != self.was_grounded:
            self.slice_charge = 0
        if grounded:
            self.slice_up_heavy_used = False
        self.was_grounded = grounded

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
        super().reset_state()
        self.was_grounded = self.coyote_time == COYOTE_TIME

    def cleanup(self):
        self.clear_effects()

    # ---------------- HUD ----------------

    def make_hud(self, x, y):
        colour = PLAYER_COLOURS[self.slot]
        self.meter_segments = []
        for i in range(self.CHARGE_MAX):
            segment_x = x - 22 + i * 22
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
        ready = self.slice_charge >= (self.CHARGE_MAX if grounded else 2)
        shape = 0 if grounded else self.BAR_SIZE / 2
        for i, segment in enumerate(self.meter_segments):
            segment.visible = grounded or i < 2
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
                self.crosscut()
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
        self.start_attack(SliceOrbitDash(self))

    def crosscut(self):
        self.start_attack(SliceCrosscut(self))

    def slice_up_heavy(self):
        # Slice gets one Up Heavy before he must touch the ground again.
        if self.slice_up_heavy_used:
            return
        self.slice_up_heavy_used = True
        self.start_attack(SliceUpHeavy(self))

    def slice_down_b(self, grounded):
        required = self.CHARGE_MAX if grounded else 2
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
                    startup=6,
                    active=8,
                    recovery=26,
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
            knife_hit.on_hit = lambda target: owner.effects.append(
                SliceBleed(owner, target)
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
        def slide(owner):
            owner.x_velocity = 13 * owner.facing

        self.start_attack(
            Attack(
                self,
                width=76,
                height=24,
                offset=(30, 14),
                startup=3,
                active=8,
                recovery=13,
                damage=7,
                knockbackx=7,
                knockbacky=22,
                angle=82,
                stun=15,
                on_fire=slide,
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


# ==========================================================
# CHARACTER: GODHUNTER
# ==========================================================


class GodhunterSpike:
    """A thrown spike that can hit while travelling, then erupts upward on landing."""

    def __init__(self, owner, x, y, vx, vy):
        self.owner, self.x, self.y = owner, x, y
        self.vx, self.vy = vx, vy
        self.age = 0
        self.erupting = False
        self.hitbox = Hitbox(
            owner, 24, 24, (0, 0), damage=4, kbx=5, kby=4, angle=18, stun=12
        )
        self.hitbox.set_active(True)
        self.done = False

    def update(self, targets, tilemap):
        if self.done:
            return
        if not self.erupting:
            old_y = self.y
            self.x += self.vx
            self.y += self.vy
            self.vy += 0.48
            self.age += 1
            self.hitbox.place(self.x, self.y, self.owner.facing)
            if self.hitbox.check(targets, self.owner.facing):
                self.delete()
                if self in projectiles:
                    projectiles.remove(self)
                return
            if tilemap.is_solid(self.x, self.y + 8) and self.vy > 0:
                self.y = old_y
                self.erupting = True
                self.age = 0
                # Re-use the projectile hitbox for the upward eruption.
                self.hitbox.zone.width = 18
                self.hitbox.zone.height = 58
                self.hitbox.offset = (0, -29)
                self.hitbox.already_hit.clear()
                self.hitbox.set_active(True)
                Particles.burst(
                    self.x,
                    self.y - 8,
                    count=14,
                    colour=(190, 205, 225),
                    speed=(2, 6),
                    life=(12, 24),
                    size=(2, 5),
                    gravity=0.12,
                    drag=0.94,
                )
        else:
            self.hitbox.place(self.x, self.y, self.owner.facing)
            self.hitbox.check(targets, self.owner.facing)
            self.age += 1
            if self.age >= 10:
                self.delete()
                if self in projectiles:
                    projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()
        self.done = True


class GodhunterTeleportDive(Move):
    """Teleport to the top of the view, steer briefly, then dive. A hit rebounds into a second spike."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "steer", 38
        self.steer_age = 0
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner, 64, 92, (0, 35), damage=10, kbx=10, kby=17, angle=-88, stun=20
            )
        )
        # Keep the player's current horizontal position; move them to the top of the view.
        owner.y = Stage.camera.y - Screen.height / 2 + 48
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 40

    def update(self, targets):
        o = self.owner
        if self.state == "steer":
            o.NoGravTimer = 2
            o.y_velocity = 0
            o.x_velocity = -10 if o.held("left") else 10 if o.held("right") else 0
            self.steer_age += 1
            if self.steer_age > 1 and o.pressed("heavy"):
                self.timer = 0
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "dive", 90
                o.NoGravTimer = 0
                o.x_velocity = 0
                o.y_velocity = 18
                self.hitbox.set_active(True)
        elif self.state == "dive":
            self.hitbox.place(o.x, o.y, 1)
            if self.hitbox.check(targets, 1):
                if self.cancelled:
                    return
                self.hitbox.set_active(False)
                # A successful hit ends the dive. The rebound is the finish, not
                # the start of another downward slam.
                o.y_velocity = -15
                o.NoGravTimer = 0
                self.end(recovery=18)
                return
            else:
                self.timer -= 1
                if o.coyote_time == COYOTE_TIME or self.timer <= 0:
                    self.hitbox.set_active(False)
                    self.end(recovery=12)


class GodhunterSideCharge(Move):
    """Fast horizontal charge. Holding Heavy extends its travel."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 0
        self.distance = 0
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 78, 42, (38, 0), damage=9, kbx=17, kby=6, angle=12, stun=18)
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 0
        owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        if self.timer < 18 or (o.held("heavy") and self.timer < 48):
            o.x_velocity = 19 * self.facing
            o.y_velocity = 0
            o.NoGravTimer = 2
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.distance += 1
            self.timer += 1
        else:
            o.x_velocity = 0
            o.y_velocity = 0
            o.NoGravTimer = 0
            self.hitbox.set_active(False)
            self.end(recovery=10)


class GodhunterDownHeavy(Move):
    """Rise, then make a wide horizontal strike on the way down."""

    def __init__(self, owner):
        super().__init__(owner)
        self.state, self.timer = "windup", 6
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 116, 48, (0, 20), damage=11, kbx=15, kby=8, angle=8, stun=20)
        )
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        if self.state == "windup":
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "rise", 12
                o.y_velocity = -15
                o.NoGravTimer = 2
        elif self.state == "rise":
            o.y_velocity = -15
            o.NoGravTimer = 2
            self.timer -= 1
            if self.timer <= 0:
                self.state, self.timer = "fall", 50
                o.y_velocity = 13
                o.NoGravTimer = 0
                self.hitbox.set_active(True)
        else:
            self.hitbox.place(o.x, o.y, self.facing)
            self.hitbox.check(targets, self.facing)
            if self.cancelled:
                return
            self.timer -= 1
            if o.coyote_time == COYOTE_TIME or self.timer <= 0:
                self.hitbox.set_active(False)
                self.end(recovery=12)


class GodhunterAerialDownHeavy(Move):
    """A downward dash that bounces Godhunter upward when it catches an opponent."""

    def __init__(self, owner):
        super().__init__(owner)
        self.timer = 24
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner, 54, 74, (0, 34), damage=10, kbx=14, kby=13, angle=-42, stun=20
            )
        )
        self.hitbox.set_active(True)
        owner.x_velocity = 0
        owner.y_velocity = 19
        owner.NoGravTimer = 2

    def update(self, targets):
        o = self.owner
        o.y_velocity = 19
        o.NoGravTimer = 2
        self.hitbox.place(o.x, o.y, self.facing)
        if self.hitbox.check(targets, self.facing):
            if self.cancelled:
                return
            o.y_velocity = -17
            o.x_velocity = 0
            o.NoGravTimer = 0
            self.end(recovery=8)
            return
        self.timer -= 1
        if o.coyote_time == COYOTE_TIME or self.timer <= 0:
            self.hitbox.set_active(False)
            o.NoGravTimer = 0
            self.end(recovery=10)


class GodhunterExecuteRiposte(Move):
    """A special riposte that executes opponents above 100% and creates a screen-height column."""

    def __init__(self, owner, victim):
        super().__init__(owner)
        self.timer = 3
        self.victim = victim
        self.execute = victim.health > 100
        self.hitbox = self.add_hitbox(
            Hitbox(owner, 90, 70, (35, 0), damage=35, kbx=3, kby=3, angle=45, stun=30)
        )
        self.hitbox.set_active(True)
        self.hitbox.on_hit = self._on_riposte_hit

    def _on_riposte_hit(self, target):
        if self.execute and target is self.victim:
            target.force_ko = True
            column = Hitbox(
                self.owner,
                72,
                Screen.height * 2,
                (0, 0),
                damage=24,
                kbx=10,
                kby=14,
                angle=90,
                stun=24,
            )
            column.set_active(True)
            column.place(target.x, target.y, 1)
            column.check(
                [p for p in players if p is not self.owner and p is not target], 1
            )
            column.delete()

    def update(self, targets):
        self.timer -= 1
        self.hitbox.place(self.owner.x, self.owner.y, self.facing)
        self.hitbox.check(targets, self.facing)
        if self.cancelled:
            return
        if self.timer <= 0:
            self.end(recovery=35)


class Godhunter(Player):
    title = "Godhunter"
    blurb = "A fragile executioner with a deadly riposte and a broad arsenal of spikes."

    MAX_HITS = 10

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
        self.hits_taken = 0
        self.used_up_special = False
        self.used_side_special = False
        self.hits_left_hud = None

    def make_hud(self, x, y):
        super().make_hud(x, y)
        self.hits_left_hud = Text(
            f"HITS LEFT  {self.MAX_HITS}", x, y - 18, 20, "white", outline=2
        )
        self.hud_sprites.append(self.hits_left_hud)

    def update_hud(self):
        if self.hits_left_hud is not None:
            remaining = max(0, self.MAX_HITS - self.hits_taken)
            self.hits_left_hud.text = f"HITS LEFT  {remaining}/{self.MAX_HITS}"

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        landed = self.coyote_time == COYOTE_TIME and not was_grounded
        if landed:
            self.used_up_special = False
            self.used_side_special = False

    def on_hit(self):
        super().on_hit()
        self.hits_taken += 1
        if self.hits_taken >= self.MAX_HITS:
            self.force_ko = True

    def reset_state(self):
        super().reset_state()
        self.hits_taken = 0
        self.used_up_special = False
        self.used_side_special = False

    def should_die(self):
        return self.hits_taken >= self.MAX_HITS

    def try_riposte(self, targets):
        near = [
            t
            for t in targets
            if t.parried_timer > 0
            and abs(t.x - self.x) <= RIPOSTE_RANGE_X
            and abs(t.y - self.y) <= RIPOSTE_RANGE_Y
        ]
        if not near:
            return False
        victim = min(near, key=lambda t: abs(t.x - self.x))
        self.facing = 1 if victim.x >= self.x else -1
        self.start_attack(GodhunterExecuteRiposte(self, victim))
        return True

    def attackChecks(self, targets=()):
        if not self.actionable:
            return
        heavy, light = self.pressed("heavy"), self.pressed("light")
        if not (heavy or light):
            return
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")
        grounded = self.coyote_time == COYOTE_TIME

        if light:
            if down:
                if grounded:
                    self.pull_shot()
                else:
                    self.dive_slash()
            elif up:
                self.up_slash()
            elif side:
                self.side_slash()
            elif not self.try_riposte(targets):
                self.spike_burst()
        else:
            if down:
                if grounded:
                    self.rising_cross()
                else:
                    self.aerial_dive()
            elif up:
                if not self.used_up_special:
                    self.used_up_special = True
                    self.teleport_dive()
            elif side:
                if not self.used_side_special:
                    self.used_side_special = True
                    self.side_charge()
            else:
                self.heavy_bolt()

    # ---------------- LIGHT ----------------

    def up_slash(self):
        self.start_attack(Attack(self, 52, 86, (8, -42), 4, 5, 9, 6, 6, 12, 90, 12))

    def side_slash(self):
        self.start_attack(Attack(self, 68, 38, (34, 0), 3, 4, 8, 5, 13, 6, 20, 10))

    def spike_burst(self):
        def fire(owner):
            for fan in (-32, -16, 0, 16, 32):
                angle = math.radians(fan)
                spike = GodhunterSpike(
                    owner,
                    owner.x + 14 * owner.facing,
                    owner.y - 2,
                    8 * math.cos(angle) * owner.facing,
                    -8 * math.sin(angle) - 2.5,
                )
                projectiles.append(spike)

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 6, 0, 16, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def pull_shot(self):
        def fire(owner):
            hb = Hitbox(owner, 22, 22, (0, 0), damage=4, kbx=4, kby=4, angle=0, stun=14)

            def pull(target):
                dx, dy = owner.x - target.x, owner.y - target.y
                dist = math.hypot(dx, dy) or 1
                target.x_velocity = dx / dist * 12
                target.y_velocity = dy / dist * 12

            hb.on_hit = pull
            Projectile(
                owner.x + 18 * owner.facing,
                owner.y,
                owner.facing,
                speed=13,
                lifetime=55,
                hitbox=hb,
                angle=0,
                gravity=0.02,
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 5, 0, 14, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def dive_slash(self):
        def bounce(owner):
            owner.y_velocity = -13
            owner.NoGravTimer = 0
            for fan in (-24, -8, 8, 24):
                hb = Hitbox(
                    owner, 14, 14, (0, 0), damage=3, kbx=3, kby=7, angle=88, stun=10
                )
                Projectile(
                    owner.x,
                    owner.y + 8,
                    owner.facing,
                    speed=5,
                    lifetime=24,
                    hitbox=hb,
                    angle=fan,
                    gravity=0.16,
                )

        self.start_attack(
            Attack(
                self, 58, 48, (0, 28), 3, 8, 10, 6, 7, 12, 15, 12, on_connect=bounce
            )
        )

    # ---------------- HEAVY ----------------

    def heavy_bolt(self):
        def fire(owner):
            hb = Hitbox(
                owner, 30, 30, (0, 0), damage=14, kbx=14, kby=10, angle=14, stun=26
            )
            Projectile(
                owner.x + 20 * owner.facing,
                owner.y,
                owner.facing,
                speed=20,
                lifetime=65,
                hitbox=hb,
                angle=0,
                gravity=0.55,
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 10, 0, 20, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def teleport_dive(self):
        self.start_attack(GodhunterTeleportDive(self))

    def side_charge(self):
        self.start_attack(GodhunterSideCharge(self))

    def rising_cross(self):
        self.start_attack(GodhunterDownHeavy(self))

    def aerial_dive(self):
        self.start_attack(GodhunterAerialDownHeavy(self))


# ==========================================================
# CHARACTER: MR CLAUS
# ==========================================================


def claus_colour(owner):
    return PLAYER_COLOURS[owner.slot] if owner.slot is not None else (210, 230, 255)


class ClausSnowSpike:
    """A snow projectile that falls vertically from a random point above the stage."""

    def __init__(self, owner, x, y, colour, speed):
        self.owner, self.colour = owner, colour
        self.x, self.y = x, y
        self.speed = speed
        self.timer = 120
        self.hitbox = Hitbox(
            owner,
            22,
            34,
            (0, 0),
            damage=3,
            kbx=4,
            kby=9,
            angle=-90,
            stun=11,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.projectile = self

    def update(self, targets, tilemap):
        self.y += self.speed
        self.hitbox.place(self.x, self.y, 1)
        if self.hitbox.check(targets, 1):
            Particles.burst(
                self.x,
                self.y,
                count=5,
                colour=self.colour,
                speed=(1, 4),
                life=(8, 15),
                size=(2, 4),
                gravity=0.1,
            )
            self.delete()
            return
        self.timer -= 1
        if self.timer <= 0 or self.y > Stage.camera.y + Screen.height / 2 + 50:
            self.delete()

    def reflect(self, parrier):
        self.owner = parrier
        self.hitbox.owner = parrier

    def delete(self):
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)


class ClausSleighDrop:
    """A falling sleigh that bursts into a radial volley of snowballs."""

    def __init__(self, owner, x, colour):
        self.owner, self.x, self.colour = owner, x, colour
        self.y = Stage.camera.y - Screen.height / 2 - 30
        self.vy = 10
        self.hitbox = Hitbox(
            owner,
            34,
            24,
            (0, 0),
            damage=4,
            kbx=5,
            kby=8,
            angle=-75,
            stun=12,
            colour=colour,
        )
        self.hitbox.set_active(True)

    def explode(self, targets):
        x, y = self.x, self.y
        self.hitbox.delete()
        if self in projectiles:
            projectiles.remove(self)
        Particles.burst(
            x,
            y,
            count=28,
            colour=self.colour,
            speed=(3, 10),
            life=(12, 28),
            size=(2, 5),
            gravity=0.12,
            drag=0.94,
        )
        for degrees in range(0, 360, 36):
            a = math.radians(degrees)
            vx, vy = math.cos(a), math.sin(a)
            facing = 1 if vx >= 0 else -1
            angle = (
                math.degrees(math.atan2(-vy, abs(vx)))
                if abs(vx) > 0.001
                else (90 if vy < 0 else -90)
            )
            hb = Hitbox(
                self.owner,
                17,
                17,
                (0, 0),
                damage=2,
                kbx=4,
                kby=5,
                angle=angle,
                stun=9,
                colour=self.colour,
            )
            Projectile(
                x, y, facing, speed=8, lifetime=38, hitbox=hb, angle=angle, gravity=0.12
            )

    def update(self, targets, tilemap):
        self.y += self.vy
        self.vy += 0.32
        self.hitbox.place(self.x, self.y, 1)
        if self.hitbox.check(targets, 1) or tilemap.is_solid(self.x, self.y + 12):
            self.explode(targets)
        elif self.y > Stage.camera.y + Screen.height:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausGasCloud:
    """A lingering, weak damaging cloud from an enemy-opened present."""

    def __init__(self, owner, x, y, colour):
        self.owner = owner
        self.timer = 105
        self.hitbox = Hitbox(
            owner,
            100,
            66,
            (0, 0),
            damage=3,
            kbx=4,
            kby=5,
            angle=45,
            stun=10,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.zone.x, self.hitbox.zone.y = x, y

    def update(self, targets, tilemap):
        self.hitbox.check(targets, 1)
        self.timer -= 1
        if self.timer <= 0:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausPresent:
    """A present arms after three seconds and opens when a fighter walks over it."""

    def __init__(self, owner, x, y, colour):
        self.owner, self.x, self.y, self.colour = owner, x, y, colour
        self.timer = 180
        self.ready = False
        self.hitbox = Hitbox(
            owner,
            30,
            24,
            (0, 0),
            damage=0,
            kbx=0,
            kby=0,
            angle=0,
            stun=0,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.hitbox.place(x, y, 1)

    def open(self, opener, targets):
        x, y = self.x, self.y
        self.delete()
        if self in projectiles:
            projectiles.remove(self)

        if opener is self.owner:
            reward = sim_rng.randrange(3)
            self.owner.buff_timer = 480
            if reward == 0:
                self.owner.health = max(0, self.owner.health - 24)
                ui.feed.add("Mr Claus found a healing present!", self.colour)
            elif reward == 1:
                self.owner.power, self.owner.knockback_power = 1.25, 1.0
                ui.feed.add("Mr Claus found a damage present!", self.colour)
            else:
                self.owner.power, self.owner.knockback_power = 1.0, 1.3
                ui.feed.add("Mr Claus found a knockback present!", self.colour)
            return

        trap = sim_rng.randrange(3)
        if trap == 0:
            blast = Hitbox(
                self.owner,
                112,
                92,
                (0, 0),
                damage=9,
                kbx=10,
                kby=11,
                angle=45,
                stun=17,
                mode="radial",
                colour=self.colour,
            )
            blast.set_active(True)
            blast.place(x, y, 1)
            blast.check(targets, 1)
            blast.delete()
            Particles.burst(
                x,
                y,
                count=32,
                colour=self.colour,
                speed=(3, 11),
                life=(12, 26),
                size=(2, 5),
                gravity=0.12,
            )
        elif trap == 1:
            projectiles.append(ClausGasCloud(self.owner, x, y, self.colour))
            Particles.burst(
                x,
                y,
                count=20,
                colour=self.colour,
                speed=(1, 5),
                life=(20, 40),
                size=(3, 7),
                gravity=-0.02,
            )
        else:
            hb = Hitbox(
                self.owner,
                34,
                34,
                (0, 0),
                damage=12,
                kbx=12,
                kby=16,
                angle=90,
                stun=22,
                colour=self.colour,
            )
            Projectile(x, y, 1, speed=17, lifetime=55, hitbox=hb, angle=90, gravity=0.1)
            Particles.burst(
                x,
                y,
                count=14,
                colour=self.colour,
                speed=(2, 7),
                life=(10, 20),
                size=(2, 4),
                gravity=0.1,
            )

    def update(self, targets, tilemap):
        if not self.ready:
            self.timer -= 1
            if self.timer <= 0:
                self.ready = True
                Particles.burst(
                    self.x,
                    self.y,
                    count=12,
                    colour=self.colour,
                    speed=(1, 4),
                    life=(12, 22),
                    size=(2, 4),
                    gravity=0.1,
                )
        if not self.ready:
            return
        self.hitbox.place(self.x, self.y, 1)
        rect = self.hitbox.zone._rect()
        if self.owner in players and self.owner._hitbox_rect().colliderect(rect):
            self.open(self.owner, targets)
            return
        for target in targets:
            if target._hitbox_rect().colliderect(rect):
                self.open(target, targets)
                return

    def delete(self):
        self.hitbox.delete()
        if getattr(self.owner, "present", None) is self:
            self.owner.present = None


class ClausChristmasTree:
    """Grows from the nearest floor point, even if summoned in mid-air."""

    def __init__(self, owner, x, floor_y, colour):
        self.owner, self.x, self.floor_y = owner, x, floor_y
        self.facing, self.colour = owner.facing, colour
        self.timer, self.height = 48, 8
        self.hitbox = Hitbox(
            owner,
            52,
            8,
            (0, 0),
            damage=7,
            kbx=7,
            kby=13,
            angle=90,
            stun=16,
            colour=colour,
        )
        self.hitbox.set_active(True)
        self.place()

    def place(self):
        self.hitbox.zone.width = 52
        self.hitbox.zone.height = self.height
        self.hitbox.zone.x = self.x
        self.hitbox.zone.y = self.floor_y - self.height / 2

    def update(self, targets, tilemap):
        self.height = min(160, self.height + 4)
        self.place()
        self.hitbox.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.delete()
            if self in projectiles:
                projectiles.remove(self)

    def delete(self):
        self.hitbox.delete()


class ClausHatCombo(Move):
    """Three quick hat swings: forward, overhead, then across the opposite side."""

    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 15
        self.swings = [
            self.add_hitbox(
                Hitbox(
                    owner,
                    58,
                    34,
                    (34, 2),
                    damage=4,
                    kbx=7,
                    kby=5,
                    angle=22,
                    stun=10,
                    colour=colour,
                )
            ),
            self.add_hitbox(
                Hitbox(
                    owner,
                    46,
                    58,
                    (0, -32),
                    damage=4,
                    kbx=5,
                    kby=8,
                    angle=90,
                    stun=10,
                    colour=colour,
                )
            ),
            self.add_hitbox(
                Hitbox(
                    owner,
                    58,
                    34,
                    (-34, 2),
                    damage=4,
                    kbx=7,
                    kby=5,
                    angle=158,
                    stun=10,
                    colour=colour,
                )
            ),
        ]
        for hb in self.swings:
            hb.set_active(False)

    def update(self, targets):
        o = self.owner
        phase = 0 if self.timer > 10 else 1 if self.timer > 5 else 2
        active = self.timer not in (11, 10, 6, 5)
        for i, hb in enumerate(self.swings):
            hb.place(o.x, o.y, self.facing)
            hb.set_active(active and i == phase)
            if active and i == phase:
                hb.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.end(recovery=8)


class ClausSleighProjectile:
    """A launched sleigh that flies forward and can hit an opponent once."""

    def __init__(self, owner, x, y, direction, colour):
        self.owner = owner
        self.x, self.y = x, y
        self.vx = 18 * direction
        self.vy = -3
        self.life = 48
        self.done = False
        self.box = Box(
            68, 26, (135, 95, 55), x, y,
            border=3, border_colour=colour, radius=7, fixed=False
        )
        self.hitbox = Hitbox(
            owner, 72, 34, (0, 0), damage=9, kbx=15, kby=8,
            angle=18, stun=18, colour=colour
        )
        self.hitbox.projectile = self
        self.hitbox.set_active(True)
        projectiles.append(self)

    def update(self, targets, tilemap):
        if self.done:
            return
        self.x += self.vx
        self.y += self.vy
        self.vy = min(self.vy + 0.12, 5)
        self.life -= 1
        self.box.go_to(self.x, self.y)
        direction = 1 if self.vx >= 0 else -1
        self.hitbox.place(self.x, self.y, direction)
        hit = self.hitbox.check(targets, direction)
        blocked = tilemap.is_solid(self.x + 34 * direction, self.y)
        if hit or blocked or self.life <= 0:
            self.delete()

    def reflect(self, parrier):
        self.owner = parrier
        self.hitbox.owner = parrier
        self.hitbox.already_hit = {parrier}
        self.vx = -self.vx

    def delete(self):
        if self.done:
            return
        self.done = True
        self.hitbox.delete()
        self.box.delete()
        if self in projectiles:
            projectiles.remove(self)


class ClausProjectileDash(Move):
    """Dash to the nearest enemy projectile, consuming it and leaving a short damaging trail."""
    SPEED = 18
    TRAIL_FRAMES = 9
    def __init__(self, owner):
        super().__init__(owner)
        self.chain_counted = False
        self.reached_target = False
        candidates = [p for p in projectiles
            if getattr(p, "owner", None) is not owner
            and hasattr(p, "x") and hasattr(p, "y")
            and not getattr(p, "done", False)]
        if not candidates:
            self.end()
            return
        self.target_projectile = min(candidates, key=lambda p: (p.x-owner.x)**2 + (p.y-owner.y)**2)
        self.destination = (self.target_projectile.x, self.target_projectile.y)
        dx, dy = self.destination[0]-owner.x, self.destination[1]-owner.y
        distance = math.hypot(dx, dy) or 1
        self.direction = (dx/distance, dy/distance)
        self.angle = math.degrees(math.atan2(-self.direction[1], self.direction[0]))
        owner.claus_dash_cooldown = 12
        owner.projectile_dash_count += 1
        self.chain_counted = True
        self.reached_target = False
        self.knockback = 7 + owner.projectile_dash_count * 2
        self.trail = []
        self.shared_hits = set()
        self.state, self.timer = "dash", 24
        owner.NoGravTimer = 2
    def _consume_target(self):
        p = self.target_projectile
        if p is None:
            return
        self.reached_target = True
        self.chain_counted = False
        if hasattr(p, "delete"):
            p.delete()
        else:
            hb = getattr(p, "hitbox", None)
            if hb is not None:
                hb.delete()
            if p in projectiles:
                projectiles.remove(p)
        if p in projectiles:
            projectiles.remove(p)
        self.target_projectile = None
    def _undo_chain(self):
        if self.chain_counted and not self.reached_target:
            self.owner.projectile_dash_count = max(0, self.owner.projectile_dash_count - 1)
            self.chain_counted = False

    def update(self, targets):
        o = self.owner
        if self.finished:
            return
        if self.state == "dash":
            dx, dy = self.direction
            old_x, old_y = o.x, o.y
            o.x += dx * self.SPEED
            o.y += dy * self.SPEED
            o.x_velocity = o.y_velocity = 0
            o.NoGravTimer = 2
            if level.touching(o):
                o.x, o.y = old_x, old_y
                self._undo_chain()
                self.target_projectile = None
                self.state, self.timer = "trail", self.TRAIL_FRAMES
            else:
                hb = self.add_hitbox(Hitbox(o, 58, 34, (0, 0), damage=5,
                    kbx=self.knockback, kby=self.knockback, angle=self.angle,
                    stun=13, colour=claus_colour(o)))
                hb.already_hit = self.shared_hits
                hb.set_active(True)
                hb.place(o.x, o.y, 1)
                hb.check(targets, 1)
                self.trail.append([hb, 0])
                self.timer -= 1
                tx, ty = self.destination
                if math.hypot(tx-o.x, ty-o.y) <= self.SPEED:
                    o.go_to(tx, ty)
                    self._consume_target()
                    self.state, self.timer = "trail", self.TRAIL_FRAMES
                elif self.timer <= 0:
                    self._undo_chain()
                    self.target_projectile = None
                    self.state, self.timer = "trail", self.TRAIL_FRAMES
        elif self.state == "trail":
            for entry in self.trail[:]:
                hb, age = entry
                hb.check(targets, 1)
                entry[1] += 1
                if entry[1] >= self.TRAIL_FRAMES:
                    hb.set_active(False)
                    self.trail.remove(entry)
            self.timer -= 1
            if self.timer <= 0:
                o.NoGravTimer = 0
                self.end(recovery=5)
    def cancel(self):
        self._undo_chain()
        self.owner.NoGravTimer = 0
        super().cancel()


class ClausSleighRide(Move):
    """Short steerable flight in the sleigh. Recharges when Claus lands."""

    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 115
        owner.projectile_dash_count = 0
        self.visual = Zone(owner.x, owner.y, 72, 30, colour)
        self.visual.visible = True
        owner.x_velocity = owner.y_velocity = 0
        owner.NoGravTimer = 3

    def update(self, targets):
        o = self.owner
        if o.pressed("jump"):
            direction = -1 if o.held("left") else 1 if o.held("right") else self.facing
            ClausSleighProjectile(
                o, o.x + 24 * direction, o.y + 4, direction, claus_colour(o)
            )
            o.x_velocity = 2 * direction
            o.y_velocity = -4
            o.NoGravTimer = 0
            self.end(recovery=10)
            return

        # A captive can be thrown out of the sleigh; doing so ends the ride immediately.
        if o.captive is not None and o.pressed("heavy") and (
            o.held("left") or o.held("right")
        ):
            o.throw_captive()
            o.NoGravTimer = 12
            self.end(recovery=12)
            return

        old_x, old_y = o.x, o.y
        dx = int(o.held("right")) - int(o.held("left"))
        dy = int(o.held("down")) - int(o.held("up"))
        o.x += dx * 7
        o.y += dy * 7
        o.x_velocity = o.y_velocity = 0
        o.NoGravTimer = 3
        if level.touching(o):
            o.x, o.y = old_x, old_y
        self.visual.x, self.visual.y = o.x, o.y
        self.timer -= 1
        if self.timer <= 0:
            o.NoGravTimer = 0
            self.end(recovery=12)

    def cancel(self):
        self.visual.delete()
        super().cancel()


class ClausSackCapture(Move):
    """Carries an opponent in the sack until Claus throws them or the timer expires."""

    def __init__(self, carrier, victim):
        super().__init__(victim)
        self.carrier = carrier
        self.timer = 105

    def update(self, targets):
        victim = self.owner
        if self.carrier not in players or victim not in players:
            self.release(False)
            return
        victim.x = self.carrier.x + 20 * self.carrier.facing
        victim.y = self.carrier.y - 6
        victim.x_velocity = victim.y_velocity = 0
        victim.NoGravTimer = 2
        self.timer -= 1
        if self.timer <= 0:
            self.release(True)

    def release(self, thrown=False):
        if self.finished:
            return
        victim, carrier = self.owner, self.carrier
        self.finished = True
        self.cancelled = True
        if victim.current_attack is self:
            victim.current_attack = None
        victim.actionableTimer = 0
        victim.actionable = True
        victim.NoGravTimer = 8 if thrown else 0
        victim.x_velocity = 13 * carrier.facing if thrown else 0
        victim.y_velocity = -4 if thrown else 0
        if getattr(carrier, "captive", None) is victim:
            carrier.captive = None

    def cancel(self):
        self.release(False)


class ClausSackGrab(Move):
    def __init__(self, owner, colour):
        super().__init__(owner)
        self.timer = 8
        self.hitbox = self.add_hitbox(
            Hitbox(
                owner,
                34,
                42,
                (28, 0),
                damage=2,
                kbx=2,
                kby=2,
                angle=15,
                stun=8,
                colour=colour,
            )
        )
        self.hitbox.set_active(True)
        self.hitbox.on_hit = self.capture

    def capture(self, target):
        if self.owner.captive is not None:
            return
        target.start_attack(ClausSackCapture(self.owner, target))
        self.owner.captive = target
        Particles.burst(
            target.x,
            target.y,
            count=12,
            colour=claus_colour(self.owner),
            speed=(2, 6),
            life=(12, 24),
            size=(2, 5),
            gravity=0.1,
        )

    def update(self, targets):
        self.hitbox.place(self.owner.x, self.owner.y, self.facing)
        self.hitbox.check(targets, self.facing)
        self.timer -= 1
        if self.timer <= 0:
            self.end(recovery=12)


class MrClaus(Player):
    title = "Mr Claus"
    blurb = "A festive fighter who builds snowstorms and uses presents and a sleigh."

    SNOW_CHARGE_MAX = 10
    STORM_DURATION = 360
    STORM_WAVES = 5
    SNOW_PROJECTILES_PER_WAVE = 8
    STORM_INTERVAL = STORM_DURATION // STORM_WAVES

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
        self.snow_charge = 0
        self.storm_timer = self.storm_spawn_timer = 0
        self.storm_waves_remaining = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.claus_dash_cooldown = 0
        self.projectile_dash_count = 0
        self.used_sleigh = False
        self.present = None
        self.captive = None
        self.buff_timer = 0
        self.power = self.knockback_power = 1.0
        self.snow_hud = []

    def make_hud(self, x, y):
        colour = claus_colour(self)
        self.snow_hud = [
            Box(
                12,
                20,
                colour,
                x - 30 + i * 15,
                y,
                border=2,
                border_colour="black",
                radius=3,
            )
            for i in range(5)
        ]
        self.hud_sprites = self.snow_hud

    def update_hud(self):
        filled = min(5, int(self.snow_charge / self.SNOW_CHARGE_MAX * 5 + 0.999))
        for i, box in enumerate(self.snow_hud):
            box.alpha = 255 if i < filled else 45

    def on_dealt_hit(self, damage, target):
        # One landed hit adds one charge, regardless of its damage.
        self.snow_charge = min(self.SNOW_CHARGE_MAX, self.snow_charge + 1)
        if self.snow_charge >= self.SNOW_CHARGE_MAX and self.storm_timer <= 0:
            self.snow_charge = 0
            self.storm_timer = self.STORM_DURATION
            self.storm_spawn_timer = 1
            self.storm_waves_remaining = self.STORM_WAVES
            Particles.burst(
                self.x,
                self.y,
                count=36,
                colour=claus_colour(self),
                speed=(2, 8),
                life=(20, 42),
                size=(2, 5),
                gravity=-0.03,
                drag=0.97,
            )
            ui.feed.add("A snowstorm is rolling in!", claus_colour(self))

    def handle_movement(self, currentLevel):
        was_grounded = self.coyote_time == COYOTE_TIME
        super().handle_movement(currentLevel)
        if self.coyote_time == COYOTE_TIME and not was_grounded:
            self.used_sleigh = False
            self.projectile_dash_count = 0

        if self.claus_dash_cooldown > 0:
            self.claus_dash_cooldown -= 1
        if self.cannon_timer > 0:
            self.cannon_timer -= 1
        if self.cannon_cooldown > 0:
            self.cannon_cooldown -= 1
        if self.buff_timer > 0:
            self.buff_timer -= 1
            if self.buff_timer == 0:
                self.power = self.knockback_power = 1.0

        if self.storm_timer > 0:
            self.storm_timer -= 1
            self.storm_spawn_timer -= 1
            targets = others(self)
            if self.storm_spawn_timer <= 0 and self.storm_waves_remaining > 0:
                top = Stage.camera.y - Screen.height / 2 - 24
                for _ in range(self.SNOW_PROJECTILES_PER_WAVE):
                    x = Stage.camera.x + sim_rng.randint(
                        -Screen.width // 2 + 16, Screen.width // 2 - 16
                    )
                    y = top - sim_rng.randint(0, 150)
                    speed = sim_rng.randint(8, 12)
                    projectiles.append(
                        ClausSnowSpike(self, x, y, claus_colour(self), speed)
                    )
                self.storm_waves_remaining -= 1
                self.storm_spawn_timer = self.STORM_INTERVAL
                Particles.burst(
                    Stage.camera.x,
                    Stage.camera.y - Screen.height / 2 + 8,
                    count=12,
                    colour=claus_colour(self),
                    speed=(1, 3),
                    life=(12, 24),
                    size=(2, 4),
                    gravity=0.08,
                )
            if self.storm_timer == 0:
                Particles.burst(
                    self.x,
                    self.y,
                    count=18,
                    colour=claus_colour(self),
                    speed=(2, 6),
                    life=(12, 26),
                    size=(2, 4),
                    gravity=0.1,
                )

    def stop_storm(self):
        self.storm_timer = self.storm_spawn_timer = 0
        self.storm_waves_remaining = 0
        for proj in projectiles[:]:
            if isinstance(proj, ClausSnowSpike) and proj.owner is self:
                proj.delete()
                projectiles.remove(proj)

    def stop_sleigh_projectiles(self):
        for proj in projectiles[:]:
            if isinstance(proj, ClausSleighProjectile) and proj.owner is self:
                proj.delete()

    def reset_state(self):
        self.stop_storm()
        self.stop_sleigh_projectiles()
        if self.captive is not None and isinstance(
            self.captive.current_attack, ClausSackCapture
        ):
            self.captive.current_attack.release(False)
        if self.present is not None:
            self.present.delete()
            if self.present in projectiles:
                projectiles.remove(self.present)
        self.captive = self.present = None
        super().reset_state()
        self.snow_charge = 0
        self.cannon_shots = self.cannon_timer = self.cannon_cooldown = 0
        self.used_sleigh = False
        self.buff_timer = 0
        self.power = self.knockback_power = 1.0

    def cleanup(self):
        self.stop_storm()
        self.stop_sleigh_projectiles()
        if self.captive is not None and isinstance(
            self.captive.current_attack, ClausSackCapture
        ):
            self.captive.current_attack.release(False)
        if self.present is not None:
            self.present.delete()
            if self.present in projectiles:
                projectiles.remove(self.present)
        self.captive = self.present = None

    def fire_snowball(self, angle=0, speed=11, damage=3, kbx=5, kby=5):
        colour = claus_colour(self)
        hb = Hitbox(
            self,
            18,
            18,
            (0, 0),
            damage=damage,
            kbx=kbx,
            kby=kby,
            angle=angle,
            stun=10,
            colour=colour,
        )
        Projectile(
            self.x + 20 * self.facing,
            self.y,
            self.facing,
            speed=speed,
            lifetime=55,
            hitbox=hb,
            angle=angle,
            gravity=0.08,
        )

    def cannon(self):
        if self.cannon_cooldown > 0 or self.cannon_timer > 0:
            return
        if self.cannon_shots >= 5:
            for angle in (-28, -14, 0, 14, 28):
                self.fire_snowball(angle, speed=12, damage=4, kbx=7, kby=6)
            self.cannon_shots = 0
            self.cannon_cooldown = 150
            Particles.burst(
                self.x + 22 * self.facing,
                self.y,
                count=18,
                colour=claus_colour(self),
                speed=(2, 7),
                life=(10, 22),
                size=(2, 4),
                gravity=0.1,
            )
            return
        self.fire_snowball(speed=11, damage=2, kbx=4, kby=4)
        self.cannon_shots += 1
        self.cannon_timer = 8

    def start_snowstorm(self):
        self.start_attack(CasinoSnowstorm(self))

    def up_light(self):
        self.start_attack(ClausHatCombo(self, claus_colour(self)))

    def side_light(self):
        def fire(owner):
            colour = claus_colour(owner)
            hb = Hitbox(
                owner,
                20,
                20,
                (0, 0),
                damage=3,
                kbx=5,
                kby=5,
                angle=20,
                stun=10,
                colour=colour,
            )
            Projectile(
                owner.x + 22 * owner.facing,
                owner.y - 2,
                owner.facing,
                speed=9,
                lifetime=42,
                hitbox=hb,
                angle=12,
                gravity=0.12,
            )

        self.start_attack(
            Attack(self, 60, 42, (32, 0), 3, 4, 8, 5, 12, 6, 12, 11, on_fire=fire)
        )

    def down_light(self):
        def fire(owner):
            projectiles.append(
                ClausSleighDrop(owner, owner.x + 50 * owner.facing, claus_colour(owner))
            )

        self.start_attack(
            Attack(self, 1, 1, (0, 0), 5, 0, 16, 0, 0, 0, 0, 0, on_fire=fire)
        )

    def up_heavy(self):
        self.used_sleigh = True
        self.start_attack(ClausSleighRide(self, claus_colour(self)))

    def throw_captive(self):
        if self.captive is None:
            return False
        capture = self.captive.current_attack
        if not isinstance(capture, ClausSackCapture):
            self.captive = None
            return False
        capture.release(True)
        if self.coyote_time != COYOTE_TIME:
            self.x_velocity = self.y_velocity = 0
            self.NoGravTimer = 12
            self.actionableTimer = max(self.actionableTimer, 12)
            self.actionable = False
        return True

    def side_heavy(self):
        if self.claus_dash_cooldown > 0:
            return
        move = ClausProjectileDash(self)
        if not move.finished:
            self.start_attack(move)

    def down_heavy(self):
        if self.present is not None and self.present in projectiles:
            return
        self.present = ClausPresent(
            self, self.x + 42 * self.facing, self.y + 20, claus_colour(self)
        )
        projectiles.append(self.present)

    def christmas_tree(self):
        x = self.x + 54 * self.facing
        floor_y = self.y
        for _ in range(100):
            if level.is_solid(x, floor_y + 12):
                break
            floor_y += 8
        projectiles.append(ClausChristmasTree(self, x, floor_y, claus_colour(self)))

    def attackChecks(self, targets=()):
        if not self.actionable:
            return
        light, heavy = self.pressed("light"), self.pressed("heavy")
        down, up = self.held("down"), self.held("up")
        side = self.held("left") or self.held("right")
        neutral = not down and not up and not side

        if heavy:
            if down:
                self.down_heavy()
            elif up:
                if not self.used_sleigh:
                    self.up_heavy()
            elif side:
                self.side_heavy()
            else:
                self.christmas_tree()
            return

        if neutral and self.held("light"):
            self.cannon()
            return
        if not light:
            return
        if down:
            self.down_light()
        elif up:
            self.up_light()
        elif side:
            self.side_light()


# All character list

CHARACTERS = {
    "Ven": Ven,
    "Rend": Rend,
    "Cleaning Lady": CleaningLady,
    "Cap'n Rex": CaptnRex,
    "Bombhead": Bombhead,
    "Angellica": Angellica,
    "The Watcher": Watcher,
    "Sion": Sion,
    "Casino": Casino,
    "Slice": Slice,
    "Godhunter": Godhunter,
    "Mr Claus": MrClaus,
}

Casino.BORROW_FROM = Casino.BORROW_FROM + (Slice, Godhunter, MrClaus)

# ==========================================================
# RESPAWNING + CAMERA
# ==========================================================


def death_effects(player):
    # Added a fix cas particales wouldnt be visible if u died off the bottom
    death_x = min(player.x, Stage.camera.x + Screen.width / 2)
    death_y = min(player.y, Stage.camera.y + Screen.height / 2)

    print(f"Death particles triggered at ({death_x}, {death_y})")

    # Main Purple burst.
    Particles.burst(
        death_x,
        death_y,
        count=70,
        colour=(100, 50, 255),
        speed=(3, 12),
        life=(30, 60),
        size=(3, 7),
        gravity=0.15,
        drag=0.98,
    )

    # Bright Pink sparks.
    Particles.burst(
        death_x,
        death_y,
        count=35,
        colour=(255, 230, 230),
        speed=(4, 10),
        life=(20, 45),
        size=(2, 5),
        gravity=0.1,
        drag=0.98,
    )

    # Smaller Purple particles.
    Particles.burst(
        death_x,
        death_y,
        count=20,
        colour=(255, 0, 255),
        speed=(2, 7),
        life=(25, 50),
        size=(2, 4),
        gravity=0.2,
        drag=0.97,
    )

    Sound.play("Death Booble")
    Sound.play("Death sfx")


def respawn(player):
    death_effects(player)
    # Respawn the player.
    px, py = level.find(player.spawnIcon)[0]
    print(f"Respawn at spawn '{player.spawnIcon}', damage was {player.health}")

    player.reset_state()
    player.go_to(px, py)

    player.health = 0

    if getattr(player, "stats", None) is not None:
        player.stats.invuln = match.rules.shield_frames  # respawn shield
        player.stats.last_attacker = None

    for other in players:  # lets characters react to a death (Bombhead's fuse refills)
        if other is not player:
            other.on_enemy_death(player)


class CameraFocus:
    # Camera in the middle of all players
    def __init__(self):
        self.x = 0
        self.y = 0

    def track(self, players):
        if not players:
            return
        self.x = sum(p.x for p in players) / len(players)
        self.y = sum(p.y for p in players) / len(players)


# ================================================================================================================================#
#                                                           ACTUAL GAME                                                          #
# ================================================================================================================================#
# SETUP
MATCH_BG = (
    Screen.background
)  # the colour fights are played on (the menus use their own)

players = []  # fighters still IN the match (eliminated ones are removed)
hud = {}  # slot -> damage counter, along the bottom of the screen
stock_hud = {}  # slot -> "STOCKS 3" / "SCORE 2" under the damage counter
tags = {}  # slot -> the little "P(whatever)" floating above each player's head
crowns = {}  # slot -> the crown above whoever won the last match
all_stats = []  # every fighter's stats, including eliminated ones
camera_zone = None
focus = None
ui = SimpleNamespace(feed=None, banner=None, clock=None)
match = SimpleNamespace(
    rules=ms.Rules(), sd=False, out_counter=0, finishing=0, winners=[]
)
training = SimpleNamespace(
    active=False,
    dummy=None,
    hud=[],
    behaviour=DUMMY_BEHAVIOURS[0],
    reset_damage=0,
    auto_reset=True,  # (these three are remembered between sessions)
    combo=0,
    combo_damage=0.0,
    last_hit=0.0,
    best=0,
    since_hit=999,
)


def others(player):  # everyone a player's attacks can hit
    return [p for p in players if p is not player]


async def start_match(entries, rules, map_index=0, online=None):
    """entries comes straight from character_select(). online = None for a local match, or {'seed':..., 'names': {slot: name}}"""
    global players, hud, stock_hud, tags, crowns, all_stats, camera_zone, focus
    Screen.background = MATCH_BG
    Particles.clear()
    load_level(map_index + 1, allLevels, allLegends)
    match.rules, match.sd, match.out_counter, match.finishing, match.winners = (
        rules,
        False,
        0,
        0,
        [],
    )
    ms.State.frame = 0
    sim_rng.seed(online["seed"] if online else None)
    names = online["names"] if online else {}

    players, hud, stock_hud, tags, crowns, all_stats = [], {}, {}, {}, {}, []
    for entry in entries:
        slot, device = entry["slot"], entry.get("device")
        if entry.get("dummy"):  # training: the practice partner
            player = Dummy(level, "player", 0, 0, spawnIcon=str(slot + 1), slot=slot)
            training.dummy = player
        else:
            if online:
                controls, pad = None, None  # buttons come from the network instead
            else:
                if device[0] == "profile":
                    controls, pad = settings.keyboard[slot], None
                elif (
                    device[0] == "remote"
                ):  # a phone: its buttons are read through player.remote
                    controls, pad = None, None
                else:
                    controls, pad = None, device[1]
            player = CHARACTERS[entry["character"]](
                level,
                "player",
                0,
                0,
                spawnIcon=str(slot + 1),
                controls=controls,
                pad=pad,
                pad_controls=settings.pad[slot],
                slot=slot,
            )
        if online:
            player.net = NetInput()
        if (
            (not online)
            and (not entry.get("dummy"))
            and device is not None
            and device[0] == "remote"
        ):
            player.remote = device[1]
            Remote.assign(
                device[1], slot, PLAYER_COLOURS[slot]
            )  # the phone shows which player it is
        player.facing = (
            1 if player.x < level.width / 2 else -1
        )  # everyone starts looking towards the middle
        player.health = rules.start_damage
        player.stats = ms.PlayerStats(
            slot,
            str(entry["character"]),
            PLAYER_COLOURS[slot],
            rules.stocks if rules.is_stock else 0,
        )
        player.stats.invuln = 0
        players.append(player)
        all_stats.append(player.stats)

    for i, player in enumerate(players):
        slot = player.slot
        colour = PLAYER_COLOURS[slot]
        hud_x = Screen.width * (i + 1) / (len(players) + 1)
        hud[slot] = Text("", hud_x, Screen.height - 40, 44, colour, outline=3)
        stock_hud[slot] = Text("", hud_x, Screen.height - 12, 22, colour, outline=2)
        player.make_hud(
            hud_x, Screen.height - 85
        )  # the character's own extra UI, just above the damage counter
        tags[slot] = Text(
            names.get(slot, "DUMMY" if isinstance(player, Dummy) else f"P{slot + 1}"),
            player.x,
            player.y - 28,
            22,
            colour,
            outline=2,
            fixed=False,
        )
        if (
            not online
            and ms.records.crown_slot == slot
            and not isinstance(player, Dummy)
        ):  # last match's winner wears the crown
            crowns[slot] = ms.Crown(player.x, player.y - 56, 30, fixed=False)

    ui.feed, ui.banner, ui.clock = ms.KillFeed(), ms.Banner(), ms.MatchClock()
    focus = CameraFocus()
    focus.track(players)
    camera_zone = level.zone()
    Stage.camera.go_to(focus.x, focus.y)
    Stage.camera.follow(focus, 100)
    Stage.camera.limit_to(camera_zone)
    Remote.set_in_match(
        True
    )  # phones switch from their menu buttons to the fight buttons
    await Screen.update()  # one frame to let the button that started the match pass, otherwise it would also pause / jump


def end_match():
    """Throws the whole fight away so the menus (and the next fight) start clean."""
    Remote.set_in_match(False)
    Remote.clear_assignments()
    global level, players, hud, stock_hud, tags, crowns, camera_zone
    if gamble.flip is not None:  # a big flip was still on screen when the match ended
        gamble.flip.delete()
    for player in players:
        player.cancel_attack()
        player.cleanup()
        player.delete_hud()
        player.delete()
    for proj in projectiles[:]:
        proj.hitbox.delete()
    projectiles.clear()
    for sprite in (
        list(hud.values())
        + list(stock_hud.values())
        + list(tags.values())
        + list(crowns.values())
    ):
        sprite.delete()
    for helper in (ui.feed, ui.banner, ui.clock):
        if helper is not None:
            helper.delete()
    ui.feed = ui.banner = ui.clock = None
    for sprite in training.hud:
        sprite.delete()
    training.hud, training.active, training.dummy = [], False, None
    players, hud, stock_hud, tags, crowns = [], {}, {}, {}, {}
    Stage.camera.reset()
    camera_zone.delete()
    level.delete()
    del level  # so load_level knows there is no old level to delete next time
    Particles.clear()
    Screen.fps = 60


def pause_requested():
    if Keyboard.pressed("escape") or Remote.pause_pressed():
        return True
    return any(p.pad is not None and Gamepad.pressed(p.pad, "start") for p in players)


# ---------------- lives / knockouts ----------------


def stock_rules():
    """Stocks matter in Stock mode, and in Sudden Death (which is always one life each)."""
    return match.rules.is_stock or match.sd


def eliminate(player):
    """Out of lives: the fighter leaves the match (their stats stay for the results screen)."""
    player.stats.final_health = player.health
    player.stats.out_order = match.out_counter
    death_effects(player)
    player.cancel_attack()
    player.cleanup()
    player.delete_hud()
    player.delete()
    players.remove(player)
    for other in players:
        other.on_enemy_death(player)
    slot = player.slot
    hud[slot].text = f"P{slot + 1}  OUT"
    hud[slot].colour = (120, 120, 120)
    stock_hud[slot].text = ""
    tags[slot].hide()
    if slot in crowns:
        crowns[slot].hide()


def begin_sudden_death(contenders):
    match.sd = True
    for p in contenders:
        p.stats.stocks = 1
        p.health = 300
        respawn(p)
    ui.banner.show("SUDDEN DEATH!", 150, (255, 70, 70))
    ui.feed.add("SUDDEN DEATH - one life each, 300% damage", (255, 90, 90))


def finish_match(winner_slots):
    match.finishing = 100  # a short slow motion "GAME!" before the results
    match.winners = winner_slots
    Screen.fps = 30
    if len(winner_slots) == 1:
        ui.banner.show("GAME!", 100, ms.GOLD)
    else:
        ui.banner.show("DRAW!", 100, "white")


def process_kos(ko_list):
    if training.active:  # training: no stocks, no stats, no results. Just come back.
        for p in ko_list:
            respawn(p)
            p.health = training.reset_damage if p is training.dummy else 0
        return
    doomed = []
    for p in ko_list:
        # Save the credited attacker before credit_ko clears last_attacker.
        killer_stats = p.stats.last_attacker
        recent_kill = (
            killer_stats is not None
            and killer_stats is not p.stats
            and ms.State.frame - p.stats.last_attacker_frame <= ms.CREDIT_FRAMES
        )
        for message, colour in ms.credit_ko(p.stats, stock_rules(), all_stats):
            ui.feed.add(message, colour)
        if recent_kill:
            killer = next(
                (fighter for fighter in players if fighter.stats is killer_stats), None
            )
            if isinstance(killer, Slice):
                killer.slice_charge = killer.CHARGE_MAX
        if stock_rules() and p.stats.stocks <= 0:
            doomed.append(p)
        else:
            respawn(p)
    if not doomed:
        return
    survivors = [p for p in players if p not in doomed]
    if not survivors:  # everybody went out on the same frame
        if match.rules.sudden_death:
            begin_sudden_death(doomed)
        else:
            for p in doomed:
                eliminate(p)
            finish_match([p.stats.slot for p in doomed])
        return
    for p in doomed:
        eliminate(p)
    match.out_counter += 1
    if len(players) == 1:
        finish_match([players[0].stats.slot])


def check_time_up(frame):
    limit = match.rules.time_limit_frames
    if not limit or match.sd or frame < limit:
        return
    front = ms.leaders(players, stock_rules())
    if len(front) == 1:
        finish_match([front[0].stats.slot])
    elif match.rules.sudden_death:
        for p in [p for p in players if p not in front]:
            eliminate(p)
        match.out_counter += 1
        begin_sudden_death(front)
    else:
        finish_match([p.stats.slot for p in front])


def build_result(frame):
    for p in players:
        p.stats.final_health = p.health
    ordered = ms.rank(all_stats, match.winners, match.rules.is_stock or match.sd)
    return ms.MatchResult(ordered, match.winners, match.rules, frame, match.sd)


# ---------------- the match ----------------


def step_game(frame, fighting):
    """One frame of the actual fight."""
    if (
        gamble.flip is not None
    ):  # Casino's big flip: the whole match is paused while it plays out
        gamble.flip.update()
    else:
        for p in players:
            before = (p.x, p.y)
            p.handle_movement(level)
            portal_transit(
                p, before[0], before[1], lambda x, y, p=p: player_fits(p, x, y)
            )

        for p in players:  # everyone decides their attack first
            p.attackChecks(others(p))
        for (
            p
        ) in players:  # then every move advances, so its fair (looking at you tristan)
            p.update_attack(others(p))

        for proj in projectiles[:]:  # copy, since update() removes finished projectiles
            proj.update([p for p in players if p is not proj.owner], level)

    ko_list = [
        p
        for p in players
        if p.should_die()
        or p.force_ko
        or level.touching(p, "Z")
        or level.touching(p, "Q")
    ]  # TODO: Death Code #ALSO "Q" is used so that the Capt'n barrel isnt killed by the top blastzone
    if match.finishing:  # the match is already decided: just put people back, no stats
        for p in ko_list:
            respawn(p)
    elif ko_list:
        process_kos(ko_list)


def update_ui(frame):
    for p in players:
        s = p.stats
        if s.invuln > 0:  # respawn shield: blink, count down
            s.invuln -= 1
            p.visible = s.invuln == 0 or (s.invuln // 4) % 2 == 0
        else:
            p.visible = True
        hud[p.slot].text = f"P{p.slot + 1}  {int(p.health)}%"
        if stock_rules():
            stock_hud[p.slot].text = f"STOCKS  {s.stocks}"
            stock_hud[p.slot].colour = (
                (255, 70, 70) if s.stocks == 1 else PLAYER_COLOURS[p.slot]
            )
        else:
            stock_hud[p.slot].text = f"SCORE  {s.score}"
        p.update_hud()
        tags[p.slot].go_to(p.x, p.y - 28)
        if p.slot in crowns:
            crowns[p.slot].go_to(p.x, p.y - 58)
    ui.feed.update()
    ui.banner.update()
    ui.clock.update(frame, match.rules.time_limit_frames, match.sd)
    if players:
        focus.track(players)


async def run_match():
    """Plays one match. Returns a MatchResult, or None if the players quit from the pause menu (or closed the window)."""
    frame = 0
    ms.State.frame = 0
    update_ui(0)
    await ms.countdown(lambda: update_ui(0))  # 3 - 2 - 1 - FIGHT!
    try:
        while Screen.running:
            if pause_requested():
                if await pause_menu() == "quit":
                    return None
                await Screen.update()  # same again: the button that closed the pause menu mustn't also jump or attack

            step_game(frame, not match.finishing)
            frame += 1
            ms.State.frame = frame
            if not match.finishing:
                check_time_up(frame)
            update_ui(frame)
            await Screen.update()

            if match.finishing:
                match.finishing -= 1
                if match.finishing == 0:
                    return build_result(frame)
        return None
    finally:
        Screen.fps = 60
        for p in players:
            p.visible = True


# ==========================================================
# ONLINE PLAY
#   Lockstep: every computer runs this whole simulation, and only the BUTTONS cross the internet (see Network.py).
#   For that to work the simulation must do exactly the same thing everywhere, so:
#     - anything random that affects the fight uses sim_rng (seeded the same for everyone), never random_float()
#     - every player reads buttons through player.net (a NetInput) instead of the keyboard
#   A fingerprint of the fight is compared every half second; if two computers ever disagree, the match is stopped.
# ==========================================================


class NetInput:
    """One player's buttons for the current frame, as bit masks (bit i = ACTIONS[i])."""

    def __init__(self):
        self.h = 0  # held
        self.p = 0  # pressed this frame

    def held(self, action):
        return bool(self.h >> ACTIONS.index(action) & 1)

    def pressed(self, action):
        return bool(self.p >> ACTIONS.index(action) & 1)


# Keyboard events can arrive while wait_for_bundle() is waiting for the other players.
# Screen._read_events() normally stores KEYDOWN events for one frame, but the next
# Screen.update() clears that set before sample_local_input() can see it. Keep those
# events separately so short taps are not lost during online play.
_online_pending_pressed = 0
_online_pending_escape = False


def _read_online_wait_events():
    """Read window events while waiting, preserving keyboard presses for the next input frame."""
    global _online_pending_pressed, _online_pending_escape

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            Screen.running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                _online_pending_escape = True

            # Convert this physical key press to the local player's configured action.
            # Ignore key-repeat events: holding a key must not create repeated presses.
            if not getattr(event, "repeat", False):
                for bit, action in enumerate(ACTIONS):
                    key = settings.keyboard[0].get(action)
                    if not key:
                        continue
                    try:
                        key_code = pygame.key.key_code(
                            key.lower().replace(" arrow", "")
                        )
                    except ValueError:
                        continue
                    if event.key == key_code:
                        _online_pending_pressed |= 1 << bit

        Keyboard._handle(event)
        Mouse._handle(event)


def sample_local_input():
    """This computer's buttons right now. Online you always use your Player 1 keyboard layout + your first controller."""
    global _online_pending_pressed

    held = 0
    pressed = _online_pending_pressed
    _online_pending_pressed = 0
    keys, layout = settings.keyboard[0], settings.pad[0]
    pad = 0 if Gamepad.count > 0 else None
    for bit, action in enumerate(ACTIONS):
        key = keys.get(action)
        if key:
            if Keyboard.held(key):
                held |= 1 << bit
            if Keyboard.pressed(key):
                pressed |= 1 << bit
        button = layout.get(action)
        if pad is not None and button is not None:
            if Gamepad.held(pad, button):
                held |= 1 << bit
            if Gamepad.pressed(pad, button):
                pressed |= 1 << bit
    return held, pressed


def state_hash():
    rows = [
        (p.slot, round(p.x, 2), round(p.y, 2), round(p.health, 2), p.stats.stocks)
        for p in players
    ]
    return zlib.crc32(repr(rows).encode())


def forfeit(slot, name):
    """Somebody left the match: they are out, and if only one fighter is left that fighter wins."""
    player = next((p for p in players if p.slot == slot), None)
    if player is None or match.finishing:
        return
    player.stats.stocks = 0
    ui.feed.add(f"{name} left the match", (255, 110, 110))
    eliminate(player)
    match.out_counter += 1
    if len(players) == 1:
        finish_match([players[0].stats.slot])


def wait_for_bundle(client, frame, waiting):
    """Blocks until everybody's buttons for this frame have arrived. Returns None if the connection died / timed out."""
    started = time.time()
    while Screen.running:
        bundle = client.take_bundle(frame)
        if bundle is not None:
            waiting.hide()
            return bundle
        if not client.connected or client.desync_frame is not None:
            return None
        waited = time.time() - started
        if waited > Network.WAIT_TIMEOUT:
            return None
        _read_online_wait_events()  # keep the window alive and preserve key presses for the next input frame
        if waited > 0.3:
            waiting.show()
            Screen._show_frame(False)
        else:
            time.sleep(0.001)
    return None


async def run_online_match(client, delay, names):
    """Plays one online match. Returns (outcome, MatchResult or None). Outcome: done / left / lost / desync / quit."""
    global _online_pending_pressed, _online_pending_escape

    _online_pending_pressed = 0
    _online_pending_escape = False
    frame = 0
    ms.State.frame = 0
    client.clear_match_state()
    for f in range(
        delay
    ):  # nobody can have pressed anything yet: the first frames are neutral
        client.send_input(f, 0, 0)
    update_ui(0)
    await ms.countdown(lambda: update_ui(0))
    waiting = Text(
        "Waiting for other players...", Screen.width / 2, 110, 34, "white", outline=3
    )
    waiting.hide()
    leave_armed = 0
    try:
        while Screen.running:
            held, pressed = sample_local_input()
            client.send_input(frame + delay, held, pressed)

            escape_pressed = Keyboard.pressed("escape") or _online_pending_escape
            _online_pending_escape = False
            if escape_pressed or Gamepad.pressed(
                0, "start"
            ):  # no pausing online, so Esc twice leaves instead
                if leave_armed:
                    client.send({"t": "leave_match"})
                    return "left", None
                leave_armed = 240
                ui.banner.show(
                    "Press ESC again to leave the match", 150, (255, 120, 120)
                )
            if leave_armed:
                leave_armed -= 1

            bundle = wait_for_bundle(client, frame, waiting)
            if bundle is None:
                if client.desync_frame is not None:
                    return "desync", None
                return (
                    "lost" if not client.connected or Screen.running else "quit"
                ), None
            for p in players:
                row = bundle["i"].get(str(p.slot), (0, 0))
                p.net.h, p.net.p = row[0], row[1]
            for slot in bundle.get("left", []):
                forfeit(slot, names.get(slot, f"P{slot + 1}"))

            step_game(frame, not match.finishing)
            frame += 1
            ms.State.frame = frame
            if not match.finishing:
                check_time_up(frame)
            if frame % 30 == 0:
                client.send({"t": "hash", "f": frame, "h": state_hash()})
            update_ui(frame)
            await Screen.update()

            if match.finishing:
                match.finishing -= 1
                if match.finishing == 0:
                    return "done", build_result(frame)
        return "quit", None
    finally:
        Screen.fps = 60
        waiting.delete()
        for p in players:
            p.visible = True


async def play_online_match(client, payload):
    """Called by the online lobby when the host starts a match. Returns True if this player wants a rematch."""
    online_rules = ms.Rules()
    online_rules.load(payload["rules"])
    entries = [
        {"slot": e["slot"], "character": e["character"]} for e in payload["entries"]
    ]
    names = {e["slot"]: e["name"] for e in payload["entries"]}
    map_index = payload["map"] if 0 <= payload["map"] < len(MAPS) else 0
    await start_match(
        entries,
        online_rules,
        map_index,
        online={"seed": payload["seed"], "names": names},
    )
    outcome, result = await run_online_match(client, payload["delay"], names)
    end_match()
    Screen.background = MENU_BG
    if outcome == "done":
        client.send({"t": "match_done"})
        result.map_name = MAPS[map_index]["name"]
        return (
            await ms.results_screen(result, PLAYER_COLOURS) == "rematch"
        )  # (no lifetime wins / crown online: seats aren't people)
    if outcome in ("desync", "lost"):
        client.send({"t": "leave_match"})
        why = (
            "The two games stopped agreeing with each other. Make sure everyone has the same files (and OS)."
            if outcome == "desync"
            else "The connection to the server was lost."
        )
        await Menu(
            "Match ended",
            [Item("OK", result="ok")],
            subtitle=why,
            spacing=68,
            width=420,
            back_result="ok",
        ).run()
    return False


# ==========================================================
# TRAINING MODE
#   Same fight code as a normal match (start_match / step_game), but: nobody loses stocks, there is no clock or results
#   screen, nothing is saved, and a Dummy stands in for the opponent. The combo counter hooks in through training_on_hit().
# ==========================================================

TRAINING_COMBO_GAP = 60  # frames between hits before it counts as a NEW combo
TRAINING_AUTO_RESET = (
    120  # frames without being hit before the dummy's damage goes back to the preset
)
TRAINING_DAMAGES = [0, 25, 50, 100, 150, 200, 300]


def training_on_hit(attacker, target, dealt):
    """Called from Hitbox.hit every time damage lands."""
    if (
        not training.active
        or target is not training.dummy
        or attacker is training.dummy
    ):
        return
    if training.since_hit > TRAINING_COMBO_GAP:
        training.combo, training.combo_damage = 0, 0.0
    training.combo += 1
    training.combo_damage += dealt
    training.last_hit = dealt
    training.since_hit = 0
    training.best = max(training.best, training.combo)


def training_reset():
    """Everyone back to their spawn point, projectiles gone, dummy back to its preset damage."""
    for proj in projectiles[:]:
        proj.hitbox.delete()
        projectiles.remove(proj)
    for p in players:
        px, py = level.find(p.spawnIcon)[0]
        p.reset_state()
        p.go_to(px, py)
        p.facing = 1 if p.x < level.width / 2 else -1
        p.health = training.reset_damage if p is training.dummy else 0
    Particles.clear()
    training.combo, training.combo_damage, training.since_hit = 0, 0.0, 999


def training_reset_requested():
    return Keyboard.pressed("r") or any(
        p.pad is not None and Gamepad.pressed(p.pad, "back") for p in players
    )


async def training_pause_menu():
    """Returns resume / reset / select / map / quit."""
    dim = Box(
        Screen.width,
        Screen.height,
        "black",
        Screen.width / 2,
        Screen.height / 2,
        alpha=170,
    )

    def cycle(options, current, step):
        return (
            options[(options.index(current) + step) % len(options)]
            if current in options
            else options[0]
        )

    def set_behaviour(step):
        training.behaviour = cycle(DUMMY_BEHAVIOURS, training.behaviour, step)
        training.dummy.behaviour = training.behaviour

    def set_damage(step):
        training.reset_damage = cycle(TRAINING_DAMAGES, training.reset_damage, step)
        training.dummy.health = training.reset_damage

    def toggle_auto(step):
        training.auto_reset = not training.auto_reset

    items = [Item("Resume", result="resume"), Item("Reset Positions", result="reset")]
    if training.dummy is not None:
        for label, value, change in (
            ("Dummy Behaviour", lambda: training.behaviour, set_behaviour),
            ("Dummy Damage", lambda: f"{training.reset_damage}%", set_damage),
            (
                "Auto-Reset Damage",
                lambda: "On" if training.auto_reset else "Off",
                toggle_auto,
            ),
        ):
            items.append(
                Item(
                    label,
                    value=value,
                    on_left=lambda c=change: c(-1),
                    on_right=lambda c=change: c(1),
                )
            )
    items += [
        Item("Change Fighter", result="select"),
        Item("Change Map", result="map"),
        Item("Quit to Menu", result="quit"),
    ]
    result = await Menu(
        "Training",
        items,
        hint="Left / Right: change     Esc to resume",
        spacing=56,
        width=620,
        back_result="resume",
    ).run()
    dim.delete()
    return result or "quit"


async def start_training(entries, map_index):
    rules = ms.Rules()
    rules.mode, rules.stocks, rules.minutes, rules.shield, rules.sudden_death = (
        "Stock",
        10,
        0,
        0,
        False,
    )
    entries = list(entries)
    free = next(
        (s for s in range(MAX_PLAYERS) if s not in {e["slot"] for e in entries}), None
    )
    training.active, training.dummy = True, None
    (
        training.combo,
        training.combo_damage,
        training.last_hit,
        training.best,
        training.since_hit,
    ) = 0, 0.0, 0.0, 0, 999
    if free is not None:  # (with four humans there's no seat left for the dummy)
        entries.append({"slot": free, "character": "Dummy", "dummy": True})
    await start_match(entries, rules, map_index)
    training.hud = [Text("", 0, 0, 28, "white", outline=3) for _ in range(4)]
    training.hud.append(
        Text(
            "R / Back: reset     Esc / Start: training menu",
            Screen.width / 2,
            66,
            20,
            (140, 140, 170),
            outline=1,
        )
    )
    if training.dummy is not None:
        training.dummy.behaviour = training.behaviour
        training.dummy.health = training.reset_damage


def training_update_ui(frame):
    update_ui(frame)
    d = training.dummy
    for p in players:
        stock_hud[p.slot].text = d.behaviour.upper() if p is d else ""
    if d is not None:
        hud[d.slot].text = f"DUMMY  {int(d.health)}%"
    ui.clock.text.text = "TRAINING"
    combo_on = training.since_hit <= TRAINING_COMBO_GAP and training.combo > 1
    lines = (
        f"HITS  {training.combo}",
        f"COMBO DAMAGE  {int(training.combo_damage)}",
        f"LAST HIT  {int(training.last_hit)}",
        f"BEST COMBO  {training.best} HITS",
    )
    for i, (t, line) in enumerate(zip(training.hud, lines)):
        t.text = line
        t.colour = ms.GOLD if combo_on and i < 2 else "white"
        t.x, t.y = 18 + t.width / 2, 30 + i * 32


async def run_training():
    """Plays until the player picks something that leaves training. Returns 'select', 'map' or 'quit'."""
    frame = 0
    ms.State.frame = 0
    training_update_ui(0)
    try:
        while Screen.running:
            if pause_requested():
                choice = await training_pause_menu()
                if choice in ("select", "map", "quit"):
                    return choice
                if choice == "reset":
                    training_reset()
                await (
                    Screen.update()
                )  # the button that closed the menu mustn't also jump or attack
            if training_reset_requested():
                training_reset()
            if training.dummy is not None:
                training.dummy.think(others(training.dummy))
            step_game(frame, True)
            frame += 1
            ms.State.frame = frame
            training.since_hit += 1
            if (
                training.auto_reset
                and training.since_hit == TRAINING_AUTO_RESET
                and training.dummy is not None
            ):
                training.dummy.health = training.reset_damage
            training_update_ui(frame)
            await Screen.update()
        return "quit"
    finally:
        Screen.fps = 60
        for p in players:
            p.visible = True


async def training_mode():
    """Fighter -> map -> practice. Returns to the main menu when the player quits."""
    pick = lambda: character_select(
        settings, CHARACTERS, min_players=1, title="Training - Choose Your Fighter"
    )
    entries = await pick()
    step = "map"
    while entries and Screen.running:
        if step == "map":
            picked = await ms.map_select(MAPS, ms.records.map_choice)
            if picked is None:  # backed out: pick fighters again
                entries = await pick()
                continue
            ms.records.set_map_choice(picked[0])
            map_index, step = picked[1], "play"
        await start_training(entries, map_index)
        outcome = await run_training()
        end_match()
        Screen.background = MENU_BG
        if outcome == "select":
            entries, step = await pick(), "map"
        elif outcome == "map":
            step = "map"
        else:
            break


# GAMELOOP
async def main():
    global rules  # (a few helpers read the match rules as a global)
    Screen.background = MENU_BG
    rules = ms.load_rules()
    while Screen.running:
        choice = await main_menu(settings)
        if choice == "online":
            await online_menu(
                settings, CHARACTERS, MAPS, rules, ONLINE_BUILD, play_online_match
            )
            Screen.background = MENU_BG
            continue
        if choice == "training":
            await training_mode()
            Screen.background = MENU_BG
            continue
        if choice != "play":
            break
        entries = await character_select(settings, CHARACTERS)
        step = "map"  # which screen comes next: "map" -> "rules" -> fight
        while entries and Screen.running:
            if step == "map":
                picked = await ms.map_select(MAPS, ms.records.map_choice)
                if picked is None:  # backed out: pick fighters again
                    entries = await character_select(settings, CHARACTERS)
                    continue
                ms.records.set_map_choice(picked[0])
                map_index = picked[1]
                step = "rules"
            if not await ms.rules_menu(
                rules, entries, PLAYER_COLOURS, MAPS[map_index]["name"]
            ):
                step = "map"  # backed out of the rules: pick the map again
                continue
            while (
                Screen.running
            ):  # one pass = one match (so "Rematch" is just another pass)
                await start_match(entries, rules, map_index)
                result = await run_match()
                end_match()
                Screen.background = MENU_BG
                if result is None:  # quit from the pause menu
                    entries = None
                    break
                result.map_name = MAPS[map_index]["name"]
                ms.records.award(result)  # wins + the crown
                action = await ms.results_screen(result, PLAYER_COLOURS)
                if action == "rematch":
                    continue
                if action == "select":
                    entries = await character_select(settings, CHARACTERS)
                    step = "map"
                elif action == "menu":
                    entries = None
                elif action == "map":
                    step = "map"
                break  # "rules" falls out to the rules menu again


if __name__ == "__main__":
    asyncio.run(main())
