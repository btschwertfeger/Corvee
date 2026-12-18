# Spec Delta

## MODIFIED Requirements

### Requirement: A claim means active work
A claim SHALL mean an actor is working on the task right now, and claiming an `open` task SHALL assert that immediately by starting it (see "Claiming an open task starts it"). A claim is not an assignment, a reservation, or an ownership record. `task add` SHALL NOT claim the task it creates. An actor that stops without finishing SHALL release the claim with `task unclaim`, or pause while keeping the claim with `task update --state open`.

#### Scenario: Add does not claim
- **WHEN** `corvee task add "x" --description "y" -o json` runs
- **THEN** the returned task has `claimed_by` null

### Requirement: Claiming is atomic
`corvee task claim <id> [<id> ...]` SHALL set `claimed_by` to the actor and `claimed_at` to now with a single conditional `UPDATE ... WHERE claimed_by IS NULL`, checked by rows affected. When the claim also starts the task (see "Claiming an open task starts it"), the state transition SHALL be part of the same transaction. Multiple ids SHALL apply in one transaction, all-or-nothing.

#### Scenario: Two processes race
- **WHEN** two processes claim the same unclaimed task at once
- **THEN** exactly one succeeds and the other exits 4

## ADDED Requirements

### Requirement: Claiming an open task starts it
A claim that succeeds while the task's stored state is `open` SHALL also transition it to `in_progress`, in the same transaction as the claim. This SHALL apply to a fresh claim, a repeat claim (heartbeat) by the current claimant, and a `--force` steal. A claim on a task already `blocked`, `review`, or `in_progress` SHALL leave its state unchanged. The existing terminal check (`done`/`cancelled` cannot be claimed, `--force` included) is unaffected.

#### Scenario: Fresh claim on an open task
- **WHEN** `corvee task claim TASK-1` runs on an `open`, unclaimed task
- **THEN** the task is claimed by the caller and its state becomes `in_progress`

#### Scenario: Repeat claim on an open task
- **WHEN** the current claimant re-runs `corvee task claim TASK-1` on a task they hold that is still `open` (for example, paused earlier with `task update --state open`)
- **THEN** `claimed_at` refreshes and the state becomes `in_progress`

#### Scenario: Forced steal of an open task
- **WHEN** `corvee task claim TASK-1 --force` steals an open task from another actor
- **THEN** the new claimant holds the task and its state becomes `in_progress`

#### Scenario: Claiming a non-open state leaves it unchanged
- **WHEN** `corvee task claim TASK-1` runs on a task already `blocked`, `review`, or `in_progress`
- **THEN** the claim succeeds and the task's state is unchanged
