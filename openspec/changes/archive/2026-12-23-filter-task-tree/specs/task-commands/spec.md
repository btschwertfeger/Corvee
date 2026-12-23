# Spec Delta

## MODIFIED Requirements

### Requirement: `task tree` shows a subtree
`corvee task tree <id>` SHALL take exactly one id and walk the `parent_of` subtree under it, including descendants in every state unless filtered. `-o json` SHALL return one nested object of `id`, `state`, `title`, and `children`. Plain text SHALL print one `id [state] title` line per task with two spaces of indent per depth, children in `parent_of` insertion order, the same order `task show` uses for `subtasks`. `-o wide` SHALL be a usage error.

#### Scenario: Nested output
- **WHEN** `TASK-1` has child `TASK-2` which has child `TASK-3` and `corvee task tree TASK-1` runs
- **THEN** `TASK-3` is printed with four spaces of indent

## ADDED Requirements

### Requirement: `task tree` filters its subtree
`task tree` SHALL accept `--state`, `--type`, `--priority`, and repeatable `--label` with `task list`'s filter semantics, so `--state` matches the displayed state while the output prints the stored state. It SHALL keep every task matching all given filters and every ancestor of a match, and omit other descendants. The root SHALL always be shown.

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

#### Scenario: State filter follows the displayed state
- **WHEN** an `open` child of `TASK-1` has an open `blocks` predecessor and `corvee task tree TASK-1 --state blocked` runs
- **THEN** the child is printed with state `open`, and `--state open` omits it

#### Scenario: Filters combine with AND
- **WHEN** one child has label `api` only, another has labels `api` and `urgent`, and `corvee task tree TASK-1 --label api --label urgent` runs
- **THEN** only the second child is printed
