## Why

Agents routinely call `task claim` (or the MCP `task_claim` tool) and then never follow up with `task start`, leaving a task an agent is actively working on sitting in `open`. Nothing in `task list`, `brief`, or `doctor` then shows anyone is on it, and a second agent can pick it up as if it were untouched. The current design teaches the two-step `claim` then `start` workflow explicitly in the `explain` cheat sheet, but the problem the cheat sheet was written to prevent keeps happening in practice.

## What Changes

- **BREAKING:** A successful `task claim` (fresh claim, repeat heartbeat claim, or forced steal) on a task currently in `open` now also moves it to `in_progress`, atomically with the claim itself. Claim no longer leaves an `open` task `open`.
- Claiming a task that is `blocked`, `review`, or already `in_progress` leaves its state unchanged — only `open` auto-starts. The terminal check (claiming a `done`/`cancelled` task fails, `--force` included) is unchanged.
- `task start` / `task_start` stays as a separate command. Its role narrows to resuming a task the caller already claimed but moved back out of `in_progress` (e.g. `task update --state open` to pause without releasing the claim) — `start` moves it back to `in_progress` without re-claiming.
- The `explain` cheat sheet, and the `task claim`/`task start` CLI epilogs, are rewritten to describe the new one-step claim-and-start default and the narrower, explicit role of `start`.

## Capabilities Affected

- **Modified:** `claims-and-assignment` — sharpens "A claim means active work" so claiming an open task also starts it, extends "Claiming is atomic" to cover the added state transition in the same transaction, and narrows `task start`'s requirement to its remaining role.

## Impact

- Code: `src/corvee/db/tasks.py` (`claim_task`), `src/corvee/cli/commands/task/claim.py` and `start.py` (epilogs), `src/corvee/mcp/tools_write.py` (`task_claim`/`task_start` docstrings), `src/corvee/cli/commands/explain.py` (`EXPLAIN_TEXT`)
- Tests: `tests/acceptance/test_db_claims_and_update.py`, `tests/acceptance/test_cli_explain_and_epilogs.py`, `tests/acceptance/test_mcp_write_tools.py`, and other acceptance tests asserting that a bare claim leaves a task `open`
- No schema change: the new behavior reuses the existing `state` column, transition table, and `task_events` field_change mechanism
