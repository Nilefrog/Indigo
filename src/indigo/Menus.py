import inspect

import pygame

import indigo.MatchSystem as ms  # crowns + the renameable match awards
from indigo.Controls import *
from indigo.GameSnake import *
from indigo.Remote import Remote  # phones used as controllers (see Remote.py)

# Really, Really Overly Complicated Menu System, That Is essentially verbatim copied from around the internet.


__all__ = [
    "MENU_BG",
    "Item",
    "Menu",
    "awards_menu",
    "character_select",
    "controls_menu",
    "main_menu",
    "pause_menu",
    "player_controls_menu",
    "settings_menu",
]

# ==========================================================
# MENUS
# ==========================================================

MENU_BG = (18, 18, 28)
WHITE = (240, 240, 245)
GREY = (140, 140, 158)
DARK = (80, 80, 92)
GOLD = (165, 145, 255)  # Indigo accent used throughout the UI
GREEN = (110, 220, 130)
RED = (240, 100, 100)

REPEAT_DELAY = 22  # frames you hold a direction before it starts repeating
REPEAT_RATE = 5  #  repeats every this many frames

_DIRS = ("up", "down", "left", "right")

# The keys that work in every normal menu (arrows OR WASD, enter/space to pick, escape to go back)
_SHARED_KEYS = {
    "up": ("up", "w"),
    "down": ("down", "s"),
    "left": ("left", "a"),
    "right": ("right", "d"),
    "confirm": ("return", "space"),
    "back": ("escape", "backspace"),
}

MENU_FONT = "Pixelart"  # Font changing shecanary (idek how this works, but it does)

_Text = Text


def Text(*args, **kwargs):
    kwargs.setdefault("font", MENU_FONT)
    return _Text(*args, **kwargs)  # What the hell is a kwargs


# ==========================================================
# INPUT: turns keyboards and controllers into simple menu events
# ==========================================================


class Nav:
    def __init__(self, settings=None, profiles=False):
        self.settings, self.profiles = settings, profiles
        self._age = {}
        self._blocked = self._snapshot()

    def _snapshot(self):
        down = set()
        shared = ("key", 0)
        for action, keys in _SHARED_KEYS.items():
            if any(Keyboard.held(key) for key in keys):
                down.add((shared, action))
        if Keyboard.held("return"):
            down.add((shared, "start"))

        for i in range(Gamepad.count):
            pad = ("pad", i)
            for d in _DIRS:
                if Gamepad.held(i, d):
                    down.add((pad, d))
            if Gamepad.held(i, "a"):
                down.add((pad, "confirm"))
            if Gamepad.held(i, ("b", "back")):
                down.add((pad, "back"))
            if Gamepad.held(i, "start"):
                down.add((pad, "start"))

        for cid in list(Remote.clients):  # phones used as controllers
            phone = ("remote", cid)
            for d in _DIRS:
                if Remote.held(cid, d):
                    down.add((phone, d))
            if Remote.held(cid, "confirm"):
                down.add((phone, "confirm"))
            if Remote.held(cid, "back"):
                down.add((phone, "back"))
            if Remote.held(cid, "pause"):  # the phone's START button
                down.add((phone, "start"))

        if self.profiles:
            for slot in range(MAX_PLAYERS):
                keys = self.settings.keyboard[slot]
                profile = ("profile", slot)
                held = lambda *actions: any(
                    keys[a] and Keyboard.held(keys[a]) for a in actions
                )  # This Scares Me Still, Thank the docs for this one
                for d in _DIRS:
                    if held(d):
                        down.add((profile, d))
                if held("jump", "light"):
                    down.add((profile, "confirm"))
                if held("heavy", "parry"):
                    down.add((profile, "back"))
        return down

    def poll(self):
        down = self._snapshot()
        self._blocked &= down
        events = []
        for item in sorted(down - self._blocked, key=repr):
            age = self._age.get(item, 0) + 1
            self._age[item] = age
            repeating = (
                item[1] in _DIRS
                and age > REPEAT_DELAY
                and (age - REPEAT_DELAY) % REPEAT_RATE == 0
            )
            if age == 1 or repeating:
                events.append(item)
        for item in list(self._age):
            if item not in down:
                del self._age[item]
        return events


# ==========================================================
# A LIST MENU
# ==========================================================


class Item:  # I found this online, its acctually pretty cool, it allows you to "make a menu item with a label, a result, and optional callbacks for when the item is confirmed or when the left/right keys are pressed. It also has an optional value that can be displayed next to the label, and an enabled flag that determines whether the item can be selected." acording to someone
    def __init__(
        self,
        label,
        result=None,
        on_confirm=None,
        on_left=None,
        on_right=None,
        value=None,
        enabled=True,
    ):
        self.label, self.result, self.value, self.enabled = (
            label,
            result,
            value,
            enabled,
        )
        self.on_confirm, self.on_left, self.on_right = on_confirm, on_left, on_right
        self.box = self.label_text = self.value_text = None


class Menu:
    def __init__(
        self,
        title,
        items,
        subtitle="",
        hint="",
        spacing=56,
        width=620,
        top=None,
        title_colour=WHITE,
        back_result="back",
    ):
        self.items = items
        self.back_result = back_result  # what escape / B returns. None = they can't back out of this menu
        self.width = width
        self.selected = next((i for i, item in enumerate(items) if item.enabled), 0)
        self._sprites = []
        self._cursor_y = None
        cx = Screen.width / 2
        if top is None:
            top = max(200, (Screen.height - (len(items) - 1) * spacing) / 2 + 40)

        self._make(Text(title, cx, 80, 64, title_colour, outline=3))
        if subtitle:
            self._make(Text(subtitle, cx, 134, 24, GREY))
        if hint:
            self._make(Text(hint, cx, Screen.height - 26, 20, GREY))
        for i, item in enumerate(
            items
        ):  # all the Boxes first, so every bit of Text sits on top of them
            item.box = self._make(
                Box(
                    width,
                    spacing - 6,
                    GOLD,
                    cx,
                    top + i * spacing,
                    alpha=85,
                    border=3,
                    border_colour=(120, 100, 190),
                    radius=12,
                )
            )
        for i, item in enumerate(items):
            y = top + i * spacing
            item.label_text = self._make(Text(item.label, cx, y, 34, WHITE))
            item.value_text = self._make(Text("", cx, y, 34, WHITE))
        self._nav = None
        self._refresh()

    def _make(self, sprite):
        self._sprites.append(sprite)
        return sprite

    def _hide(self):
        for s in self._sprites:
            s.visible = False

    def _show(self):
        for s in self._sprites:
            s.visible = True
        self._refresh()

    def close(self):
        for s in self._sprites:
            s.delete()
        self._sprites = []

    # Runs the menu until something closes it. Returns that item's result (None if the window was closed)
    async def run(self):
        Remote.menu_opened()  # phones show their menu buttons while any menu is on screen
        try:
            return await self._run()
        finally:
            Remote.menu_closed()

    async def _run(self):
        self._nav = Nav()
        last_mouse = (Mouse.x, Mouse.y)
        result = None
        while Screen.running and result is None:
            await Screen.update()
            nav = self._nav
            for device, action in nav.poll():
                if (
                    action == "start" and device[0] == "key"
                ):  # Enter already counts as "confirm", so don't press it twice
                    continue
                result = await self._handle(action)
                if (
                    result is not None or self._nav is not nav
                ):  # (a screen opened from here makes a fresh Nav, so the old events are stale)
                    break

            if result is None:
                if (
                    (Mouse.x, Mouse.y) != last_mouse
                ):  # the mouse only steals the selection when it actually MOVES
                    last_mouse = (Mouse.x, Mouse.y)
                    for i, item in enumerate(self.items):
                        if item.enabled and item.box.touching_mouse():
                            self.selected = i
                if Mouse.clicked:
                    for i, item in enumerate(self.items):
                        if item.enabled and item.box.touching_mouse():
                            self.selected = i
                            result = await self._activate()
            self._refresh()
        self.close()
        return result

    async def _handle(self, action):
        item = self.items[self.selected]
        if action == "up":
            self._move(-1)
        elif action == "down":
            self._move(1)
        elif action == "left" and item.on_left:
            item.on_left()
        elif action == "right" and item.on_right:
            item.on_right()
        elif action in ("confirm", "start"):
            return await self._activate()
        elif action == "back":
            return self.back_result
        return None

    def _move(self, step):
        for _ in range(len(self.items)):
            self.selected = (self.selected + step) % len(self.items)
            if self.items[self.selected].enabled:
                return

    async def _activate(self):
        item = self.items[self.selected]
        if not item.enabled:
            return None
        if item.result is not None:
            return item.result
        if item.on_confirm:
            self._hide()
            outcome = item.on_confirm()
            if inspect.isawaitable(
                outcome
            ):  # a lambda that opens another screen hands back its coroutine
                await outcome
            self._nav = Nav()
            self._show()
        return None

    def _refresh(self):
        cx = Screen.width / 2
        left, right = cx - self.width / 2 + 28, cx + self.width / 2 - 28
        target_y = self.items[self.selected].label_text.y
        if self._cursor_y is None:
            self._cursor_y = target_y
        else:
            self._cursor_y += (target_y - self._cursor_y) * 0.28
            if abs(target_y - self._cursor_y) < 0.5:
                self._cursor_y = target_y

        for i, item in enumerate(self.items):
            selected = i == self.selected
            colour = WHITE if selected else (GREY if item.enabled else DARK)
            item.box.visible = selected
            if selected:
                item.box.y = self._cursor_y
                item.box.colour = (45, 42, 72)
                item.box.alpha = 115
                item.box.border_colour = (145, 125, 220)
            item.label_text.colour = colour
            item.label_text.text = item.label
            if item.value is None:  # a lone label is centred
                item.label_text.x = cx
                item.value_text.visible = False
            else:  # a label with a value is split left / right
                value = str(item.value())
                if selected and (item.on_left or item.on_right):
                    value = f"<  {value}  >"
                item.value_text.text = value
                item.value_text.colour = GOLD if selected else colour
                item.value_text.visible = True
                item.label_text.x = left + item.label_text.width / 2
                item.value_text.x = right - item.value_text.width / 2


# ==========================================================
# MAIN MENU + SETTINGS
# ==========================================================


async def main_menu(settings, title="INDIGO"):
    items = [
        Item("Play", result="play"),
        Item("Training", result="training"),
        Item("Online", result="online"),
        Item("Phone Controllers", on_confirm=remote_menu),
        Item("Settings", on_confirm=lambda: settings_menu(settings)),
        Item("Quit", result="quit"),
    ]
    return await Menu(
        title,
        items,
        hint="Arrows / WASD / controller to move     Enter / Space / A to pick",
        spacing=68,
        width=420,
        back_result=None,
    ).run()


async def settings_menu(settings):
    def toggle_fullscreen():
        settings.fullscreen = not settings.fullscreen
        settings.apply()

    def change_volume(step):
        settings.volume = max(0, min(100, settings.volume + step))
        settings.apply()

    def cycle_volume():  # pressing confirm on the slider steps up, then wraps round to 0
        settings.volume = (
            0 if settings.volume >= 100 else min(100, settings.volume + 10)
        )
        settings.apply()

    items = [
        Item("Controls", on_confirm=lambda: controls_menu(settings)),
        Item(
            "Fullscreen",
            value=lambda: "On" if settings.fullscreen else "Off",
            on_confirm=toggle_fullscreen,
            on_left=toggle_fullscreen,
            on_right=toggle_fullscreen,
        ),
        Item(
            "Volume",
            value=lambda: f"{settings.volume}%",
            on_confirm=cycle_volume,
            on_left=lambda: change_volume(-10),
            on_right=lambda: change_volume(10),
        ),
        Item("Award Names", on_confirm=awards_menu),
        Item("Back", result="back"),
    ]
    await Menu(
        "Settings",
        items,
        hint="Left / Right to change     Esc to go back",
        spacing=64,
        width=520,
    ).run()
    settings.save()


async def controls_menu(settings):
    def summary(slot):
        return (
            "Keyboard + Controller"
            if settings.has_keyboard(slot)
            else "Controller only"
        )

    items = [
        Item(
            f"Player {slot + 1}",
            value=lambda s=slot: summary(s),
            on_confirm=lambda s=slot: player_controls_menu(settings, s),
        )
        for slot in range(MAX_PLAYERS)
    ]
    items.append(Item("Back", result="back"))
    await Menu(
        "Controls",
        items,
        subtitle="Every player has their own keyboard and controller layout",
        hint="Pick a player to change their controls     Esc to go back",
        spacing=64,
        width=700,
    ).run()


async def player_controls_menu(settings, slot):
    tab = ["keyboard"]  # a list, so the little functions below can change it

    def flip_tab():
        tab[0] = "pad" if tab[0] == "keyboard" else "keyboard"

    def binding(action):
        if tab[0] == "keyboard":
            return key_label(settings.keyboard[slot][action])
        return pad_label(settings.pad[slot][action])

    def reset():
        if tab[0] == "keyboard":
            settings.reset_keyboard(slot)
        else:
            settings.reset_pad(slot)

    items = [
        Item(
            "Device",
            value=lambda: "Keyboard" if tab[0] == "keyboard" else "Controller",
            on_confirm=flip_tab,
            on_left=flip_tab,
            on_right=flip_tab,
        )
    ]
    for action in ACTIONS:
        items.append(
            Item(
                ACTION_LABELS[action],
                value=lambda a=action: binding(a),
                on_confirm=lambda a=action: _capture(settings, slot, a, tab[0]),
            )
        )
    items.append(Item("Reset to Default", on_confirm=reset))
    items.append(Item("Back", result="back"))
    await Menu(
        f"Player {slot + 1} Controls",
        items,
        hint="Left / Right: keyboard or controller     Enter: change a control     Esc: back",
        spacing=42,
        width=620,
        title_colour=PLAYER_COLOURS[slot],
    ).run()
    settings.save()


# Waits for the player to press the key / button they want. Escape cancels. Returns True if something was bound.
async def _capture(settings, slot, action, device):
    cx, cy = Screen.width / 2, Screen.height / 2
    sprites = [
        Box(Screen.width, Screen.height, "black", cx, cy, alpha=235),
        Text(
            ACTION_LABELS[action].upper(),
            cx,
            cy - 80,
            60,
            PLAYER_COLOURS[slot],
            outline=3,
        ),
        Text(
            "Press a key..."
            if device == "keyboard"
            else "Press a controller button...",
            cx,
            cy,
            36,
            WHITE,
        ),
        Text("Esc to cancel", cx, cy + 60, 22, GREY),
    ]
    message = Text("", cx, cy + 115, 28, RED)
    sprites.append(message)

    bound = False
    while Screen.running and not bound:
        await Screen.update()
        if Keyboard.pressed("escape"):
            break
        if device == "keyboard":
            for key in Keyboard.pressed_keys():
                error = settings.set_key(slot, action, key)
                if error:
                    message.text = error
                else:
                    bound = True
                    break
        elif Gamepad.count == 0:
            message.text = "No controller detected, plug one in!"
        else:
            name = Gamepad.any_pressed()
            if name:
                settings.set_pad(slot, action, name)
                bound = True
    for s in sprites:
        s.delete()
    return bound


# ==========================================================
# AWARD NAMES  (Settings > Award Names)
#   Players can type their own name for every match award, e.g. "Gravity's Biggest Fan" -> "Best At Falling".
#   They're saved in records.json and show up on the match end screen.
# ==========================================================

# What shift turns each key into (letters just become capitals)
_SHIFTED = {
    "1": "!",
    "2": "@",
    "3": "#",
    "4": "$",
    "5": "%",
    "6": "^",
    "7": "&",
    "8": "*",
    "9": "(",
    "0": ")",
    "-": "_",
    "=": "+",
    "'": '"',
    ";": ":",
    ",": "<",
    ".": ">",
    "/": "?",
}
_PLAIN_KEYS = set("abcdefghijklmnopqrstuvwxyz0123456789-=',.;/")


# Reads this frame's typed characters from the keyboard. Returns (characters, backspace_pressed, enter_pressed, escape_pressed)
def _typed_this_frame():
    shift = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
    chars, backspace, enter, escape = "", False, False, False
    for name in Keyboard.pressed_keys():
        if (
            len(name) == 3 and name[0] == "[" and name[2] == "]" and name[1].isdigit()
        ):  # number pad keys are called "[1]"
            name = name[1]
        if name == "space":
            chars += " "
        elif name == "backspace":
            backspace = True
        elif name in ("return", "enter"):
            enter = True
        elif name == "escape":
            escape = True
        elif name in _PLAIN_KEYS:
            chars += (
                (name.upper() if name.isalpha() else _SHIFTED.get(name, name))
                if shift
                else name
            )
    return chars, backspace, enter, escape


# Pops up a box where the player types. Enter saves, Escape cancels. Returns the new text, or None if they cancelled.
async def _text_entry(prompt, current, hint_text="", max_len=ms.AWARD_MAX_LEN):
    cx, cy = Screen.width / 2, Screen.height / 2
    sprites = [
        Box(Screen.width, Screen.height, "black", cx, cy, alpha=235),
        Text(prompt, cx, cy - 130, 40, GOLD, outline=3),
    ]
    if hint_text:
        sprites.append(Text(hint_text, cx, cy - 80, 22, GREY))
    sprites.append(
        Box(820, 70, WHITE, cx, cy, alpha=25, border=3, border_colour=GOLD, radius=10)
    )
    field = Text("", cx, cy, 44, WHITE, outline=2)
    count = Text("", cx + 340, cy + 56, 20, GREY)
    sprites += [
        field,
        count,
        Text(
            "Type on the keyboard     Enter: save     Esc: cancel     Leave it blank to go back to the default",
            cx,
            cy + 110,
            22,
            GREY,
        ),
    ]

    text, frame, held_backspace = current, 0, 0
    result = None
    done = False
    while Screen.running and not done:
        await Screen.update()
        chars, backspace, enter, escape = _typed_this_frame()
        if escape:
            done = True
        elif enter:
            result, done = text, True
        else:
            for c in chars:
                if len(text) < max_len:
                    text += c
            if backspace:
                text = text[:-1]
            if Keyboard.held("backspace"):  # holding backspace keeps deleting
                held_backspace += 1
                if held_backspace > 25 and held_backspace % 3 == 0:
                    text = text[:-1]
            else:
                held_backspace = 0
        frame += 1
        field.text = text + ("|" if (frame // 30) % 2 == 0 else " ")
        field.x = cx
        count.text = f"{len(text)} / {max_len}"
        count.x = cx + 410 - count.width / 2
    for s in sprites:
        s.delete()
    return result


# The "Phone Controllers" screen: shows the address (and a QR code if the optional qrcode package is installed) and who has connected.
async def remote_menu():
    try:
        url = await Remote.start()
    except OSError:
        url = None
    cx = Screen.width / 2
    sprites = [Text("Phone Controllers", cx, 70, 60, GOLD, outline=3)]
    qr_overlay = None
    if url is None:
        sprites.append(
            Text(
                "Couldn't start: every network port from 8765 to 8784 is busy.",
                cx,
                300,
                28,
                RED,
            )
        )
    else:
        sprites += [
            Text("1. Join the same Wi-Fi as this computer", cx, 150, 28, WHITE),
            Text(
                "2. On the phone, scan the code or type this address into its browser:",
                cx,
                190,
                28,
                WHITE,
            ),
            Text(url, cx, 245, 34 if len(url) < 40 else 28, GOLD, outline=2),
        ]
        qr_overlay = _qr_overlay(url, cx, 440, 250)
        if qr_overlay is not None:
            Screen.overlays.append(qr_overlay)
        else:
            sprites.append(
                Text(
                    "(install the 'qrcode' package to show a scan-able code here)",
                    cx,
                    400,
                    20,
                    GREY,
                )
            )
        sprites.append(
            Text(
                "3. At the Play screen press OK on the phone to join. It shows the game too.",
                cx,
                590,
                26,
                WHITE,
            )
        )
    status = Text("", cx, 635, 26, GREEN)
    sprites += [status, Text("Back: return", cx, Screen.height - 24, 20, GREY)]

    nav = Nav()
    try:
        done = False
        while Screen.running and not done:
            await Screen.update()
            names = [Remote.label(cid) for cid in Remote.clients]
            status.text = (
                ("Connected: " + ", ".join(names))
                if names
                else "Waiting for a phone..."
            )
            for device, action in nav.poll():
                if action in ("back", "confirm", "start"):
                    done = True
    finally:
        if qr_overlay is not None and qr_overlay in Screen.overlays:
            Screen.overlays.remove(qr_overlay)
        for s in sprites:
            s.delete()


def _qr_overlay(url, cx, cy, size):
    """A function that draws a QR code of url on every frame, or None if the optional 'qrcode' package isn't installed."""
    try:
        import qrcode

        qr = qrcode.QRCode(border=0)
        qr.add_data(url)
        qr.make(fit=True)
        matrix = qr.get_matrix()
    except Exception:
        return None
    modules = len(matrix)
    cell = max(2, size // (modules + 4))  # +4 = the white margin a scanner needs
    side = cell * (modules + 4)
    surf = pygame.Surface((side, side))
    surf.fill((255, 255, 255))
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                surf.fill((0, 0, 0), ((x + 2) * cell, (y + 2) * cell, cell, cell))
    return lambda screen: screen.blit(surf, (cx - side / 2, cy - side / 2))


async def awards_menu():
    async def rename(key, what):
        new = await _text_entry(
            f"Rename:  {what}",
            ms.records.award_label(key),
            "Shown on the match end screen",
        )
        if new is not None:
            ms.records.set_award_name(key, new)

    def reset_all():
        ms.records.reset_award_names()

    items = [
        Item(
            what,
            value=lambda k=key: ms.records.award_label(k),
            on_confirm=lambda k=key, w=what: rename(k, w),
        )
        for key, _, what, _, _ in ms.AWARD_DEFS
    ]
    items.append(Item("Reset All to Default", on_confirm=reset_all))
    items.append(Item("Back", result="back"))
    await Menu(
        "Award Names",
        items,
        subtitle="Pick an award to type your own name for it",
        hint="Enter: rename (keyboard needed to type)     Esc: back",
        spacing=60,
        width=1000,
        title_colour=GOLD,
    ).run()


# ==========================================================
# PAUSE
# ==========================================================


async def pause_menu():
    dim = Box(
        Screen.width,
        Screen.height,
        "black",
        Screen.width / 2,
        Screen.height / 2,
        alpha=170,
    )  # made first, so it sits BEHIND the menu's text
    items = [Item("Resume", result="resume"), Item("Quit to Menu", result="quit")]
    result = await Menu(
        "Paused",
        items,
        hint="Esc to resume",
        spacing=68,
        width=420,
        back_result="resume",
    ).run()
    dim.delete()
    return result


# ==========================================================
# CHARACTER SELECT
#   Up to 4 players. Each joins with their own keyboard layout or controller, moves their own cursor, and locks in.
#   Characters come from the dictionary you pass in (name -> class). Each class can define:
#       title (shown name), blurb (one line), preview (sprite name), preview_size (percent)
#   so adding a character to the game adds it to this screen automatically.
# ==========================================================


async def character_select(
    settings, characters, min_players=2, title="Choose Your Fighter"
):
    """Four-player platform-fighter character select with join and ready animations."""
    W, H = Screen.width, Screen.height
    names = list(characters)
    tiles = names + ["Random"]
    count = len(tiles)
    sprites = []

    def make(sprite):
        sprites.append(sprite)
        return sprite

    def title_of(tile):
        return tile if tile == "Random" else getattr(characters[tile], "title", tile)

    def art_of(tile):
        if tile == "Random":
            return None
        cls = characters[tile]
        # Use the character's own preview art where it exists, otherwise the closest
        # current character sprite. Several fighters do not have dedicated key art yet.
        known_art = {
            "Ven": "ven_idle",
            "Rend": "Rend",
            "Bombhead": "Bombhead",
            "Angellica": "Angellica",
            "Casino": "Casino",
        }
        return cls.__dict__.get(
            "preview", known_art.get(tile, getattr(cls, "sprite_name", "player"))
        )

    def all_ready():
        return len(joined) >= min_players and all(p["locked"] for p in joined.values())

    make(Text(title.upper(), W / 2, 42, 48, WHITE, outline=3))

    # The character grid occupies the middle of the screen. Player panels sit around it.
    cols = 4
    gap_x, gap_y = 12, 10
    tile_w = min(174, (W - 2 * 270 - (cols - 1) * gap_x) // cols)
    tile_h = 64
    rows = -(-count // cols)
    grid_w = cols * tile_w + (cols - 1) * gap_x
    grid_h = rows * tile_h + (rows - 1) * gap_y
    grid_left = (W - grid_w) / 2
    grid_top = max(125, (H - grid_h) / 2 - 8)

    # Draw the centre backing before its buttons so it stays behind them.
    make(
        Box(
            grid_w + 28,
            grid_h + 28,
            (18, 18, 28),
            W / 2,
            grid_top + grid_h / 2,
            alpha=190,
            border=3,
            border_colour=(75, 75, 95),
            radius=12,
        )
    )

    tile_boxes, tile_labels = [], []
    for i, tile in enumerate(tiles):
        x = grid_left + (i % cols) * (tile_w + gap_x) + tile_w / 2
        y = grid_top + (i // cols) * (tile_h + gap_y) + tile_h / 2
        tile_boxes.append(
            make(
                Box(
                    tile_w,
                    tile_h,
                    GREY,
                    x,
                    y,
                    alpha=18,
                    border=2,
                    border_colour=GREY,
                    radius=8,
                )
            )
        )
        tile_labels.append(
            make(
                Text("RANDOM" if tile == "Random" else title_of(tile), x, y, 23, WHITE)
            )
        )

    # Four coloured panels, arranged like a traditional platform-fighter lobby.
    panel_w, panel_h = 238, 278
    panel_positions = [
        (panel_w / 2 + 8, panel_h / 2 + 8),
        (W - panel_w / 2 - 8, panel_h / 2 + 8),
        (panel_w / 2 + 8, H - panel_h / 2 - 8),
        (W - panel_w / 2 - 8, H - panel_h / 2 - 8),
    ]
    panels, panel_headers, panel_devices, panel_status, panel_names, panel_art = (
        [],
        [],
        [],
        [],
        [],
        [],
    )
    panel_y = [p[1] for p in panel_positions]
    join_age = [999] * MAX_PLAYERS

    for slot, (px, py) in enumerate(panel_positions):
        panels.append(
            make(
                Box(
                    panel_w,
                    panel_h,
                    (95, 95, 105),
                    px,
                    -panel_h,
                    alpha=90,
                    border=4,
                    border_colour=PLAYER_COLOURS[slot],
                    radius=18,
                )
            )
        )
        panel_headers.append(
            make(
                Text(
                    f"P{slot + 1}",
                    px,
                    -panel_h + 34,
                    30,
                    PLAYER_COLOURS[slot],
                    outline=2,
                )
            )
        )
        panel_devices.append(make(Text("", px, -panel_h + 72, 18, GREY)))
        panel_names.append(make(Text("NOT JOINED", px, -panel_h + 218, 25, GREY)))
        panel_status.append(make(Text("Press to join", px, -panel_h + 250, 18, GREY)))
        panel_art.append(None)
        if ms.records.crown_slot == slot:
            make(ms.Crown(px - panel_w / 2 + 25, py - panel_h / 2 + 25, 30))

    ready_box = make(
        Box(
            W * 0.72,
            88,
            (24, 24, 38),
            W + W * 0.4,
            H / 2,
            alpha=245,
            border=4,
            border_colour=GREEN,
            radius=12,
        )
    )
    ready_text = make(
        Text("READY TO START  -  PRESS START", W + W * 0.4, H / 2, 34, GREEN, outline=2)
    )
    joined = {}

    def free_slot():
        return next((s for s in range(MAX_PLAYERS) if s not in joined), None)

    def join_prompt(slot):
        keys = settings.keyboard[slot]
        key = keys["jump"] or keys["light"]
        return f"Press {key_label(key)} to join" if key else "Press A to join"

    def move_cursor(p, action):
        i = p["cursor"]
        if action == "left":
            i = (i - 1) % count
        elif action == "right":
            i = (i + 1) % count
        elif action == "down":
            i = i + cols if i + cols < count else i % cols
        elif action == "up":
            i = i - cols if i - cols >= 0 else i + cols * ((count - 1 - i) // cols)
        p["cursor"] = i

    def finish():
        picks = []
        for slot in sorted(joined):
            tile = tiles[joined[slot]["cursor"]]
            if tile == "Random":
                tile = names[random_number(0, len(names) - 1)]
            picks.append(
                {"slot": slot, "character": tile, "device": joined[slot]["device"]}
            )
        return picks

    def set_art(slot, tile):
        old = panel_art[slot]
        if old is not None:
            old.delete()
            panel_art[slot] = None
        art = art_of(tile)
        if tile == "Random":
            # Give Random its own key-art-style placeholder instead of leaving
            # the character preview area empty.
            panel_art[slot] = make(
                Text(
                    "?",
                    panel_positions[slot][0],
                    panel_y[slot] + 25,
                    150,
                    GOLD,
                    outline=6,
                )
            )
        elif art:
            try:
                panel_art[slot] = make(
                    Sprite(art, panel_positions[slot][0], panel_y[slot] + 25, size=300)
                )
                panel_art[slot].fixed = True
            except FileNotFoundError:
                panel_art[slot] = None

    def refresh():
        ready = all_ready()
        occupied_tiles = {}
        for slot, p in joined.items():
            occupied_tiles.setdefault(p["cursor"], []).append(slot)

        for i, box in enumerate(tile_boxes):
            users = occupied_tiles.get(i, [])
            colour = PLAYER_COLOURS[users[0]] if users else (100, 100, 110)
            box.colour = box.border_colour = colour
            box.alpha, box.border = (75, 4) if users else (18, 2)
            tile_labels[i].colour = WHITE if users else GREY

        for slot in range(MAX_PLAYERS):
            p = joined.get(slot)
            target_y = panel_positions[slot][1]
            if p is None:
                join_age[slot] = 999
                panel_y[slot] += (target_y - panel_y[slot]) * 0.25
                panels[slot].colour = (85, 85, 95)
                panels[slot].border_colour = (90, 90, 100)
                panels[slot].alpha = 65
                panel_names[slot].text = "NOT JOINED"
                panel_names[slot].colour = GREY
                panel_devices[slot].text = ""
                panel_status[slot].text = join_prompt(slot)
                panel_status[slot].colour = GREY
                if panel_art[slot] is not None:
                    panel_art[slot].visible = False
            else:
                join_age[slot] = min(join_age[slot] + 1, 20)
                # Panels drop in from above when a player joins, then settle into their corner.
                progress = min(1.0, join_age[slot] / 18)
                eased = 1 - (1 - progress) ** 3
                panel_y[slot] = -panel_h + (target_y + panel_h) * eased
                colour = PLAYER_COLOURS[slot]
                panels[slot].colour = panels[slot].border_colour = colour
                panels[slot].alpha = 65 if p["locked"] else 38
                tile = tiles[p["cursor"]]
                panel_names[slot].text = title_of(tile)
                panel_names[slot].colour = WHITE
                panel_devices[slot].text = (
                    "KEYBOARD"
                    if p["device"][0] == "profile"
                    else Remote.label(p["device"][1])
                    if p["device"][0] == "remote"
                    else f"CONTROLLER {p['device'][1] + 1}"
                )
                panel_status[slot].text = "READY" if p["locked"] else "PICK A FIGHTER"
                panel_status[slot].colour = GREEN if p["locked"] else GREY
                if panel_art[slot] is None or getattr(
                    panel_art[slot], "_indigo_art", None
                ) != art_of(tile):
                    set_art(slot, tile)
                    if panel_art[slot] is not None:
                        panel_art[slot]._indigo_art = art_of(tile)
                if panel_art[slot] is not None:
                    panel_art[slot].visible = True
                    panel_art[slot].x = panel_positions[slot][0]
                    panel_art[slot].y = panel_y[slot] + 25

            offset = panel_y[slot] - target_y
            panels[slot].y = panel_y[slot]
            panel_headers[slot].y = panel_y[slot] - panel_h / 2 + 28
            panel_devices[slot].y = panel_y[slot] - panel_h / 2 + 58
            panel_names[slot].y = panel_y[slot] + panel_h / 2 - 48
            panel_status[slot].y = panel_y[slot] + panel_h / 2 - 20
            panel_headers[slot].x = panel_devices[slot].x = panel_names[
                slot
            ].x = panel_status[slot].x = panel_positions[slot][0]

        if ready:
            ready_box.x += (W / 2 - ready_box.x) * 0.22
            ready_text.x = ready_box.x
            ready_box.visible = ready_text.visible = True
        else:
            ready_box.x = W + W * 0.4
            ready_text.x = ready_box.x
            ready_box.visible = ready_text.visible = False

    nav = Nav(settings, profiles=True)
    result, done = None, False
    refresh()
    while Screen.running and not done:
        await Screen.update()
        for device, action in nav.poll():
            kind = device[0]
            if kind == "key":
                if action == "back":
                    done = True
                elif action == "start" and all_ready():
                    result, done = finish(), True
                continue

            slot = next((s for s, p in joined.items() if p["device"] == device), None)
            if slot is None:
                if action == "confirm":
                    slot = device[1] if kind == "profile" else free_slot()
                    if slot is not None and slot not in joined:
                        joined[slot] = {
                            "device": device,
                            "cursor": slot % len(names),
                            "locked": False,
                        }
                        join_age[slot] = 0
                        set_art(slot, tiles[joined[slot]["cursor"]])
                elif action == "back" and not joined:
                    done = True
                continue

            p = joined[slot]
            if action in _DIRS and not p["locked"]:
                move_cursor(p, action)
            elif action == "confirm":
                if not p["locked"]:
                    p["locked"] = True
                elif all_ready():
                    result, done = finish(), True
            elif action == "start" and all_ready():
                result, done = finish(), True
            elif action == "back":
                if p["locked"]:
                    p["locked"] = False
                else:
                    del joined[slot]
                    if panel_art[slot] is not None:
                        panel_art[slot].delete()
                        panel_art[slot] = None
            if done:
                break
        refresh()

    for sprite in sprites:
        try:
            sprite.delete()
        except (ValueError, AttributeError):
            pass
    return result
