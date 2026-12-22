# Design

## Context

`_build_tree` in `src/corvee/cli/commands/task/tree.py` already does two passes over the subtree: an iterative walk that discovers every descendant (seeded visited-set, so a hand-edited cycle can't hang it), then an iterative render pass from a `discovery_order` list. Filtering needs to decide which nodes survive *before* rendering, based on each node's own fields plus whether any descendant survives -- information the existing discovery pass doesn't carry (it only records parent-to-children edges, not task state/type/priority/labels, and nothing bottom-up).

## Goals / Non-Goals

**Goals:**
- Reuse `task list`'s exact flag names and filter semantics (`--state`, `--type`, `--priority`, `--label`), so a user who already knows `task list --label stage/drafting` needs nothing new to learn.
- Keep the no-flags-given path byte-for-byte identical to today's output.

**Non-Goals:**
- Not reusing `task list`'s SQL-level `TaskFilter`/`list_tasks` machinery directly -- tree already has every task's full row in memory from the existing discovery pass (`require_task` per node), and the pruning decision (keep as connector vs. omit) has no SQL equivalent, so filtering happens in Python over the already-built node map, not as an additional `WHERE` clause.
- Not adding `--all`, pagination, or the relation-filter flags (`--blocks`/`--blocked-by`/`--relates-to`/`--parent`) -- see proposal's Changes section for why each is out of scope.

## Decisions

- **Connector-preserving pruning, not whole-subtree pruning.** Alternative considered: the instant a node doesn't match, drop it and everything below it (simplest to implement -- a single top-down filter pass). Rejected: it would hide a genuinely matching descendant under a non-matching ancestor -- e.g. an `open` child task under a `done` parent task (a completely ordinary shape: a chapter marked done after most work finished, with one leftover open fixme) would vanish entirely under `--state open`, which directly undermines the reason this filtering is being added. Connector-preserving requires a bottom-up pass first (does this node or any descendant match?) before the existing top-down render pass, but keeps the tree fully navigable to every match.
- **Root is exempt from the filter.** The id on the command line is what the caller explicitly asked to see the tree of; filtering it out when it doesn't match its own filter (e.g. `task tree TASK-1 --state open` where `TASK-1` itself is `done`) would make the command fail to answer the question asked ("what does this id's tree look like, filtered"). The root prints regardless; only its descendants are subject to pruning.
- **Filters combine with AND, matching `task list` exactly**, including repeated `--label`. No new combination semantics introduced.

## Risks / Trade-offs

- [A connector node (shown only because a descendant matches) looks identical in plain-text output to a genuinely-matching node, which could read as "this task matches" when it doesn't] → Mitigation: accepted for this change -- `-o json`'s `state`/`type`/`priority`/labels per node already let a caller tell the difference programmatically if it matters; a visual marker (e.g. dimming) is a presentation nicety that can be added later without a spec change, not a correctness requirement.
- [The bottom-up "does this subtree contain a match" pass adds a second full traversal] → Mitigation: negligible at this tool's scale (single-machine, one project's backlog); no pagination or streaming concerns apply to `task tree` today either.

## Migration Plan

No data migration, no breaking change. Implementation order:
1. Extend `_build_tree`'s node map with the fields needed to filter (`type`, `priority`, labels) -- `state` is already present.
2. Add the bottom-up "does this node or a descendant match" pass.
3. Add the four CLI options; wire them into `_build_tree`'s pruning.
4. Tests for each flag alone, combined, the connector case, the root-exemption case, and the no-flags regression case.
5. `task tree --help` epilog example.
