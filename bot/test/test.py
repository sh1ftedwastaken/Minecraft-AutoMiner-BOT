from math import floor

import minescript as m
from bot.pathing import planner
 
player_pos = map(floor, m.player().position)
px, py, pz = player_pos
m.echo(planner.find_path("astar", (px, py, pz)))