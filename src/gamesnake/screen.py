import asyncio

import pygame

from gamesnake import _runtime as _rt

# ======SCREEN======


class _Screen:
    def __init__(self, width=480, height=360, resizable=False):

        # You Can Read Any Screen Variables Using screen.(variable)
        # For Example, You can Get the screen width using
        # _rt.Screen.width

        self.width = width
        self.height = height
        self.resizable = resizable
        self.is_fullscreen = False
        self.surface = None
        self.fps = 30
        self.running = True
        self.background = "white"
        self._freeze = 0  # how many frames of hitstop are still waiting to be played
        self._parry_flash_frames = 0
        self._parry_flash_hold = 0
        self._parry_flash_fade = 16
        self._parry_flash_duration = 16
        self.frame_hooks = []  # called at the start of every frame (Remote.py checks phone buttons)
        self.overlays = []  # called with the finished picture just before it is shown (QR code, phone view)
        self._screen_set()

    def _screen_set(
        self,
    ):  # This is called internally, to apply your changes after you set them
        flags = pygame.SCALED
        if self.resizable:
            flags |= pygame.RESIZABLE
        if self.is_fullscreen:
            flags |= pygame.FULLSCREEN
        self.surface = pygame.display.set_mode((self.width, self.height), flags)
        self.surface.fill(
            self.background
        )  # Fixes a Bug Where the Screen would be black for exactly 1 frame after running

    # The Update function is Very Important!
    # Your Screen Doesnt Visually Change, Unless you do Screen.update() at the end of your code!
    # The Example Script Has This Implemented for you, but if you start from a fresh file, remember that!

    # Remember to do Screen.update() At The End of Your Gameloop!

    # This is probably the most important function in the code
    async def update(self):
        _rt.Keyboard._new_frame()
        _rt.Mouse._new_frame()
        for hook in self.frame_hooks:
            hook()
        self._read_events()
        _rt.Gamepad._poll()  # controllers are read once per frame, just like the keyboard

        await self._show_frame(advance=True)

        # Hitstop: hold the picture for a few frames, freezing the whole game loop.
        while self._freeze > 0 and self.running:
            self._freeze -= 1
            # Read events without clearing them, so a press during the freeze still counts afterwards.
            self._read_events()
            await self._show_frame(advance=False)

    # Reads everything the window has told us since last time (key presses, clicks, the window being closed)
    def _read_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            _rt.Keyboard._handle(event)
            _rt.Mouse._handle(event)

    # Draws one frame and waits for the next one. advance=False redraws the exact same picture (nothing moves)
    async def _show_frame(self, advance):
        # Draw order: backdrop, tiles, sprites, particles, then zones.
        _rt.Stage._draw_frame(advance)
        for overlay in self.overlays:  # finished-picture hooks (QR code, phone view)
            overlay(self.surface)
        self._draw_parry_flash(advance)
        pygame.display.flip()
        self.surface.fill(self.background)
        _rt._clock.tick(self.fps)
        # Hand control back to the browser for a moment (required on the web, free on desktop).
        await asyncio.sleep(0)

    # Recolours the whole scene and holds it during the parry freeze.
    def parry_flash(self, hold_frames=60, fade_frames=16):
        self._parry_flash_hold = max(self._parry_flash_hold, int(hold_frames))
        self._parry_flash_fade = max(self._parry_flash_fade, int(fade_frames))
        self._parry_flash_frames = self._parry_flash_fade

    def _draw_parry_flash(self, advance):
        if self._parry_flash_frames <= 0 and self._parry_flash_hold <= 0:
            return

        # Crush the image into a bold two-colour duotone: dark indigo
        # shadows and bright icy-cyan highlights.
        grayscale = pygame.transform.grayscale(self.surface)
        duotone = pygame.Surface(self.surface.get_size()).convert()
        duotone.fill((28, 12, 62))
        pygame.transform.threshold(
            duotone,
            grayscale,
            (0, 0, 0),
            (132, 132, 132),
            (165, 238, 255),
            inverse_set=True,
        )

        # Stay fully polarized during the hold, then fade back to normal.
        if self._parry_flash_hold > 0:
            alpha = 255
        else:
            progress = self._parry_flash_frames / max(1, self._parry_flash_fade)
            alpha = round(255 * progress)
        duotone.set_alpha(alpha)
        self.surface.blit(duotone, (0, 0))

        # Neither phase advances during hitstop redraws.
        if advance:
            if self._parry_flash_hold > 0:
                self._parry_flash_hold -= 1
            elif self._parry_flash_frames > 0:
                self._parry_flash_frames -= 1

    # Freezes the whole game for a few frames. Great for making big hits feel heavy!
    # Example: Screen.hitstop(6) freezes for 6 frames (a tenth of a second at 60 fps)
    # The freeze happens at the next Screen.update(), and takes the largest value rather than adding.
    def hitstop(self, frames):
        self._freeze = max(self._freeze, int(frames))

    # Using Pygame, We can Modify the Size of The Screen, to Enlarge it, and go beyond the typical size!
    def size(
        self, width, height
    ):  # Simply input your desired width and height in pixels!
        self.width = width
        self.height = height
        self._screen_set()

    # We Can Also Set Whether or Not The Window Can Be Resized By Users, By Clicking and Dragging on the Edge
    def set_resizable(self, on=True):  # Simply input True, or False
        self.resizable = on
        self._screen_set()

    # We Can Also, Toggle Fullscreen For the User!
    def fullscreen(self, on=True):  # Simply input True or False
        self.is_fullscreen = on
        self._screen_set()

    def toggle_fullscreen(
        self,
    ):  # This Does The Same Thing as Fullscreen, but it will toggle it for you
        self.is_fullscreen = (
            not self.is_fullscreen
        )  # This Flips Fullscreen from off to on, and on to off!
        self._screen_set()
