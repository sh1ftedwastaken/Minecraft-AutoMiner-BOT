## CHANGE DEPENDING ON YOUR NEEDS

# SLOTS (REMEMBER TO SUBTRACT 1 TO THE REAL SLOT NUMBER)
SWORD_SLOT        = 0
PICKAXE_SLOT      = 1
AXE_SLOT          = 2
SHOVEL_SLOT       = 3
WATER_BUCKET_SLOT = 4
FOOD_SLOT         = 5
BLOCKS_SLOT       = 8

# MINING (CURRENT VERSION ONLY MINES DIAMONDS, NEXT UPDATE WILL ADD OTHER ORES 🤩)
MINING_ORE = "diamond"

# PLAYER HEALTH
MIN_HEALTH = 10

# MOVEMENT
# DEPRECATED (remove in phase 6 with the descend rewrite)
STOP_Y_LEVEL = -58


## NOT CHANGE THESE CONST
# THRESHOLDS ARE INCLUSIVE

# BREAKABLE TYPE AND HAND ITEMS
SHOVEL_BREAKABLE = {
    "minecraft:dirt", 
    "minecraft:gravel", 
    "minecraft:clay",
    "minecraft:grass_block[snowy=false]", 
    "minecraft:sand", 
    "minecraft:soul_sand",
}
        
BLOCKS_ITEM = {
    "minecraft:cobblestone",
    "minecraft:stone", 
    "minecraft:cobbled_deepslate", 
    "minecraft:deepslate",               
    "minecraft:diorite", 
    "minecraft:granite",
    "minecraft:sandstone",
    "minecraft:tuff",
    "minecraft:dirt"
}

FOOD_ITEMS = {
    "minecraft:cooked_beef", 
    "minecraft:cooked_chicken", 
    "minecraft:cooked_porkchop", 
    "minecraft:cooked_salmon", 
    "minecraft:golden_carrot", 
    "minecraft:golden_apple", 
    "minecraft:pumpkin_pie",
    "minecraft:bread",
    "minecraft:apple",
    "minecraft:carrot",
}

PICKAXES = {
    "minecraft:wooden_pickaxe",
    "minecraft:stone_pickaxe",
    "minecraft:iron_pickaxe",
    "minecraft:copper_pickaxe",
    "minecraft:golden_pickaxe",
    "minecraft:diamond_pickaxe",
    "minecraft:netherite_pickaxe",
}

SHOVELS = {
    "minecraft:wooden_shovel",
    "minecraft:stone_shovel",
    "minecraft:iron_shovel",
    "minecraft:copper_shovel",
    "minecraft:golden_shovel",
    "minecraft:diamond_shovel",
    "minecraft:netherite_shovel",
}

WEAPONS = {
    "minecraft:wooden_sword",
    "minecraft:stone_sword",
    "minecraft:iron_sword",
    "minecraft:copper_sword",
    "minecraft:golden_sword",
    "minecraft:diamond_sword",
    "minecraft:netherite_sword",
    
    "minecraft:wooden_axe",
    "minecraft:stone_axe",
    "minecraft:iron_axe",
    "minecraft:copper_axe",
    "minecraft:golden_axe",
    "minecraft:diamond_axe",
    "minecraft:netherite_axe",
    
    "minecraft:crossbow",
    "minecraft:bow",
}

BUCKETS_ITEM = {
    "minecraft:water_bucket",
    "minecraft:bucket",
}

HAND_ITEMS = FOOD_ITEMS.union(BLOCKS_ITEM).union(BUCKETS_ITEM).union(WEAPONS)


# TIMINGS (seconds)
ONE_TICK_TIME = 0.05
STUCK_TIMEOUT = 3


# PLAYER PHYSICS
GROUND_Y_VEL     = (-0.1556, 0.0)
FALLING_Y_VEL    = (-0.59, -3.92)
STANDING_X_Z_VEL = 0.035
MAX_WALKING_VEL  = 0.11786


# PLAYER YAW AND PITCH
YAW_FACING_NORTH         = 180
YAW_FACING_SOUTH         = 0
YAW_FACING_EAST          = -90
YAW_FACING_WEST          = 90
PITCH_LOOK_UP            = -90
PITCH_LOOK_DOWN          = 90
PITCH_LOOK_AHEAD         = 27.5
PITCH_LOOK_INCLINED_DOWN = 30
PITCH_LOOK_INCLINED_UP   = -60


# MOVEMENT
MAX_CENTER_OFFSET = (0.01, 0.02)
COORDS_OFFSET     = 0.5          # Center offset after floor


# PRIORITY RATING
CLUSTER_DISTANCE_SCORE = 1.5
CLUSTER_SIZE_SCORE     = 2.3


# SAFETY
Y_LEVEL_LAVA_CHECK = (-59, -56)


# MINING
# DEPRECATED (remove in phase 6 with the descend rewrite)
MINING_Y_LEVEL            = (-57, -58)
# DEPRECATED (remove in phase 6 with the descend rewrite)
FLOOR_Y_LEVEL             = -59
# DEPRECATED (remove in phase 6 with the descend rewrite)
INVALID_Y_LEVEL           = (-60, -64)
# DEPRECATED (remove in phase 6 with the descend rewrite)
Y_LEVEL_LAVA_PUDDLE       = -55
MAX_SEARCHING_RADIUS      = 32
MAX_PATH_SEARCHING_RADIUS = 24


# SCANNING
MAX_SCAN_Y_LEVEL = 15 # Prevents lag and excessive consumption of resources


## PLANNING (phase 2+) - 3D pathfinder + block replacement
PLANNING_ORE = "diamond"
PATH_REPLACEMENT_BLOCK = "minecraft:lime_stained_glass"
PATH_MAX_DROP_BLOCKS = 3

## MOTION (phase 3) - smooth yaw/pitch controller (degrees per 0.05s tick)
MOTION_TICK = ONE_TICK_TIME
MOTION_YAW_MAX_DEG_PER_TICK = 15.0
MOTION_PITCH_MAX_DEG_PER_TICK = 7.0
MOTION_MIN_DEG_PER_TICK = 0.2
MOTION_DEADBAND_DEG = 0.4
MOTION_WALK_GATE_DEG = 15.0
MOTION_LOOKAHEAD_NODES = 1
MOTION_SPRINT_MIN_NODES = 4
MOTION_SPRINT_ENABLED = True
MOTION_KP = 0.65                        # step = clamp(KP * |err|, MIN, MAX)
PLAYER_EYE_HEIGHT = 1.62                # aim origin offset above feet

## COMBAT (phase 5) - hybrid mob handling
HOSTILE_ENTITY_TYPES = frozenset({
    "entity.minecraft.zombie", "entity.minecraft.skeleton", "entity.minecraft.creeper",
    "entity.minecraft.spider", "entity.minecraft.cave_spider", "entity.minecraft.slime",
    "entity.minecraft.drowned", "entity.minecraft.witch", "entity.minecraft.enderman",
    "entity.minecraft.pillager", "entity.minecraft.vindicator", "entity.minecraft.ravager",
    "entity.minecraft.hoglin", "entity.minecraft.zoglin", "entity.minecraft.phantom",
    "entity.minecraft.stray", "entity.minecraft.husk", "entity.minecraft.bogged",
    "entity.minecraft.zombie_villager", "entity.minecraft.illusioner", "entity.minecraft.breeze",
    "entity.minecraft.piglin", "entity.minecraft.piglin_brute", "entity.minecraft.ghast",
    "entity.minecraft.blaze", "entity.minecraft.creeper",
})

COMBAT_SCAN_INTERVAL = 0.25
COMBAT_SCAN_RADIUS = 25.0
COMBAT_SCAN_LIMIT = 15
COMBAT_ENGAGE_DISTANCE = 4.5
COMBAT_CREEPER_RETREAT_DISTANCE = 3.0
COMBAT_RESUME_DELAY = 1.0
COMBAT_MAX_FIGHT_SECONDS = 15.0

## WALK (phase 4) - tick-synced 3D path executor
WALK_ARRIVE_TOLERANCE = 0.12
WALK_CENTER_TOLERANCE = 0.06
WALK_STUCK_TICKS = 60
WALK_EQUIP_TIMEOUT_TICKS = 4