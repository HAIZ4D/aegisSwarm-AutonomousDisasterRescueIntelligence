"""
Wrap MCP handler functions as LangChain Tool objects.
The agent discovers tools dynamically — no hardcoded drone logic here.
"""

import json
from langchain_core.tools import tool as lc_tool
from mcp_server.handlers import (
    handle_move_to,
    handle_scan_area,
    handle_check_battery,
    handle_return_to_base,
    handle_get_mission_state,
    handle_mark_survivor_rescued,
)


def _parse_args(tool_input: str | dict, *required_keys) -> dict | None:
    """Parse tool input from LangChain (string or dict)."""
    if isinstance(tool_input, dict):
        return tool_input
    try:
        parsed = json.loads(tool_input)
        return parsed
    except Exception:
        # Try simple key=value parsing
        result = {}
        for part in str(tool_input).split(","):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                result[k.strip()] = v.strip().strip('"\'')
        return result if result else None


def _make_move_to(tool_input):
    args = _parse_args(tool_input)
    if not args:
        return json.dumps({"error": "Invalid args. Expected: drone_id, x, y"})
    try:
        return handle_move_to(
            str(args["drone_id"]),
            int(args["x"]),
            int(args["y"]),
        )
    except (KeyError, ValueError) as e:
        return json.dumps({"error": f"move_to arg error: {e}. Expected: drone_id, x, y"})


def _make_scan_area(tool_input):
    args = _parse_args(tool_input)
    if not args:
        return json.dumps({"error": "Invalid args. Expected: drone_id"})
    try:
        return handle_scan_area(str(args["drone_id"]))
    except KeyError as e:
        return json.dumps({"error": f"scan_area arg error: {e}"})


def _make_check_battery(tool_input):
    args = _parse_args(tool_input)
    if not args:
        return json.dumps({"error": "Invalid args. Expected: drone_id"})
    try:
        return handle_check_battery(str(args["drone_id"]))
    except KeyError as e:
        return json.dumps({"error": f"check_battery arg error: {e}"})


def _make_return_to_base(tool_input):
    args = _parse_args(tool_input)
    if not args:
        return json.dumps({"error": "Invalid args. Expected: drone_id"})
    try:
        return handle_return_to_base(str(args["drone_id"]))
    except KeyError as e:
        return json.dumps({"error": f"return_to_base arg error: {e}"})


def _make_get_mission_state(_tool_input=None):
    return handle_get_mission_state()


def _make_mark_survivor_rescued(tool_input):
    args = _parse_args(tool_input)
    if not args:
        return json.dumps({"error": "Invalid args. Expected: x, y"})
    try:
        return handle_mark_survivor_rescued(int(args["x"]), int(args["y"]))
    except (KeyError, ValueError) as e:
        return json.dumps({"error": f"mark_survivor_rescued arg error: {e}"})


def get_langchain_tools():
    """
    Return all 6 AegisSwarm tools as LangChain @tool objects.
    Used by the LangGraph Commander agent.
    Delegates to commander._build_langgraph_tools() to avoid duplication.
    """
    from agent.commander import _build_langgraph_tools
    return _build_langgraph_tools()
