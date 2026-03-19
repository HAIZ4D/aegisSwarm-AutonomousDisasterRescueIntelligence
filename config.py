# AegisSwarm Configuration

import os
from dotenv import load_dotenv

load_dotenv()

# --- Grid ---
GRID_WIDTH = 20
GRID_HEIGHT = 20
BASE_POSITION = (0, 0)

# --- Drones ---
NUM_DRONES = 3
DRONE_IDS = ["drone_A", "drone_B", "drone_C"]
INITIAL_BATTERY = 100.0
BATTERY_PER_MOVE = 1.0
BATTERY_PER_SCAN = 2.0
BATTERY_PER_TICK_IDLE = 0.1
BATTERY_LOW_THRESHOLD = 40.0   # max return distance ~28 steps + buffer
DRONE_FAILURE_CHANCE = 0.0003  # 0.03% per step — ~5% per full 20-step journey with optimized move_to

# --- Scanning ---
SCAN_RADIUS = 2
DETECTION_PROBABILITY = 0.85

# --- Map Generation ---
OBSTACLE_DENSITY = 0.12       # ~12% of cells
NUM_BUILDING_CLUSTERS = 7     # collapsed building clusters
CLUSTER_SIZE_MIN = 2
CLUSTER_SIZE_MAX = 4
NUM_SURVIVORS = 8

# --- Probability Heatmap ---
PROB_COLLAPSED_BUILDING = 0.75
PROB_EMPTY = 0.10
PROB_OBSTACLE = 0.0
PROB_BASE = 0.0
PROB_SCANNED_EMPTY_FACTOR = 0.3   # multiply by this when scanned and empty
PROB_SCANNED_MIN = 0.05

# --- LLM ---
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.0-flash")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MAX_ITERATIONS = 50
LLM_TEMPERATURE = 0.1

# --- Seed ---
DEMO_SEED = 42

# --- UI ---
UI_REFRESH_INTERVAL = 0.5     # seconds between Streamlit reruns
MAX_LOG_ENTRIES = 200

# --- Simulation Speed ---
# Seconds the commander sleeps between each step (one grid move per drone).
# Lower = faster. Controlled by the UI speed slider at runtime.
STEP_DELAY_DEFAULT = 0.4      # default: 0.4s per step — visible movement

# --- Tactical Light Map Cell Colors (for matplotlib) ---
CELL_COLORS = {
    "empty":              "#E8EDF5",   # cool ice-blue floor
    "obstacle":           "#374151",   # dark charcoal (clearly impassable)
    "collapsed_building": "#DC6B19",   # vivid amber-orange (wreckage hotspot)
    "survivor":           "#FACC15",   # bright yellow — unmistakable against orange/green
    "survivor_found":     "#16A34A",   # vivid green (secured / rescued)
    "base":               "#2563EB",   # clear royal blue (HQ)
}

# Drone markers: rich deep colors that show clearly on light backgrounds
DRONE_COLORS = ["#0369A1", "#7C3AED", "#15803D"]  # deep ocean / deep violet / deep forest
