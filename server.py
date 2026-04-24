"""team-tickets MCP server.

Stdio transport. Two read-only tools:
  - list_recent_tickets(status, limit) → tickets array
  - get_ticket_health(ticket_id) → health signals

This is course curriculum for the AI-Augmented Engineering course,
M4. Learners READ this server end-to-end as part of a code_read step
— the reasoning behind which tools "earn their place" is itself the
pedagogy. Keep it small and obvious.
"""
from __future__ import annotations

import json
import pathlib
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

_DATA_FILE = pathlib.Path(__file__).parent / "mock_data.json"


def _load() -> dict[str, Any]:
    return json.loads(_DATA_FILE.read_text())


def _health_for(ticket: dict[str, Any]) -> dict[str, Any]:
    """Derive health signals from a ticket's state. Toy model:
      red    — blocked OR (p1 AND days_open > 10)
      yellow — p1/p2 open > 5 days, OR >= 10 comments with no assignee
      green  — everything else that isn't done/cancelled
    """
    reasons: list[str] = []
    if ticket["status"] in ("done", "cancelled"):
        return {"ticket_id": ticket["id"], "health": "green", "reasons": ["closed"], "days_open": ticket["days_open"]}
    if ticket["blocked_by"]:
        reasons.append(f"blocked by: {', '.join(ticket['blocked_by'])}")
    if ticket["priority"] == "p1" and ticket["days_open"] > 10:
        reasons.append(f"p1 ticket open {ticket['days_open']} days")
    if ticket["priority"] in ("p1", "p2") and ticket["status"] == "open" and ticket["days_open"] > 5:
        reasons.append(f"{ticket['priority']} unassigned {ticket['days_open']} days")
    if ticket["comment_count"] >= 10 and not ticket["assignee"]:
        reasons.append(f"{ticket['comment_count']} comments but no assignee")

    if any("blocked" in r or ("p1" in r and ticket["days_open"] > 10) for r in reasons):
        health = "red"
    elif reasons:
        health = "yellow"
    else:
        health = "green"
    return {"ticket_id": ticket["id"], "health": health, "reasons": reasons or ["healthy"], "days_open": ticket["days_open"]}


app = Server("team-tickets")


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_recent_tickets",
            description=(
                "List recent internal-team tickets, filtered by status. "
                "Read-only — safe to call for context-enrichment. Returns "
                "JSON: [{id, title, status, assignee, priority, created_at}]."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["open", "in_progress", "blocked", "done", "cancelled", "all"],
                        "description": "Ticket status filter. Default: open.",
                        "default": "open",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum tickets to return (1-25). Default: 10.",
                        "default": 10,
                        "minimum": 1,
                        "maximum": 25,
                    },
                },
            },
        ),
        Tool(
            name="get_ticket_health",
            description=(
                "Compute health signals (red / yellow / green) for a single "
                "ticket based on days-open, priority, comment activity, and "
                "blockers. Returns JSON: {ticket_id, health, reasons, days_open}."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "integer",
                        "description": "Ticket id. Call list_recent_tickets first to find valid ids.",
                    },
                },
                "required": ["ticket_id"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any] | None) -> list[TextContent]:
    args = arguments or {}
    data = _load()
    if name == "list_recent_tickets":
        status = args.get("status", "open")
        limit = min(max(1, int(args.get("limit", 10))), 25)
        rows = data["tickets"]
        if status != "all":
            rows = [t for t in rows if t["status"] == status]
        rows = sorted(rows, key=lambda t: t["created_at"], reverse=True)[:limit]
        # Strip internal fields the learner doesn't need
        public = [
            {k: t[k] for k in ("id", "title", "status", "assignee", "priority", "created_at")}
            for t in rows
        ]
        return [TextContent(type="text", text=json.dumps(public, indent=2))]
    if name == "get_ticket_health":
        tid = int(args.get("ticket_id", 0))
        ticket = next((t for t in data["tickets"] if t["id"] == tid), None)
        if not ticket:
            return [TextContent(type="text", text=json.dumps({"error": f"ticket {tid} not found"}))]
        return [TextContent(type="text", text=json.dumps(_health_for(ticket), indent=2))]
    return [TextContent(type="text", text=json.dumps({"error": f"unknown tool: {name}"}))]


async def main() -> None:
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
