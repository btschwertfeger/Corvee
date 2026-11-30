# Proposal

## Why

An agent resuming work cannot see what other actors did meanwhile without a loop of calls. It runs `task list --since --all` to find touched tasks, then `task show --since` once per task, and `fact list --since` followed by `fact show` per fact, which has no trimming flag. `brief` covers the caller's own claims, ready work, stale claims, and the newest facts, and says nothing about a comment, a state change, or a verification by someone else. `task_events` and `fact_events` already hold every one of those events with an actor, a session, and a timestamp. No command reads them across records.

## What Changes

- A new top-level `corvee log` command prints task and fact events newest first, merged across scope. It accepts `--since`, `--by`, `--kind`, `--scope`, and `--limit`, and the limit applies after the merge. Like every other listing, the CLI applies no cap unless `--limit` is given.
- With `-o json` each event is one object that carries the record's `ref` and `scope` beside the event's own fields. Plain text prints one line per event in the format `task show` uses under `events:`, led by the `ref`.
- The MCP server gains a read-only `log` tool with the same filters, which makes 28 tools. Like the search tools, it caps at 20 results by default and reports how many more it omitted.
- `explain` lists `log` among the core commands and says what it answers at the start of a session.

Hiding the caller's own events, `--after` paging, `--fields` projection, `-o wide`, a `log` section in `brief`, and any watching or notification behavior stay out of scope. A caller who wants to skip its own events filters on `actor` with `jq`.

## Capabilities

### New Capabilities

- `activity-log`: the `log` command, its filters, ordering, scope handling, and event row shape.

### Modified Capabilities

- `cli-conventions`: the command tree gains `log`.
- `local-global-scope`: `log` joins the commands whose `--scope` defaults to `all` and merges both databases.
- `mcp-tools`: the fixed inventory grows from 27 to 28 tools, `log` joins the readers that take no `session_id`, and a requirement defines the tool.
- `explain-command`: the core command list covers `log`.

## Impact

- Code: a new `src/corvee/cli/commands/log.py` registered in `src/corvee/cli/main.py`, event query functions in `src/corvee/db/events.py`, line formatting reused from `src/corvee/output.py`, a `log` tool in `src/corvee/mcp/tools_read.py`, and `EXPLAIN_TEXT` in `src/corvee/cli/commands/explain.py`.
- Docs: the tool count and table in `docs/mcp.md`.
- Schema: none. The command reads existing tables and adds no column or migration.
- Output shapes: `log` is a new array-of-objects shape. Existing commands and tools keep their shapes.
- Tests: new acceptance tests for the command and the MCP tool, the MCP tool inventory test (`test_mcp_docs_tool_inventory.py` and the tool-count assertions), the `--help` examples test, and the `explain` acceptance test.
