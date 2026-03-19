from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DroneStatus(Enum):
    IDLE = "idle"
    SEARCHING = "searching"
    RETURNING = "returning"
    ASSISTING = "assisting"
    FAILED = "failed"


@dataclass
class Drone:
    id: str
    position: tuple[int, int]          # (x, y) on the 20x20 grid
    battery_level: float = 100.0       # 0.0–100.0
    status: DroneStatus = DroneStatus.IDLE
    current_task: Optional[str] = None
    path_history: list = field(default_factory=list)
    scan_count: int = 0
    survivors_found: int = 0
    steps_taken: int = 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "position": list(self.position),
            "battery_level": round(self.battery_level, 1),
            "status": self.status.value,
            "current_task": self.current_task,
            "scan_count": self.scan_count,
            "survivors_found": self.survivors_found,
            "steps_taken": self.steps_taken,
        }

    def is_operational(self) -> bool:
        return self.status != DroneStatus.FAILED

    def estimated_range(self) -> int:
        """Steps the drone can take before battery hits 0."""
        from config import BATTERY_PER_MOVE
        return int(self.battery_level / BATTERY_PER_MOVE)
