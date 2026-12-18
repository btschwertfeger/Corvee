# Spec Delta

## MODIFIED Requirements

### Requirement: Track work as it happens
The block SHALL state as a rule, separate from the example flow, that nontrivial work is tracked as it happens and never after the fact. It SHALL say to `task add` with a description and `task claim` before starting, and to record a fact when it is established. It SHALL state that claiming an `open` task also starts it (moves it to `in_progress`), and that `task start` resumes a task paused back to `open` while still claimed, without re-claiming it.

#### Scenario: Rule present
- **WHEN** `corvee explain` runs
- **THEN** the text says to file and claim a task before starting work and names claiming as the step that sets `in_progress`

## ADDED Requirements

### Requirement: Claim starts an open task, `task start` resumes a paused one
The worked example flow SHALL show `task claim` alone moving an `open` task to `in_progress`, rather than a separate `task claim` then `task start` pair. The block SHALL explain `task start` as the way to resume a task that was paused back to `open` with `task update --state open` while the claim stayed with the same actor, without needing to re-claim it.

#### Scenario: Claim-starts in the worked example
- **WHEN** `corvee explain` runs
- **THEN** the worked example's `task claim` line is immediately followed by a comment or step noting the task is now `in_progress`, with no separate `task start` call in that same flow

#### Scenario: `task start` described as resuming
- **WHEN** `corvee explain` runs
- **THEN** the text says `task start` resumes a task paused back to `open` while still claimed
