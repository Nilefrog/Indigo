import pygame

from gamesnake.assets import _find_sound

# ======SOUND======
class _Sound:
    def __init__(self):
        self._cache = {}  # sounds are stored here
        self._volume = 100  # a percentage, like Scratch
        self._works = (
            pygame.mixer.get_init() is not None
        )  # did pygame find the speakers?
        if not self._works:
            try:
                pygame.mixer.init()
                self._works = True
            except pygame.error:
                print("Warning!: Speakers not found, so sounds are switched off.")

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, percent):
        self._volume = max(0, min(100, percent))  # keeps it between 0 and 100
        if self._works:
            pygame.mixer.music.set_volume(self._volume / 100)

    # Play Sounds can Overlap Themselves!
    def play(self, name):
        if name not in self._cache:
            path = _find_sound(
                name
            )  # runs even with no speakers, so typos are still caught
            try:
                self._cache[name] = pygame.mixer.Sound(path) if self._works else None
            except pygame.error as e:
                raise ValueError(
                    f"Error!: Could not load '{name}' ({e}). Try a .wav or .ogg file!"
                )
        sound = self._cache[name]
        if sound:
            sound.set_volume(self._volume / 100)
            sound.play()

    # play_music comes with an explicit number of loops to be played, using -1 will repeat the music infintely.
    def play_music(self, name, loops=-1):  # -1 means repeat forever
        path = _find_sound(name)
        if not self._works:
            return
        try:
            pygame.mixer.music.load(path)
        except pygame.error as e:
            raise ValueError(
                f"Error!: Could not load '{name}' ({e}). Try a .wav or .ogg file!"
            )
        pygame.mixer.music.set_volume(self._volume / 100)
        pygame.mixer.music.play(loops)

    def stop_music(self):
        if self._works:
            pygame.mixer.music.stop()

    def stop_all(self):  # like Scratch's "stop all sounds"
        if self._works:
            pygame.mixer.stop()
            pygame.mixer.music.stop()


