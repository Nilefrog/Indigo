import os
import time
import zlib

import pygame

import indigo.game.game as _game
from indigo import MatchSystem as ms
from indigo import Network
from indigo.Controls import ACTIONS, PLAYER_COLOURS
from indigo.game.map import MAPS
from indigo.game.settings import settings
from indigo.GameSnake import Gamepad, Keyboard, Mouse, Screen, Text
from indigo.Menus import MENU_BG, Item, Menu

_HERE = os.path.dirname(os.path.abspath(__file__))
ONLINE_BUILD = Network.build_id(
    [
        os.path.join(_HERE, f)
        for f in (
            "Platform_Fighter.py",
            "GameSnake.py",
            "MatchSystem.py",
            "../characters/characters.py",
            "../characters/sys.py",
            "../characters/casino.py",
            "combat/hitbox.py",
            "player.py",
            "game.py",
        )
    ]
)

# ONLINE PLAY
#   Lockstep: every computer runs this whole simulation, and only the BUTTONS cross the internet (see Network.py).
#   For that to work the simulation must do exactly the same thing everywhere, so:
#     - anything random that affects the fight uses sim_rng (seeded the same for everyone), never random_float()
#     - every player reads buttons through player.net (a NetInput) instead of the keyboard
#   A fingerprint of the fight is compared every half second; if two computers ever disagree, the _game.match is stopped.


class NetInput:
    """One player's buttons for the current frame, as bit masks (bit i = ACTIONS[i])."""

    def __init__(self):
        self.h = 0  # held
        self.p = 0  # pressed this frame

    def held(self, action):
        return bool(self.h >> ACTIONS.index(action) & 1)

    def pressed(self, action):
        return bool(self.p >> ACTIONS.index(action) & 1)


_online_pending_pressed = 0
_online_pending_escape = False


# Keyboard events can arrive while wait_for_bundle() is waiting for the other _game.players.
# Screen._read_events() normally stores KEYDOWN events for one frame, but the next
# Screen.update() clears that set before sample_local_input() can see it. Keep those
# events separately so short taps are not lost during online play.


def _read_online_wait_events():
    """Read window events while waiting, preserving keyboard presses for the next input frame."""
    global _online_pending_pressed, _online_pending_escape

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            Screen.running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                _online_pending_escape = True

            # Convert this physical key press to the local player's configured action.
            # Ignore key-repeat events: holding a key must not create repeated presses.
            if not getattr(event, "repeat", False):
                for bit, action in enumerate(ACTIONS):
                    key = settings.keyboard[0].get(action)
                    if not key:
                        continue
                    try:
                        key_code = pygame.key.key_code(
                            key.lower().replace(" arrow", "")
                        )
                    except ValueError:
                        continue
                    if event.key == key_code:
                        _online_pending_pressed |= 1 << bit

        Keyboard._handle(event)
        Mouse._handle(event)


def sample_local_input():
    """This computer's buttons right now. Online you always use your Player 1 keyboard layout + your first controller."""
    global _online_pending_pressed

    held = 0
    pressed = _online_pending_pressed
    _online_pending_pressed = 0
    keys, layout = settings.keyboard[0], settings.pad[0]
    pad = 0 if Gamepad.count > 0 else None
    for bit, action in enumerate(ACTIONS):
        key = keys.get(action)
        if key:
            if Keyboard.held(key):
                held |= 1 << bit
            if Keyboard.pressed(key):
                pressed |= 1 << bit
        button = layout.get(action)
        if pad is not None and button is not None:
            if Gamepad.held(pad, button):
                held |= 1 << bit
            if Gamepad.pressed(pad, button):
                pressed |= 1 << bit
    return held, pressed


def state_hash():
    rows = [
        (p.slot, round(p.x, 2), round(p.y, 2), round(p.health, 2), p.stats.stocks)
        for p in _game.players
    ]
    return zlib.crc32(repr(rows).encode())


def forfeit(slot, name):
    """Somebody left the match: they are out, and if only one fighter is left that fighter wins."""
    player = next((p for p in _game.players if p.slot == slot), None)
    if player is None or _game.match.finishing:
        return
    player.stats.stocks = 0
    _game.ui.feed.add(f"{name} left the match", (255, 110, 110))
    _game.eliminate(player)
    _game.match.out_counter += 1
    if len(_game.players) == 1:
        _game.finish_match([_game.players[0].stats.slot])


def wait_for_bundle(client, frame, waiting):
    """Blocks until everybody's buttons for this frame have arrived. Returns None if the connection died / timed out."""
    started = time.time()
    while Screen.running:
        bundle = client.take_bundle(frame)
        if bundle is not None:
            waiting.hide()
            return bundle
        if not client.connected or client.desync_frame is not None:
            return None
        waited = time.time() - started
        if waited > Network.WAIT_TIMEOUT:
            return None
        _read_online_wait_events()  # keep the window alive and preserve key presses for the next input frame
        if waited > 0.3:
            waiting.show()
            Screen._show_frame(False)
        else:
            time.sleep(0.001)
    return None


async def run_online_match(client, delay, names):
    """Plays one online match. Returns (outcome, MatchResult or None). Outcome: done / left / lost / desync / quit."""
    global _online_pending_pressed, _online_pending_escape

    _online_pending_pressed = 0
    _online_pending_escape = False
    frame = 0
    ms.State.frame = 0
    client.clear_match_state()
    for f in range(
        delay
    ):  # nobody can have pressed anything yet: the first frames are neutral
        client.send_input(f, 0, 0)
    _game.update_ui(0)
    await ms.countdown(lambda: _game.update_ui(0))
    waiting = Text(
        "Waiting for other players...", Screen.width / 2, 110, 34, "white", outline=3
    )
    waiting.hide()
    leave_armed = 0
    try:
        while Screen.running:
            held, pressed = sample_local_input()
            client.send_input(frame + delay, held, pressed)

            escape_pressed = Keyboard.pressed("escape") or _online_pending_escape
            _online_pending_escape = False
            if escape_pressed or Gamepad.pressed(
                0, "start"
            ):  # no pausing online, so Esc twice leaves instead
                if leave_armed:
                    client.send({"t": "leave_match"})
                    return "left", None
                leave_armed = 240
                _game.ui.banner.show(
                    "Press ESC again to leave the match", 150, (255, 120, 120)
                )
            if leave_armed:
                leave_armed -= 1

            bundle = wait_for_bundle(client, frame, waiting)
            if bundle is None:
                if client.desync_frame is not None:
                    return "desync", None
                return (
                    "lost" if not client.connected or Screen.running else "quit"
                ), None
            for p in _game.players:
                row = bundle["i"].get(str(p.slot), (0, 0))
                p.net.h, p.net.p = row[0], row[1]
            for slot in bundle.get("left", []):
                forfeit(slot, names.get(slot, f"P{slot + 1}"))

            _game.step_game(frame, not _game.match.finishing)
            frame += 1
            ms.State.frame = frame
            if not _game.match.finishing:
                _game.check_time_up(frame)
            if frame % 30 == 0:
                client.send({"t": "hash", "f": frame, "h": state_hash()})
            _game.update_ui(frame)
            await Screen.update()

            if _game.match.finishing:
                _game.match.finishing -= 1
                if _game.match.finishing == 0:
                    return "done", _game.build_result(frame)
        return "quit", None
    finally:
        Screen.fps = 60
        waiting.delete()
        for p in _game.players:
            p.visible = True


async def play_online_match(client, payload):
    """Called by the online lobby when the host starts a match. Returns True if this player wants a rematch."""
    online_rules = ms.Rules()
    online_rules.load(payload["rules"])
    entries = [
        {"slot": e["slot"], "character": e["character"]} for e in payload["entries"]
    ]
    names = {e["slot"]: e["name"] for e in payload["entries"]}
    map_index = payload["map"] if 0 <= payload["map"] < len(MAPS) else 0
    await _game.start_match(
        entries,
        online_rules,
        map_index,
        online={"seed": payload["seed"], "names": names},
    )
    outcome, result = await run_online_match(client, payload["delay"], names)
    _game.end_match()
    Screen.background = MENU_BG
    if outcome == "done":
        client.send({"t": "match_done"})
        result.map_name = MAPS[map_index]["name"]
        return (
            await ms.results_screen(result, PLAYER_COLOURS) == "rematch"
        )  # (no lifetime wins / crown online: seats aren't people)
    if outcome in ("desync", "lost"):
        client.send({"t": "leave_match"})
        why = (
            "The two games stopped agreeing with each other. Make sure everyone has the same files (and OS)."
            if outcome == "desync"
            else "The connection to the server was lost."
        )
        await Menu(
            "Match ended",
            [Item("OK", result="ok")],
            subtitle=why,
            spacing=68,
            width=420,
            back_result="ok",
        ).run()
    return False
