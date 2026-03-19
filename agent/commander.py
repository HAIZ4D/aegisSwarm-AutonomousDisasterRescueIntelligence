"""
AegisSwarm Commander Agent — LangGraph ReAct agent that controls the drone fleet.
Runs in a background thread; communicates via the shared MissionState singleton.

Uses LangGraph prebuilt create_react_agent (LangChain 1.x / LangGraph 1.x API).
"""

import threading
import json
import time
from typing import Optional

from simulation.engine import get_state
from simulation.events import EventType
from config import (
    LLM_MODEL, LLM_MAX_ITERATIONS, LLM_TEMPERATURE,
    ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY,
)


# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------

def _build_llm():
    """Build the LLM — tries Google Gemini first, then Anthropic, then OpenAI."""
    if GOOGLE_API_KEY:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=LLM_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    if ANTHROPIC_API_KEY:
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=LLM_MODEL,
            api_key=ANTHROPIC_API_KEY,
            temperature=LLM_TEMPERATURE,
            max_tokens=4096,
        )

    if OPENAI_API_KEY:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model="gpt-4o",
            api_key=OPENAI_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    raise RuntimeError(
        "No LLM available. Set GOOGLE_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY in your .env file."
    )


# ---------------------------------------------------------------------------
# LangChain tools (structured)
# ---------------------------------------------------------------------------

def _build_langgraph_tools():
    """Build tools as LangChain @tool decorated functions for LangGraph."""
    from langchain_core.tools import tool
    from mcp_server.handlers import (
        handle_move_to, handle_scan_area, handle_check_battery,
        handle_return_to_base, handle_get_mission_state, handle_mark_survivor_rescued,
    )

    @tool
    def get_mission_state() -> str:
        """Get full mission snapshot: drone statuses, heatmap top zones, rescue progress.
        Call this at the START of every reasoning cycle. No input needed."""
        return handle_get_mission_state()

    @tool
    def check_battery(drone_id: str) -> str:
        """Check battery level and estimated movement range for a drone.
        Args: drone_id (str) — e.g. 'drone_A', 'drone_B', 'drone_C'"""
        return handle_check_battery(drone_id)

    @tool
    def move_to(drone_id: str, x: int, y: int) -> str:
        """Move a drone ONE step toward target (x, y). Call repeatedly until status='arrived'.
        Args: drone_id (str), x (int 0-19), y (int 0-19)"""
        return handle_move_to(drone_id, x, y)

    @tool
    def scan_area(drone_id: str) -> str:
        """Scan all cells within radius 2 of the drone. Detects survivors, updates heatmap.
        Call when the drone reaches a target zone.
        Args: drone_id (str)"""
        return handle_scan_area(drone_id)

    @tool
    def return_to_base(drone_id: str) -> str:
        """Move a drone ONE step toward base (0,0) for recharging.
        Call repeatedly until status='recharged'. Use when battery < 20%.
        Args: drone_id (str)"""
        return handle_return_to_base(drone_id)

    @tool
    def mark_survivor_rescued(x: int, y: int) -> str:
        """Mark a detected survivor at (x, y) as rescued.
        Call IMMEDIATELY when scan_area reports a survivor at a position.
        Args: x (int), y (int)"""
        return handle_mark_survivor_rescued(x, y)

    return [get_mission_state, check_battery, move_to, scan_area,
            return_to_base, mark_survivor_rescued]


# ---------------------------------------------------------------------------
# Commander class (LangGraph-based)
# ---------------------------------------------------------------------------

def _build_mcp_tools(mcp_client):
    """
    Build LangChain @tool functions that delegate every call through the real
    MCP JSON-RPC protocol via InProcessMCPClient.  The tool signatures and
    docstrings are identical to _build_langgraph_tools() so the LLM sees the
    same interface regardless of transport.
    """
    from langchain_core.tools import tool

    @tool
    def get_mission_state() -> str:
        """Get full mission snapshot: drone statuses, heatmap top zones, rescue progress.
        Call this at the START of every reasoning cycle. No input needed."""
        return mcp_client.call_tool("get_mission_state", {})

    @tool
    def check_battery(drone_id: str) -> str:
        """Check battery level and estimated movement range for a drone.
        Args: drone_id (str) — e.g. 'drone_A', 'drone_B', 'drone_C'"""
        return mcp_client.call_tool("check_battery", {"drone_id": drone_id})

    @tool
    def move_to(drone_id: str, x: int, y: int) -> str:
        """Move a drone ONE step toward target (x, y). Call repeatedly until status='arrived'.
        Args: drone_id (str), x (int 0-19), y (int 0-19)"""
        return mcp_client.call_tool("move_to", {"drone_id": drone_id, "x": x, "y": y})

    @tool
    def scan_area(drone_id: str) -> str:
        """Scan all cells within radius 2 of the drone. Detects survivors, updates heatmap.
        Call when the drone reaches a target zone.
        Args: drone_id (str)"""
        return mcp_client.call_tool("scan_area", {"drone_id": drone_id})

    @tool
    def return_to_base(drone_id: str) -> str:
        """Move a drone ONE step toward base (0,0) for recharging.
        Call repeatedly until status='recharged'. Use when battery < 20%.
        Args: drone_id (str)"""
        return mcp_client.call_tool("return_to_base", {"drone_id": drone_id})

    @tool
    def mark_survivor_rescued(x: int, y: int) -> str:
        """Mark a detected survivor at (x, y) as rescued.
        Call IMMEDIATELY when scan_area reports a survivor at a position.
        Args: x (int), y (int)"""
        return mcp_client.call_tool("mark_survivor_rescued", {"x": x, "y": y})

    return [get_mission_state, check_battery, move_to, scan_area,
            return_to_base, mark_survivor_rescued]


class Commander:
    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._agent = None
        self._initialized = False
        self._mcp_client = None
        self.error: Optional[str] = None
        self.step_delay: float = 0.4   # seconds between ticks — UI slider writes here

    def initialize(self):
        try:
            from langgraph.prebuilt import create_react_agent
            from agent.prompt import SYSTEM_PROMPT
            llm = _build_llm()

            # --- Try real in-process MCP session first ---
            tools = None
            try:
                from mcp_server.server import create_mcp_server
                from agent.mcp_client import InProcessMCPClient
                mcp_srv = create_mcp_server()
                if mcp_srv is not None:
                    self._mcp_client = InProcessMCPClient(mcp_srv)
                    self._mcp_client.start()
                    tools = _build_mcp_tools(self._mcp_client)
                    print("[Commander] Using real MCP protocol (in-process JSON-RPC).")
            except Exception as mcp_err:
                print(f"[Commander] MCP client unavailable ({mcp_err}), falling back to direct tools.")
                tools = None

            if tools is None:
                tools = _build_langgraph_tools()

            self._agent = create_react_agent(
                llm,
                tools,
                prompt=SYSTEM_PROMPT,
            )
            self._initialized = True
        except Exception as e:
            self.error = str(e)
            raise

    def start(self):
        if not self._initialized:
            self.initialize()
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="Commander")
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if self._mcp_client is not None:
            self._mcp_client.stop()

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _run_loop(self):
        from agent.prompt import build_mission_prompt
        from simulation.engine import trigger_aftershock
        state = get_state()
        if state is None:
            return

        while not self._stop_event.is_set():
            if not state.mission_active or state.mission_complete:
                break

            state.tick += 1
            state.fleet.tick_idle_battery_drain()

            # Trigger aftershock every 5 ticks
            if state.tick > 0 and state.tick % 5 == 0:
                trigger_aftershock(state)

            # Collect operator messages and inject into prompt
            pending_msgs = state.pop_operator_messages()
            op_suffix = ""
            if pending_msgs:
                op_suffix = ("\n\nOPERATOR COMMANDS (execute these immediately before anything else):\n"
                             + "\n".join(f"- {m}" for m in pending_msgs))
                for msg in pending_msgs:
                    state.log_simple(
                        EventType.OPERATOR_COMMAND, "OPERATOR",
                        f"⌨ {msg[:80]}", f"Operator command: {msg}",
                    )

            try:
                mission_prompt = build_mission_prompt(
                    f"Tick {state.tick} | Rescued: {state.survivors_rescued}/{state.survivors_total}"
                    + op_suffix
                )
                # Stream through agent steps to capture reasoning
                for step in self._agent.stream(
                    {"messages": [{"role": "user", "content": mission_prompt}]},
                    {"recursion_limit": LLM_MAX_ITERATIONS},
                    stream_mode="updates",
                ):
                    if self._stop_event.is_set():
                        break
                    _process_agent_step(state, step)

            except Exception as e:
                state.log_simple(
                    EventType.AGENT_REASONING,
                    "COMMANDER",
                    "Agent error",
                    f"Agent error on tick {state.tick}: {str(e)[:300]}",
                )
                time.sleep(2)

            time.sleep(max(0.05, self.step_delay))

        if state.mission_complete:
            state.log_simple(
                EventType.MISSION_COMPLETE,
                "COMMANDER",
                "Mission loop ended",
                f"Commander shutting down — {state.survivors_rescued}/{state.survivors_total} rescued.",
            )


def _process_agent_step(state, step: dict):
    """Extract reasoning and tool calls from a LangGraph stream step."""
    for node_name, node_data in step.items():
        messages = node_data.get("messages", [])
        for msg in messages:
            # AI message with tool calls
            if hasattr(msg, "content") and hasattr(msg, "tool_calls"):
                # Log reasoning text
                content = msg.content
                if isinstance(content, str) and content.strip():
                    state.log_simple(
                        EventType.AGENT_REASONING,
                        "COMMANDER",
                        "Reasoning",
                        content[:400],
                    )
                elif isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text", "").strip()
                            if text:
                                state.log_simple(
                                    EventType.AGENT_REASONING,
                                    "COMMANDER",
                                    "Reasoning",
                                    text[:400],
                                )
                # Log tool invocations
                for tc in (msg.tool_calls or []):
                    tool_name = tc.get("name", "unknown")
                    tool_args = tc.get("args", {})
                    state.log_simple(
                        EventType.AGENT_REASONING,
                        "COMMANDER",
                        f"→ {tool_name}({_fmt_args(tool_args)})",
                        f"Calling tool: {tool_name} with {_fmt_args(tool_args)}",
                    )
            # Tool result message
            elif hasattr(msg, "content") and hasattr(msg, "name"):
                try:
                    result = json.loads(msg.content) if isinstance(msg.content, str) else {}
                    if result.get("survivors_detected"):
                        for pos in result["survivors_detected"]:
                            state.log_simple(
                                EventType.SURVIVOR_DETECTED,
                                "SCANNER",
                                f"Survivor at {pos}",
                                f"Scan confirmed survivor at ({pos[0]},{pos[1]})",
                                {"position": pos},
                            )
                except Exception:
                    pass


def _fmt_args(args: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in args.items())


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def build_commander() -> Commander:
    if not ANTHROPIC_API_KEY and not OPENAI_API_KEY and not GOOGLE_API_KEY:
        raise RuntimeError(
            "No LLM API key found. Set GOOGLE_API_KEY, ANTHROPIC_API_KEY, or "
            "OPENAI_API_KEY in your .env file before launching the mission."
        )
    return Commander()
