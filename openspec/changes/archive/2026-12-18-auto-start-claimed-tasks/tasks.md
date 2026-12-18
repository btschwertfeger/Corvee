# Tasks

## 1. `claim_task` starts an open task

- [x] 1.1 Add failing tests to `TestClaimTask` in `tests/acceptance/test_db_claims_and_update.py` for the new `claims-and-assignment` scenarios: fresh claim on an `open` task ends `in_progress`, a repeat claim by the current claimant on a still-`open` task ends `in_progress`, a `--force` steal of an `open` task ends `in_progress`, and claiming a `blocked`/`review`/already-`in_progress` task leaves its state unchanged. Verify: `uv run pytest tests/acceptance/test_db_claims_and_update.py::TestClaimTask` fails with the new assertions, passes with the existing ones.
- [x] 1.2 Implement the state transition in `claim_task` (`src/corvee/db/tasks.py:267`): read the task's state once via the existing `require_task` call, and after each of the three branches (fresh claim, repeat/heartbeat, forced steal) writes `claimed_by`/`claimed_at`, if the pre-claim state was `open` also `UPDATE tasks SET state = 'in_progress' ...` and `record_field_change(field="state", old_value="open", new_value="in_progress", ...)` in the same transaction. Verify: the tests from 1.1 pass.
- [x] 1.3 Update `TestApplyUpdateTransientClaimRules` and any other `test_db_claims_and_update.py` case that asserts a claimed task stays `open` (e.g. claim-then-field-update flows) to account for the new auto-start, and audit `tests/acceptance/test_db_ready_search_mine_comment.py`, `tests/acceptance/test_db_stats.py`, `tests/acceptance/test_cli_claim_update.py`, and `tests/acceptance/test_cli_ready_search_mine_comment.py` for the same assumption (a task claimed in a fixture and expected to still be `open`/returned by `ready`, which filters on `open`). Fix each by pausing explicitly with `task update --state open` where the test needs an open-and-claimed fixture. Verify: `uv run pytest tests/acceptance/` passes.

## 2. MCP `task_claim`/`task_start` tools

- [x] 2.1 Add a failing test in `tests/acceptance/test_mcp_write_tools.py` asserting `task_claim` on an `open` task returns `state: "in_progress"` in its structured output, and that `task_claim` on a `blocked`/`review` task leaves `state` unchanged. Verify: test fails before 2.2, passes after.
- [x] 2.2 Update the `task_claim` docstring in `src/corvee/mcp/tools_write.py:70` to state it also starts an `open` task, and update the `task_start` docstring at `src/corvee/mcp/tools_write.py:157` to describe its narrowed role (resuming a task already claimed by the caller but paused back to a non-`in_progress` state, without re-claiming). No production code change needed in `task_start` itself (see design.md - `task start` / `apply_update` is unaffected). Verify: tests from 2.1 pass; `tests/acceptance/test_mcp_docs_tool_inventory.py` still passes (tool descriptions stay well-formed).
- [x] 2.3 Check `tests/acceptance/test_mcp_concurrency.py` and `tests/acceptance/test_mcp_create_and_find_tools.py` for any claim fixture that assumes the claimed task stays `open`, and fix as in 1.3. Verify: `uv run pytest tests/acceptance/test_mcp_concurrency.py tests/acceptance/test_mcp_create_and_find_tools.py tests/acceptance/test_mcp_write_tools.py` passes.

## 3. CLI epilogs

- [x] 3.1 Rewrite the `EPILOG` in `src/corvee/cli/commands/task/claim.py` to show claiming an open task moving it to `in_progress` in one step (replace the line "Reserve a task without starting it (use `task start` to begin work)"), and rewrite the `EPILOG` in `src/corvee/cli/commands/task/start.py` to describe resuming a paused-but-still-claimed task instead of "claim a task and move it to in_progress in one call". Verify: `corvee task claim --help` and `corvee task start --help` print the updated text; no automated epilog-content test currently pins this text (confirm via `grep -rn "EPILOG\|Reserve a task" tests/acceptance/test_cli_explain_and_epilogs.py tests/acceptance/test_cli_claim_update.py tests/acceptance/test_cli_task_start.py`), so no test changes expected here beyond what 3.2 covers.
- [x] 3.2 Audit `tests/acceptance/test_cli_claim_update.py` and `tests/acceptance/test_cli_task_start.py` for CLI-level assertions that `task claim` leaves state `open`, and fix per 1.3's pattern. Verify: `uv run pytest tests/acceptance/test_cli_claim_update.py tests/acceptance/test_cli_task_start.py` passes.

## 4. `explain` cheat sheet

- [x] 4.1 Update `test_teaches_task_start_and_that_claim_alone_does_not_start` in `tests/acceptance/test_cli_explain_and_epilogs.py` (and any sibling test in the same file asserting the old two-step wording, e.g. around the "File it, claim it, start it" line) to assert the new one-step claim-starts wording and the narrowed description of `task start` as a resume step. Verify: test fails against current `EXPLAIN_TEXT`.
- [x] 4.2 Rewrite the relevant paragraph of `EXPLAIN_TEXT` in `src/corvee/cli/commands/explain.py` (the "File it, claim it, start it" rule and worked example around lines 54-65) to match the `explain-command` spec delta: claim alone starts an open task, and `task start` is introduced as the way to resume a task paused back to `open` while still claimed. Verify: tests from 4.1 pass.

## 5. Full verification

- [x] 5.1 Run `uv run pytest` for the full suite and `hatch run check` (lint/type/format gate per `.openspec/config.yaml` rules) and fix any remaining fallout. Verify: both commands exit 0.
- [x] 5.2 Run `openspec validate --change auto-start-claimed-tasks --strict` (append `--store "<id>"` only if this change lives in a registered store). Verify: it reports no errors or warnings.

## Workflow follow-up

- Archive the change once review and merge are complete.
