# Design

## Context

See `proposal.md` for the motivation. Everything `log` needs already exists.

- `task_events` and `fact_events` hold one row per event. Both carry `kind`, `old_value`, `new_value`, `actor`, `session_id`, and `created_at`. Tasks add `field` and `body`, facts add `proof` and `note`. Both are read per record today by `get_task_events` and `get_fact_events` in `db/events.py`.
- `output.py::_format_event_line` already renders one line per event for either record type and either kind set.
- `cli/scope.py::fetch_merged` merges a per-database fetch across scope, and callers sort and limit afterwards. `brief.py` exposes its section functions to the MCP tools, which pass an already-resolved actor, project path, and `local_available`.
- The MCP search tools slice the merged result to `limit` and report `omitted`.

## Goals / Non-Goals

**Goals:**
- Add the command and the tool without a schema change or migration.
- Reuse the merge, event line, and MCP omission patterns so `log` behaves like its neighbors.

**Non-Goals:**
- An index on `created_at`. Event tables grow with activity, and a scan per call is acceptable at this scale.
- A shared abstraction over `task_events` and `fact_events`. Both tables stay as they are.

## Decisions

**One fetch function per database in `db/events.py`.** `list_events(conn, filt, *, scope)` queries both event tables with the same `since`, `by`, and `kind` conditions and returns uniform dict rows. Task rows leave `proof` and `note` null, fact rows leave `field` and `body` null, and `ref` comes from `task_ref` and `fact_ref`. Each row also carries its event id and a record-type marker for sorting, which the command strips before output. A single `UNION ALL` query was the alternative. It saves one round trip and duplicates the condition list in two halves, so two plain queries sharing one condition builder read more simply.

**Sort and limit after the merge.** The command merges with `fetch_merged`, sorts once on `(created_at, scope rank, record-type rank, event id)` descending where `local` and task events rank higher, then slices to `--limit`. This is the rule `local-global-scope` sets for every merged read.

**The row key is `ref`, not `id`.** An event has no public id, and an `id` key invites reading it as the event's own. `ref` matches the vocabulary the MCP tools already use for record ids.

**Plain text reuses `_format_event_line`.** `output.py` gains an `emit_events` function beside `emit_tasks` and `emit_facts`, and the private line formatter takes an optional `ref` placed after the timestamp. `task show` and `fact show` pass none, so their output stays as is. A table with a new truncated detail column was the alternative, and it would have duplicated the per-kind detail logic that `_format_event_line` already owns.

**The CLI is uncapped and MCP is capped.** `corvee log` applies no limit unless `--limit` is given, like every other CLI listing, and a JSON array has no place to report omissions. The MCP tool defaults `limit` to 20 and returns `{"result", "omitted"}`, like `task_search`. A default cap on the CLI would drop events with no signal to the caller.

**The CLI function is shared with MCP.** `cli/commands/log.py` exposes a `log_events` function that takes the scope filter and the filters, plus the `actor`, `project_db_path`, and `local_available` overrides, as `brief`'s section functions do. The MCP tool calls it and applies its own cap, which keeps one implementation of filtering and ordering.

**Event kinds are a constant with a `narrow_` helper.** `constants.py` gains `EVENT_KINDS` and `narrow_event_kind`, following the existing pattern that replaces `typing.cast`. The CLI feeds `EVENT_KINDS` to `click.Choice`, so shell completion offers the kinds. `narrow_event_kind` raises an `AssertionError` as a backstop, so the MCP tool validates with its own `validate_event_kind` in `mcp/tools_common.py`, as `validate_scope_filter` does for scope, and returns the usage-error shape with the code `invalid_kind`. The tool schema advertises the kinds as an advisory `enum`.

**Option letters.** `--since` is `-d`, `--scope` is `-s`, `--limit` is `-n`, and `-o` is the output format, as elsewhere. `--by` takes `-y` and `--kind` takes `-K`. No other option uses those letters, so the alias requirement in `cli-conventions` needs no exception. A group-level `--actor` already sets the caller's identity, so the filter is `--by`, in line with `--claimed-by` and `--verified-by`.

## Risks / Trade-offs

- An uncapped `corvee log` on a long history prints every event. → The `explain` example and `docs` show `--since` and `--limit`, and the MCP tool is capped.
- A shared actor string across sessions makes `--by` unable to tell them apart. → `doctor` already reports the collision, and `session_id` is on every row.
- Events tied on `created_at` need the extra tie-break for a stable `--limit`. → The ordering requirement states it and a test sets equal timestamps directly.

## Migration Plan

None. The change adds a command and a tool, reads existing tables, and writes nothing. Removing it later is deleting the command, the tool, and the tests.
