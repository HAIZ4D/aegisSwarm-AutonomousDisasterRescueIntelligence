from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(Enum):
    DRONE_MOVED = "drone_moved"
    DRONE_ARRIVED = "drone_arrived"
    DRONE_SCANNED = "drone_scanned"
    SURVIVOR_DETECTED = "survivor_detected"
    SURVIVOR_RESCUED = "survivor_rescued"
    DRONE_RETURNING = "drone_returning"
    DRONE_RECHARGED = "drone_recharged"
    DRONE_FAILED = "drone_failed"
    SELF_HEAL = "self_heal"
    MISSION_COMPLETE = "mission_complete"
    AGENT_REASONING = "agent_reasoning"
    AFTERSHOCK = "aftershock"
    OPERATOR_COMMAND = "operator_command"


@dataclass
class SimEvent:
    event_type: EventType
    tick: int
    agent: str
    action: str
    reasoning: str
    data: dict = field(default_factory=dict)

    def to_log_dict(self) -> dict:
        return {
            "tick": self.tick,
            "type": self.event_type.value,
            "agent": self.agent,
            "action": self.action,
            "reasoning": self.reasoning,
            "data": self.data,
        }
