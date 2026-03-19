"""
FastMCP Server — registers all 6 AegisSwarm tools.

For the hackathon build, this server is used as the canonical tool registry.
LangChain binds the handler functions directly (in-process) — no network overhead.
"""

try:
    from mcp.server.fastmcp import FastMCP
    _MCP_AVAILABLE = True
except ImportError:
    _MCP_AVAILABLE = False
    FastMCP = None

from mcp_server.handlers import (
    handle_move_to,
    handle_scan_area,
    handle_check_battery,
    handle_return_to_base,
    handle_get_mission_state,
    handle_mark_survivor_rescued,
)


def create_mcp_server():
    if not _MCP_AVAILABLE:
        print("[MCP] fastmcp not available — tools will run in-process only.")
        return None

    mcp = FastMCP("AegisSwarm")

    @mcp.tool()
    def move_to(drone_id: str, x: int, y: int) -> str:
        """
        Move a drone one step toward the target coordinates (x, y).
        Call repeatedly until the response status is 'arrived'.
        Returns: status, new_position, battery, steps_remaining.
        """
        return handle_move_to(drone_id, x, y)

    @mcp.tool()
    def scan_area(drone_id: str) -> str:
        """
        Scan all cells within radius 2 of the drone's current position.
        Detects survivors and updates the probability heatmap.
        Returns: scanned_cells, survivors_detected, battery_used.
        """
        return handle_scan_area(drone_id)

    @mcp.tool()
    def check_battery(drone_id: str) -> str:
        """
        Check the current battery level and estimated movement range of a drone.
        Returns: battery percentage, status, estimated_range (steps).
        """
        return handle_check_battery(drone_id)

    @mcp.tool()
    def return_to_base(drone_id: str) -> str:
        """
        Command a drone to return to base. One step per call.
        On arrival the drone is recharged to 100% and set to idle.
        Returns: status ('returning' or 'recharged'), position, battery.
        """
        return handle_return_to_base(drone_id)

    @mcp.tool()
    def get_mission_state() -> str:
        """
        Get a full snapshot of the current mission: all drone statuses,
        top heatmap zones, survivors rescued, and mission progress.
        Call this at the start of every reasoning cycle.
        """
        return handle_get_mission_state()

    @mcp.tool()
    def mark_survivor_rescued(x: int, y: int) -> str:
        """
        Mark a detected survivor at (x, y) as rescued.
        Updates the grid, heatmap, and mission counters.
        Returns: total_rescued, remaining, mission_complete flag.
        """
        return handle_mark_survivor_rescued(x, y)

    return mcp


if __name__ == "__main__":
    # Run as a standalone stdio MCP server.
    # Usage: python -m mcp_server.server
    # The simulation engine must already be initialized (not useful standalone
    # without an external state source), but this enables future integration
    # with external MCP clients (e.g., Claude Desktop, VS Code MCP extension).
    import sys
    server = create_mcp_server()
    if server is None:
        print("[MCP] FastMCP not available — install the mcp package.", file=sys.stderr)
        sys.exit(1)
    server.run(transport="stdio")
