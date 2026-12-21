# Minecraft Auto-Miner Bot (v2.0)

> **Note:**  
> This branch contains **version 2.0**, a major architectural refactor of the project.  
> The stable, fully working **version (v1.0)** is available on the **main** branch.

---

## System Architecture

![Architecture Diagram](bot/docs/ArchitectureDiagram.drawio.svg)  
This diagram shows the separation between high-level systems (modes)
and low-level systems (core). Modes decide what the player do, while core systems
execution interact with the MineScript API.

---

## Overview

**Version 2.0** is a full architectural redesign of the original Minecraft Auto-Miner Bot.  
This version is not only have more features; it focuses on improving clarity, scalability, testability, and
performance reasoning.

The project transitions from a single messy and compacted script (`mod.py`) to a modular, system oriented
bot framework, inspired by real world game AI, robotics, and software engineering systems.

---

## 🛠️ Quick-Start Installation

### Step 1: Install MineScript

Download MineScript 4.0+ from [Modrinth](https://modrinth.com/mod/minescript) or [CurseForge](https://www.curseforge.com/minecraft/mc-mods/minescript) and place it in your Minecraft `mods/` folder. Launch Minecraft once to generate the `minescript` directory.

### Step 2: Copy the Bot Folder

Copy the entire `bot/` folder from this repository into your Minecraft `minescript/` directory:

```
.minecraft/
├── minescript/
│   ├── bot/              ← Paste here
│   │   ├── main.py
│   │   ├── core/
│   │   ├── modes/
│   │   ├── test/
│   │   └── docs/
│   └── ... (other scripts)
├── mods/
│   └── minescript.jar
└── ...
```

### Step 3: Configure Hotbar Slots

> ⚠️ **Required** — the bot uses these specific hotbar slots. If your hotbar is arranged differently, the bot will grab the wrong items.

The bot was built with this hotbar layout:

```
1: Pickaxe   2: (anything)   3: Shovel       4: Water Bucket
5: Food      6: (anything)   7: (anything)   8: Blocks          9: (anything)
```

Open `bot/core/constants.py` and adjust these values to match **your** hotbar:

> ⚠️ **Note:** REMEMBER TO SUBTRACT 1 TO THE REAL SLOT NUMBER. Example: sword commonly goes in slot 1 (slot number), so subtract slow number by 1 and set 0 in the constant value. Slots numbers in minecraft are 1-indexed (1 - 9), while in the code they are 0-indexed (1 - 8).

| Constant            | Default | Your Slot                                                     |
| ------------------- | ------- | ------------------------------------------------------------- |
| `PICKAXE_SLOT`      | `1`     | The slot holding your pickaxe                                 |
| `SHOVEL_SLOT`       | `3`     | The slot holding your shovel                                  |
| `WATER_BUCKET_SLOT` | `4`     | The slot with your water bucket                               |
| `FOOD_SLOT`         | `5`     | The slot with your food                                       |
| `BLOCKS_SLOT`       | `8`     | The slot with placeable blocks (cobblestone, deepslate, etc.) |

### Step 4: Launch and Run

1. Launch Minecraft and join a world
2. Open chat (press `T`)
3. Type: `\bot\main`
4. You'll see: **Bot ACTIVATED**
5. Type: `.bot auto`

That's it. The bot will descend to diamond level and begin autonomous mining.

---

## 💬 Chat Commands

| Command         | What It Does                                                                                   |
| --------------- | ---------------------------------------------------------------------------------------------- |
| `.bot auto`     | **Full autonomous mode** — descends, scans, mines, repeats. The main event.                    |
| `.bot descend`  | **Safe descent only** — mines straight down to diamond level (Y=-58) with full hazard handling |
| `.bot scan`     | **Resource scanner** — reports nearby ore clusters without mining anything                     |
| `.bot restart`  | **Safe restart** — eat food, kill old jobs, relaunch auto-miner fresh                          |
| `.bot stop`     | **Stop mining** — kills all running bot jobs except the main listener                          |
| `.bot stop all` | **Emergency kill** — kills EVERYTHING including the main listener                              |
| `.bot help`     | **Show commands** — prints this list in Minecraft chat                                         |

<video src="bot/docs/chat_demo.mp4" controls="controls" style="max-width: 100%;"></video>

_Caption: Type `.bot auto` and the bot takes over — no keyboard input needed afterward._

---

## 🎮 What the Bot Can Do

### The Scenario

You're at Y=40 in a new cave system. You have a diamond pickaxe, a water bucket, some food, and a stack of cobblestone. You type:

```
.bot auto
```

Here's what happens automatically:

1. **Descent** — The bot calibrates sprint, centers on its block, and mines straight down. It checks for lava below and water above. If it starts falling, it deploys a water bucket clutch mid-air. If it detects lava, it paths sideways. If it hits water, it block-escapes.

2. **Scan** — At Y=-58, it scans outward in expanding spherical shells (radius 16 → 20 → 24 → 28 → 32). Only the **frontier** between known and unknown space is checked — no redundant re-scanning.

3. **Cluster** — Detected diamond ore blocks are grouped into clusters using 3D flood-fill. Any ore within a 3×3×3 cube is considered one group.

4. **Score** — Each cluster gets a priority score. Clusters within 10 blocks use the formula `Score = 2.3 × Distance − 2.3 × Size` (lower wins, favoring large nearby clusters). Beyond 10 blocks, it picks the single largest cluster.

5. **Pathfind** — The bot projects the 3D terrain onto a 2D walkability grid, excludes lava blocks and their flow neighbors, and runs A\* with Manhattan heuristic to find the shortest mineable path.

6. **Mine & Move** — It follows the path block by block, placing floor blocks when needed, re-centering on each coordinate, breaking ore in Y-descending order, and dealing with stuck situations.

7. **Repeat** — After mining a cluster, it re-centers and loops back to step 2 — forever, until you type `.bot stop` or a hazard triggers a safety shutdown.

> 🔬 **For complete algorithmic specifications — A\* heuristic details, shell expansion math, cluster scoring derivations, and pipeline mermaid diagrams — see [./bot/docs/ARCHITECTURE.md](./bot/docs/ARCHITECTURE.md).**

### What It Won't Do

- ❌ Fight mobs (it stops if it sees one)
- ❌ Get stuck in loops (stuck > 3s = recovery, stuck > 7.5s = restart)
- ❌ Fall into lava (scanned before every step)
- ❌ Drain your tools (auto-swaps pickaxe/shovel based on block type)

---

## High-Level systems (`modes/`)

Modes are what the bot is trying to accomplish after execution, using the core systems.

| File            | Purpose                                                            |
| --------------- | ------------------------------------------------------------------ |
| `descend.py`    | Safely mine down to target Y (Y-level -58 is the default value)    |
| `scan_only.py`  | Scan ores without mining (return diamonds coords and best cluster) |
| `auto_miner.py` | Full autonomous mining loop (descend, scan, and mine)              |

### Why this matters

- Modes are changeable depending on the user needs
- Behavior changes don’t affect low-level systems
- Better structure and organization

---

## Explicit Execution Flow

### Before

- Execution happened implicitly inside mod.py
- Hard to understand control flow
- Tightly coupled logic (different parts of a system are highly dependent on each other's)

### Now

- Explicit entry points
- main.py or test scripts decide what to run independently
- Clear start -> behavior -> finish flow

Example:

`import bot.modes.descend as descend`  
`  descend.run()`

This makes the system easier to reason about, debug, and extend.

---

## Testability Added (test/ Folder)

New capabilities:

- Run partial systems without full automation
- Debug player tracking independently
- Easier debugging of low-level systems
- Compare old vs new approaches safely

This was **not** possible with the v1.0 monolithic design.

---

## 🛡️ Safety Systems

The bot has three layers of safety: descent-specific hazard handlers, a mining emergency routine, and a multi-threaded watchdog system.

### Watchdog Hazard Monitoring (@bot\core\player.py — `auto_stop_restart` thread)

| Hazard               | Condition                                                                 | Action                                                     |
| -------------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------- |
| **Hostile Entity**   | `targeted_entity` exists and name does NOT end with "Gravel"              | `stop()` — kills all jobs                                  |
| **Lava Proximity**   | `player.lava_around` set is non-empty                                     | `lavaSave()` then `stop()`                                 |
| **Weapon Drawn**     | `main_hand_item` ends with `_sword` or `_axe`                             | `stop()` — player pulled out a weapon                      |
| **Low Health**       | `player.health ≤ MIN_HEALTH` (10)                                         | `stop()` — player must recover manually                    |
| **Stuck Escalation** | No movement for `STUCK_TIMEOUT × 2.5` (7.5s) and `player._restart = True` | `restart()` — eat food, relaunch auto_miner, kill old jobs |

> **Note:** `eat_food()` (slot 5) is called **only** during `restart()` before relaunch and after `lavaSave()`. Low health triggers a hard stop — food recovery is not automatic.

### Descent Safety (@bot\core\safety_descend.py)

| Routine                         | Trigger                                              | Behavior                                                                                                                                          |
| ------------------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `waterDrop()`                   | `player.y_vel < -0.59` and not in water              | Sneak → select water bucket (slot 4) → spam use while falling → **water bucket clutch**                                                           |
| `closeToLava()`                 | `scanEnvironment()` detects lava below               | Path-builds away from lava via `goToTarget()` with a 3-step offset                                                                                |
| `inWater()`                     | `scanEnvironment()` detects water at player position | Center on block → dig floor → place blocks around (8 positions) → place block above head → bucket water back → resume                             |
| `scanEnvironment(max_depth=14)` | Called every tick during descent                     | Scans 3×3 columns downward from y+1 to `max(py - 14, -64)`. Reports `(lava: bool, water: bool)`. Includes single-block lava-puddle check at Y=-55 |

### Mining Safety (@bot\core\safety_mining.py)

| Routine      | Trigger                                             | Behavior                                                                                            |
| ------------ | --------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `lavaSave()` | `auto_stop_restart` detects `lava_around` non-empty | Stop all input → find safe block above (dy=2) → look at it → place water bucket (slot 4) → eat food |

### Stuck Detection (@bot\core\movement.py — `update_stuck_timer`)

- Position tracked every game tick via the `player_info` thread
- **Mining exception**: if `player_get_targeted_block(2.25)` targets a non-floor block, the stuck timer resets (bot is actively mining, not stuck)
- Timeout #1 — 3 seconds: `recover_from_stuck()` reorients yaw and re-centers
- Timeout #2 — 7.5 seconds: `restart()` pipeline fires (only if `player._restart = True`)

> For the complete hazard mitigation matrix, restart pipeline job-tracking details, and multi-threaded watchdog implementation, see [./bot/docs/ARCHITECTURE.md](./bot/docs/ARCHITECTURE.md).

---

## Designed for Future Growth

This architecture enables future additions such as:

- Pathfinding systems (**A\***)
- Memory allocation of blocks of data directly from Minecraft
- Behavior trees
- ML-based decision scoring

---

## Summary

**Version 2.0** replaces the original `mod.py` with a modular bot architecture.  
Low-level systems handle individual actions such as states, movement, safety, and decision-making, while high-level
systems define behavior.

This refactor prioritizes clarity, extensibility, testability, and performance logic, laying on AI-driven automation.

---

## Author

CBTTHH  
Computer Science student  
GitHub: https://github.com/CBTTHH  
YouTube: https://www.youtube.com/@CBTTHH
