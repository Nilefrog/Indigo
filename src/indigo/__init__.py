import asyncio
import tracemalloc

import pygame

tracemalloc.start()

from indigo.game.game import (
    async_main,
)
from indigo.GameSnake import *


def main():

    # Set the Screen Size and FPS
    Screen.size(1280, 720)
    Screen.fps = 60

    # Allows the Screen to be Moved and Altered
    Screen.set_resizable(True)
    pygame.display.set_caption("Indigo")

    asyncio.run(async_main())


if __name__ == "__main__":
    main()
