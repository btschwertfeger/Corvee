# Design

## Context

Claim staleness touches five capabilities because the same `--stale <duration>` concept (default `4h`) was reused for three unrelated purposes: a `task list` filter, a `doctor` finding (`shared_actor_sessions`), and a `brief` default section. Fact staleness (`fact list --stale`, `doctor`'s `facts.stale`) is a separate re-verification-aging concept on the same flag name in `doctor` and stays. See `proposal.md` for why this is being removed rather than tuned.

## Goals / Non-Goals

**Goals:**
- No passage-of-time signal about a claim anywhere in the CLI or MCP surface.
- `fact` staleness (re-verification aging) keeps working exactly as before, including `doctor --stale`'s duration input for `facts.stale`.
- Every `--force`/claim-conflict behavior is unaffected; only the advisory signal goes away.

**Non-Goals:**
- Not touching `--since` on `task list`/`fact list` beyond rewording its spec text to stop citing `--stale`'s syntax as the shared duration-format definition; its own behavior is unchanged.
- Not introducing a replacement diagnostic for actor-identity collisions (two sessions sharing one unconfigured `CORVEE_ACTOR`); confirmed with the maintainer this goes away with no substitute.

## Decisions

- **`doctor --stale` stays as a flag, repurposed.** It now drives only `facts.stale`'s window; `tasks.stale` is removed from `doctor`'s output shape entirely rather than kept and hardcoded to some default. Alternative considered: drop `--stale` from `doctor` and give fact staleness its own flag name — rejected as unnecessary churn to an orthogonal, unaffected feature.
- **`shared_actor_sessions` is removed, not decoupled onto an independent window.** It reused the same staleness concept; the maintainer was asked directly and chose removal over keeping it on its own hardcoded window (see proposal's Why). `claims-and-assignment`'s "Unconfigured sessions share one identity" requirement keeps describing the underlying race (both claims succeed) but drops the "`doctor` SHALL detect this" sentence.
- **`explain-command`'s "Claims and output conventions" requirement is replaced, not edited in place.** `openspec validate --strict` rejects a MODIFIED requirement that drops a previously-named scenario ("Stale listing", "Custom window", "Staleness note" in the three affected specs) without adding an equal-or-larger set under the same names. Since those scenarios test behavior that no longer exists, each is handled as REMOVED (with Reason/Migration) plus ADDED, and the explain-command requirement is renamed to "Output conventions" since the surviving content is no longer about claims specifically.

## Risks / Trade-offs

- [A long-abandoned claim (crashed agent, dead session) can no longer be surfaced by any built-in signal] → Mitigation: this is the explicit, accepted trade-off the maintainer chose (remove the concept entirely); recovery stays available via `task unclaim`/`--force`, just without a hint for when to reach for it.
- [Scripts or muscle-memory invoking `task list --stale`, `doctor`'s old `tasks.stale` key, or `brief`'s `stale` key break] → Mitigation: this is flagged **BREAKING** in the proposal; `cicd.yaml`'s `test` job and `hatch run check` will catch any remaining internal reference.

## Migration Plan

No data migration: no schema or stored-data changes, only CLI surface, JSON shape, and docs/spec text. Implementation order (each step keeps `hatch run check` green before the next):
1. Remove `task list --stale` (CLI option, `TaskFilter.stale_before`, its SQL condition).
2. Repurpose `doctor --stale` to fact-only; remove `tasks.stale` and `shared_actor_sessions` from its stats/findings.
3. Remove `brief`'s `stale` section (CLI table/JSON, MCP tool).
4. Update `explain.py`'s Claims paragraph and `docs/concurrency.md`.
5. Sweep tests for every removed surface; run `hatch run check`.
6. Archive the change, syncing the five delta specs into the main specs.
