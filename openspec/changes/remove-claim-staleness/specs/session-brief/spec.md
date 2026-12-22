# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: `brief` composes five sections`
- TO: `### Requirement: `brief` composes four sections`

- FROM: `### Requirement: `ready` is capped and `stale` is fixed`
- TO: `### Requirement: `ready` is capped`

## MODIFIED Requirements

### Requirement: `brief` composes four sections
`corvee brief [--scope local|global|all] [-o table|wide|json]` SHALL combine `task mine`, `task ready`, `fact list`, and `task labels` in one read-only call, with no query logic of its own. With `-o json` it SHALL return one object with the keys `mine`, `ready`, `facts`, and `labels`, each holding the same row shape as its source command.

#### Scenario: JSON keys
- **WHEN** `corvee brief -o json` runs
- **THEN** stdout is an object with `mine`, `ready`, `facts`, and `labels` arrays

### Requirement: `ready` is capped
The `ready` section SHALL be capped at 5 rows and SHALL NOT be configurable through a flag. A caller wanting more uses `task ready --limit`.

#### Scenario: Cap
- **WHEN** ten tasks are ready and `corvee brief -o json` runs
- **THEN** `ready` holds five

### Requirement: `brief --scope` follows `task list`
`--scope` SHALL default to `all` and behave exactly as on `task list`, applied identically to `mine`, `ready`, and `facts`, including dropping a missing local project so that a purely global `brief` runs from any directory.

#### Scenario: Global brief from anywhere
- **WHEN** `corvee brief --scope global` runs in an uninitialized directory
- **THEN** the exit code is 0

### Requirement: Plain-text output omits empty sections
Plain-text output SHALL render labeled `mine:`, `ready:`, `facts:`, and `labels:` sections, each as the same fixed-width table its source command uses. A section with zero rows SHALL be omitted entirely instead of printing a header over an empty table.

#### Scenario: Clean backlog
- **WHEN** nothing is claimed or ready and no facts or labels exist
- **THEN** `corvee brief` prints no section headers

#### Scenario: Fact columns
- **WHEN** a fact exists and `corvee brief` runs
- **THEN** the `facts:` table has the columns `ID`, `CLAIM`, and `STATUS`

#### Scenario: Long claim cut
- **WHEN** a fact with a 100-character claim exists and `corvee brief` runs
- **THEN** the claim cell in the `facts:` table is 60 cells wide and ends in `...`

#### Scenario: Wide fact columns
- **WHEN** a fact exists and `corvee brief -o wide` runs
- **THEN** the `facts:` table has the columns `fact list -o wide` shows and carries the full claim
