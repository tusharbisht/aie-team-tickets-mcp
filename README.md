# team-tickets MCP

A tiny Model Context Protocol server bundled with the **AI-Augmented
Engineering** course. Simulates a Linear-flavored internal team-tickets
API so learners have a realistic MCP to CONSUME from Claude Code.

This MCP is course curriculum — not a production tool. It's deliberately
small (~150 lines) so a learner can read the whole thing as M4.S1's
`code_read` exercise and explain which tools earn their place.

## Tools

### `list_recent_tickets(status: str = "open", limit: int = 10)`

Returns recent tickets filtered by status. Default: open tickets, most
recent 10. Status values: `open | in_progress | blocked | done | cancelled`.

**Returns:** JSON array of `{id, title, status, assignee, created_at, priority}`.

**Used when:** the learner needs to reference real-looking ticket state
in a prompt. Claude Code calls this tool to enrich its context.

### `get_ticket_health(ticket_id: int)`

Returns the "health" signals for a single ticket. Health is computed
from days-open, comment activity, assignee-last-seen, and blockers.

**Returns:** `{ticket_id, health: "green"|"yellow"|"red", reasons: [...], days_open}`.

**Used when:** the learner is triaging or summarizing tickets and needs
more context than the list tool provides.

## Not included (intentional)

No write tools. No destructive operations. An MCP shipped in a course
should never surface authority the learner can use to break their
real environment. Treat as a read-only service.

## Transport

stdio only. The server is installed in the learner's Claude Code
settings.json as an extension; Claude Code launches it as a subprocess
and speaks MCP framing over the pipe.

## Configuration

Learners add to their `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "team-tickets": {
      "command": "python",
      "args": ["/absolute/path/to/team-tickets-mcp/server.py"]
    }
  }
}
```

## Files

- `server.py` — MCP server (stdio, 2 tools)
- `mock_data.json` — synthetic ticket dataset
- `requirements.txt` — runtime dependencies
- `README.md` — this file
