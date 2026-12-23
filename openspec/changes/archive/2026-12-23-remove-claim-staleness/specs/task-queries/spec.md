# Spec Delta

## MODIFIED Requirements

### Requirement: `task list` options
`corvee task list` (alias `ls`) SHALL accept `--state`, `--type`, `--priority`, `--label`, `--parent`, `--blocks`, `--blocked-by`, `--relates-to`, `--claimed-by`, `--unclaimed`, `--assigned-to`, `--since <duration>`, `--all`, `--scope`, `--after`, `--limit`, and `--fields`. By default it SHALL exclude `done` and `cancelled` tasks, and `--all` SHALL include them.

#### Scenario: Default hides closed tasks
- **WHEN** a `done` task exists and `corvee task list` runs
- **THEN** the `done` task is not listed

### Requirement: `--since` matches recent updates
`--since <duration>` on `task list` and `fact list` SHALL match `updated_at >= now - <duration>`, where `<duration>` is an integer followed by `s`, `m`, `h`, `d`, or `w`. On `task list` it SHALL compose with the open-only default, and `--all` SHALL also catch tasks closed in that window.

#### Scenario: Recently closed
- **WHEN** a task was closed an hour ago and `corvee task list --since 7d --all` runs
- **THEN** the task is listed
