# Proposal

## Why

Claims never expire on their own today, but `corvee` surfaces a "staleness"
signal anyway — `task list --stale [<duration>]` (default `4h`), `doctor`'s
`tasks.stale` count and `shared_actor_sessions` finding (same window), and
`brief`'s default `stale` section — all meant as the input to a deliberate
`task claim --force`. The maintainer doesn't want this signal at all: no
passage-of-time hint anywhere, for a solo/small-team workflow where a claim
sitting quiet for a few hours (or days, across an intermittent research
task) is normal, not a problem to flag. A claim should only ever change via
an explicit `task unclaim` or a deliberate `--force` steal.

Fact staleness (`fact list --stale`, `doctor`'s `facts.stale`) is a
separate, unrelated re-verification-aging concept and stays untouched.

## What Changes

- **BREAKING**: Remove `--stale`/`-i` from `task list`; no duration-based
  claim filter remains.
- **BREAKING**: Remove `--stale` from `doctor`; `tasks.stale` drops out of
  its JSON/table shape and table output. `facts.stale` (fact re-verification
  aging, unrelated) stays, with its own `--stale <duration>` option taking
  over doctor's duration input.
- **BREAKING**: Remove the `shared_actor_sessions` finding from `doctor`.
  It reused the same stale-window concept to flag two live sessions sharing
  one unconfigured actor string on a claim; removing the window removes its
  only input.
- **BREAKING**: Remove `brief`'s `stale` section (`--scope`-merged tasks
  whose claim has gone quiet) from both CLI table/JSON output and the MCP
  `brief` tool's structured result. The remaining keys are `mine`, `ready`,
  `facts`, `labels`, and `stages`.
- Update `docs/concurrency.md`'s "What a claim means" section: drop the
  "but staleness is surfaced" half, keep "claims never expire on their own".
- Update the `explain` cheat sheet's Claims paragraph to drop the "goes
  stale after 4h" mention and the `task list --stale` pointer.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `claims-and-assignment`: "Claims never expire but staleness is surfaced"
  becomes "Claims never expire" — drop the staleness-surfacing half of the
  requirement and its scenario.
- `task-queries`: drop `--stale` from `task list`'s documented option list;
  reword the `--since` requirement's duration-syntax cross-reference so it
  no longer points at `--stale` as the shared format definition.
- `project-health`: drop `tasks.stale` from `doctor`'s JSON shape and the
  `--stale` window's claim-counting half; drop the `shared_actor_sessions`
  finding kind and its requirement/scenario entirely; `facts.stale` and its
  own window behavior are untouched.
- `session-brief`: drop `stale` from the JSON key list, the
  capped/fixed-cutoff requirement, the `--scope`-follows-`task-list`
  requirement, and the plain-text section-header list. Record the shipped
  `stages` key, which the spec does not mention yet.
- `mcp-tools`: the `brief` tool's section list drops `stale` and names
  `stages`.
- `cli-conventions`: the bad-duration scenario and the `-S` collision note
  no longer cite `task list --stale`.
- `facts`: `fact list --stale` states its own default and duration syntax
  instead of pointing at `task list --stale`.
- `explain-command`: "Claims and output conventions" drops the "claim goes
  stale after 4h" wording requirement; its scenario no longer expects that
  mention.

## Impact

- CLI: `src/corvee/cli/commands/task/list_.py` (`--stale` option, filter
  wiring), `src/corvee/cli/commands/doctor.py` (`--stale` option, output),
  `src/corvee/cli/commands/brief.py` (`stale_section`, JSON/table assembly),
  `src/corvee/cli/commands/explain.py` (Claims paragraph).
- DB: `src/corvee/db/tasks.py` (`TaskFilter.stale_before`, its SQL
  condition, `ready_tasks`/`list_tasks` if they reference it), `src/corvee/
  db/stats.py` (`tasks.stale` counting, `shared_actor_sessions` detection).
- MCP: `src/corvee/mcp/tools_read.py` (`brief` tool's `stale` key,
  `doctor`/`list` tool option surfaces if they expose `--stale`).
- Docs: `docs/concurrency.md`.
- Tests: every acceptance/unit/e2e test asserting `--stale`, `tasks.stale`,
  `shared_actor_sessions`, or `brief`'s `stale` section needs removing or
  rewriting.
- No change to fact staleness (`fact list --stale`, `doctor`'s
  `facts.stale`) or to `--force`/claim-conflict behavior itself.
