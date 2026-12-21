import minescript as m
from bot.core.player_class import get_player

# Player tracker initialization...
try:
    player = get_player()
    player.start()
except Exception as e:
    m.echo(f"{type(e)} Error: {e}")
