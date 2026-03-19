"""
In-process MCP client — connects the LangGraph Commander to the AegisSwarm
FastMCP server using real MCP JSON-RPC protocol over anyio memory streams.

Architecture:
  Commander thread
      │  synchronous call_tool()
      ▼
  asyncio.run_coroutine_threadsafe()
      │  scheduled into dedicated event loop
      ▼
  ClientSession.call_tool()   ←— MCP JSON-RPC over in-memory streams —→   FastMCP server
      │
      ▼
  handlers.py  →  MissionState singleton  (same process, shared memory)

This means real MCP protocol is used (the LLM's tool calls go through
JSON-RPC serialization/deserialization) while the simulation state is still
shared in-process — no network socket needed.
"""

import asyncio
import json
import threading
from typing import Optional


class InProcessMCPClient:
    """
    Runs a FastMCP server and a connected MCP ClientSession in a dedicated
    asyncio event loop thread. Exposes a synchronous call_tool() that is safe
    to call from the Commander background thread.
    """

    def __init__(self, mcp_server_obj):
        """
        Args:
            mcp_server_obj: FastMCP instance from create_mcp_server().
        """
        self._mcp = mcp_server_obj
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._session = None
        self._ready = threading.Event()
        self._done_flag = False
        self._init_error: Optional[Exception] = None

    # ------------------------------------------------------------------
    # Public API (called from Commander thread)
    # ------------------------------------------------------------------

    def start(self):
        """Launch the event loop thread and block until the session is ready."""
        t = threading.Thread(
            target=self._run_event_loop, daemon=True, name="MCPEventLoop"
        )
        t.start()
        if not self._ready.wait(timeout=15):
            raise RuntimeError(
                "MCP in-process session did not initialize within 15 s"
            )
        if self._init_error:
            raise self._init_error
        print("[MCP] In-process session ready — using real MCP JSON-RPC protocol.")

    def stop(self):
        """Signal the session lifecycle to exit cleanly."""
        self._done_flag = True

    def call_tool(self, tool_name: str, args: dict) -> str:
        """
        Synchronously call an MCP tool from any thread.
        Returns a JSON string (same format as the handler functions).
        """
        if self._session is None:
            return json.dumps({"error": "MCP session not ready"})
        if self._loop is None or not self._loop.is_running():
            return json.dumps({"error": "MCP event loop not running"})
        future = asyncio.run_coroutine_threadsafe(
            self._call_async(tool_name, args), self._loop
        )
        try:
            return future.result(timeout=30)
        except Exception as exc:
            return json.dumps({"error": f"MCP call failed: {exc}"})

    @property
    def available_tools(self) -> list:
        return list(self._tool_names) if hasattr(self, "_tool_names") else []

    # ------------------------------------------------------------------
    # Internal — runs in the MCPEventLoop thread
    # ------------------------------------------------------------------

    def _run_event_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._session_lifecycle())
        except Exception as exc:
            self._init_error = exc
            self._ready.set()

    async def _session_lifecycle(self):
        try:
            from mcp.shared.memory import create_connected_server_and_client_session

            async with create_connected_server_and_client_session(
                self._mcp._mcp_server
            ) as session:
                self._session = session

                # Discover registered tools
                tool_list = await session.list_tools()
                self._tool_names = [t.name for t in tool_list.tools]

                self._ready.set()

                # Keep the session alive until stop() is called
                while not self._done_flag:
                    await asyncio.sleep(0.05)

        except Exception as exc:
            self._init_error = exc
            self._ready.set()

    async def _call_async(self, tool_name: str, args: dict) -> str:
        result = await self._session.call_tool(tool_name, args)
        if result.content:
            for item in result.content:
                if hasattr(item, "text"):
                    return item.text
        return json.dumps({"error": "empty MCP response"})
