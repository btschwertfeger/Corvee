# Proposal

## Why

`corvee task tree <id>` always walks the full `parent_of` subtree "including descendants in every state" (`openspec/specs/task-commands/spec.md:126`), with zero filtering options (`src/corvee/cli/commands/task/tree.py` takes only the positional ref and `--output`). A subtree mixing a handful of open tasks with a large number of already-done ones is hard to scan. `task list` already solves exactly this with `--state`/`--type`/`--priority`/`--label`; `task tree` should accept the same flags instead of inventing a separate mechanism.

## Changes

- Add `--state`, `--type`, `--priority`, and `--label` (repeatable, AND semantics) to `corvee task tree <id>`, matching `task list`'s existing flag names and filter semantics exactly.
- **Not breaking**: these are new, optional flags. With none given, `task tree` behaves exactly as today -- every descendant, every state.
- Define tree-specific pruning semantics (a flat list filter has no equivalent concept): a node matching every given filter is kept; a non-matching node with at least one matching descendant stays visible as a connector, so the tree remains navigable down to every match; the root (the id given on the command line) is always shown regardless of whether it matches.
- Out of scope, deliberately: `--all` (meaningless, tree's default already includes every state), pagination (`--after`/`--limit`, doesn't fit a tree shape), and the relation filters `--blocks`/`--blocked-by`/`--relates-to`/`--parent` (orthogonal to the `parent_of` walk tree already performs; `--parent` would also conflict with the positional ref argument). `--claimed-by`/`--assigned-to`/`--unclaimed` could be a future addition if wanted; not needed to solve the stated problem.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `task-commands`: "`task tree` shows a subtree" gains the four filter flags and the connector-preserving pruning rule described above. "`task tree` survives cycles" is unrelated and untouched.

## Impact

- CLI: `src/corvee/cli/commands/task/tree.py` (new options, `_build_tree`'s traversal needs a second, bottom-up pass to decide which non-matching nodes survive as connectors).
- DB: none -- this reuses `task_links`/`tasks` queries already in place; filtering is applied to the already-walked in-memory tree, the same way `task list`'s label filter already composes with its other filters.
- Tests: new acceptance tests for each filter flag alone, filters combined (AND), the connector-preserving behavior (a matching descendant under a non-matching ancestor stays reachable), and the no-flags-given regression case (unchanged output).
- Docs: `task tree --help` epilog gains an example; no narrative doc depends on this.
