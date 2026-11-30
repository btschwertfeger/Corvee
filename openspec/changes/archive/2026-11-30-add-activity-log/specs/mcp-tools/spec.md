# Spec Delta

## MODIFIED Requirements

### Requirement: Fixed tool inventory
The server SHALL expose exactly these 28 tools: `task_show`, `fact_show`, `brief`, `log`, `task_claim`, `task_unclaim`, `task_comment`, `task_start`, `task_done`, `task_cancel`, `task_review`, `task_reopen`, `task_block`, `task_add`, `task_search`, `fact_search`, `fact_add`, `fact_verify`, `task_update`, `task_label`, `task_unlabel`, `task_link`, `task_unlink`, `task_assign`, `task_unassign`, `fact_revise`, `fact_retract`, and `fact_unverify`.

#### Scenario: Tool count
- **WHEN** a client lists the server's tools
- **THEN** it receives these 28 names and no others

### Requirement: Parameters are described and closed-choice ones carry enums
Every parameter on every tool SHALL carry a JSON schema `description`. Every closed-choice argument (`scope`, `task_type`, `priority`, `state`, `relation`, `kind`) SHALL also carry an `enum`. The `enum` SHALL be advisory, so a bad value still reaches the handler and returns the usage-error shape instead of a protocol-level validation error.

#### Scenario: Bad enum value
- **WHEN** `task_add` is called with `priority` `urgent`
- **THEN** the result is the usage-error shape with exit code 2

#### Scenario: Bad event kind
- **WHEN** `log` is called with `kind` `nonsense`
- **THEN** the result is the usage-error shape with exit code 2

### Requirement: Writers accept `session_id`, readers do not
The 22 tools that write an event SHALL accept an optional `session_id`. `brief`, `log`, `fact_search`, `task_search`, `task_show`, and `fact_show` write nothing and SHALL NOT accept it.

#### Scenario: Read tool with session id
- **WHEN** `task_show` is called with `session_id`
- **THEN** the result is an `unknown_argument` error

## ADDED Requirements

### Requirement: `log` reads the activity feed
`log` SHALL accept an optional `scope` (default `all`), `since` duration, `by` actor, `kind`, and `limit` (default 20, validated `>= 1`, applied to the merged and sorted feed). It SHALL return `{"result": [...], "omitted": <int>}`, where `result` holds the rows `corvee log -o json` returns and `omitted` counts further events the `limit` cut off. A bad `since` or `kind` SHALL be a usage error (exit 2).

#### Scenario: Capped feed
- **WHEN** 25 events exist and `log` runs with no arguments
- **THEN** `result` has 20 entries and `omitted` is 5

#### Scenario: Filter by actor
- **WHEN** `log` is called with `by` `agent:a`
- **THEN** every row in `result` has `actor` `agent:a`
