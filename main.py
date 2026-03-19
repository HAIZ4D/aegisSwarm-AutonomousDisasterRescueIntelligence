"""
AegisSwarm — Entry Point

Usage:
    streamlit run ui/app.py          # Full dashboard (recommended)
    python main.py --demo            # Terminal demo (no UI)
    python main.py --test-map        # Print the generated map and exit
"""

import sys
import os
import argparse


def run_terminal_demo(seed: int = 42):
    """Run a headless simulation in the terminal — useful for smoke testing."""
    import time
    import json

    print("\n" + "="*60)
    print("  AegisSwarm — Terminal Run")
    print("="*60)

    from simulation.engine import initialize_mission
    from agent.commander import build_commander
    from environment.grid import print_map

    state = initialize_mission(seed=seed)
    print_map(state.environment, state.fleet.drones)

    print(f"\n[MISSION] {state.survivors_total} survivors on map. Deploying Commander...")

    commander = build_commander()
    commander.initialize()
    commander.start()

    try:
        while state.mission_active and not state.mission_complete:
            time.sleep(2)
            rescued = state.survivors_rescued
            total = state.survivors_total
            tick = state.tick
            print(f"  Tick {tick:03d} | Rescued: {rescued}/{total} | "
                  f"Drones: {[f'{d.id[-1]}@{d.position} {d.battery_level:.0f}%' for d in state.fleet.get_all_drones()]}")

            # Print latest log entries
            logs = state.get_recent_logs(n=3)
            for entry in logs[-3:]:
                print(f"    [{entry['agent']:12s}] {entry['reasoning'][:80]}")

        print("\n" + "="*60)
        if state.mission_complete:
            print(f"  ✅ MISSION COMPLETE — {state.survivors_rescued}/{state.survivors_total} rescued")
        else:
            print(f"  Mission ended. {state.survivors_rescued}/{state.survivors_total} rescued")
        print("="*60 + "\n")

    except KeyboardInterrupt:
        print("\n[Interrupted] Stopping Commander...")
    finally:
        commander.stop()


def test_map(seed: int = 42):
    """Print the generated map and basic stats."""
    from simulation.engine import initialize_mission
    from environment.grid import print_map

    state = initialize_mission(seed=seed)
    print_map(state.environment, state.fleet.drones)

    env = state.environment
    n_obstacles = len(env.obstacle_positions)
    n_buildings = len(env.building_positions)
    n_survivors = len(env.survivor_positions)

    print(f"Map seed: {seed}")
    print(f"Obstacles:          {n_obstacles}")
    print(f"Collapsed buildings:{n_buildings}")
    print(f"Hidden survivors:   {n_survivors}")
    print(f"Survivor positions: {env.survivor_positions}")

    top = state.heatmap.get_top_zones(n=5)
    print(f"\nTop heatmap zones:")
    for x, y, p in top:
        print(f"  ({x:2d},{y:2d}) prob={p:.2f}")


def main():
    parser = argparse.ArgumentParser(description="AegisSwarm CLI")
    parser.add_argument("--run", action="store_true", help="Run terminal simulation (requires API key)")
    parser.add_argument("--test-map", action="store_true", help="Print map and exit")
    parser.add_argument("--seed", type=int, default=42, help="Map seed (default: 42)")
    args = parser.parse_args()

    if args.test_map:
        test_map(seed=args.seed)
    elif args.run:
        run_terminal_demo(seed=args.seed)
    else:
        print("AegisSwarm")
        print("  Run the dashboard: streamlit run ui/app.py")
        print("  Terminal run:      python main.py --run")
        print("  Test map:          python main.py --test-map")


if __name__ == "__main__":
    main()
