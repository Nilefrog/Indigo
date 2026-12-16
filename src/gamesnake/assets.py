import os
import sys
from importlib.resources import files

import pygame

from gamesnake.common import _IMAGE_TYPES, _SOUND_TYPES, _FONT_TYPES

# Where project assets live on disk (next to the user's script).
def _find_project_folder():
    main = sys.modules.get("__main__")
    path = getattr(main, "__file__", None)
    return os.path.dirname(os.path.abspath(path)) if path else os.getcwd()


_project_dir = _find_project_folder()

# Images are loaded from the disk ONCE, then remembered.
_image_cache = {}

# The built-in asset location (originally set near the TileMap section).
_assets = None

def _assets_root():
    global _assets
    if _assets is None:
        _assets = files("indigo") / "assets"
    return _assets

# Keep the original name as a lazy-ish alias for compatibility.
class _AssetsProxy:
    def __truediv__(self, other):
        return _assets_root() / other
    def __rtruediv__(self, other):
        return other / _assets_root()
    def __fspath__(self):
        return str(_assets_root())

assets = _AssetsProxy()


def _load_images_from_disk(kind, name):
    folder = os.path.join(_project_dir, kind)
    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Error!: No Folder Named '{kind}'. It Should Be Next to Your Script, Here: {_project_dir}"
        )

    for ext in _IMAGE_TYPES:  # Single Sprites
        path = os.path.join(folder, name + ext)
        if os.path.isfile(path):
            return [(name, pygame.image.load(path).convert_alpha())]

    sub = os.path.join(folder, name)  # Folders of Costumes
    if os.path.isdir(sub):
        files = sorted(f for f in os.listdir(sub) if f.lower().endswith(_IMAGE_TYPES))
        if files:
            return [
                (
                    os.path.splitext(f)[0],
                    pygame.image.load(os.path.join(sub, f)).convert_alpha(),
                )
                for f in files
            ]

    found = sorted({os.path.splitext(f)[0] for f in os.listdir(folder)})
    raise FileNotFoundError(
        f"Error!: Could Not Find '{name}' in your '{kind}' folder. Found: {', '.join(found) or 'Nothing'}"
    )


# This Loads the images directly out of the cache.
def _load_images(kind, name):
    kind = assets/kind
    if (kind, name) not in _image_cache:
        _image_cache[(kind, name)] = _load_images_from_disk(kind, name)
    return _image_cache[(kind, name)]


def _find_sound(name):
    folder = os.path.join(_project_dir, assets / "sounds")
    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Error!: No Folder Named 'sounds'. It Should Be Next to Your Script, Here: {_project_dir}"
        )
    for ext in _SOUND_TYPES:
        path = os.path.join(folder, name + ext)
        if os.path.isfile(path):
            return path
    for file in sorted(
        os.listdir(folder)
    ):  # same name with different capitals (Windows doesn't mind, Linux and browsers do)
        base, ext = os.path.splitext(file)
        if base.lower() == name.lower() and ext.lower() in _SOUND_TYPES:
            return os.path.join(folder, file)
    found = sorted({os.path.splitext(f)[0] for f in os.listdir(folder)})
    raise FileNotFoundError(
        f"Error!: Could Not Find '{name}' in your 'sounds' folder. Found: {', '.join(found) or 'Nothing'}"
    )
