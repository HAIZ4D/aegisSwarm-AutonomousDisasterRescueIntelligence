import math
from typing import Optional
from drone.drone import Drone, DroneStatus
from config import (
    DRONE_IDS, INITIAL_BATTERY, BASE_POSITION,
    BATTERY_LOW_THRESHOLD, DRONE_FAILURE_CHANCE, BATTERY_PER_TICK_IDLE
)


class FleetManager:
    def __init__(self):
        self.drones: dict[str, Drone] = {}
        self._spawn_fleet()

    def _spawn_fleet(self):
        for i, drone_id in enumerate(DRONE_IDS):
            self.drones[drone_id] = Drone(
                id=drone_id,
                position=BASE_POSITION,
                battery_level=INITIAL_BATTERY,
            )

    def get_drone(self, drone_id: str) -> Optional[Drone]:
        return self.drones.get(drone_id)

    def get_all_drones(self) -> list[Drone]:
        return list(self.drones.values())

    def get_idle_drones(self) -> list[Drone]:
        return [d for d in self.drones.values()
                if d.status == DroneStatus.IDLE and d.is_operational()]

    def get_nearest_idle_drone(self, position: tuple[int, int], exclude_id: str = "") -> Optional[Drone]:
        """Find the nearest idle operational drone to the given position."""
        candidates = [d for d in self.get_idle_drones() if d.id != exclude_id]
        if not candidates:
            return None
        return min(candidates, key=lambda d: _manhattan(d.position, position))

    def tick_idle_battery_drain(self):
        """Drain battery for idle drones each tick."""
        for drone in self.drones.values():
            if drone.status == DroneStatus.IDLE and drone.is_operational():
                drone.battery_level = max(0.0, drone.battery_level - BATTERY_PER_TICK_IDLE)

    def check_self_heal(self, mission_state) -> list[dict]:
        """
        Check all drones for low battery or failure.
        Returns a list of log entries describing actions taken.
        """
        logs = []
        for drone in list(self.drones.values()):
            if not drone.is_operational():
                continue
            # Low battery → return to base
            if (drone.battery_level < BATTERY_LOW_THRESHOLD
                    and drone.status != DroneStatus.RETURNING):
                task = drone.current_task
                logs.append({
                    "type": "self_heal",
                    "reasoning": (
                        f"{drone.id} battery critical at {drone.battery_level:.0f}% "
                        f"→ commanding return to base"
                    ),
                })
                # Reassign task to nearest idle drone if possible
                if task:
                    nearest = self.get_nearest_idle_drone(drone.position, exclude_id=drone.id)
                    if nearest:
                        nearest.current_task = task
                        nearest.status = DroneStatus.SEARCHING
                        logs.append({
                            "type": "self_heal",
                            "reasoning": (
                                f"Reassigning task '{task}' from {drone.id} "
                                f"to {nearest.id}"
                            ),
                        })
                drone.status = DroneStatus.RETURNING
                drone.current_task = "Return to base (battery critical)"
        return logs

    def simulate_random_failure(self, drone_id: str) -> Optional[str]:
        """5% chance of drone failure per move. Returns reason string or None."""
        import random
        drone = self.get_drone(drone_id)
        if drone and drone.is_operational():
            if random.random() < DRONE_FAILURE_CHANCE:
                drone.status = DroneStatus.FAILED
                reason = f"{drone_id} suffered a critical hardware failure"
                # Reassign task
                reassign_msg = ""
                if drone.current_task:
                    nearest = self.get_nearest_idle_drone(drone.position, exclude_id=drone_id)
                    if nearest:
                        nearest.current_task = drone.current_task
                        nearest.status = DroneStatus.SEARCHING
                        reassign_msg = f" → task reassigned to {nearest.id}"
                    drone.current_task = None
                return reason + reassign_msg
        return None

    def reset_drone_at_base(self, drone_id: str):
        """Recharge drone when it arrives at base."""
        drone = self.get_drone(drone_id)
        if drone and drone.is_operational():   # never revive a FAILED drone
            drone.battery_level = INITIAL_BATTERY
            drone.status = DroneStatus.IDLE
            drone.current_task = None
            drone.position = BASE_POSITION


def _manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
