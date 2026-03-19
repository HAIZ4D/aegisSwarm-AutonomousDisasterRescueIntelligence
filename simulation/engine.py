"""
MissionState singleton + simulation step engine.

All MCP tool handlers and the UI read/write through the global `state` object.
"""

from __future__ import annotations
import threading
from dataclasses import dataclass, field
from typing import Optional

from drone.fleet import FleetManager
from drone.drone import DroneStatus
from environment.grid import EnvironmentMap, generate_map, CellType
from environment.heatmap import HeatmapEngine
from simulation.events import SimEvent, EventType
from config import (
    DEMO_SEED, MAX_LOG_ENTRIES,
    BATTERY_PER_MOVE, BATTERY_PER_SCAN, BATTERY_LOW_THRESHOLD,
    SCAN_RADIUS, DETECTION_PROBABILITY, BASE_POSITION,
    INITIAL_BATTERY,
)


@dataclass
class MissionState:
    fleet: FleetManager
    environment: EnvironmentMap
    heatmap: HeatmapEngine
    tick: int = 0
    survivors_total: int = 0
    survivors_rescued: int = 0
    mission_active: bool = False
    mission_complete: bool = False
    reasoning_log: list = field(default_factory=list)
    # Operator chat queue
    operator_messages: list = field(default_factory=list)
    # Aftershock tracking
    last_aftershock_tick: int = 0
    aftershock_count: int = 0
    # Analytics
    rescue_timeline: list = field(default_factory=list)   # [{"tick":int,"position":[x,y]}]
    cells_scanned_total: int = 0
    detection_attempts: int = 0   # times a drone scanned a cell with a hidden survivor
    detection_hits: int = 0       # times the survivor was actually detected
    heatmap_guided_finds: int = 0 # survivors found in a top-10 heatmap zone at time of detection
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def log(self, event: SimEvent):
        with self._lock:
            entry = event.to_log_dict()
            self.reasoning_log.append(entry)
            if len(self.reasoning_log) > MAX_LOG_ENTRIES:
                self.reasoning_log.pop(0)

    def log_simple(self, event_type: EventType, agent: str, action: str, reasoning: str, data: dict = None):
        self.log(SimEvent(
            event_type=event_type,
            tick=self.tick,
            agent=agent,
            action=action,
            reasoning=reasoning,
            data=data or {},
        ))

    def get_recent_logs(self, n: int = 50) -> list[dict]:
        with self._lock:
            return list(self.reasoning_log[-n:])

    def pop_operator_messages(self) -> list[str]:
        """Return and clear all pending operator messages (thread-safe)."""
        with self._lock:
            msgs = list(self.operator_messages)
            self.operator_messages.clear()
            return msgs


# ---------------------------------------------------------------------------
# Global singleton — imported by MCP handlers and UI
# ---------------------------------------------------------------------------
_state: Optional[MissionState] = None
_state_lock = threading.Lock()


def get_state() -> Optional[MissionState]:
    return _state


def initialize_mission(seed: int = DEMO_SEED) -> MissionState:
    global _state
    import random
    random.seed(seed)

    env = generate_map(seed)
    fleet = FleetManager()
    heatmap = HeatmapEngine(env)

    state = MissionState(
        fleet=fleet,
        environment=env,
        heatmap=heatmap,
        survivors_total=len(env.survivor_positions),
        survivors_rescued=0,
        mission_active=True,
        mission_complete=False,
    )
    state.log_simple(
        EventType.AGENT_REASONING,
        "SYSTEM",
        "Mission initialized",
        f"Map generated with {state.survivors_total} survivors. "
        f"{len(fleet.drones)} drones deployed at base {BASE_POSITION}.",
    )

    with _state_lock:
        _state = state
    return state


# ---------------------------------------------------------------------------
# Movement helper (Manhattan stepping)
# ---------------------------------------------------------------------------

def step_toward(current: tuple[int, int], target: tuple[int, int],
                env: EnvironmentMap) -> tuple[tuple[int, int], bool]:
    """
    BFS-based single step toward target.
    Returns (new_position, arrived). Handles obstacles correctly.
    """
    if current == target:
        return current, True

    # BFS to find shortest path
    from collections import deque
    queue = deque([(current, [current])])
    visited = {current}

    while queue:
        pos, path = queue.popleft()
        px, py = pos
        for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            nx, ny = px + dx, py + dy
            npos = (nx, ny)
            if npos == target:
                # Return the first step in the path toward target
                next_step = path[1] if len(path) > 1 else npos
                arrived = (next_step == target)
                return next_step, arrived
            if npos not in visited and env.is_passable(nx, ny):
                visited.add(npos)
                queue.append((npos, path + [npos]))

    # No path found — stay in place
    return current, False


# ---------------------------------------------------------------------------
# Core drone movement (called by move_to handler)
# ---------------------------------------------------------------------------

def move_drone_step(state: MissionState, drone_id: str,
                    tx: int, ty: int) -> dict:
    """Move drone one step toward (tx, ty). Returns status dict."""
    drone = state.fleet.get_drone(drone_id)
    if drone is None:
        return {"error": f"Drone {drone_id} not found"}
    if not drone.is_operational():
        return {"error": f"Drone {drone_id} is {drone.status.value}"}
    if drone.battery_level <= 0:
        return {"error": f"Drone {drone_id} battery depleted"}

    old_pos = drone.position
    new_pos, arrived = step_toward(old_pos, (tx, ty), state.environment)

    drone.position = new_pos
    drone.battery_level = max(0.0, drone.battery_level - BATTERY_PER_MOVE)
    drone.steps_taken += 1

    # Track path history (keep last 30 positions for trail rendering)
    if old_pos != new_pos:
        drone.path_history.append(new_pos)
        if len(drone.path_history) > 30:
            drone.path_history = drone.path_history[-30:]

    # Update cell occupancy
    if old_pos != new_pos:
        state.environment.cells[old_pos].drone_present = None
    state.environment.cells[new_pos].drone_present = drone_id

    # Check for self-heal after move
    failure_reason = state.fleet.simulate_random_failure(drone_id)
    if failure_reason:
        state.log_simple(EventType.DRONE_FAILED, drone_id, "FAILED", failure_reason)

    steps_remaining = _manhattan(new_pos, (tx, ty))
    status = "arrived" if arrived else "moving"
    if not drone.is_operational():
        status = "failed"

    return {
        "status": status,
        "new_position": list(new_pos),
        "battery": round(drone.battery_level, 1),
        "steps_remaining": steps_remaining,
    }


# ---------------------------------------------------------------------------
# Scanning (called by scan_area handler)
# ---------------------------------------------------------------------------

def scan_area(state: MissionState, drone_id: str) -> dict:
    import random
    drone = state.fleet.get_drone(drone_id)
    if drone is None:
        return {"error": f"Drone {drone_id} not found"}
    if not drone.is_operational():
        return {"error": f"Drone {drone_id} is {drone.status.value}"}

    cx, cy = drone.position
    scanned_cells = []
    survivors_detected = []
    cell_types = {}

    for x in range(max(0, cx - SCAN_RADIUS), min(state.environment.width, cx + SCAN_RADIUS + 1)):
        for y in range(max(0, cy - SCAN_RADIUS), min(state.environment.height, cy + SCAN_RADIUS + 1)):
            if _manhattan((cx, cy), (x, y)) > SCAN_RADIUS:
                continue
            cell = state.environment.cells.get((x, y))
            if cell is None:
                continue
            scanned_cells.append([x, y])
            cell_types[f"{x},{y}"] = cell.cell_type.value

            if cell.has_hidden_survivor and cell.cell_type == CellType.SURVIVOR:
                state.detection_attempts += 1
                if random.random() < DETECTION_PROBABILITY:
                    state.detection_hits += 1
                    # Check if this find was guided by the heatmap (cell was in top-10 zones)
                    top_zones = {(zx, zy) for zx, zy, _ in state.heatmap.get_top_zones(n=10)}
                    if (x, y) in top_zones:
                        state.heatmap_guided_finds += 1
                    cell.is_scanned = True
                    survivors_detected.append([x, y])
                    state.heatmap.on_survivor_detected(x, y)
                    state.log_simple(
                        EventType.SURVIVOR_DETECTED, drone_id,
                        f"Survivor detected at ({x},{y})",
                        f"{drone_id} scanned ({x},{y}) → survivor detected! Probability set to 1.0",
                        {"position": [x, y]},
                    )
                else:
                    # Missed — do NOT mark scanned; reduce probability so zone is re-visited
                    state.heatmap.map[x, y] = max(0.4, state.heatmap.map[x, y] * 0.7)
                    state.log_simple(
                        EventType.DRONE_SCANNED, drone_id,
                        f"Uncertain signal at ({x},{y})",
                        f"{drone_id} detected uncertain signal at ({x},{y}) — probability reduced, zone flagged for re-scan",
                    )
            else:
                cell.is_scanned = True
                state.heatmap.on_scan_empty(x, y)

    drone.battery_level = max(0.0, drone.battery_level - BATTERY_PER_SCAN)
    drone.scan_count += 1
    state.cells_scanned_total += len(scanned_cells)

    state.log_simple(
        EventType.DRONE_SCANNED, drone_id,
        f"Scanned {len(scanned_cells)} cells",
        f"{drone_id} completed area scan at ({cx},{cy}) — "
        f"{len(survivors_detected)} survivor(s) detected",
        {"scanned": len(scanned_cells), "survivors": len(survivors_detected)},
    )

    return {
        "scanned_cells": scanned_cells,
        "survivors_detected": survivors_detected,
        "cell_types": cell_types,
        "battery_used": BATTERY_PER_SCAN,
        "battery_remaining": round(drone.battery_level, 1),
        "drone_position": list(drone.position),
    }


# ---------------------------------------------------------------------------
# Return to base (called by return_to_base handler)
# ---------------------------------------------------------------------------

def return_drone_to_base(state: MissionState, drone_id: str) -> dict:
    drone = state.fleet.get_drone(drone_id)
    if drone is None:
        return {"error": f"Drone {drone_id} not found"}
    if not drone.is_operational():
        return {"error": f"Drone {drone_id} has FAILED and cannot be recovered"}

    if drone.position == BASE_POSITION:
        state.fleet.reset_drone_at_base(drone_id)
        state.log_simple(
            EventType.DRONE_RECHARGED, drone_id,
            "Recharged at base",
            f"{drone_id} arrived at base and recharged to 100%",
        )
        return {"status": "recharged", "position": list(BASE_POSITION), "battery": INITIAL_BATTERY}

    drone.status = DroneStatus.RETURNING
    result = move_drone_step(state, drone_id, BASE_POSITION[0], BASE_POSITION[1])

    if result.get("status") == "arrived":
        state.fleet.reset_drone_at_base(drone_id)
        state.log_simple(
            EventType.DRONE_RECHARGED, drone_id,
            "Recharged at base",
            f"{drone_id} arrived at base and recharged to 100%",
        )
        return {"status": "recharged", "position": list(BASE_POSITION), "battery": INITIAL_BATTERY}

    state.log_simple(
        EventType.DRONE_RETURNING, drone_id,
        f"Returning to base",
        f"{drone_id} returning to base from {drone.position}, battery {drone.battery_level:.0f}%",
    )
    return {
        "status": "returning",
        "position": list(drone.position),
        "battery": round(drone.battery_level, 1),
    }


def _manhattan(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ---------------------------------------------------------------------------
# Aftershock — dynamic disaster event
# ---------------------------------------------------------------------------

def trigger_aftershock(state: MissionState) -> dict:
    """
    Collapse a random cluster of empty cells into wreckage.
    40% chance each cluster cell traps a new survivor.
    """
    import random

    # Candidate cells: empty, not near base, not already special
    candidates = [
        (x, y) for (x, y), cell in state.environment.cells.items()
        if cell.cell_type == CellType.EMPTY
        and _manhattan((x, y), BASE_POSITION) > 4
    ]
    if not candidates:
        return {"status": "no_candidates"}

    cx, cy = random.choice(candidates)

    # Build a small cluster (1–3 cells)
    cluster = [(cx, cy)]
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        if random.random() < 0.45:
            nx, ny = cx + dx, cy + dy
            if state.environment.in_bounds(nx, ny):
                c = state.environment.cells.get((nx, ny))
                if c and c.cell_type == CellType.EMPTY:
                    cluster.append((nx, ny))

    new_survivors = 0
    for ex, ey in cluster:
        cell = state.environment.cells[(ex, ey)]
        cell.cell_type = CellType.COLLAPSED_BUILDING
        state.environment.building_positions.add((ex, ey))
        state.heatmap.map[ex, ey] = 0.75
        # 40% chance a survivor is trapped
        if random.random() < 0.40:
            cell.cell_type = CellType.SURVIVOR
            cell.has_hidden_survivor = True
            state.environment.survivor_positions.append((ex, ey))
            state.survivors_total += 1
            state.heatmap.map[ex, ey] = 1.0
            new_survivors += 1

    state.last_aftershock_tick = state.tick
    state.aftershock_count += 1

    detail = (f"{new_survivors} new survivor(s) trapped!"
              if new_survivors else "no new survivors detected.")
    msg = f"AFTERSHOCK! {len(cluster)} cell(s) collapsed near ({cx},{cy}) — {detail}"
    state.log_simple(
        EventType.AFTERSHOCK, "SYSTEM", msg, msg,
        {"position": [cx, cy], "cells": len(cluster), "new_survivors": new_survivors},
    )
    return {"position": [cx, cy], "cells_collapsed": len(cluster), "new_survivors": new_survivors}
