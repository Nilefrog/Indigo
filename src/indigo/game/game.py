from types import SimpleNamespace

from indigo import MatchSystem as ms
from indigo.characters.sys import clear_glitch
from indigo.characters.casino import gamble
from indigo.characters.characters import CHARACTERS
from indigo.characters.slice import Slice
from indigo.characters.the_watcher import player_fits, portal_transit
from indigo.Controls import PLAYER_COLOURS
from indigo.game.combat.projectile import projectiles
from indigo.game.dummy import DUMMY_BEHAVIOURS, Dummy
from indigo.game.map import MAPS, allLegends, allLevels, load_level
from indigo.game.online import ONLINE_BUILD, NetInput, play_online_match
from indigo.game.rng import sim_rng
from indigo.game.settings import settings
from indigo.game.training import training_mode
from indigo.GameSnake import (
    Box,
    Gamepad,
    Keyboard,
    Particles,
    Screen,
    Sound,
    Stage,
    Text,
)
from indigo.Menus import MENU_BG, character_select, main_menu, pause_menu
from indigo.OnlineMenus import online_menu
from indigo.Remote import Remote

MATCH_BG = (
    Screen.background
)  # the colour fights are played on (the menus use their own)
level = None  # current TileMap, set when a match starts
players = []  # fighters still IN the match (eliminated ones are removed)
hud = {}  # slot -> damage counter, along the bottom of the screen
stock_hud = {}  # slot -> "STOCKS 3" / "SCORE 2" under the damage counter
hud_panels = {}
hud_panel_targets = {}
tags = {}  # slot -> the little "P(whatever)" floating above each player's head
crowns = {}  # slot -> the crown above whoever won the last match
all_stats = []  # every fighter's stats, including eliminated ones
camera_zone = None
focus = None
ui = SimpleNamespace(feed=None, banner=None, clock=None)
match = SimpleNamespace(
    rules=ms.Rules(), sd=False, out_counter=0, finishing=0, winners=[]
)
training = SimpleNamespace(
    active=False,
    dummy=None,
    hud=[],
    behaviour=DUMMY_BEHAVIOURS[0],
    reset_damage=0,
    auto_reset=True,  # (these three are remembered between sessions)
    combo=0,
    combo_damage=0.0,
    last_hit=0.0,
    best=0,
    since_hit=999,
)


def others(player):  # everyone a player's attacks can hit, including paired inactive bodies
    targets = []
    for fighter in players:
        if fighter is player:
            continue
        targets.append(fighter)
        partner = getattr(fighter, "inactive_partner", None)
        if partner is not None:
            targets.append(partner)
    return targets


async def start_match(entries, rules, map_index=0, online=None):
    """entries comes straight from character_select(). online = None for a local match, or {'seed':..., 'names': {slot: name}}"""
    global \
        level, \
        players, \
        hud, \
        stock_hud, \
        hud_panels, \
        hud_panel_targets, \
        tags, \
        crowns, \
        all_stats, \
        camera_zone, \
        focus
    Screen.background = MATCH_BG
    Particles.clear()
    level = load_level(map_index + 1, allLevels, allLegends)
    match.rules, match.sd, match.out_counter, match.finishing, match.winners = (
        rules,
        False,
        0,
        0,
        [],
    )
    ms.State.frame = 0
    sim_rng.seed(online["seed"] if online else None)
    names = online["names"] if online else {}

    players, hud, stock_hud, hud_panels, hud_panel_targets, tags, crowns, all_stats = (
        [],
        {},
        {},
        {},
        {},
        {},
        {},
        [],
    )
    for entry in entries:
        slot, device = entry["slot"], entry.get("device")
        if entry.get("dummy"):  # training: the practice partner
            player = Dummy(level, "player", 0, 0, spawnIcon=str(slot + 1), slot=slot)
            training.dummy = player
        else:
            if online:
                controls, pad = None, None  # buttons come from the network instead
            else:
                if device[0] == "profile":
                    controls, pad = settings.keyboard[slot], None
                elif (
                    device[0] == "remote"
                ):  # a phone: its buttons are read through player.remote
                    controls, pad = None, None
                else:
                    controls, pad = None, device[1]
            player = CHARACTERS[entry["character"]](
                level,
                "player",
                0,
                0,
                spawnIcon=str(slot + 1),
                controls=controls,
                pad=pad,
                pad_controls=settings.pad[slot],
                slot=slot,
            )
        if online:
            player.net = NetInput()
        if (
            (not online)
            and (not entry.get("dummy"))
            and device is not None
            and device[0] == "remote"
        ):
            player.remote = device[1]
            Remote.assign(
                device[1], slot, PLAYER_COLOURS[slot]
            )  # the phone shows which player it is
        player.facing = (
            1 if player.x < level.width / 2 else -1
        )  # everyone starts looking towards the middle
        player.health = rules.start_damage
        player.stats = ms.PlayerStats(
            slot,
            str(entry["character"]),
            PLAYER_COLOURS[slot],
            rules.stocks if rules.is_stock else 0,
        )
        if getattr(player, "eliminate_after_first_ko", False):
            player.stats.stocks = 1
        player.stats.invuln = 0
        inactive = getattr(player, "inactive_partner", None)
        if inactive is not None:
            inactive.facing = -player.facing
            inactive.go_to(player.x + 54 * player.facing, player.y)
        players.append(player)
        all_stats.append(player.stats)

    for i, player in enumerate(players):
        slot = player.slot
        colour = PLAYER_COLOURS[slot]
        hud_x = Screen.width * (i + 1) / (len(players) + 1)
        hud_panel_targets[slot] = Screen.height - 48
        hud_panels[slot] = Box(
            220,
            104,
            (20, 20, 34),
            hud_x,
            Screen.height + 64,
            alpha=220,
            border=3,
            border_colour=colour,
            radius=14,
        )
        hud[slot] = Text("", hud_x, Screen.height - 40, 44, colour, outline=3)
        stock_hud[slot] = Text("", hud_x, Screen.height - 12, 22, colour, outline=2)
        player.make_hud(
            hud_x, Screen.height - 85
        )  # the character's own extra UI, just above the damage counter
        tags[slot] = Text(
            names.get(slot, "DUMMY" if isinstance(player, Dummy) else f"P{slot + 1}"),
            player.x,
            player.y - 28,
            22,
            colour,
            outline=2,
            fixed=False,
        )
        if (
            not online
            and ms.records.crown_slot == slot
            and not isinstance(player, Dummy)
        ):  # last match's winner wears the crown
            crowns[slot] = ms.Crown(player.x, player.y - 56, 30, fixed=False)

    ui.feed, ui.banner, ui.clock = ms.KillFeed(), ms.Banner(), ms.MatchClock()
    focus = CameraFocus()
    focus.track(players)
    camera_zone = level.zone()
    Stage.camera.go_to(focus.x, focus.y)
    Stage.camera.follow(focus, 100)
    Stage.camera.limit_to(camera_zone)
    Remote.set_in_match(
        True
    )  # phones switch from their menu buttons to the fight buttons
    await Screen.update()  # one frame to let the button that started the match pass, otherwise it would also pause / jump


def end_match():
    """Throws the whole fight away so the menus (and the next fight) start clean."""
    Remote.set_in_match(False)
    Remote.clear_assignments()
    global \
        level, \
        players, \
        hud, \
        stock_hud, \
        hud_panels, \
        hud_panel_targets, \
        tags, \
        crowns, \
        camera_zone
    if gamble.flip is not None:  # a big flip was still on screen when the match ended
        gamble.flip.delete()
    for player in players:
        player.cancel_attack()
        glitch_status = getattr(player, "_glitch_status", None)
        if glitch_status is not None:
            glitch_status.delete()
        player.cleanup()
        player.delete_hud()
        player.delete()
    for proj in projectiles[:]:
        cleanup = getattr(proj, "_remove", None)
        if callable(cleanup):
            cleanup()
        else:
            hitbox = getattr(proj, "hitbox", None)
            if hitbox is not None:
                hitbox.delete()
            if proj in projectiles:
                projectiles.remove(proj)
    projectiles.clear()
    for sprite in (
        list(hud_panels.values())
        + list(hud.values())
        + list(stock_hud.values())
        + list(tags.values())
        + list(crowns.values())
    ):
        sprite.delete()
    for helper in (ui.feed, ui.banner, ui.clock):
        if helper is not None:
            helper.delete()
    ui.feed = ui.banner = ui.clock = None
    for sprite in training.hud:
        sprite.delete()
    training.hud, training.active, training.dummy = [], False, None
    players, hud, stock_hud, hud_panels, hud_panel_targets, tags, crowns = (
        [],
        {},
        {},
        {},
        {},
        {},
        {},
    )
    Stage.camera.reset()
    camera_zone.delete()
    level.delete()
    del level  # so load_level knows there is no old level to delete next time
    Particles.clear()
    Screen.fps = 60


def pause_requested():
    if Keyboard.pressed("escape") or Remote.pause_pressed():
        return True
    return any(p.pad is not None and Gamepad.pressed(p.pad, "start") for p in players)


# ---------------- lives / knockouts ----------------


def stock_rules():
    """Stocks matter in Stock mode, and in Sudden Death (which is always one life each)."""
    return match.rules.is_stock or match.sd


def eliminate(player):
    """Out of lives: the fighter leaves the match (their stats stay for the results screen)."""
    player.stats.final_health = player.health
    player.stats.out_order = match.out_counter
    death_effects(player)
    player.cancel_attack()
    glitch_status = getattr(player, "_glitch_status", None)
    if glitch_status is not None:
        glitch_status.delete()
    player.cleanup()
    player.delete_hud()
    player.delete()
    players.remove(player)
    for other in players:
        other.on_enemy_death(player)
    slot = player.slot
    hud[slot].text = f"P{slot + 1}  OUT"
    hud[slot].colour = (120, 120, 120)
    stock_hud[slot].text = ""
    tags[slot].hide()
    if slot in crowns:
        crowns[slot].hide()


def begin_sudden_death(contenders):
    match.sd = True
    for p in contenders:
        p.stats.stocks = 1
        p.health = 300
        respawn(p)
    ui.banner.show("SUDDEN DEATH!", 150, (255, 70, 70))
    ui.feed.add("SUDDEN DEATH - one life each, 300% damage", (255, 90, 90))


def finish_match(winner_slots):
    match.finishing = 100  # a short slow motion "GAME!" before the results
    match.winners = winner_slots
    Screen.fps = 30
    if len(winner_slots) == 1:
        ui.banner.show("GAME!", 100, ms.GOLD)
    else:
        ui.banner.show("DRAW!", 100, "white")


def process_kos(ko_list):
    if training.active:  # training: no stocks, no stats, no results. Just come back.
        for p in ko_list:
            respawn(p)
            p.health = training.reset_damage if p is training.dummy else 0
        return
    doomed = []
    for p in ko_list:
        # Save the credited attacker before credit_ko clears last_attacker.
        killer_stats = p.stats.last_attacker
        recent_kill = (
            killer_stats is not None
            and killer_stats is not p.stats
            and ms.State.frame - p.stats.last_attacker_frame <= ms.CREDIT_FRAMES
        )
        for message, colour in ms.credit_ko(p.stats, stock_rules(), all_stats):
            ui.feed.add(message, colour)
        if recent_kill:
            killer = next(
                (fighter for fighter in players if fighter.stats is killer_stats), None
            )
            if killer is not None:
                # A credited kill removes every Glitched stack from the killer.
                clear_glitch(killer)
                if isinstance(killer, Slice):
                    killer.slice_charge = killer.CHARGE_MAX
        if getattr(p, "eliminate_after_first_ko", False) or (
            stock_rules() and p.stats.stocks <= 0
        ):
            doomed.append(p)
        else:
            respawn(p)
    if not doomed:
        return
    survivors = [p for p in players if p not in doomed]
    if not survivors:  # everybody went out on the same frame
        if match.rules.sudden_death:
            # The Fallen's one-stock passive is absolute, even in a simultaneous-KO sudden death.
            one_stock_out = [
                p for p in doomed if getattr(p, "eliminate_after_first_ko", False)
            ]
            for p in one_stock_out:
                eliminate(p)
            contenders = [p for p in doomed if p not in one_stock_out]
            if contenders:
                begin_sudden_death(contenders)
            else:
                finish_match([])
        else:
            for p in doomed:
                eliminate(p)
            finish_match([p.stats.slot for p in doomed])
        return
    for p in doomed:
        eliminate(p)
    match.out_counter += 1
    if len(players) == 1:
        finish_match([players[0].stats.slot])


def check_time_up(frame):
    limit = match.rules.time_limit_frames
    if not limit or match.sd or frame < limit:
        return
    front = ms.leaders(players, stock_rules())
    if len(front) == 1:
        finish_match([front[0].stats.slot])
    elif match.rules.sudden_death:
        for p in [p for p in players if p not in front]:
            eliminate(p)
        match.out_counter += 1
        begin_sudden_death(front)
    else:
        finish_match([p.stats.slot for p in front])


def build_result(frame):
    for p in players:
        p.stats.final_health = p.health
    ordered = ms.rank(all_stats, match.winners, match.rules.is_stock or match.sd)
    return ms.MatchResult(ordered, match.winners, match.rules, frame, match.sd)


# ---------------- the match ----------------


def step_game(frame, fighting):
    """One frame of the actual fight."""
    if (
        gamble.flip is not None
    ):  # Casino's big flip: the whole match is paused while it plays out
        gamble.flip.update()
    else:
        for p in players:
            before = (p.x, p.y)
            p.handle_movement(level)
            portal_transit(
                p, before[0], before[1], lambda x, y, p=p: player_fits(p, x, y)
            )

        for p in players:  # everyone decides their attack first
            p.attackChecks(others(p))
        for (
            p
        ) in players:  # then every move advances, so its fair (looking at you tristan)
            p.update_attack(others(p))

        for proj in projectiles[:]:  # copy, since update() removes finished projectiles
            proj.update(others(proj.owner), level)

    ko_list = [
        p
        for p in players
        if p.should_die()
        or p.force_ko
        or level.touching(p, "Z")
        or level.touching(p, "Q")
    ]  # TODO: Death Code #ALSO "Q" is used so that the Capt'n barrel isnt killed by the top blastzone
    if match.finishing:  # the match is already decided: just put people back, no stats
        for p in ko_list:
            respawn(p)
    elif ko_list:
        process_kos(ko_list)


def update_ui(frame):
    for p in players:
        s = p.stats
        if p.slot in hud_panels:
            panel = hud_panels[p.slot]
            panel.y += (hud_panel_targets[p.slot] - panel.y) * 0.2
            if abs(hud_panel_targets[p.slot] - panel.y) < 0.5:
                panel.y = hud_panel_targets[p.slot]
        intangible = getattr(p, "_sys_intangible", False)
        if s.invuln > 0:  # respawn shield: blink, count down
            s.invuln -= 1
            p.visible = (s.invuln == 0 or (s.invuln // 4) % 2 == 0) and not intangible
        else:
            p.visible = not intangible
        hud[p.slot].text = f"P{p.slot + 1}  {int(p.health)}%"
        if stock_rules():
            stock_hud[p.slot].text = f"STOCKS  {s.stocks}"
            stock_hud[p.slot].colour = (
                (255, 70, 70) if s.stocks == 1 else PLAYER_COLOURS[p.slot]
            )
        else:
            stock_hud[p.slot].text = f"SCORE  {s.score}"
        p.update_hud()
        glitch_status = getattr(p, "_glitch_status", None)
        if glitch_status is not None:
            glitch_status.update()
        inactive = getattr(p, "inactive_partner", None)
        if inactive is not None:
            inactive.visible = p.visible
        tags[p.slot].visible = not intangible
        tags[p.slot].go_to(p.x, p.y - 28)
        if p.slot in crowns:
            crowns[p.slot].visible = not intangible
            crowns[p.slot].go_to(p.x, p.y - 58)
    ui.feed.update()
    ui.banner.update()
    ui.clock.update(frame, match.rules.time_limit_frames, match.sd)
    if players:
        focus.track(players)


async def run_match():
    """Plays one match. Returns a MatchResult, or None if the players quit from the pause menu (or closed the window)."""
    frame = 0
    ms.State.frame = 0
    update_ui(0)
    await ms.countdown(lambda: update_ui(0))  # 3 - 2 - 1 - FIGHT!
    try:
        while Screen.running:
            if pause_requested():
                if await pause_menu() == "quit":
                    return None
                await Screen.update()  # same again: the button that closed the pause menu mustn't also jump or attack

            step_game(frame, not match.finishing)
            frame += 1
            ms.State.frame = frame
            if not match.finishing:
                check_time_up(frame)
            update_ui(frame)
            await Screen.update()

            if match.finishing:
                match.finishing -= 1
                if match.finishing == 0:
                    return build_result(frame)
        return None
    finally:
        Screen.fps = 60
        for p in players:
            p.visible = True


async def async_main():
    global rules  # (a few helpers read the match rules as a global)
    Screen.background = MENU_BG
    rules = ms.load_rules()
    while Screen.running:
        choice = await main_menu(settings)
        if choice == "online":
            await online_menu(
                settings, CHARACTERS, MAPS, rules, ONLINE_BUILD, play_online_match
            )
            Screen.background = MENU_BG
            continue
        if choice == "training":
            await training_mode()
            Screen.background = MENU_BG
            continue
        if choice != "play":
            break
        entries = await character_select(settings, CHARACTERS)
        step = "map"  # which screen comes next: "map" -> "rules" -> fight
        while entries and Screen.running:
            if step == "map":
                picked = await ms.map_select(MAPS, ms.records.map_choice)
                if picked is None:  # backed out: pick fighters again
                    entries = await character_select(settings, CHARACTERS)
                    continue
                ms.records.set_map_choice(picked[0])
                map_index = picked[1]
                step = "rules"
            if not await ms.rules_menu(
                rules, entries, PLAYER_COLOURS, MAPS[map_index]["name"]
            ):
                step = "map"  # backed out of the rules: pick the map again
                continue
            while (
                Screen.running
            ):  # one pass = one match (so "Rematch" is just another pass)
                await start_match(entries, rules, map_index)
                result = await run_match()
                end_match()
                Screen.background = MENU_BG
                if result is None:  # quit from the pause menu
                    entries = None
                    break
                result.map_name = MAPS[map_index]["name"]
                ms.records.award(result)  # wins + the crown
                action = await ms.results_screen(result, PLAYER_COLOURS)
                if action == "rematch":
                    continue
                if action == "select":
                    entries = await character_select(settings, CHARACTERS)
                    step = "map"
                elif action == "menu":
                    entries = None
                elif action == "map":
                    step = "map"
                break  # "rules" falls out to the rules menu again


def death_effects(player):
    # Added a fix cas particales wouldnt be visible if u died off the bottom
    death_x = min(player.x, Stage.camera.x + Screen.width / 2)
    death_y = min(player.y, Stage.camera.y + Screen.height / 2)

    print(f"Death particles triggered at ({death_x}, {death_y})")

    # Main Purple burst.
    Particles.burst(
        death_x,
        death_y,
        count=70,
        colour=(100, 50, 255),
        speed=(3, 12),
        life=(30, 60),
        size=(3, 7),
        gravity=0.15,
        drag=0.98,
    )

    # Bright Pink sparks.
    Particles.burst(
        death_x,
        death_y,
        count=35,
        colour=(255, 230, 230),
        speed=(4, 10),
        life=(20, 45),
        size=(2, 5),
        gravity=0.1,
        drag=0.98,
    )

    # Smaller Purple particles.
    Particles.burst(
        death_x,
        death_y,
        count=20,
        colour=(255, 0, 255),
        speed=(2, 7),
        life=(25, 50),
        size=(2, 4),
        gravity=0.2,
        drag=0.97,
    )

    Sound.play("Death Booble")
    Sound.play("Death sfx")


def respawn(player):
    death_effects(player)
    # Respawn the player.
    px, py = level.find(player.spawnIcon)[0]
    print(f"Respawn at spawn '{player.spawnIcon}', damage was {player.health}")

    player.reset_state()
    player.go_to(px, py)

    player.health = 0

    if getattr(player, "stats", None) is not None:
        player.stats.invuln = match.rules.shield_frames  # respawn shield
        player.stats.last_attacker = None

    for other in players:  # lets characters react to a death (Bombhead's fuse refills)
        if other is not player:
            other.on_enemy_death(player)


class CameraFocus:
    # Camera in the middle of all players
    def __init__(self):
        self.x = 0
        self.y = 0

    def track(self, players):
        if not players:
            return
        tracked = []
        for player in players:
            tracked.append(player)
            partner = getattr(player, "inactive_partner", None)
            if partner is not None:
                tracked.append(partner)
        self.x = sum(p.x for p in tracked) / len(tracked)
        self.y = sum(p.y for p in tracked) / len(tracked)
