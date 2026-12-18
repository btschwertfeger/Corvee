# Design

## Context

See `proposal.md` - Why.

`claim_task` (`src/corvee/db/tasks.py:267`) currently only ever touches `claimed_by`/`claimed_at`; `apply_update` (`src/corvee/db/tasks.py:561`) is the only path that writes `state`, including the `in_progress` transition and the terminal-state claim-clearing rule. `task start` (CLI `src/corvee/cli/commands/task/start.py`, MCP `task_start` in `src/corvee/mcp/tools_write.py:157`) is a thin wrapper that calls `apply_update(..., state="in_progress")` directly - it never goes through `claim_task` at all. `validate_transition` (`src/corvee/guards/transitions.py`) already permits `open -> in_progress`, so the transition itself needs no new table entry.

## Goals / Non-Goals

**Goals:**
- Claiming an `open` task starts it, in the same transaction as the claim, for all three claim paths (fresh claim, repeat/heartbeat claim, forced steal).
- Leave `task start` working unchanged for its narrowed role: moving a task the caller already holds back to `in_progress` from a non-open state reached via `task update --state ...` (e.g. a deliberate pause back to `open`, or `blocked`/`review`).
- Preserve every other `claim_task` guarantee: the conditional-`UPDATE`-based race safety, the terminal-state rejection, and `--force` steal semantics.

**Non-Goals:**
- No change to `apply_update`'s transient-claim rules (field-only updates still take-and-release a transient claim; `--state in_progress` still keeps it). Those are a different code path and untouched by this change.
- No change to the transition table itself, to `blocked`/`review` handling, or to terminal-state claim-clearing.
- No new CLI flag to opt in or out of the new claim behavior - this is a hard behavior change per the user's direction, not a toggle.

## Decisions

**Fold the state transition into `claim_task` itself, not a wrapper.** `claim_task` already reads the task's current state via `require_task` before deciding fresh-claim vs. repeat vs. steal. Each of those three branches already does one `UPDATE ... WHERE ...` plus one `record_field_change` for `claimed_by`/`claimed_at`. Adding "if the pre-image state was `open`, also `UPDATE tasks SET state = 'in_progress' ...` and `record_field_change(field='state', ...)` inside the same branch keeps the whole operation inside `claim_task`'s existing per-connection transaction (corvee relies on the caller's `with corvee_context()` / MCP `write_context` wrapping each write in one `conn` transaction - see `storage-concurrency` spec), with no new function and no risk of the claim committing without the state change or vice versa.

Alternative considered: have `claim_task` call `apply_update(..., state="in_progress")` internally instead of writing `state` directly. Rejected - `apply_update`'s transient-claim logic (take-claim-if-unclaimed, release-unless-in_progress) overlaps with and partially duplicates what `claim_task` already does for `claimed_by`; nesting one inside the other would mean reasoning about two claim-taking code paths firing in the same call. Writing the `state` column directly, guarded by the same `if task.state == "open"` check already available from the pre-fetch, is the smaller diff and keeps `claim_task` self-contained.

**Guard on the state read before the branch, not after.** The fresh-claim, repeat-claim, and forced-steal branches each re-derive or reuse `task.state` from the single `require_task` call at the top of `claim_task`. Checking `task.state == "open"` once, before dispatching to a branch, avoids re-fetching the row a second time and keeps the "which branch" and "does it also start" decisions independent (a repeat claim and a stolen claim both check the same flag).

**No change to `task start` / `apply_update`.** Since `claim_task` now starts `open` tasks itself, the scenario `task start` continues to serve is: the caller already holds the claim (so `claim_task` would be a no-op heartbeat on `claimed_at` only) but the stored state is not `open` - it was moved there deliberately via `task update --state open` (pause) while the claim stayed, per the existing `apply_update` current-claimant branch. `task start` still routes through `apply_update(..., state="in_progress")`, unchanged, and still works from `blocked`, `review`, or `done` per the existing "task start is update to in_progress" requirement. No code change is needed there; only its CLI epilog, MCP docstring, and the `explain` text describing its role change.

## Risks / Trade-offs

**Breaking behavior change for any existing script or agent that relies on `task claim` leaving a task `open`.** → Called out as **BREAKING** in the proposal; there is no deprecation window since this reverses a one-release-old convention, not a long-stable contract, and the whole point of the change is that agents were not following the two-step convention anyway. No migration tooling - existing `open`+claimed tasks are unaffected until the next claim call on them.

**A bystander's `task_list`/`brief` view of "what's actually `in_progress`" now changes on every claim of an open task, including an unintentional one.** → Unchanged from today's risk surface: `claim_task` already requires the terminal-state check and claim-conflict/`--force` guard before any write, so an accidental claim was already a visible, correctable action (`task unclaim` or `task update --state open` to pause).

**Doubled field-change events on a fresh claim-that-starts (one for `claimed_by`, one for `state`).** → Matches the event shape `apply_update`'s transient-claim path already produces for a `--state in_progress` update on an unclaimed task (see "Starting work keeps the claim" in `claims-and-assignment`), so `task_events` readers already handle two events from one logical action.

## Migration Plan

No data migration - existing rows are unaffected until acted on. Roll out as a single release noting the breaking change in the changelog; no feature flag, since the proposal's whole premise is that the two-step convention needs to go, not coexist.
