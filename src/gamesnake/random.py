import random

# ======RANDOM======


# This Code Uses The Random Module to generate a random number!
# To Use this Module, it must be imported at the top of the script, which is done automatically for you with this script.
# random_number, takes 2  numbers, a Min and a Max Number and generates a number between them.
def random_number(x, y):
    if not isinstance(x, int) or not isinstance(y, int):
        raise ValueError(  # noqa: TRY004 - kept for compatibility with existing callers
            "Error!: random_number takes two integers as inputs, a min and a max!"
        )

    return random.randint(x, y)


# random float also generates a random number, but this time its a decimal between 0 and 1
# Note That it Can generate the number 0, but not the number one, think of it as 0 <= x < 1
def random_float():
    return random.random()
