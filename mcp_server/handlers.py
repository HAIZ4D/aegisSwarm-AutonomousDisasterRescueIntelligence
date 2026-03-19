"""
MCP Tool Handlers — these are the actual Python functions that implement each tool.
They are called both by the FastMCP server and directly as LangChain Tool functions.
"""

import json
from simulation.engine import (
    get_state, move_drone_step, scan_area,
    return_drone_to_base,
)
from environment.grid import CellType
from drone.drone import DroneStatus
from simulation.events import EventType
from config import BATTERY_LOW_THRESHOLD


def _state_or_error():
    state = get_state()
    if state is None:
        return None, json.dumps({"error": "Mission not initialized"})
    return state, None


# ---------------------------------------------------------------------------
# Tool 1: move_to
# ---------------------------------------------------------------------------

def handle_move_to(drone_id: str, x: int, y: int) -> str:
    """
    Move a drone all the way to (x, y) in one call (loops internally).
    Returns status='arrived', 'battery_low', or 'failed'.
    """
    state, err = _state_or_error()
    if err:
        return err

    drone = state.fleet.get_drone(drone_id)
    if drone is None:
        return json.dumps({"error": f"Unknown drone: {drone_id}"})

    if not state.environment.in_bounds(x, y):
        return json.dumps({"error": f"Target ({x},{y}) is out of bounds"})

    if drone.status == DroneStatus.IDLE:
        drone.status = DroneStatus.SEARCHING
        if drone.current_task is None:
            drone.current_task = f"Moving to ({x},{y})"

    result = {"status": "moving", "new_position": list(drone.position), "battery": drone.battery_level}
    for _ in range(60):  # safety cap — covers full 20×20 grid
        if not drone.is_operational():
            result = {"status": "failed", "new_position": list(drone.position),
                      "battery": round(drone.battery_level, 1)}
            break
        if drone.battery_level <= BATTERY_LOW_THRESHOLD:
            result = {"status": "battery_low", "new_position": list(drone.position),
                      "battery": round(drone.battery_level, 1),
                      "hint": "battery critical — call return_to_base immediately"}
            break
        result = move_drone_step(state, drone_id, x, y)
        if result.get("status") in ("arrived", "failed") or result.get("error"):
            break

    # Single self-heal pass after the full journey
    heal_logs = state.fleet.check_self_heal(state)
    for entry in heal_logs:
        state.log_simple(EventType.SELF_HEAL, "SELF-HEAL",
                         entry["reasoning"], entry["reasoning"])

    return json.dumps(result)


# ---------------------------------------------------------------------------
# Tool 2: scan_area
# ---------------------------------------------------------------------------

def handle_scan_area(drone_id: str) -> str:
    """
    Scan all cells within radius 2 of the drone's current position.
    Returns detected survivors and updated heatmap info.
    """
    state, err = _state_or_error()
    if err:
        return err

    result = scan_area(state, drone_id)
    return json.dumps(result)


# ---------------------------------------------------------------------------
# Tool 3: check_battery
# ---------------------------------------------------------------------------

def handle_check_battery(drone_id: str) -> str:
    """
    Check battery level and estimated remaining range for a drone.
    """
    state, err = _state_or_error()
    if err:
        return err

    drone = state.fleet.get_drone(drone_id)
    if drone is None:
        return json.dumps({"error": f"Unknown drone: {drone_id}"})

    return json.dumps({
        "drone_id": drone_id,
        "battery": round(drone.battery_level, 1),
        "status": drone.status.value,
        "estimated_range": drone.estimated_range(),
        "position": list(drone.position),
        "low_battery_warning": drone.battery_level < 20.0,
    })


# ---------------------------------------------------------------------------
# Tool 4: return_to_base
# ---------------------------------------------------------------------------

def handle_return_to_base(drone_id: str) -> str:
    """
    Command a drone to return to base and recharge in one call (loops internally).
    Returns status='recharged' or 'failed'.
    """
    state, err = _state_or_error()
    if err:
        return err

    result = {"status": "returning"}
    for _ in range(60):
        result = return_drone_to_base(state, drone_id)
        if result.get("status") in ("recharged", "failed") or result.get("error"):
            break

    return json.dumps(result)


# ---------------------------------------------------------------------------
# Tool 5: get_mission_state
# ---------------------------------------------------------------------------

def handle_get_mission_state() -> str:
    """
    Get a full snapshot of the current mission state.
    Includes all drone statuses, heatmap top zones, and mission progress.
    """
    state, err = _state_or_error()
    if err:
        return err

    drones_data = [d.to_dict() for d in state.fleet.get_all_drones()]
    top_zones = state.heatmap.get_top_zones(n=10)

    return json.dumps({
        "tick": state.tick,
        "mission_active": state.mission_active,
        "mission_complete": state.mission_complete,
        "survivors_total": state.survivors_total,
        "survivors_rescued": state.survivors_rescued,
        "survivors_remaining": state.survivors_total - state.survivors_rescued,
        "drones": drones_data,
        "heatmap_top_zones": [
            {"x": x, "y": y, "probability": round(p, 3)}
            for x, y, p in top_zones
        ],
        "available_drone_ids": [
            d.id for d in state.fleet.get_all_drones() if d.is_operational()
        ],
    })


# ---------------------------------------------------------------------------
# Tool 6: mark_survivor_rescued
# ---------------------------------------------------------------------------

def handle_mark_survivor_rescued(x: int, y: int) -> str:
    """
    Mark a survivor at (x, y) as rescued.
    Updates the grid cell, heatmap, and mission counters.
    """
    state, err = _state_or_error()
    if err:
        return err

    cell = state.environment.cells.get((x, y))
    if cell is None:
        return json.dumps({"error": f"Cell ({x},{y}) does not exist"})

    if cell.cell_type == CellType.SURVIVOR_FOUND:
        return json.dumps({
            "status": "already_rescued",
            "position": [x, y],
            "total_rescued": state.survivors_rescued,
            "remaining": state.survivors_total - state.survivors_rescued,
        })

    if not cell.has_hidden_survivor:
        return json.dumps({"error": f"No survivor at ({x},{y})"})

    # Perform rescue
    cell.cell_type = CellType.SURVIVOR_FOUND
    cell.survivor_probability = 0.0
    state.heatmap.on_survivor_rescued(x, y)
    state.survivors_rescued += 1
    # Record rescue timeline for debrief
    state.rescue_timeline.append({"tick": state.tick, "position": [x, y]})

    # Update drone stats
    for drone in state.fleet.get_all_drones():
        if drone.position == (x, y):
            drone.survivors_found += 1

    state.log_simple(
        EventType.SURVIVOR_RESCUED,
        "COMMANDER",
        f"Survivor RESCUED at ({x},{y})",
        f"Survivor at ({x},{y}) successfully rescued. "
        f"Total rescued: {state.survivors_rescued}/{state.survivors_total}",
        {"position": [x, y], "total_rescued": state.survivors_rescued},
    )

    # Check win condition
    if state.survivors_rescued >= state.survivors_total:
        state.mission_complete = True
        state.mission_active = False
        state.log_simple(
            EventType.MISSION_COMPLETE,
            "SYSTEM",
            "MISSION COMPLETE",
            f"All {state.survivors_total} survivors rescued! Mission accomplished.",
        )

    return json.dumps({
        "status": "rescued",
        "position": [x, y],
        "total_rescued": state.survivors_rescued,
        "remaining": state.survivors_total - state.survivors_rescued,
        "mission_complete": state.mission_complete,
    })
