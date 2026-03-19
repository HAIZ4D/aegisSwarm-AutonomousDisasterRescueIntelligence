# AegisSwarm – Autonomous Disaster Rescue Intelligence

> Hackathon project: AI-powered disaster response with autonomous drone swarm coordination.

---

## Project Overview

An AI agent (Commander) coordinates a fleet of simulated drones on a 20×20 disaster grid (earthquake/flood scenario). The system demonstrates:

- **Agentic AI** — LangChain ReAct agent makes autonomous decisions
- **Swarm Intelligence** — multiple drones working cooperatively
- **MCP (Model Context Protocol)** — all drone actions exposed as AI tools
- **Explainable AI** — every decision logged with human-readable reasoning
- **Self-Healing Swarm** — system adapts when drones fail or battery is low

---

## Stack

| Layer | Technology |
|-------|-----------|
| AI Agent | LangChain `create_react_agent` + `AgentExecutor` |
| Tool Protocol | MCP (FastMCP) — in-process bindings for hackathon |
| Simulation | Python (custom engine) |
| UI | Streamlit + matplotlib |
| LLM | Claude claude-sonnet-4-6 (or GPT-4o as fallback) |

---

## Directory Structure

```
c:\aegisSwarm\
├── main.py                    # Entry point
├── config.py                  # All constants (grid size, battery thresholds, etc.)
├── requirements.txt
│
├── agent/
│   ├── commander.py           # LangChain ReAct agent loop
│   ├── prompt.py              # System + task prompt templates
│   └── tool_bindings.py       # MCP tools wrapped as LangChain Tool objects
│
├── mcp_server/
│   ├── server.py              # FastMCP server with all 6 tools registered
│   └── handlers.py            # Tool implementations (read/write MissionState)
│
├── simulation/
│   ├── engine.py              # Tick loop, MissionState singleton
│   └── events.py              # Event types (drone_moved, survivor_found, etc.)
│
├── drone/
│   ├── drone.py               # Drone dataclass + DroneStatus enum
│   └── fleet.py               # FleetManager + self-healing logic
│
├── environment/
│   ├── grid.py                # GridCell, EnvironmentMap, map generation
│   └── heatmap.py             # Survivor probability heatmap engine
│
└── ui/
    ├── app.py                 # Streamlit layout, session state, polling loop
    ├── map_renderer.py        # 20x20 grid visualization (matplotlib)
    ├── heatmap_renderer.py    # Probability overlay (YlOrRd, alpha=0.4)
    └── log_panel.py           # Streaming AI reasoning log panel
```

---

## Key Data Structures

### Drone
```python
class DroneStatus(Enum): IDLE / SEARCHING / RETURNING / ASSISTING / FAILED

@dataclass
class Drone:
    id: str
    position: tuple[int, int]    # (x, y) on 20x20 grid
    battery_level: float         # 0.0–100.0
    status: DroneStatus
    current_task: Optional[str]
    path_history: list[tuple]
    survivors_found: int
```

### GridCell
```python
class CellType(Enum): EMPTY / OBSTACLE / COLLAPSED_BUILDING / SURVIVOR / BASE / SURVIVOR_FOUND

@dataclass
class GridCell:
    x: int
    y: int
    cell_type: CellType
    survivor_probability: float  # 0.0–1.0
    is_scanned: bool
    drone_present: Optional[str]
```

### MissionState (singleton — shared by all modules)
```python
@dataclass
class MissionState:
    drones: dict[str, Drone]
    environment: EnvironmentMap
    heatmap: np.ndarray          # shape (20,20), float32
    tick: int
    survivors_total: int
    survivors_rescued: int
    mission_active: bool
    reasoning_log: list[dict]    # {"tick", "agent", "action", "reasoning"}
```

---

## MCP Tools (6 Total)

| Tool | Input | Key Output |
|------|-------|-----------|
| `move_to` | `drone_id, x, y` | `{status, new_position, battery, steps_remaining}` |
| `scan_area` | `drone_id` | `{scanned_cells, survivors_detected, battery_used}` |
| `check_battery` | `drone_id` | `{battery, status, estimated_range}` |
| `return_to_base` | `drone_id` | `{status, position, battery}` |
| `get_mission_state` | — | `{tick, drones[], heatmap_top_zones[], survivors_rescued}` |
| `mark_survivor_rescued` | `x, y` | `{total_rescued, remaining}` |

**Important:** For hackathon, tools bind as direct Python function calls (not network MCP protocol) — same architecture, zero network overhead.

---

## Simulation Rules

### Map Generation (`generate_map(seed)`)
1. BASE at (0,0)
2. ~15% OBSTACLE cells (random scatter)
3. 6–8 COLLAPSED_BUILDING clusters of 2–4 cells
4. 5–10 SURVIVORS inside/adjacent to collapsed buildings (hidden until scanned)
5. Initial survivor probabilities: `collapsed_building=0.75`, `empty=0.10`, `obstacle=0.00`

### Battery Model
- Per cell moved: `-1.0`
- Per scan: `-2.0`
- Per tick idle: `-0.1`
- Recharge at base: `+100.0` (instant)

### Scanning
- Radius: 2 (Manhattan distance)
- Detection probability: 85%
- On scan empty cell: `heatmap[x][y] *= 0.3` (min 0.05)
- On survivor detected: `heatmap[x][y] = 1.0`

### Self-Healing Swarm
- Battery < 20% → find nearest idle drone → reassign task → `return_to_base` original drone
- 5% random failure chance per move → `status = FAILED` → reassign all pending tasks
- Every decision logged with human-readable reasoning

---

## AI Agent Design

### Commander Agent Loop
1. `get_mission_state()` → refresh all drone positions, batteries, heatmap
2. For each drone: `check_battery()` → if <20%, `return_to_base()`
3. Query `heatmap.get_top_zones(n=5)` → prioritized targets
4. Assign idle drones: `move_to(drone_id, target_x, target_y)`
5. At target: `scan_area()` → if survivor: `mark_survivor_rescued(x, y)`
6. Repeat until `survivors_rescued == survivors_total`

### System Prompt Core
```
You are AegisSwarm Commander. Coordinate drones on a 20x20 disaster grid.
MISSION: Locate all survivors efficiently.
RULES:
1. Battery < 20% → return_to_base immediately.
2. Prioritize collapsed_building zones (highest survivor probability).
3. Call get_mission_state() at start of each cycle.
4. Call mark_survivor_rescued(x,y) immediately on detection.
5. Before every tool call, state your reasoning in one sentence.
```

---

## UI Layout

```
| Col 1 (50%)              | Col 2 (25%)         | Col 3 (25%)          |
|--------------------------|---------------------|----------------------|
| Grid Map + Heatmap       | Drone Status Panel  | Explainable AI Log   |
| Toggle: heatmap overlay  | Battery progress bar| Per-decision reasons |
| Drone markers (A/B/C)    | Status badge        | Color-coded entries  |
| Mission summary bar      | Position + task     | Self-heal events     |
```

**Cell Colors:** EMPTY=`#D3D3D3` | OBSTACLE=`#4A4A4A` | COLLAPSED=`#8B4513` | SURVIVOR=`#FF6B6B` | RESCUED=`#00FF7F` | BASE=`#1E90FF`

**Log Colors:** Blue=movement | Yellow=self-heal | Green=discovery | Red=failure

---

## Build Phases (Estimated Time)

| Phase | Focus | Time |
|-------|-------|------|
| 1 | Foundation: grid, drones, data structures | 30 min |
| 2 | MCP server: all 6 tools callable | 45 min |
| 3 | Simulation engine: movement, battery, scanning | 30 min |
| 4 | Probability heatmap engine | 30 min |
| 5 | LangChain Commander agent | 60 min |
| 6 | Streamlit UI dashboard | 45 min |
| 7 | Self-healing, polish, demo prep | 30 min |
| **Total** | | **~4.5 hrs** |

---

## Dependencies

```
langchain>=0.1.0
langchain-openai>=0.0.1
mcp>=1.0.0
streamlit>=1.30.0
numpy>=1.24.0
matplotlib>=3.7.0
python-dotenv>=1.0.0
```

---

## Risk Mitigations

| Risk | Mitigation |
|------|-----------|
| LLM API latency | `config.DEMO_MODE=True` uses pre-seeded response cache |
| MCP complexity | In-process function bindings (not network protocol) |
| Streamlit state loss | All state in `st.session_state.mission` |
| Pathfinding bugs | Manhattan stepping (not BFS) as default |

---

## Demo Sequence (Presentation)
1. Show 20×20 grid with brown collapsed buildings and obstacles
2. Enable heatmap overlay — red zones highlight high-probability areas
3. Run 3 ticks — drones deploy, scan, first survivor discovered
4. Trigger self-heal — set one drone battery to 15% → AI reassigns, logs explain why
5. Point to reasoning log — every decision shown in plain English
6. Final state: all survivors rescued, mission complete summary

---

## Optional Features (Only If Time Allows)

### Mesh Communication
- Add `communication_range=8` to Drone
- BFS over drone positions to check relay chain before executing tools
- Tool returns `{"error": "out_of_range"}` if no path → agent adapts

### Multi-Agent Upgrade
- Commander (LangChain supervisor) → Scout agents per drone (lightweight workers)
- Use LangGraph for the two-tier hierarchy
- Hackathon shortcut: fake Scout layer — Commander issues detailed instructions, UI labels them as individual Scout AI outputs
