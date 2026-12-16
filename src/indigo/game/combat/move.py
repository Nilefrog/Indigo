# Move - base class for anything that can sit in player.current_attack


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
