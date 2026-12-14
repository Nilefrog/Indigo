import random

# The random numbers that affect gameplay (e.g. how fast a droplet is thrown). Seeded identically for everyone online.
# (random_float() is still fine for particles and sounds, which only change how things LOOK.)

sim_rng = random.Random()
