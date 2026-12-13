from indigo import MatchSystem as ms
from indigo.game.player import Player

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
