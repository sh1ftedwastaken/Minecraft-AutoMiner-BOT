import re

import minescript as m
import bot.core.constants as C


def _category(item: str) -> str | None:
    if item.endswith("pickaxe"): return "pickaxe"      # BEFORE axe; "minecraft:pickaxe" has no underscore
    elif item.endswith("_axe"): return "axe"             # "_axe" excludes pickaxe ("...pickaxe" ends in "kaxe")
    elif item.endswith("sword"): return "sword"
    elif item.endswith("shovel"): return "shovel"
    elif item in C.BUCKETS_ITEM: return "bucket"
    elif item in C.FOOD_ITEMS: return "food"
    elif item in C.BLOCKS_ITEM: return "block"
    return None


_ANCHORS = (
    ("sword", C.SWORD_SLOT),
    ("pickaxe", C.PICKAXE_SLOT),
    ("axe", C.AXE_SLOT),
    ("shovel", C.SHOVEL_SLOT),
    ("bucket", C.WATER_BUCKET_SLOT),
    ("food", C.FOOD_SLOT),
    ("block", C.BLOCKS_SLOT),
)

_TOOL_MATERIAL = {
    "netherite" : 5, "diamond" : 5,
    "iron" : 4, "gold" : 3,
    "copper" : 2,  "stone" : 1, 
    "wooden" : 0
}


def _enchantments(nbt: str | None) -> dict:
    ench = {}
    if nbt:
        for name in ("minecraft:fortune", "minecraft:efficiency", "minecraft:sharpness"):
            match = re.search(name + r"[^0-9]*(\d+)", nbt)
            if match:
                ench[name] = int(match.group(1))
    return ench

def _material_robustness(item: str) -> int:
    pattern = re.compile(
    r"minecraft:(netherite|diamond|iron|gold|copper|stone|wooden)_(?:pickaxe|axe|shovel|hoe|sword)\b")
    match = pattern.search(item)
    if not match:
        return -1
    return _TOOL_MATERIAL[match.group(1)]


class Inventory:
    def __init__(self) -> None:
        self.best_sword: m.ItemStack | None = None
        self.sword_slot = -1
        self.best_axe: m.ItemStack | None = None
        self.axe_slot = -1
        self.best_pick: m.ItemStack | None = None
        self.pick_slot = -1
        self.best_shovel: m.ItemStack | None = None
        self.shovel_slot = -1

    def _compare(self, first: m.ItemStack, second: m.ItemStack):
        first_mat = _material_robustness(first.item)
        second_mat = _material_robustness(second.item)
        if second_mat != first_mat:
            return second if second_mat > first_mat else first

        first_ench = _enchantments(first.nbt)
        second_ench = _enchantments(second.nbt)

        if (second_ench.get("minecraft:fortune", 0) >
            first_ench.get("minecraft:fortune", 0)):
            return second

        if (second_ench.get("minecraft:efficiency", 0) >
            first_ench.get("minecraft:efficiency", 0)):
            return second

        if (second_ench.get("minecraft:sharpness", 0) >
            first_ench.get("minecraft:sharpness", 0)):
            return second

        return first

    def _move(self, src: int, dst: int):
        if src <= 8 and dst >= 9:
            m.player_inventory_select_slot(src)
            m.player_inventory_slot_to_hotbar(dst)
        elif src >= 9 and dst <= 8:
            m.player_inventory_select_slot(dst)
            m.player_inventory_slot_to_hotbar(src)
        elif src <= 8 and dst <= 8:
            # pivot through inventory slot 9; its content is restored
            m.player_inventory_select_slot(dst)
            m.player_inventory_slot_to_hotbar(9)
            m.player_inventory_select_slot(src)
            m.player_inventory_slot_to_hotbar(9)
            m.player_inventory_select_slot(dst)
            m.player_inventory_slot_to_hotbar(9)
        else:
            # pivot through hotbar slot 7; its content is restored
            m.player_inventory_select_slot(7)
            m.player_inventory_slot_to_hotbar(src)
            m.player_inventory_slot_to_hotbar(dst)
            m.player_inventory_slot_to_hotbar(src)

    def equip_sword(self):
        self.best_sword, self.sword_slot = None, -1
        for item_stack in m.player_inventory():
            if _category(item_stack.item) == "sword":
                if not self.best_sword:
                    self.best_sword = item_stack
                    self.sword_slot = item_stack.slot
                    continue

                self.best_sword = self._compare(self.best_sword, item_stack)
                self.sword_slot = self.best_sword.slot

        if not self.best_sword:
            m.echo("[Inventory] Sword not found in hotbar")
            return False

        if not (0 <= self.sword_slot <= 8):
            m.player_inventory_select_slot(C.SWORD_SLOT)
            m.player_inventory_slot_to_hotbar(self.sword_slot)
        elif self.sword_slot != C.SWORD_SLOT:
            self._move(self.sword_slot, C.SWORD_SLOT)
        else:
            m.player_inventory_select_slot(C.SWORD_SLOT)
        return True

    def equip_pickaxe(self):
        self.best_pick, self.pick_slot = None, -1
        for item_stack in m.player_inventory():
            if _category(item_stack.item) == "pickaxe":
                if not self.best_pick:
                    self.best_pick = item_stack
                    self.pick_slot = item_stack.slot
                    continue

                self.best_pick = self._compare(self.best_pick, item_stack)
                self.pick_slot = self.best_pick.slot

        if not self.best_pick:
            m.echo("[Inventory] Pickaxe not found in hotbar")
            return False

        if not (0 <= self.pick_slot <= 8):
            m.player_inventory_select_slot(C.PICKAXE_SLOT)
            m.player_inventory_slot_to_hotbar(self.pick_slot)
        elif self.pick_slot != C.PICKAXE_SLOT:
            self._move(self.pick_slot, C.PICKAXE_SLOT)
        else:
            m.player_inventory_select_slot(C.PICKAXE_SLOT)
        return True

    def equip_axe(self):
        self.best_axe, self.axe_slot = None, -1
        for item_stack in m.player_inventory():
            if _category(item_stack.item) == "axe":
                if not self.best_axe:
                    self.best_axe = item_stack
                    self.axe_slot = item_stack.slot
                    continue

                self.best_axe = self._compare(self.best_axe, item_stack)
                self.axe_slot = self.best_axe.slot

        if not self.best_axe:
            m.echo("[Inventory] Axe not found in hotbar")
            return False

        if not (0 <= self.axe_slot <= 8):
            m.player_inventory_select_slot(C.AXE_SLOT)
            m.player_inventory_slot_to_hotbar(self.axe_slot)
        elif self.axe_slot != C.AXE_SLOT:
            self._move(self.axe_slot, C.AXE_SLOT)
        else:
            m.player_inventory_select_slot(C.AXE_SLOT)
        return True

    def equip_shovel(self):
        self.best_shovel, self.shovel_slot = None, -1
        for item_stack in m.player_inventory():
            if _category(item_stack.item) == "shovel":
                if not self.best_shovel:
                    self.best_shovel = item_stack
                    self.shovel_slot = item_stack.slot
                    continue

                self.best_shovel = self._compare(self.best_shovel, item_stack)
                self.shovel_slot = self.best_shovel.slot

        if not self.best_shovel:
            m.echo("[Inventory] Shovel not found in hotbar")
            return False

        if not (0 <= self.shovel_slot <= 8):
            m.player_inventory_select_slot(C.SHOVEL_SLOT)
            m.player_inventory_slot_to_hotbar(self.shovel_slot)
        elif self.shovel_slot != C.SHOVEL_SLOT:
            self._move(self.shovel_slot, C.SHOVEL_SLOT)
        else:
            m.player_inventory_select_slot(C.SHOVEL_SLOT)
        return True

    def _best(self, items, category):
        best = None
        for item_stack in items:
            if _category(item_stack.item) == category:
                best = item_stack if best is None else self._compare(best, item_stack)
        return best

    def organize_hotbar(self):
        for category, anchor in _ANCHORS:
            best = self._best(m.player_inventory(), category)
            if not best or best.slot == anchor:
                continue
            self._move(best.slot, anchor)

    def organize_inventory(self):
        self.organize_hotbar()
        for category, anchor in _ANCHORS:
            self._place(category, anchor)
        self._place_misc()

    def _place(self, category, anchor):
        cols = [anchor] + list(range(anchor + 1, 9)) + list(range(anchor - 1, -1, -1))
        targets = [anchor] + [c + d for c in cols for d in (27, 18, 9)]
        self._arrange(lambda s: _category(s.item) == category, targets)

    def _place_misc(self):
        cols = [6, 7, 8, 5, 4, 3, 2, 1, 0]
        targets = [c + d for c in cols for d in (27, 18, 9)]
        self._arrange(lambda s: _category(s.item) is None, targets, fixed=(6, 7))

    def _arrange(self, match, targets, fixed=()):
        by_slot = {s.slot: s for s in m.player_inventory()}
        available = [t for t in targets if t not in by_slot or match(by_slot[t])]

        done = set()
        for target in available:
            items = m.player_inventory()
            candidates = [s for s in items
                          if match(s) and s.slot not in done and s.slot not in fixed]
            if not candidates:
                break
            best = candidates[0]
            for item_stack in candidates[1:]:
                best = self._compare(best, item_stack)
            current = next((s for s in items if s.slot == target), None)
            if current and match(current) and current.slot not in done:
                best = self._compare(current, best)
            if best.slot != target:
                self._move(best.slot, target)
            done.add(target)


inventory = Inventory()
equip_sword = inventory.equip_sword
equip_pickaxe = inventory.equip_pickaxe
equip_axe = inventory.equip_axe
equip_shovel = inventory.equip_shovel
organize_hotbar = inventory.organize_hotbar
organize_inventory = inventory.organize_inventory

