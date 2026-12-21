import time
import math
import threading

import minescript as m
import bot.core.minescript_extra as m_extra
import bot.core.safety_mining as safety
import bot.core.constants as C
import bot.core.combat as combat
from bot.core.restart import restart


class PlayerTracker:
    """Continuously tracks the local player state on the game tick."""
    
    def __init__(self, *, track_hand_items: bool = True) -> None:
        # Public
        self.health: float = 20.0
        
        self.x: int = 0
        self.y: int = 0
        self.z: int = 0
        self.precise_position: tuple = (0.0, 0.0, 0.0)
        
        self.yaw: float   = 0.0
        self.pitch: float = 0.0
        self.x_vel: float = 0.0
        self.y_vel: float = 0.0
        self.z_vel: float = 0.0
        
        self.targeted_block = None
        self.targeted_entity = None
        self.main_hand_item: str | None = ""
        self.off_hand_item:  str | None = ""
        
        # Private
        self._lava_around: set     = set()
        self._nearby_threats: list = []
        self._combat_active: bool  = False
        self._auto_tracking: bool  = False
        
        self._restart: bool      = False
        self.stop_tracking: bool = False
        
        self._last_pos: tuple = (0, 0, 0)
        self._last_time_movement: float = time.time()
        self._last_entity_scan_error: str | None = None
        
        self._track_hand_items_enabled: bool = track_hand_items
        
        self._state_lock = threading.RLock()
        self._stop_event = threading.Event()
        self._threads: list     = []
        self._last_errors: dict = {}
        self._started = False
        
        try:
            self._sample_position()
        except Exception as e:
            m.echo(f"{m_extra.txt_clr('r')}[player] initial sample failed: {e}")
    
    
    @property
    def position(self) -> tuple:
        """Floored foot position."""
        return (self.x, self.y, self.z)
    
    
    @property
    def seconds_since_movement(self) -> float:
        return time.time() - self._last_time_movement
    
    
    @property
    def facing(self) -> float:
        """Nearest cardinal yaw in Minecraft's yaw convention."""
        yaw = ((self.yaw + 180) % 360) - 180
        
        if -135 <= yaw < -45: return C.YAW_FACING_EAST
        if -45 < yaw <= 45: return C.YAW_FACING_SOUTH
        if 45 < yaw < 135: return C.YAW_FACING_WEST
        return C.YAW_FACING_NORTH
    
    
    def start(self, *, track_hand_items: bool = True) -> None:
        """Start the tick synced tracking threads once."""
        ready_events : list[threading.Event] = []
        
        with self._state_lock:
            if self._started:
                return
            self._stop_event.clear()
            self._started = True
        
        ready_events.append(self._start_thread(
            self._track_position, "bot-player-position"))
        if track_hand_items and self._track_hand_items_enabled:
            ready_events.append(self._start_thread(
                self._track_hand_items, "bot-player-hands"))
        ready_events.append(self._start_thread(
            self._hazard_detection, "bot-player-hazard"))
        ready_events.append(self._start_thread(
            self._entity_scan, "bot-player-entities"))
        ready_events.append(self._start_thread(
            self.auto_stop_restart, "bot-player-watchdog"))
        
        for event in ready_events:
            if not event.wait(timeout=2.0):
                raise RuntimeError("A tracking thread failed to start in time.")
    
    
    def stop(self) -> None:
        """Stop all tracking threads without touching Minescript jobs."""
        self.stop_tracking = True
        self._stop_event.set()
        
        current_thread = threading.current_thread()
        
        for thread in list(self._threads):
            if thread is current_thread:
                continue    # the watchdog stops itself - joining it would raise
            thread.join(timeout=1)
        
        with self._state_lock:
            self._threads.clear()
            self._started = False

    
    def _start_thread(self, target, name: str) -> threading.Event:
        ready_event = threading.Event()
        
        def runner():
            ready_event.set()
            target()
            
        thread = threading.Thread(target=runner, name=name, daemon=True)
        thread.start()
        with self._state_lock:
            self._threads.append(thread)
            
        return ready_event
    
    
    def _log_error(self, scope: str, message: str) -> None:
        """Echo a worker error at most once per distinct message."""
        with self._state_lock:
            previous = self._last_errors.get(scope)
            self._last_errors[scope] = message
        
        if (previous != message):
            m.echo(f"{m_extra.txt_clr('r')}{scope}: {message}")
    
    
    # ------------------------------------------------------------------
    # Tick synced workers
    # ------------------------------------------------------------------
    def _track_position(self) -> None:
        while (not self._stop_event.is_set()):
            try:
                with m.tick_loop:
                    self._sample_position()
            except Exception as e:
                self._log_error("[player] position update failed", str(e))
    
    
    def _track_hand_items(self) -> None:
        while (not self._stop_event.is_set()):
            try:
                with m.tick_loop:
                    self._sample_hands()
                    self._auto_select_tool()
            except Exception as e:
                self._log_error("[player] hand update failed", str(e))
    
    
    def _hazard_detection(self) -> None:
        while (not self._stop_event.is_set()):
            try:
                with m.tick_loop:
                    self._sample_lava()
            except Exception as e:
                self._log_error("[player] hazard update failed", str(e))
    
    
    def _entity_scan(self) -> None:
        # Threat scanning stays at the C.COMBAT_SCAN_INTERVAL cadence (phase 1
        # behaviour) by counting game ticks instead of sleeping between scans.
        scan_every_ticks = max(1, int(C.COMBAT_SCAN_INTERVAL / C.ONE_TICK_TIME))
        tick = 0
        
        while (not self._stop_event.is_set()):
            try:
                with m.tick_loop:
                    if (tick % scan_every_ticks == 0):
                        threats = combat.scan_threats()
                        with self._state_lock:
                            self._nearby_threats = threats
                            self._last_entity_scan_error = None
                        combat.state.update(threats)
                    else:
                        m.player()   # keeps the thread aligned with the game tick
                    
                    tick += 1
            except Exception as e:
                error_message = str(e)
                with self._state_lock:
                    if (error_message != self._last_entity_scan_error):
                        self._last_entity_scan_error = error_message
                        report = True
                    else:
                        report = False
                
                if report:
                    m.echo(f"{m_extra.txt_clr('r')}Entity scan error: {error_message}")
    
    
    def auto_stop_restart(self) -> None:
        while (not self._stop_event.is_set()):
            try:
                with m.tick_loop:
                    m.player()   # tick pacing for the watchdog
                    
                    if (not self._auto_tracking):
                        continue
                    
                    time_stuck = time.time() - self._last_time_movement
                    
                    with self._state_lock:
                        targeted_entity = self.targeted_entity
                        lava_around = set(self._lava_around)
                        main_hand_item = self.main_hand_item
                        health = self.health
                        targeted_block = self.targeted_block
                        combat_active = self._combat_active
                    
                    if targeted_entity and (not targeted_entity.name.endswith("gravel")) \
                       and (not combat.is_hostile(targeted_entity)) and (not combat_active):
                        m.echo(f"{m_extra.txt_clr('g')}\nENTITY DETECTED: {m_extra.txt_clr('p')}{targeted_entity.name}\n")
                        self._stop_bot()
                    
                    elif lava_around:
                        m.echo(f"{m_extra.txt_clr('r')}\nVERY CLOSE TO LAVA\n")
                        safety.lavaSave()
                        self._stop_bot()
                    
                    elif main_hand_item and (not combat_active) and \
                         (main_hand_item.endswith("sword") or main_hand_item.endswith("_axe")):
                        m.echo(f"{m_extra.txt_clr('r')}\nPLAYER PULLET OUT HIS COMBAT WEAPON\n")
                        self._stop_bot()
                    
                    elif health <= C.MIN_HEALTH:
                        m.echo(f"{m_extra.txt_clr('r')}\nPLAYER HAS LOW HEALTH... RECOVER AND TRY AGAIN\n")
                        self._stop_bot()
                    
                    elif (time_stuck > C.STUCK_TIMEOUT * 2.5):
                        if (not self._restart):
                            continue
                        if targeted_block and targeted_block.type.endswith(f"{C.MINING_ORE}_ore"):
                            self._last_time_movement = time.time()
                            continue
                        
                        restart()
                        self.stop()
            except Exception as e:
                self._log_error("[player] watchdog failed", str(e))
    
    
    def _stop_bot(self) -> None:
        m.echo(f"{m_extra.txt_clr('y')}\nSTOPPING SCRIPT\n")
        m_extra.toggle_all(False)
        
        self.stop()
        m_extra.kill_jobs()
    
    
    # ------------------------------------------------------------------
    # Sampling
    # ------------------------------------------------------------------
    def _sample_position(self) -> None:
        data = m.player()
        
        px, py, pz = data.position
        
        with self._state_lock:
            self.x, self.y, self.z = map(math.floor, (px, py, pz))
            
            self.health = data.health
            self.yaw = data.yaw
            self.pitch = ((float(data.pitch) + 90) % 180) - 90
            
            self.x_vel, self.y_vel, self.z_vel = map(
                lambda v: round(v, 5), (v for v in data.velocity)
                )
            
            current_pos = (self.x, self.y, self.z)
            if current_pos != self._last_pos:
                self._last_pos = current_pos
                self._last_time_movement = time.time()
    
    
    def _sample_hands(self) -> None:
        targeted_block = m.player_get_targeted_block(5)
        targeted_entity = m.player_get_targeted_entity(5)
        
        hands = m.player_hand_items()
        main_hand_item = hands.main_hand.item if hands.main_hand else None
        off_hand_item  = hands.off_hand.item if hands.off_hand else None
        
        with self._state_lock:
            self.targeted_block  = targeted_block
            self.targeted_entity = targeted_entity
            self.main_hand_item  = main_hand_item
            self.off_hand_item   = off_hand_item
    
    
    def _auto_select_tool(self) -> None:
        if (not self._auto_tracking):
            return
        if (not self.main_hand_item):
            return
        if self.main_hand_item in C.HAND_ITEMS:
            return
        if self._combat_active:
            return
        
        with self._state_lock:
            targeted_block = self.targeted_block
        
        if (not targeted_block):
            return
        
        try:
            if targeted_block.type in C.SHOVEL_BREAKABLE:
                m.player_inventory_select_slot(C.SHOVEL_SLOT)
            else:
                m.player_inventory_select_slot(C.PICKAXE_SLOT)
        except Exception as e:
            m.echo(f"{m_extra.txt_clr('r')}Error: {e}")
    
    
    def _sample_lava(self) -> None:
        with self._state_lock:
            px, py, pz = self.x, self.y, self.z
        
        pos1 = (px, py, pz)
        pos2 = (px, py + 1, pz)
        
        m.await_loaded_region(px - 2, pz - 2, px + 2, pz + 2)
        region = m.get_block_region(pos1, pos2)
        
        lava_around = set()
        
        for x, y, z in (pos1, pos2):
            block = region.get_block(x, y, z)
            if block and block.startswith("minecraft:lava"):
                lava_around.add((x, y, z))
        
        with self._state_lock:
            self._lava_around = lava_around


_default_player: PlayerTracker | None = None
_default_player_lock = threading.Lock()


def get_player() -> PlayerTracker:
    """Return the process wide shared PlayerTracker instance."""
    global _default_player
    
    with _default_player_lock:
        if _default_player is None:
            _default_player = PlayerTracker()
        return _default_player