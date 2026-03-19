import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from config import (
    GRID_WIDTH, GRID_HEIGHT, BASE_POSITION,
    OBSTACLE_DENSITY, NUM_BUILDING_CLUSTERS,
    CLUSTER_SIZE_MIN, CLUSTER_SIZE_MAX, NUM_SURVIVORS,
    PROB_COLLAPSED_BUILDING, PROB_EMPTY, PROB_OBSTACLE, PROB_BASE,
)


class CellType(Enum):
    EMPTY = "empty"
    OBSTACLE = "obstacle"
    COLLAPSED_BUILDING = "collapsed_building"
    SURVIVOR = "survivor"           # hidden — looks empty until scanned
    BASE = "base"
    SURVIVOR_FOUND = "survivor_found"


@dataclass
class GridCell:
    x: int
    y: int
    cell_type: CellType
    survivor_probability: float = 0.0
    is_scanned: bool = False
    has_hidden_survivor: bool = False   # true even before scanned
    drone_present: Optional[str] = None

    def display_type(self) -> CellType:
        """What the UI should show — survivors hidden until scanned."""
        if self.cell_type == CellType.SURVIVOR and not self.is_scanned:
            return CellType.COLLAPSED_BUILDING
        return self.cell_type

    def to_dict(self) -> dict:
        return {
            "x": self.x,
            "y": self.y,
            "cell_type": self.display_type().value,
            "survivor_probability": round(self.survivor_probability, 3),
            "is_scanned": self.is_scanned,
            "drone_present": self.drone_present,
        }


@dataclass
class EnvironmentMap:
    width: int = GRID_WIDTH
    height: int = GRID_HEIGHT
    cells: dict = field(default_factory=dict)       # (x,y) -> GridCell
    base_position: tuple = BASE_POSITION
    survivor_positions: list = field(default_factory=list)
    obstacle_positions: set = field(default_factory=set)
    building_positions: set = field(default_factory=set)

    def get_cell(self, x: int, y: int) -> Optional[GridCell]:
        return self.cells.get((x, y))

    def is_passable(self, x: int, y: int) -> bool:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        cell = self.cells.get((x, y))
        return cell is not None and cell.cell_type != CellType.OBSTACLE

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height


def generate_map(seed: int = 42) -> EnvironmentMap:
    rng = random.Random(seed)
    env = EnvironmentMap()

    # Initialize all cells as EMPTY
    for x in range(GRID_WIDTH):
        for y in range(GRID_HEIGHT):
            env.cells[(x, y)] = GridCell(
                x=x, y=y,
                cell_type=CellType.EMPTY,
                survivor_probability=PROB_EMPTY,
            )

    # Place BASE
    bx, by = BASE_POSITION
    env.cells[(bx, by)].cell_type = CellType.BASE
    env.cells[(bx, by)].survivor_probability = PROB_BASE

    # Place OBSTACLES (~12% of non-base cells)
    total_cells = GRID_WIDTH * GRID_HEIGHT
    num_obstacles = int(total_cells * OBSTACLE_DENSITY)
    placed_obstacles = 0
    attempts = 0
    while placed_obstacles < num_obstacles and attempts < num_obstacles * 10:
        attempts += 1
        ox = rng.randint(0, GRID_WIDTH - 1)
        oy = rng.randint(0, GRID_HEIGHT - 1)
        # Keep a clear zone around base (3x3)
        if abs(ox - bx) <= 2 and abs(oy - by) <= 2:
            continue
        cell = env.cells[(ox, oy)]
        if cell.cell_type == CellType.EMPTY:
            cell.cell_type = CellType.OBSTACLE
            cell.survivor_probability = PROB_OBSTACLE
            env.obstacle_positions.add((ox, oy))
            placed_obstacles += 1

    # Place COLLAPSED BUILDING clusters
    for _ in range(NUM_BUILDING_CLUSTERS):
        cx = rng.randint(3, GRID_WIDTH - 3)
        cy = rng.randint(3, GRID_HEIGHT - 3)
        cluster_size = rng.randint(CLUSTER_SIZE_MIN, CLUSTER_SIZE_MAX)
        for _ in range(cluster_size):
            bldx = cx + rng.randint(-1, 1)
            bldy = cy + rng.randint(-1, 1)
            if not env.in_bounds(bldx, bldy):
                continue
            cell = env.cells[(bldx, bldy)]
            if cell.cell_type == CellType.EMPTY:
                cell.cell_type = CellType.COLLAPSED_BUILDING
                cell.survivor_probability = PROB_COLLAPSED_BUILDING
                env.building_positions.add((bldx, bldy))

    # Place SURVIVORS (hidden inside or adjacent to collapsed buildings)
    building_list = list(env.building_positions)
    survivor_candidates = set()
    for (bx2, by2) in building_list:
        survivor_candidates.add((bx2, by2))
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            nx, ny = bx2 + dx, by2 + dy
            if env.in_bounds(nx, ny) and env.cells[(nx, ny)].cell_type in (
                CellType.EMPTY, CellType.COLLAPSED_BUILDING
            ):
                survivor_candidates.add((nx, ny))

    survivor_list = list(survivor_candidates)
    rng.shuffle(survivor_list)
    placed_survivors = 0
    for (sx, sy) in survivor_list:
        if placed_survivors >= NUM_SURVIVORS:
            break
        cell = env.cells[(sx, sy)]
        if cell.cell_type in (CellType.EMPTY, CellType.COLLAPSED_BUILDING):
            cell.cell_type = CellType.SURVIVOR
            cell.has_hidden_survivor = True
            cell.survivor_probability = PROB_COLLAPSED_BUILDING
            env.survivor_positions.append((sx, sy))
            placed_survivors += 1

    return env


def print_map(env: EnvironmentMap, drones: dict = None):
    """Debug: print grid to stdout."""
    symbols = {
        CellType.EMPTY: ".",
        CellType.OBSTACLE: "#",
        CellType.COLLAPSED_BUILDING: "B",
        CellType.SURVIVOR: "S",
        CellType.BASE: "@",
        CellType.SURVIVOR_FOUND: "!",
    }
    drone_positions = {}
    if drones:
        for drone_id, drone in drones.items():
            drone_positions[drone.position] = drone_id[6]  # letter A/B/C

    print(f"\n{'='*42}")
    print(f"  AegisSwarm Grid ({GRID_WIDTH}x{GRID_HEIGHT})")
    print(f"  @ = base  B = collapsed  S = survivor  # = obstacle")
    print(f"{'='*42}")
    for y in range(GRID_HEIGHT - 1, -1, -1):
        row = f"{y:2d} "
        for x in range(GRID_WIDTH):
            if (x, y) in drone_positions:
                row += drone_positions[(x, y)] + " "
            else:
                cell = env.cells[(x, y)]
                row += symbols.get(cell.display_type(), "?") + " "
        print(row)
    print("   " + " ".join(f"{x%10}" for x in range(GRID_WIDTH)))
    print(f"{'='*42}\n")
