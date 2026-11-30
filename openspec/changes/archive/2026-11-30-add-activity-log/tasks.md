# Tasks

## 1. Event kinds and query

- [x] 1.1 Add `EVENT_KINDS` and `narrow_event_kind` to `src/corvee/constants.py`, tests first in `tests/unit/test_constants.py` for every known kind accepted and an unknown one rejected, and verify `hatch run test tests/unit/test_constants.py` passes
- [x] 1.2 Write failing acceptance tests in `tests/acceptance/test_db_events.py` for `list_events` covering the shared row shape for a task comment and a fact verification, the `since`, `by`, and `kind` filters combining with AND, and the tie-break on equal `created_at` set through direct SQL, then add `list_events` to `src/corvee/db/events.py` and verify the file passes

## 2. CLI command

- [x] 2.1 Write failing acceptance tests in `tests/acceptance/test_cli_log.py` for the scenarios in `specs/activity-log/spec.md`, including the merged local and global feed, `--limit` applied after the merge, exit 2 for `--since banana`, `--kind nonsense`, `--limit 0`, and `-o wide`, exit 6 for `--scope local` without a project, a global-only run from an uninitialized directory, an empty feed printing nothing, and `log` leaving a task's events and `updated_at` unchanged
- [x] 2.2 Add `emit_events` to `src/corvee/output.py` and an optional `ref` on the private event line formatter, with unit tests in `tests/unit/test_output.py` showing the ref lands after the timestamp and that `task show` and `fact show` lines are unchanged, and verify `hatch run test tests/unit/test_output.py` passes
- [x] 2.3 Add `src/corvee/cli/commands/log.py` with a `log_events` function, the `log` command, and an `--help` epilog of at least three runnable examples, using `-d`, `-s`, `-n`, `-o`, `-y` for `--by`, and `-K` for `--kind`, register it in `src/corvee/cli/main.py`, and verify `tests/acceptance/test_cli_log.py` plus the epilog and short-alias tests in `test_cli_explain_and_epilogs.py` and `test_cli_params.py` pass

## 3. MCP tool

- [x] 3.1 Update `_EXPECTED_TOOLS` in `tests/e2e/test_mcp_protocol.py` to include `log`, add `"Twenty-eight": 28` to the count words in `tests/acceptance/test_mcp_docs_tool_inventory.py`, and write failing tests in `tests/acceptance/test_mcp_read_tools.py` for the default cap of 20 with `omitted`, the `by` filter, exit 2 for a bad `since` or `kind` or `limit` 0, and `session_id` rejected as `unknown_argument`
- [x] 3.2 Add the `log` tool to `src/corvee/mcp/tools_read.py` calling `log_events` and returning `{"result", "omitted"}`, mention it in `_BASE_INSTRUCTIONS` in `src/corvee/mcp/server.py`, and verify the new tests plus `test_mcp_tool_descriptions.py` and `test_mcp_unknown_arguments.py` pass
- [x] 3.3 Change the count word in `docs/mcp.md` to `Twenty-eight`, add a `log` row to its tool table, and verify `tests/acceptance/test_mcp_docs_tool_inventory.py` passes

## 4. Orientation and docs

- [x] 4.1 Write a failing assertion in the explain acceptance test that a `corvee log --since` example with a comment about what other actors changed appears before the `task add` example, then add it to `EXPLAIN_TEXT` in `src/corvee/cli/commands/explain.py` and verify the test passes
- [x] 4.2 Add a short paragraph on catching up with `corvee log --since` to `docs/quickstart.md`, and verify `hatch run docs-build` passes

## 5. Integration checks

- [x] 5.1 Run `openspec validate add-activity-log --strict` and verify it reports no errors
- [x] 5.2 Run `hatch run check` and verify every prek hook and the 90% coverage gate pass

## Workflow follow-up

- Archive the change after review, which syncs the delta specs into `openspec/specs/`.
- Run `openspec validate --specs --strict` on the synced specs.
