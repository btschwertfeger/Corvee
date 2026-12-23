# Tasks

## 1. Remove `task list --stale`

- [x] 1.1 Remove the `--stale`/`-i` option from `src/corvee/cli/commands/task/list_.py` and the `stale_before` field/filter from `TaskFilter`/`list_tasks` in `src/corvee/db/tasks.py`; remove or rewrite the acceptance tests exercising it; verify `corvee task list --help` no longer lists `--stale` and `hatch run test -k list` passes.

## 2. Repurpose `doctor --stale` to facts only

- [x] 2.1 Remove `tasks.stale` from `project_stats` in `src/corvee/db/stats.py` and from `doctor`'s JSON/table output in `src/corvee/cli/commands/doctor.py`; remove or rewrite affected tests; verify `corvee doctor -o json` has no `tasks.stale` key while `facts.stale` still works with `corvee doctor --stale 1h -o json`.
- [x] 2.2 Remove the `shared_actor_sessions` detection function and its finding kind from `src/corvee/db/stats.py`; remove or rewrite affected tests; verify `corvee doctor -o json` never reports a `shared_actor_sessions` finding even when two sessions share one actor on one claim.

## 3. Remove `brief`'s `stale` section

- [x] 3.1 Remove `stale_section()` and its CLI table/JSON wiring from `src/corvee/cli/commands/brief.py`; remove or rewrite `tests/acceptance/test_cli_brief.py` cases exercising it; verify `corvee brief -o json` has no `stale` key and plain-text output has no `stale:` header.
- [x] 3.2 Remove the `stale` key (and its docstring mention) from the MCP `brief` tool in `src/corvee/mcp/tools_read.py`; remove or rewrite affected MCP tests (`tests/acceptance/test_mcp_read_tools.py`, `tests/e2e/test_mcp_protocol.py`); verify the MCP `brief` tool's structured result has no `stale` key.

## 4. Update docs and the explain cheat sheet

- [x] 4.1 Update the Claims paragraph in `src/corvee/cli/commands/explain.py` to drop the "goes stale after 4h" mention and the `task list --stale` pointer; update `tests/acceptance/test_cli_explain_and_epilogs.py` accordingly; verify `corvee explain` output.
- [x] 4.2 Update `docs/concurrency.md`'s "What a claim means" section to drop the "but staleness is surfaced" half, keeping "claims never expire on their own"; verify by reading the rendered section.

## 5. Final sweep

- [x] 5.1 Grep the repo (`src/`, `tests/`, `docs/`, non-archived `openspec/specs/`) for remaining claim-staleness references (`stale_before`, `tasks.stale`, `shared_actor_sessions`, `brief`'s `stale` key) distinct from fact staleness, and fix any stragglers; run `hatch run check` green.

## Workflow follow-up

- Archive the change once implemented and reviewed, syncing the eight delta specs into the main specs.
- Verify the archived result with `openspec validate --specs --strict`.
