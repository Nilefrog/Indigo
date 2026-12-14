from indigo.Controls import Settings
from indigo.game.controls import P1_CONTROLS, P2_CONTROLS, PAD_CONTROLS

# Every player slot gets its OWN copy of these, which the Settings menu can change. Players 3 and 4 have no keyboard keys by default
# (they are controller players until you bind some in Settings > Controls), and the choices are saved to settings.json.
settings = Settings(default_keys=[P1_CONTROLS, P2_CONTROLS], default_pad=PAD_CONTROLS)
settings.apply()

# Everything that can change how a fight plays out. Online, players must have identical copies or the fights would drift apart.
