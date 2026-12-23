# Spec Delta

## MODIFIED Requirements

### Requirement: Core commands with one example each
The block SHALL list the commands needed most of the time with one example each, covering `brief`, `task mine`, `log`, `task ready`, `task search`, `task list`, `task add`, `task claim`, `task update`, `task comment`, `task show`, `task link`, `task claims`, and `task assign`. `brief` and `task mine` SHALL come first and `task search` SHALL precede `task add`, since resuming beats starting something new and checking for an existing task stops duplicate filing.

#### Scenario: Order
- **WHEN** `corvee explain` runs
- **THEN** the `brief` example appears before the `task add` example, and `task search` appears before `task add`

#### Scenario: Brief example names facts
- **WHEN** `corvee explain` runs
- **THEN** the comment on the `brief` example names facts

### Requirement: Track work as it happens
The block SHALL state as a rule, separate from the example flow, that nontrivial work is tracked as it happens and never after the fact. It SHALL say to `task add` with a description and `task claim` before starting, and to record a fact when it is established. It SHALL state that claiming an `open` task also starts it (moves it to `in_progress`).

#### Scenario: Rule present
- **WHEN** `corvee explain` runs
- **THEN** the text says to file and claim a task before starting work and names claiming as the step that sets `in_progress`

### Requirement: Nudge away from default type and priority
After the add and claim example flow, the block SHALL warn against leaving every task at the `task` and `medium` defaults when a more specific value is true, and SHALL recommend recording a real dependency as `task link ... --relation blocks`. It SHALL name `blocked_by` as the JSON and MCP signal while `state` stays `open`.

#### Scenario: Blocks guidance
- **WHEN** `corvee explain` runs
- **THEN** the text mentions `--relation blocks` and `blocked_by`

## REMOVED Requirements

### Requirement: Claim starts an open task, `task start` resumes a paused one
**Reason**: Pausing a claimed task and resuming it happens too rarely to earn a place in the cheat sheet.
**Migration**: See "Claim starts an open task" below. `corvee task start --help` documents resuming.

## ADDED Requirements

### Requirement: Claim starts an open task
The worked example flow SHALL show `task claim` alone moving an `open` task to `in_progress`, rather than a separate `task claim` then `task start` pair.

#### Scenario: Claim-starts in the worked example
- **WHEN** `corvee explain` runs
- **THEN** the worked example's `task claim` line notes the task is now `in_progress`, and no `task start` call appears

### Requirement: Related tasks are grouped under an epic
The block SHALL say related pieces go under a shared `--type epic` task with one `--parent` child each, and SHALL name `task tree` and `task list --parent` for viewing them.

#### Scenario: Epic guidance
- **WHEN** `corvee explain` runs
- **THEN** the text shows `--type epic` and `--parent` examples and names `task tree`

### Requirement: Stage label convention
The block SHALL say a project phase is a label named `stage/<name>`, and SHALL say to check the `stages` section of `brief` before inventing a new one.

#### Scenario: Stage guidance
- **WHEN** `corvee explain` runs
- **THEN** the text mentions `stage/<name>` and the `stages` section of `brief`
