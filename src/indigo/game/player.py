from indigo.game.combat.attack import Attack
from indigo.game.controls import PAD_CONTROLS
from indigo.game.gravity import gravity_scale
from indigo.GameSnake import Gamepad, Keyboard, Particles, Sprite, TileMap
from indigo.Remote import Remote

# How many frames you can still jump after leaving the ground. It's also how the game knows you're standing on
# something: touching the floor sets coyote_time to COYOTE_TIME, and "exactly COYOTE_TIME" means "grounded this frame".

COYOTE_TIME = 15

PARRY_STUN = (
    180  # frames an attacker is stunned (and open to a riposte) after being parried
)
RIPOSTE_RANGE_X = 80  # how close you must be to a parried player for neutral+light to become a riposte
RIPOSTE_RANGE_Y = 45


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
        self.soap_slick_timer = 0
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
        old_x = self.x
        was_grounded = self.coyote_time > 0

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
        if self.soap_slick_timer > 0:
            self.soap_slick_timer -= 1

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
                        self.x_velocity = max(self.x_velocity, -self.max_speed)

                if self.held("right"):
                    if self.x_velocity < self.max_speed:
                        self.x_velocity += self.walk_acceleration
                        self.x_velocity = min(self.x_velocity, self.max_speed)
            else:  # Arial Movement Options
                if self.held("left"):
                    if self.x_velocity > -self.max_speed:
                        self.x_velocity -= self.air_acceleration
                        self.x_velocity = max(self.x_velocity, -self.max_speed)

                if self.held("right"):
                    if self.x_velocity < self.max_speed:
                        self.x_velocity += self.air_acceleration
                        self.x_velocity = min(self.x_velocity, self.max_speed)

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

        slick = 0.25 if self.soap_slick_timer > 0 else 1.0
        if self.coyote_time == COYOTE_TIME - 1:  # Friction Sepreate of actionability
            # Calculate Ground Friction
            if self.x_velocity > 0:
                self.x_velocity -= self.walk_decceleration * slick
                self.x_velocity = max(self.x_velocity, 0)
            if self.x_velocity < 0:
                self.x_velocity += self.walk_decceleration * slick
                self.x_velocity = min(self.x_velocity, 0)
        else:
            # Calculate Air Friction
            if self.x_velocity > 0:
                self.x_velocity -= self.air_decceleration * slick
                self.x_velocity = max(self.x_velocity, 0)
            if self.x_velocity < 0:
                self.x_velocity += self.air_decceleration * slick
                self.x_velocity = min(self.x_velocity, 0)

        self.x += self.x_velocity
        if currentLevel.touching(self):
            self.x = old_x
            self.x_velocity = 0

        old_rect = self._hitbox_rect()
        self.y += self.y_velocity
        new_rect = self._hitbox_rect()
        hit_drop_platform = None

        # Drop-through platforms are solid while grounded. Holding down only
        # bypasses them if the player was already airborne before this frame.
        if self.y_velocity > 0 and (not self.held("down") or was_grounded):
            tile_size = currentLevel.tile_size
            first_col = max(0, new_rect.left // tile_size)
            last_col = min(currentLevel.cols - 1, (new_rect.right - 1) // tile_size)
            first_row = max(0, old_rect.bottom // tile_size)
            last_row = min(currentLevel.rows - 1, new_rect.bottom // tile_size)

            for row in range(first_row, last_row + 1):
                for col in range(first_col, last_col + 1):
                    if currentLevel._cell(col, row) != "d":
                        continue
                    platform_top = row * tile_size
                    horizontal_overlap = (
                        new_rect.right > col * tile_size
                        and new_rect.left < (col + 1) * tile_size
                    )
                    crossed_top = (
                        old_rect.bottom <= platform_top
                        and new_rect.bottom >= platform_top
                    )
                    if horizontal_overlap and crossed_top:
                        hit_drop_platform = platform_top
                        break
                if hit_drop_platform is not None:
                    break

            # A Fallen spear lodged in a wall provides its own one-way collision
            # surface. This is kept separate from the TileMap so no tiles are spawned.
            from indigo.game import game as _game

            for fighter in _game.players:
                spear = getattr(fighter, "spear", None)
                platform = getattr(spear, "platform_hitbox", None)
                if spear is None or spear.mode != "platform" or platform is None:
                    continue

                platform_left, platform_top, platform_right, _ = platform
                horizontal_overlap = (
                    new_rect.right > platform_left
                    and new_rect.left < platform_right
                )
                crossed_top = (
                    old_rect.bottom <= platform_top
                    and new_rect.bottom >= platform_top
                )
                # Keep the player grounded when already standing on the spear.
                # Rect edges are integer-rounded while the spear may have float
                # coordinates, so a small tolerance prevents one-pixel drift from
                # making the player fall through after standing still.
                standing_on_top = abs(old_rect.bottom - platform_top) <= 2
                if horizontal_overlap and (crossed_top or standing_on_top):
                    if hit_drop_platform is None or platform_top < hit_drop_platform:
                        hit_drop_platform = platform_top

        if currentLevel.touching(self) or hit_drop_platform is not None:
            self.coyote_time = COYOTE_TIME
            if hit_drop_platform is not None:
                # Preserve the hitbox's vertical offset from the sprite centre.
                hitbox_bottom_offset = new_rect.bottom - self.y
                self.y = hit_drop_platform - hitbox_bottom_offset
            else:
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

    def delete_hud(self):
        for sprite in self.hud_sprites:
            sprite.delete()
        self.hud_sprites = []

    def reset_state(self):
        """Back to a clean slate (used when respawning)."""
        self.cancel_attack()
        glitch_status = getattr(self, "_glitch_status", None)
        if glitch_status is not None:
            glitch_status.delete()
        self._sys_intangible = False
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

    def should_die(self):
        """Return True to be sent back to the spawn point this frame (Bombhead's fuse running out). Characters override this."""
        return False

    def on_enemy_death(self, dead):
        """Another player just died / respawned. Characters override this (Bombhead's fuse refills)."""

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
