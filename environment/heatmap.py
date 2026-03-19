import numpy as np
from config import (
    GRID_WIDTH, GRID_HEIGHT,
    PROB_COLLAPSED_BUILDING, PROB_EMPTY, PROB_OBSTACLE, PROB_BASE,
    PROB_SCANNED_EMPTY_FACTOR, PROB_SCANNED_MIN,
)


class HeatmapEngine:
    def __init__(self, environment):
        self.env = environment
        self.map = np.zeros((GRID_WIDTH, GRID_HEIGHT), dtype=np.float32)
        self._initialize_from_env()

    def _initialize_from_env(self):
        from environment.grid import CellType
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                cell = self.env.cells[(x, y)]
                ct = cell.cell_type
                if ct == CellType.OBSTACLE:
                    self.map[x, y] = PROB_OBSTACLE
                elif ct == CellType.BASE:
                    self.map[x, y] = PROB_BASE
                elif ct in (CellType.COLLAPSED_BUILDING, CellType.SURVIVOR):
                    self.map[x, y] = PROB_COLLAPSED_BUILDING
                else:
                    self.map[x, y] = PROB_EMPTY

    def on_scan_empty(self, x: int, y: int):
        """Cell was scanned and found empty — reduce probability."""
        self.map[x, y] = max(PROB_SCANNED_MIN, self.map[x, y] * PROB_SCANNED_EMPTY_FACTOR)

    def on_survivor_detected(self, x: int, y: int):
        """Survivor detected at this cell — max probability."""
        self.map[x, y] = 1.0

    def on_survivor_rescued(self, x: int, y: int):
        """Survivor rescued — zero out probability."""
        self.map[x, y] = 0.0

    def get_value(self, x: int, y: int) -> float:
        return float(self.map[x, y])

    def get_top_zones(self, n: int = 5, min_probability: float = 0.15) -> list[tuple]:
        """
        Return top-n (x, y, probability) tuples sorted by probability descending.
        Uses probability threshold (not scanned flag) so missed detections get re-visited.
        """
        from environment.grid import CellType
        candidates = []
        for x in range(GRID_WIDTH):
            for y in range(GRID_HEIGHT):
                cell = self.env.cells.get((x, y))
                if cell is None:
                    continue
                if cell.cell_type in (CellType.SURVIVOR_FOUND, CellType.OBSTACLE, CellType.BASE):
                    continue
                prob = float(self.map[x, y])
                if prob >= min_probability:
                    candidates.append((x, y, prob))
        candidates.sort(key=lambda t: t[2], reverse=True)
        return candidates[:n]

    def as_list(self) -> list[list[float]]:
        """Serialize heatmap as nested list for JSON transport."""
        return self.map.tolist()

    def get_numpy(self) -> np.ndarray:
        """Return raw numpy array (GRID_WIDTH x GRID_HEIGHT)."""
        return self.map.copy()
