# Areas where gravity is different (Angellica's gravity zone). Each one has .scale and .contains(player).

gravity_fields = []


def gravity_scale(player):
    """How strongly gravity pulls this player right now (1 = normal). Overlapping fields don't stack: the weakest one wins."""
    return min([f.scale for f in gravity_fields if f.contains(player)], default=1)
