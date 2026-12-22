# Tasks

## 1. Carry filterable fields and add the bottom-up match pass

- [ ] 1.1 In `src/corvee/cli/commands/task/tree.py`'s `_build_tree`, extend each node's stored data with `type`, `priority`, and labels (fetched the same way `state`/`title` already are); verify with a unit/acceptance test that `-o json` output is unchanged with no filters given (byte-for-byte regression check).
- [ ] 1.2 Add a bottom-up pass computing, for each node, whether it or any descendant matches a given filter set; verify with a focused test on a small hand-built tree (no CLI involved yet) that the match set is correct for a three-level chain with the match only at the leaf.

## 2. Add the CLI options and pruning

- [ ] 2.1 Add `--state`, `--type`, `--priority`, and `--label` (repeatable) options to the `tree` command, reusing `task list`'s option definitions/help text where practical; wire them into `_build_tree` so a non-matching, non-connector node is omitted from `children` and the root is always kept; verify `corvee task tree --help` shows the new flags with runnable examples.
- [ ] 2.2 Acceptance tests: state filter excludes a non-matching leaf, a non-matching ancestor survives as a connector to a matching descendant, the root prints even when it doesn't match, labels combine with AND (repeated `--label`), and `-o json`'s nested shape matches plain text's pruning for the same call.

## 3. Final check

- [ ] 3.1 Run `hatch run check`; confirm the no-flags-given path is still byte-for-byte identical to pre-change output on a representative fixture tree.

## Workflow follow-up

- Archive the change once implemented and reviewed, syncing the delta spec into `task-commands`.
- Verify the archived result with `openspec validate --specs --strict`.
