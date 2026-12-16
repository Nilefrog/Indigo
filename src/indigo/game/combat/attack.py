from indigo.game.combat.hitbox import Hitbox
from indigo.game.combat.move import Move
from indigo.GameSnake import Sprite

# Attack - the simple "startup / active / recovery" move (one hitbox)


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
