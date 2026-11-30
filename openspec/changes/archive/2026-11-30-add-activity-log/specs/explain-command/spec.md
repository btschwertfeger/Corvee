# Spec Delta

## MODIFIED Requirements

### Requirement: Core commands with one example each
The block SHALL list the commands needed most of the time with one example each, covering `brief`, `task mine`, `log`, `task ready`, `task search`, `task list`, `task add`, `task claim`, `task start`, `task update`, `task comment`, `task show`, `task link`, `task claims`, and `task assign`. `brief` and `task mine` SHALL come first and `task search` SHALL precede `task add`, since resuming beats starting something new and checking for an existing task stops duplicate filing.

#### Scenario: Order
- **WHEN** `corvee explain` runs
- **THEN** the `brief` example appears before the `task add` example, and `task search` appears before `task add`

#### Scenario: Brief example names facts
- **WHEN** `corvee explain` runs
- **THEN** the comment on the `brief` example names facts

## ADDED Requirements

### Requirement: `log` catches a resuming session up
The block SHALL show a `corvee log --since` example before any `task add` example. Its comment SHALL say it shows what other actors changed since a given time.

#### Scenario: Log example
- **WHEN** `corvee explain` runs
- **THEN** a `corvee log --since` example appears before the `task add` example, with a comment about what other actors changed
