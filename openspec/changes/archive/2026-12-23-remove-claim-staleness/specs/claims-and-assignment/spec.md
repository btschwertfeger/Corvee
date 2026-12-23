# Spec Delta

## MODIFIED Requirements

### Requirement: Unconfigured sessions share one identity
corvee SHALL NOT invent a substitute identity for the `human:$USER` fallback. Two sessions on one machine that both skip `CORVEE_ACTOR` therefore resolve to the same actor, and the second session's claim looks like the first actor's own repeat claim.

#### Scenario: Two sessions, one actor
- **WHEN** two sessions with no `CORVEE_ACTOR` both claim `TASK-1`
- **THEN** both calls succeed

## REMOVED Requirements

### Requirement: Claims never expire but staleness is surfaced
**Reason**: The maintainer asked to drop the staleness signal entirely, not just its CLI surface -- no flag or command anywhere should hint that a claim has gone quiet.
**Migration**: See the new "Claims never expire" requirement below. `corvee task list --stale` no longer exists; there is no replacement query for "claims older than a duration."

## ADDED Requirements

### Requirement: Claims never expire
Claims SHALL NOT expire on their own, and there SHALL be no TTL or heartbeat process. There SHALL be no flag or command that lists or flags a claim by how long it has gone untouched.

#### Scenario: Old claim stays exactly as claimed
- **WHEN** a task's `claimed_at` is set to five hours ago and `corvee task list -o json` runs
- **THEN** the task's `claimed_by` is unchanged
