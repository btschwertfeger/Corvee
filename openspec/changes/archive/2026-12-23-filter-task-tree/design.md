# Design

## Context

`_build_tree` in `src/corvee/cli/commands/task/tree.py` does two passes over the subtree: an iterative walk that discovers every descendant (seeded visited-set, so a hand-edited cycle can't hang it), then an iterative render pass over `discovery_order` in reverse, so every child is built before its parent. That second pass can drop non-matching nodes without another traversal.

## Goals / Non-Goals

**Goals:**
- Reuse `task list`'s exact flag names and filter semantics (`--state`, `--type`, `--priority`, `--label`), so a user who already knows `task list --label stage/drafting` needs nothing new to learn.
- Keep the no-flags-given path byte-for-byte identical to today's output.

**Non-Goals:**
- Not adding `--all`, pagination, or the relation-filter flags (`--blocks`/`--blocked-by`/`--relates-to`/`--parent`) -- see proposal's Changes section for why each is out of scope.

## Decisions

- **Matching reuses `list_tasks`.** The matching ids come from the same `TaskFilter` query `task list` runs, so the semantics cannot drift. This includes `--state` matching the displayed state: an `open` task with an open blocker matches `blocked` and still prints its stored state. Comparing the fields of each node in Python would have to restate that rule.
- **Connector-preserving pruning, not whole-subtree pruning.** Alternative considered: the instant a node doesn't match, drop it and everything below it (simplest to implement -- a single top-down filter pass). Rejected: it would hide a genuinely matching descendant under a non-matching ancestor -- e.g. an `open` child task under a `done` parent task (a completely ordinary shape: a chapter marked done after most work finished, with one leftover open fixme) would vanish entirely under `--state open`, which directly undermines the reason this filtering is being added. Connector-preserving requires a bottom-up pass first (does this node or any descendant match?) before the existing top-down render pass, but keeps the tree fully navigable to every match.
- **Root is exempt from the filter.** The id on the command line is what the caller explicitly asked to see the tree of; filtering it out when it doesn't match its own filter (e.g. `task tree TASK-1 --state open` where `TASK-1` itself is `done`) would make the command fail to answer the question asked ("what does this id's tree look like, filtered"). The root prints regardless; only its descendants are subject to pruning.
- **Filters combine with AND, matching `task list` exactly**, including repeated `--label`. No new combination semantics introduced.

## Risks / Trade-offs

- [A connector node looks identical in plain text to a matching node] → Accepted. `-o json` carries each node's `state`, and `task show` gives the rest.
- [The match query reads every matching task in the database, inside or outside the subtree] → Negligible at this tool's scale.

## Migration Plan

No data migration, no breaking change.
