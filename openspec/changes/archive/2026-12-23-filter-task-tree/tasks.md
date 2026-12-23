# Tasks

## 1. Match and prune

- [x] 1.1 Get the matching ids from `list_tasks` and prune in `_build_tree`'s reverse pass; existing tree tests stay green with no filters given.

## 2. Add the CLI options and pruning

- [x] 2.1 Add `--state`, `--type`, `--priority`, and `--label` (repeatable) options to the `tree` command, reusing `task list`'s option definitions/help text where practical; wire them into `_build_tree` so a non-matching, non-connector node is omitted from `children` and the root is always kept; verify `corvee task tree --help` shows the new flags with runnable examples.
- [x] 2.2 Acceptance tests: state filter excludes a non-matching leaf, a non-matching ancestor survives as a connector to a matching descendant, the root prints even when it doesn't match, labels combine with AND (repeated `--label`), and `-o json`'s nested shape matches plain text's pruning for the same call.

## 3. Final check

- [x] 3.1 Run `hatch run check`; confirm the no-flags-given path is still byte-for-byte identical to pre-change output on a representative fixture tree.

## Workflow follow-up

- Archive the change once implemented and reviewed, syncing the delta spec into `task-commands`.
- Verify the archived result with `openspec validate --specs --strict`.
