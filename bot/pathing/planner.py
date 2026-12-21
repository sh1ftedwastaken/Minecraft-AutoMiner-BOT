"""Path computation and glass-tunnel construction for the bot pathing package."""

from __future__ import annotations

import sys
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import minescript as m

from bot.core import constants as C
from bot.core import minescript_extra as m_extra
from bot.pathing.voxel_grid_extraction import voxelGrid

_DIST_DIR = Path(__file__).resolve().parent / "dist"          # C++ binding
if str(_DIST_DIR) not in sys.path:
    sys.path.insert(0, str(_DIST_DIR))

import bot_pathing as pathfinding


Coord = tuple[int, int, int]

DEFAULT_ORE = f"{C.PLANNING_ORE}_ore"
GREEN_GLASS_BLOCK = "minecraft:green_stained_glass"
YELLOW_GLASS_BLOCK = "minecraft:yellow_stained_glass"
RED_GLASS_BLOCK = "minecraft:red_stained_glass"
AIR_BLOCK = "minecraft:air"
GREEN_GLASS_RETAIN = 4
YELLOW_GLASS_RETAIN = 2
COMMAND_FLUSH_INTERVAL = 128


class PathfindingError(RuntimeError):
    """Raised when a path request have a problem."""


@dataclass(frozen=True)
class PathResult:
    algorithm:str
    start:Coord
    end:Coord
    path:tuple[Coord, ...]
    min_y:int
    elapsed_seconds:float
    total_elapsed_seconds:float = 0.0
    radius:int = 0
    voxel_count:int = 0
    nodes_expanded:int = 0
    peak_frontier_size:int = 0
    cluster_coords:tuple[Coord, ...] = ()



# ------------------------------------------------------------------
# Pathfinding
# ------------------------------------------------------------------
def _as_coord(value) -> Coord:
    if len(value) != 3:
        raise PathfindingError(f"Expected 3 coordinates (x, y, z), but got {value!r}")
    return (int(value[0]), int(value[1]), int(value[2]))


def _in_bounds(position:Coord, min_pos:Coord, max_pos:Coord) -> bool:
    return all(
        min_pos[axis] <= position[axis] <= max_pos[axis]
        for axis in range(3)
    )


def format_coord(position:Coord) -> str:
    return f"({position[0]}, {position[1]}, {position[2]})"


def _create_pathfinder(ore:str = DEFAULT_ORE):
    voxel = voxelGrid(ore=ore)
    voxel_buffer, metadata = voxel.extract_voxel_grid()

    initial_pos, min_pos, max_pos = map(_as_coord, metadata)
    
    grid = pathfinding.VoxelGrid(
        voxel_buffer,
        (initial_pos, min_pos, max_pos),
    )

    return grid, voxel_buffer, initial_pos, min_pos, max_pos


def find_path(
    algorithm:str,
    start:Coord,
    target:Coord | None = None,
    *,
    ore:str = DEFAULT_ORE,
    benchmark:bool = False,
) -> PathResult:
    """Compute a path from ``start`` to ``target`` or the best ore cluster.

    Preprocessing runs on every call (it marks hazard blocks in the grid).
    ``cluster_coords`` on the returned ``PathResult`` always describes all ore
    cells of the best preprocessing cluster (sorted, ``()`` if none) - even
    when an explicit ``target`` is given and the path ends at that target
    instead of the cluster center.
    """
    if algorithm not in {"astar", "dijkstra"}:
        raise PathfindingError(f"Unknown algorithm: {algorithm}")

    start = _as_coord(start)
    total_started_at = time.perf_counter()

    m.echo(f"{m_extra.txt_clr('g')}Extracting {ore} voxel grid...")
    grid, _, initial_pos, min_pos, max_pos = _create_pathfinder(ore=ore)

    radius = max(
        abs(initial_pos[0] - min_pos[0]),
        abs(max_pos[0] - initial_pos[0]),
        abs(initial_pos[2] - min_pos[2]),
        abs(max_pos[2] - initial_pos[2]),
    )
    voxel_count = (
        (max_pos[0] - min_pos[0] + 1)
        * (max_pos[1] - min_pos[1] + 1)
        * (max_pos[2] - min_pos[2] + 1)
    )

    if not _in_bounds(start, min_pos, max_pos):
        raise PathfindingError(
            f"Start {format_coord(start)} is outside the voxel grid "
            f"{format_coord(min_pos)}..{format_coord(max_pos)}"
        )

    # This also preprocesses hazards and returns cluster center + member coords
    cluster_extraction = grid.extractPreProcessVoxelWithCoords()
    if cluster_extraction is None:
        cluster_center = None
        cluster_coords:tuple[Coord, ...] = ()
    else:
        cluster_center, raw_cluster_coords = cluster_extraction
        cluster_coords = tuple(sorted(_as_coord(c) for c in raw_cluster_coords))

    if not target:
        if not cluster_center:
            raise PathfindingError(
                f"No reachable {ore} cluster found in the extraction radius"
            )
        end = _as_coord(cluster_center)
        m.echo(
            f"{m_extra.txt_clr('g')}Using best {ore} cluster center: "
            f"{m_extra.txt_clr('a')}{format_coord(end)}"
        )
    else:
        end = _as_coord(target)

    if not _in_bounds(end, min_pos, max_pos):
        raise PathfindingError(
            f"Target {format_coord(end)} is outside the voxel grid "
            f"{format_coord(min_pos)}..{format_coord(max_pos)}"
        )

    m.echo(
        f"{m_extra.txt_clr('g')}Searching with {algorithm.upper()}: "
        f"{m_extra.txt_clr('a')}{format_coord(start)} -> {format_coord(end)}"
    )

    started_at = time.perf_counter()
    if algorithm == "astar":
        raw_path = grid.AStart(start, end, benchmark)
    else:
        raw_path = grid.Dijkstra(start, end, benchmark)
    elapsed = time.perf_counter() - started_at

    if benchmark:
        stats = (
            pathfinding.getLastAStarResult()
            if algorithm == "astar"
            else pathfinding.getLastDijkstraResult()
        )
    else:
        stats = None

    if not raw_path:
        raise PathfindingError(
            f"No path found from {format_coord(start)} to {format_coord(end)}"
        )

    path = tuple(_as_coord(node) for node in raw_path)

    if path[0] != start or path[-1] != end:
        raise PathfindingError("Pathfinder returned an invalid endpoint")

    total_elapsed = time.perf_counter() - total_started_at

    return PathResult(
        algorithm=algorithm,
        start=start,
        end=end,
        path=path,
        min_y=min_pos[1],
        elapsed_seconds=elapsed,
        total_elapsed_seconds=total_elapsed,
        radius=radius,
        voxel_count=voxel_count,
        nodes_expanded=int(stats.get("nodesExpanded", 0)) if stats else 0,
        peak_frontier_size=int(stats.get("peakFrontierSize", 0)) if stats else 0,
        cluster_coords=cluster_coords,
    )


# ------------------------------------------------------------------
# Minecraft CLI for Path Generation (only when commands are ON)
# ------------------------------------------------------------------

def _body_cells(feet:Coord) -> tuple[Coord, Coord]:
    """Return the feet and head cells for a player standing at feet."""
    x, y, z = feet
    return ((x, y, z), (x, y + 1, z))


def _transition_cells(previous:Coord, current:Coord):
    """Yield body cells occupied while moving or dropping between nodes."""
    px, py, pz = previous
    cx, cy, cz = current
    horizontal = cx != px or cz != pz

    if cy < py:
        # Enter the destination column at the old height, then fill every
        # body cell down to the landing height.
        start_y = py if horizontal else py - 1
        for y in range(start_y, cy - 1, -1):
            yield from _body_cells((cx, y, cz))
    elif cy > py and horizontal:
        # Diagonal step-up: the head sweeps through the cell above the
        # previous head.
        yield (px, py + 2, pz)


def _set_block(cell:Coord, block:str) -> str:
    x, y, z = cell
    return f"setblock {x} {y} {z} {block} replace"

def iter_glass_cells(path:tuple[Coord, ...]):
    seen: set[Coord] = set()

    for index, feet in enumerate(path):
        if index:
            for cell in _transition_cells(path[index - 1], feet):
                if cell in seen:
                    continue
                seen.add(cell)
                yield cell

        for cell in _body_cells(feet):
            if cell in seen:
                continue
            seen.add(cell)
            yield cell


def iter_glass_commands(path:tuple[Coord, ...]):
    """Yield the animated green/yellow/red glass trail commands."""
    green:deque[Coord] = deque()
    yellow:deque[Coord] = deque()
    red:Coord | None = None

    for cell in iter_glass_cells(path):
        if red is not None:
            yield _set_block(red, AIR_BLOCK)
            red = None

        yield _set_block(cell, GREEN_GLASS_BLOCK)
        green.append(cell)

        if len(green) > GREEN_GLASS_RETAIN:
            yellow_cell = green.popleft()
            yield _set_block(yellow_cell, YELLOW_GLASS_BLOCK)
            yellow.append(yellow_cell)

        if len(yellow) > YELLOW_GLASS_RETAIN:
            red_cell = yellow.popleft()
            yield _set_block(red_cell, RED_GLASS_BLOCK)
            red = red_cell

    # Finish with ramining blocks
    while red is not None or green or yellow:
        if red is not None:
            yield _set_block(red, AIR_BLOCK)
            red = None

        if yellow:
            red = yellow.popleft()
            yield _set_block(red, RED_GLASS_BLOCK)

        if green:
            yellow_cell = green.popleft()
            yield _set_block(yellow_cell, YELLOW_GLASS_BLOCK)
            yellow.append(yellow_cell)


def build_glass_path(
    path:tuple[Coord, ...],
    wait_seconds:float = 0.0,
    *,
    stop_event:threading.Event | None = None,
) -> int:
    """Build the path in-game, returning the number of commands."""
    if wait_seconds < 0:
        raise ValueError("wait_seconds cannot be negative")

    count = 0
    for command in iter_glass_commands(path):
        if stop_event is not None and stop_event.is_set():
            break

        m.execute(command)
        count += 1

        if wait_seconds > 0:
            m.flush()
            if stop_event is not None:
                stop_event.wait(wait_seconds)
            else:
                time.sleep(wait_seconds)
        elif count % COMMAND_FLUSH_INTERVAL == 0:
            m.flush()

    m.flush()
    return count
