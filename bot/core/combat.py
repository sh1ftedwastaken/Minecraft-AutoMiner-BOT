"""Foundation for hybrid mob handling. Phase 1 = detection + classification only; engaging mobs is phase 5."""
import math
from dataclasses import dataclass, field

import minescript as m
import bot.core.constants as C


@dataclass
class Enemy:
    name:str
    type:str
    position:tuple
    distance:float
    health:float


def is_hostile(entity:m.EntityData) -> bool:
    return entity.type in C.HOSTILE_ENTITY_TYPES


def scan_threats(max_distance=C.COMBAT_SCAN_RADIUS, limit=C.COMBAT_SCAN_LIMIT) -> list[Enemy]:
    entities = m.entities(
        max_distance=max_distance, 
        sort="nearest", 
        limit=limit
    )
    px, py, pz = m.player().position
    threats = []
    
    for entity in entities:
        if not is_hostile(entity):
            continue
        
        ex, ey, ez = entity.position  
        distance = math.dist((px, py, pz), 
                             (ex, ey, ez))
        
        threats.append(Enemy(
            name = entity.name,
            type = entity.type,
            position = (ex, ey, ez),
            distance = distance,
            health = entity.health
        ))
    
    return threats


@dataclass
class CombatState:
    active:bool  = False
    threats:list = field(default_factory=list)
    target:Enemy | None = None
    
    def update(self, threats) -> None:
        self.threats = threats
        self.target  = threats[0] if threats else None
    
    def clear(self) -> None:
        self.active = False
        self.threats = []
        self.target = None


state = CombatState()
