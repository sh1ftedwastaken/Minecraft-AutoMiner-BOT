from math import floor

import minescript as m
from bot.pathing import planner
from bot.core import motion

x, y, z = m.player().position
motion.aim_at(x, y + 3, z + 4)

# hand = m.hand