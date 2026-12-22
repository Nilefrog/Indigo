import indigo.game.combat.projectile as _projectile
import indigo.game.game as _game
from indigo import MatchSystem as ms
from indigo.characters.characters import CHARACTERS
from indigo.Controls import MAX_PLAYERS
from indigo.game.dummy import DUMMY_BEHAVIOURS
from indigo.game.map import MAPS
from indigo.game.settings import settings
from indigo.GameSnake import Box, Gamepad, Keyboard, Particles, Screen, Text
from indigo.Menus import MENU_BG, Item, Menu, character_select

# ==========================================================
# TRAINING MODE
#   Same fight code as a normal match (_game.start_match / _game.step_game), but: nobody loses stocks, there is no clock or results
#   screen, nothing is saved, and a Dummy stands in for the opponent. The combo counter hooks in through training_on_hit().
# ==========================================================

TRAINING_COMBO_GAP = 60  # frames between hits before it counts as a NEW combo
TRAINING_AUTO_RESET = (
    120  # frames without being hit before the dummy's damage goes back to the preset
)
TRAINING_DAMAGES = [0, 25, 50, 100, 150, 200, 300]


def training_on_hit(attacker, target, dealt):
    """Called from Hitbox.hit every time damage lands."""
    if (
        not _game.training.active
        or target is not _game.training.dummy
        or attacker is _game.training.dummy
    ):
        return
    if _game.training.since_hit > TRAINING_COMBO_GAP:
        _game.training.combo, _game.training.combo_damage = 0, 0.0
    _game.training.combo += 1
    _game.training.combo_damage += dealt
    _game.training.last_hit = dealt
    _game.training.since_hit = 0
    _game.training.best = max(_game.training.best, _game.training.combo)


def training_reset():
    """Everyone back to their spawn point, _projectile.projectiles gone, dummy back to its preset damage."""
    for proj in _projectile.projectiles[:]:
        cleanup = getattr(proj, "_remove", None)
        if callable(cleanup):
            cleanup()
        else:
            hitbox = getattr(proj, "hitbox", None)
            if hitbox is not None:
                hitbox.delete()
            if proj in _projectile.projectiles:
                _projectile.projectiles.remove(proj)
    for p in _game.players:
        px, py = _game.level.find(p.spawnIcon)[0]
        p.reset_state()
        p.go_to(px, py)
        p.facing = 1 if p.x < _game.level.width / 2 else -1
        p.health = _game.training.reset_damage if p is _game.training.dummy else 0
    Particles.clear()
    _game.training.combo, _game.training.combo_damage, _game.training.since_hit = (
        0,
        0.0,
        999,
    )


def training_reset_requested():
    return Keyboard.pressed("r") or any(
        p.pad is not None and Gamepad.pressed(p.pad, "back") for p in _game.players
    )


async def training_pause_menu():
    """Returns resume / reset / select / map / quit."""
    dim = Box(
        Screen.width,
        Screen.height,
        "black",
        Screen.width / 2,
        Screen.height / 2,
        alpha=170,
    )

    def cycle(options, current, step):
        return (
            options[(options.index(current) + step) % len(options)]
            if current in options
            else options[0]
        )

    def set_behaviour(step):
        _game.training.behaviour = cycle(
            DUMMY_BEHAVIOURS, _game.training.behaviour, step
        )
        _game.training.dummy.behaviour = _game.training.behaviour

    def set_damage(step):
        _game.training.reset_damage = cycle(
            TRAINING_DAMAGES, _game.training.reset_damage, step
        )
        _game.training.dummy.health = _game.training.reset_damage

    def toggle_auto(step):
        _game.training.auto_reset = not _game.training.auto_reset

    items = [Item("Resume", result="resume"), Item("Reset Positions", result="reset")]
    if _game.training.dummy is not None:
        for label, value, change in (
            ("Dummy Behaviour", lambda: _game.training.behaviour, set_behaviour),
            ("Dummy Damage", lambda: f"{_game.training.reset_damage}%", set_damage),
            (
                "Auto-Reset Damage",
                lambda: "On" if _game.training.auto_reset else "Off",
                toggle_auto,
            ),
        ):
            items.append(
                Item(
                    label,
                    value=value,
                    on_left=lambda c=change: c(-1),
                    on_right=lambda c=change: c(1),
                )
            )
    items += [
        Item("Change Fighter", result="select"),
        Item("Change Map", result="map"),
        Item("Quit to Menu", result="quit"),
    ]
    result = await Menu(
        "Training",
        items,
        hint="Left / Right: change     Esc to resume",
        spacing=56,
        width=620,
        back_result="resume",
    ).run()
    dim.delete()
    return result or "quit"


async def start_training(entries, map_index):
    rules = ms.Rules()
    rules.mode, rules.stocks, rules.minutes, rules.shield, rules.sudden_death = (
        "Stock",
        10,
        0,
        0,
        False,
    )
    entries = list(entries)
    free = next(
        (s for s in range(MAX_PLAYERS) if s not in {e["slot"] for e in entries}), None
    )
    _game.training.active, _game.training.dummy = True, None
    (
        _game.training.combo,
        _game.training.combo_damage,
        _game.training.last_hit,
        _game.training.best,
        _game.training.since_hit,
    ) = 0, 0.0, 0.0, 0, 999
    if free is not None:  # (with four humans there's no seat left for the dummy)
        entries.append({"slot": free, "character": "Dummy", "dummy": True})
    await _game.start_match(entries, rules, map_index)
    _game.training.hud = [Text("", 0, 0, 28, "white", outline=3) for _ in range(4)]
    _game.training.hud.append(
        Text(
            "R / Back: reset     Esc / Start: training menu",
            Screen.width / 2,
            66,
            20,
            (140, 140, 170),
            outline=1,
        )
    )
    if _game.training.dummy is not None:
        _game.training.dummy.behaviour = _game.training.behaviour
        _game.training.dummy.health = _game.training.reset_damage


def training_update_ui(frame):
    _game.update_ui(frame)
    d = _game.training.dummy
    for p in _game.players:
        _game.stock_hud[p.slot].text = d.behaviour.upper() if p is d else ""
    if d is not None:
        _game.hud[d.slot].text = f"DUMMY  {int(d.health)}%"
    _game.ui.clock.text.text = "TRAINING"
    combo_on = (
        _game.training.since_hit <= TRAINING_COMBO_GAP and _game.training.combo > 1
    )
    lines = (
        f"HITS  {_game.training.combo}",
        f"COMBO DAMAGE  {int(_game.training.combo_damage)}",
        f"LAST HIT  {int(_game.training.last_hit)}",
        f"BEST COMBO  {_game.training.best} HITS",
    )
    for i, (t, line) in enumerate(zip(_game.training.hud, lines)):
        t.text = line
        t.colour = ms.GOLD if combo_on and i < 2 else "white"
        t.x, t.y = 18 + t.width / 2, 30 + i * 32


async def run_training():
    """Plays until the player picks something that leaves training. Returns 'select', 'map' or 'quit'."""
    frame = 0
    ms.State.frame = 0
    training_update_ui(0)
    try:
        while Screen.running:
            if _game.pause_requested():
                choice = await training_pause_menu()
                if choice in ("select", "map", "quit"):
                    return choice
                if choice == "reset":
                    training_reset()
                await (
                    Screen.update()
                )  # the button that closed the menu mustn't also jump or attack
            if training_reset_requested():
                training_reset()
            if _game.training.dummy is not None:
                _game.training.dummy.think(_game.others(_game.training.dummy))
            _game.step_game(frame, True)
            frame += 1
            ms.State.frame = frame
            _game.training.since_hit += 1
            if (
                _game.training.auto_reset
                and _game.training.since_hit == TRAINING_AUTO_RESET
                and _game.training.dummy is not None
            ):
                _game.training.dummy.health = _game.training.reset_damage
            training_update_ui(frame)
            await Screen.update()
        return "quit"
    finally:
        Screen.fps = 60
        for p in _game.players:
            p.visible = True


async def training_mode():
    """Fighter -> map -> practice. Returns to the main menu when the player quits."""
    pick = lambda: character_select(
        settings, CHARACTERS, min_players=1, title="Training - Choose Your Fighter"
    )
    entries = await pick()
    step = "map"
    while entries and Screen.running:
        if step == "map":
            picked = await ms.map_select(MAPS, ms.records.map_choice)
            if picked is None:  # backed out: pick fighters again
                entries = await pick()
                continue
            ms.records.set_map_choice(picked[0])
            map_index, step = picked[1], "play"
        await start_training(entries, map_index)
        outcome = await run_training()
        _game.end_match()
        Screen.background = MENU_BG
        if outcome == "select":
            entries, step = await pick(), "map"
        elif outcome == "map":
            step = "map"
        else:
            break
