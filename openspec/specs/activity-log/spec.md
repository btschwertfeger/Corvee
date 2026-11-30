# activity-log Specification

## Purpose

`corvee log` answers what other actors did across tasks and facts since a given time. It merges the existing task and fact event timelines into one newest-first feed, so a resuming session reads one list instead of opening every touched record.

## Requirements

### Requirement: `log` prints one merged event feed
`corvee log [--since <duration>] [--by <actor>] [--kind <kind>] [--scope local|global|all] [--limit <n>] [-o table|json]` SHALL return the events of every task and fact, one row per event. It SHALL be read-only, write no event, and leave `updated_at` untouched.

#### Scenario: Task and fact events together
- **WHEN** a comment on `TASK-1` and a verification of `FACT-2` exist and `corvee log -o json` runs
- **THEN** the array holds both events

#### Scenario: Reading writes nothing
- **WHEN** `corvee log` runs, then `corvee task show TASK-1 -o json`
- **THEN** `events` and `updated_at` on `TASK-1` match what they were before `log` ran

### Requirement: Event rows share one shape
With `-o json` each event SHALL be one object with the keys `ref`, `scope`, `kind`, `field`, `old_value`, `new_value`, `body`, `proof`, `note`, `actor`, `session_id`, and `created_at`. `ref` SHALL be the record's namespaced id, such as `TASK-14` or `FACT-GLOBAL-2`. A key that the event's record type does not carry SHALL be null.

#### Scenario: Task comment
- **WHEN** `TASK-1` has a comment and `corvee log --kind comment -o json` runs
- **THEN** the row has `ref` `TASK-1`, `scope` `local`, `body` set, and `proof` and `note` null

#### Scenario: Fact verification
- **WHEN** `FACT-2` is verified with proof and `corvee log --kind verified -o json` runs
- **THEN** the row has `ref` `FACT-2`, `proof` set, and `body` and `field` null

### Requirement: Events are ordered newest first
`log` SHALL sort by `created_at` descending. Rows with equal `created_at` SHALL break the tie by `scope` (`local` first), then task events before fact events, then newest event first within one database.

The tie rule keeps a repeated query returning the same array, which makes `--limit` meaningful.

#### Scenario: Interleaved records
- **WHEN** events are written to `TASK-1`, then `FACT-1`, then `TASK-2` in that order and `corvee log -o json` runs
- **THEN** the rows come back for `TASK-2`, `FACT-1`, `TASK-1`

#### Scenario: Equal timestamps
- **WHEN** a task event and a fact event in one database share one `created_at`
- **THEN** the task event is listed first

### Requirement: `--since` keeps recent events
`--since <duration>` SHALL keep events with `created_at >= now - <duration>`, using the duration syntax of `--stale`. Without it `log` SHALL apply no lower bound. A malformed duration SHALL exit 2 with error code `invalid_duration`.

#### Scenario: Recent only
- **WHEN** one event is two days old and one is an hour old and `corvee log --since 1d -o json` runs
- **THEN** only the hour-old event is returned

#### Scenario: Bad duration
- **WHEN** `corvee log --since banana` runs
- **THEN** the exit code is 2 with error code `invalid_duration`

### Requirement: `--by` and `--kind` filter events
`--by <actor>` SHALL keep events whose `actor` equals the value exactly. `--kind <kind>` SHALL keep events of one kind, where `kind` is `created`, `comment`, `field_change`, `revised`, `verified`, `unverified`, or `retracted`, and any other value SHALL exit 2. Filters SHALL combine with AND.

#### Scenario: One actor's comments
- **WHEN** `agent:a` and `agent:b` each comment and `corvee log --by agent:a --kind comment -o json` runs
- **THEN** only `agent:a`'s comment is returned

#### Scenario: Unknown kind
- **WHEN** `corvee log --kind nonsense` runs
- **THEN** the exit code is 2

### Requirement: `--limit` applies to the merged feed
`--limit <n>` SHALL keep the first `n` rows of the merged, sorted feed and never apply per database. Without it `log` SHALL apply no cap. `--limit` SHALL require a positive integer, and `0` or a negative value SHALL exit 2.

#### Scenario: Newest event lives in the global database
- **WHEN** the newest event belongs to a global task and `corvee log --limit 1 -o json` runs
- **THEN** the single row is that global event

#### Scenario: Zero limit
- **WHEN** `corvee log --limit 0` runs
- **THEN** the exit code is 2

### Requirement: `log --scope` follows `task list`
`--scope` SHALL default to `all` and behave as on `task list`. A missing local project or global database SHALL drop out of the merge silently, `log` SHALL NOT create the global database, and an explicit `--scope local` without a project SHALL exit 6 with error code `no_project`.

#### Scenario: Global feed from anywhere
- **WHEN** `corvee log --scope global` runs in an uninitialized directory
- **THEN** the exit code is 0

#### Scenario: Explicit local without a project
- **WHEN** `corvee log --scope local` runs where no project resolves
- **THEN** the exit code is 6 with error code `no_project`

### Requirement: Plain text prints one line per event
`-o table` SHALL print one line per event holding the timestamp, `ref`, actor, kind, and the detail `task show` prints for that kind under `events:`. A feed with no rows SHALL print nothing. `-o wide` SHALL exit 2.

#### Scenario: Comment line
- **WHEN** `agent:a` comments `rate limit hit` on `TASK-1` and `corvee log` runs
- **THEN** a line holds the timestamp, `TASK-1`, `agent:a`, `comment`, and `rate limit hit`

#### Scenario: Empty feed
- **WHEN** no event matches and `corvee log` runs
- **THEN** stdout is empty and the exit code is 0
