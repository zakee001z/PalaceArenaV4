"""One unified roster. Move names and balancing numbers live in combat_config.py."""
from combat_config import ROLES,WEAPONS,SPEEDS,HEALTH,POWERS,ARMOR,MOVE_IDS,MOVE_TITLES
NAMES=['AUREN', 'TAREK', 'NYRA', 'SEIRAN', 'JORIN', 'NOCT', 'RIVEN', 'KAEL', 'ZEPHYR', 'DAIGO', 'MIRA', 'AKARI', 'ELARA', 'SEREN']
KEYS=['auren', 'tarek', 'nyra', 'seiran', 'jorin', 'noct', 'riven', 'kael', 'zephyr', 'daigo', 'mira', 'akari', 'elara', 'seren']
ARCHETYPES=[0, 1, 2, 1, 0, 0, 2, 2, 0, 1, 0, 0, 2, 2]
CHAINS=[('J', 'J', 'K'),
 ('K', 'K', 'J'),
 ('J', 'K', 'J'),
 ('J', 'K', 'K'),
 ('K', 'J', 'J'),
 ('J', 'J', 'J'),
 ('K', 'J', 'K'),
 ('K', 'K', 'K'),
 ('J', 'J', 'J', 'K'),
 ('J', 'K', 'K', 'J'),
 ('K', 'J', 'J', 'K'),
 ('J', 'K', 'J', 'K'),
 ('K', 'J', 'K', 'J'),
 ('K', 'K', 'K', 'J')]
TAGLINES=['THE EMBER FIST',
 'THE IRON TIDE',
 'THE JADE BLADE',
 'MIDNIGHT STRATEGIST',
 'THE IVORY CRANE',
 'SILVER SHADOW',
 'THE AMBER SPARK',
 'LAVENDER TEMPEST',
 'EMERALD REVERIE',
 'THE OBSIDIAN DRAGON',
 'THE BURGUNDY PHOENIX',
 'RUBY EMPRESS',
 'THE ROSE TEMPEST',
 'THE GOLDEN LOTUS']

ROSTER=[]
for i,name in enumerate(NAMES):
    moves=dict(zip(MOVE_IDS,MOVE_TITLES[i]))
    ROSTER.append(dict(name=name,style=ROLES[i],weapon=WEAPONS[i],speed=SPEEDS[i],hp=HEALTH[i],power=POWERS[i],armor=ARMOR[i],asset="roster_"+KEYS[i],combat_asset="combat_"+KEYS[i],archetype=ARCHETYPES[i],chain=CHAINS[i],tagline=TAGLINES[i],moves=moves,combos=tuple(moves[m] for m in [6,3,7,8])))
