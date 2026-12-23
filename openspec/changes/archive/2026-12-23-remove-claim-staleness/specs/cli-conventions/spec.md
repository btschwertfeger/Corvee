# Spec Delta

## MODIFIED Requirements

### Requirement: Exit 2 covers invalid input
Exit 2 SHALL cover a bad flag, an unknown `--fields` name, an invalid state, a cross-namespace id, an id outside the `identifiers` grammar, a malformed `--stale` or `--since` duration, `import` of malformed JSON, a dump missing `schema_version` or carrying a non-integer one, and a dump row with an unknown column.

#### Scenario: Bad duration
- **WHEN** `corvee fact list --stale banana` runs
- **THEN** the exit code is 2

### Requirement: Uppercase variants resolve in-command collisions
When two option names in one command collide, the second SHALL take an uppercase variant of the first's letter. These are `--parent`/`-P` beside `--priority`/`-p`, `--blocked-by`/`-B` beside `--blocks`/`-b`, `--state`/`-S` beside `--scope`/`-s`, `--status`/`-S` on `fact list`, and `--title`/`-T` beside `--type`/`-t`.

#### Scenario: Parent alias
- **WHEN** `corvee task list -P TASK-1` runs
- **THEN** it filters to direct children of `TASK-1`
