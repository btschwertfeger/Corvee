# project-health Specification

## Purpose

`corvee doctor` answers "how big is this backlog, how much of it is stuck, and is the database sound" in one call. It reports counts and integrity findings that no count could reveal, so a broken database cannot report as healthy.

## Requirements

### Requirement: `doctor` reports one document
`corvee doctor [--stale <duration>] [-o table|json]` SHALL emit one JSON object with a top-level `schema_version` and a `local` and a `global` key. Each of those SHALL hold `db_path`, `tasks` (`total`, `by_state`, `claimed`), `facts` (`total`, `by_status`, `stale`), `labels` (a count), and `findings`.

#### Scenario: Shape
- **WHEN** `corvee doctor -o json` runs in a project
- **THEN** stdout is an object whose `local` entry has `db_path`, `tasks`, `facts`, `labels`, and `findings`, and whose `facts` has `total`, `by_status`, and `stale`

### Requirement: Table output uses prefixed lines
Table output SHALL print the same fields as plain `local.` and `global.` prefixed `key: value` lines, since there is one row per database and not many.

#### Scenario: Prefixes
- **WHEN** `corvee doctor` runs in a project
- **THEN** lines such as `local.tasks.total: 3` appear

#### Scenario: Stale facts line
- **WHEN** `corvee doctor` runs in a project
- **THEN** a `local.facts.stale:` line appears

### Requirement: `doctor` never hard-fails outside a project
`local` SHALL be `null` when no project resolves from the current directory, and `global` SHALL be `null` when `~/.corvee/corvee.db` does not exist. `doctor` SHALL be read-only, using a plain `BEGIN`, and SHALL NOT create the global database.

#### Scenario: No project, no global database
- **WHEN** `corvee doctor -o json` runs in an uninitialized directory on a machine without a global database
- **THEN** the exit code is 0, `local` and `global` are null, and no file is created

### Requirement: Findings are a list of integrity problems
`findings` SHALL be a list of objects, empty on a healthy project. Two kinds exist, `cycle` and `dangling_foreign_key`, because no count can reveal them.

#### Scenario: Healthy project
- **WHEN** `corvee doctor -o json` runs against a sound database
- **THEN** `local.findings` is `[]`

### Requirement: Cycle findings
A `blocks` or `parent_of` cycle SHALL be reported as `{"kind": "cycle", "relation": "blocks"|"parent_of", "task_ids": [...]}`, giving the cycle in edge order as a closed loop that repeats the first id last. `link` is cycle-checked on insert, so only a hand-edited database can hold one.

#### Scenario: Hand-edited cycle
- **WHEN** a database holds `A blocks B` and `B blocks A` and `corvee doctor -o json` runs
- **THEN** `findings` has a `cycle` entry with relation `blocks` and task ids `[A, B, A]`

### Requirement: Dangling foreign key findings
Each `PRAGMA foreign_key_check` hit SHALL be reported as `{"kind": "dangling_foreign_key", "table": <name>, "rowid": <n>, "references": <parent table>}`, since `PRAGMA foreign_keys` is only set on connections corvee itself opens.

#### Scenario: Orphan row
- **WHEN** a `task_events` row references a task deleted outside corvee
- **THEN** `findings` has a `dangling_foreign_key` entry for `task_events` referencing `tasks`

### Requirement: Cycle detection is per relation and read-only
Cycles SHALL be detected with a white, gray, black depth-first search over `task_links`, one relation at a time, so a `blocks` cycle and a `parent_of` cycle are reported separately. Every integrity check SHALL be read-only and run inside `doctor`'s plain `BEGIN`.

#### Scenario: Separate reports
- **WHEN** a database holds one `blocks` cycle and one `parent_of` cycle
- **THEN** `findings` holds two `cycle` entries, one per relation

### Requirement: `doctor --stale` sets the fact stale window
`--stale` SHALL set the duration behind `facts.stale`, defaulting to `4h`. `facts.stale` counts the facts `fact list --stale` returns for that window, which are `verified` facts whose `verified_at` is older than it and never `unverified` or `retracted` ones.

#### Scenario: Stale fact
- **WHEN** a fact was verified 2 hours ago and `corvee doctor --stale 1h -o json` runs
- **THEN** `local.facts.stale` is 1

#### Scenario: Unverified fact never stale
- **WHEN** an `unverified` fact exists and `corvee doctor --stale 1h -o json` runs
- **THEN** `local.facts.stale` is 0
