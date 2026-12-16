import pygame

from gamesnake import _runtime as _rt

class _Mouse:
    def __init__(self):
        self._clicked = False
        self._right_clicked = False
        self._middle_clicked = False

    # This Returns The Mouse's X Co-Ordinate (on the screen)
    @property
    def x(self):
        return pygame.mouse.get_pos()[0]

    # This Returns The Mouse's Y Co-Ordinate (on the screen)
    @property
    def y(self):
        return pygame.mouse.get_pos()[1]

    # Mouse position in the WORLD, rather than on the screen. They differ when the camera has moved!
    @property
    def world_x(self):
        return self.x + _rt.Stage._offset()[0]

    @property
    def world_y(self):
        return self.y + _rt.Stage._offset()[1]

    # This Checks If the Mouse's Left Click is Currently Being Held Down
    @property
    def left_down(self):
        return pygame.mouse.get_pressed()[0]

    down = left_down  # down is Kept as a Shortcut for left_down

    # This Checks If the Mouse's Right Click is Currently Being Held Down
    @property
    def right_down(self):
        return pygame.mouse.get_pressed()[2]

    # This Checks If the Mouse's Middle Click is Currently Being Held Down
    @property
    def middle_down(self):
        return pygame.mouse.get_pressed()[1]

    # This Returns The Mouse has just been clicked.
    @property
    def clicked(self):
        return self._clicked

    # This Returns if Right Click Has Just Been Pressed
    @property
    def right_clicked(self):
        return self._right_clicked

    # This returns if Middle Click has Just Been Pressed
    @property
    def middle_clicked(self):
        return self._middle_clicked

    # The Rest of This Does Similar Things to self._pressed in Keyboard, by simply reseting every frame to False
    # and Showing True if it was clicked this Frame
    def _new_frame(self):
        self._clicked = False
        self._middle_clicked = False
        self._right_clicked = False

    def _handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._clicked = True
            elif event.button == 2:
                self._middle_clicked = True
            elif event.button == 3:
                self._right_clicked = True


