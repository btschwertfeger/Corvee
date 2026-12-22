# Spec Delta

## MODIFIED Requirements

### Requirement: `task tree` shows a subtree
`corvee task tree <id>` SHALL take exactly one id and walk the `parent_of` subtree under it. `-o json` SHALL return one nested object of `id`, `state`, `title`, and `children`. Plain text SHALL print one `id [state] title` line per task with two spaces of indent per depth, children in `parent_of` insertion order, the same order `task show` uses for `subtasks`. `-o wide` SHALL be a usage error.

It SHALL accept `--state`, `--type`, `--priority`, and `--label` (repeatable, AND semantics), matching `task list`'s flag names and filter semantics exactly. With none given, every descendant in every state SHALL be included, unchanged from today. When any are given: a node matching every given filter SHALL be kept; a non-matching node with at least one matching descendant SHALL stay visible as a connector, so the tree remains navigable down to every match; a non-matching node with no matching descendant SHALL be omitted. The root (the id given on the command line) SHALL always be shown regardless of whether it matches.

#### Scenario: Nested output
- **WHEN** `TASK-1` has child `TASK-2` which has child `TASK-3` and `corvee task tree TASK-1` runs
- **THEN** `TASK-3` is printed with four spaces of indent

#### Scenario: No flags given is unchanged
- **WHEN** `TASK-1` has a `done` child and an `open` child and `corvee task tree TASK-1` runs with no filter flags
- **THEN** both children are printed

#### Scenario: State filter excludes non-matching leaves
- **WHEN** `TASK-1` has a `done` child and an `open` child and `corvee task tree TASK-1 --state open` runs
- **THEN** the `open` child is printed and the `done` child is not

#### Scenario: Non-matching ancestor stays as a connector
- **WHEN** `TASK-1` (`done`) has child `TASK-2` (`done`) which has child `TASK-3` (`open`), and `corvee task tree TASK-1 --state open` runs
- **THEN** `TASK-3` is printed, and `TASK-2` is also printed since it sits on the only path to `TASK-3`

#### Scenario: Root always shown
- **WHEN** `TASK-1` is `done` with no children and `corvee task tree TASK-1 --state open` runs
- **THEN** `TASK-1` is printed even though it does not match `--state open`

#### Scenario: Filters combine with AND
- **WHEN** one child has label `api` only, another has labels `api` and `urgent`, and `corvee task tree TASK-1 --label api --label urgent` runs
- **THEN** only the second child is printed
