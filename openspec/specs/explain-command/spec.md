# explain-command Specification

## Purpose

An agent should not need every subcommand's `--help` or the README to learn that corvee exists and how to use it minimally. `corvee explain` prints one short, fixed orientation block that an agent reads once per session.

## Requirements

### Requirement: `explain` is static and cheap
`corvee explain` SHALL print a fixed plain-text block, with no database access and no `-o`/`--output` flag, small enough to read once per session without consuming meaningful context.

The static output also means `explain` never surfaces live data such as label names, which `brief` provides instead.

#### Scenario: Works anywhere
- **WHEN** `corvee explain` runs in a directory with no project and no global database
- **THEN** the exit code is 0 and no file is created

#### Scenario: No output flag
- **WHEN** `corvee explain -o json` runs
- **THEN** the exit code is 2

### Requirement: Output is grouped under three headers
The block SHALL be grouped under the plain headers `TASKS`, `FACTS`, and a closing `GENERAL`, so a task-only agent can skip `FACTS`. Content that applies to both (`--global`, `--actor` and `--session-id`, the `-o json` convention, the `--help` pointer) SHALL stay in `GENERAL` without duplication.

#### Scenario: Headers present
- **WHEN** `corvee explain` runs
- **THEN** the lines `TASKS`, `FACTS`, and `GENERAL` appear in that order

### Requirement: Purpose statement
The block SHALL open with corvee's purpose, including that claims support multiple concurrent agents and that a separate store holds checked-true facts.

#### Scenario: Purpose present
- **WHEN** `corvee explain` runs
- **THEN** the first paragraph mentions multiple agents and a store of checked-true facts

### Requirement: Core commands with one example each
The block SHALL list the commands needed most of the time with one example each, covering `brief`, `task mine`, `log`, `task ready`, `task search`, `task list`, `task add`, `task claim`, `task update`, `task comment`, `task show`, `task link`, `task claims`, and `task assign`. `brief` and `task mine` SHALL come first and `task search` SHALL precede `task add`, since resuming beats starting something new and checking for an existing task stops duplicate filing.

#### Scenario: Order
- **WHEN** `corvee explain` runs
- **THEN** the `brief` example appears before the `task add` example, and `task search` appears before `task add`

#### Scenario: Brief example names facts
- **WHEN** `corvee explain` runs
- **THEN** the comment on the `brief` example names facts

### Requirement: `log` catches a resuming session up
The block SHALL show a `corvee log --since` example before any `task add` example. Its comment SHALL say it shows what other actors changed since a given time.

#### Scenario: Log example
- **WHEN** `corvee explain` runs
- **THEN** a `corvee log --since` example appears before the `task add` example, with a comment about what other actors changed

### Requirement: Track work as it happens
The block SHALL state as a rule, separate from the example flow, that nontrivial work is tracked as it happens and never after the fact. It SHALL say to `task add` with a description and `task claim` before starting, and to record a fact when it is established. It SHALL state that claiming an `open` task also starts it (moves it to `in_progress`).

#### Scenario: Rule present
- **WHEN** `corvee explain` runs
- **THEN** the text says to file and claim a task before starting work and names claiming as the step that sets `in_progress`

### Requirement: One task per independent item
Immediately after that rule, the block SHALL state that a request breaking into several independently resolvable items gets one task per item, not one task bundling them.

#### Scenario: Batch guidance
- **WHEN** `corvee explain` runs
- **THEN** the text tells the reader to file one task per item for a batch of distinct pieces

### Requirement: Nudge away from default type and priority
After the add and claim example flow, the block SHALL warn against leaving every task at the `task` and `medium` defaults when a more specific value is true, and SHALL recommend recording a real dependency as `task link ... --relation blocks`. It SHALL name `blocked_by` as the JSON and MCP signal while `state` stays `open`.

#### Scenario: Blocks guidance
- **WHEN** `corvee explain` runs
- **THEN** the text mentions `--relation blocks` and `blocked_by`

### Requirement: Facts and scope
The block SHALL show a `fact add` and `fact verify` example and say facts are not linked to tasks by the schema. It SHALL say `--global` on `task add` and `fact add` files into the shared database and is needed only on `add`.

#### Scenario: Global note
- **WHEN** `corvee explain` runs
- **THEN** the text states that `--global` is needed only on `add`

#### Scenario: Verify example
- **WHEN** `corvee explain` runs
- **THEN** the `FACTS` section contains a `corvee fact verify` example

### Requirement: Facts are consulted before asserting
The `FACTS` section SHALL tell the reader to run `fact search` before asserting or re-deriving something uncertain, to rely only on a `verified` fact, and to treat an `unverified` one as unchecked. It SHALL say `brief` lists the newest facts and `fact search` finds the rest.

The rule repeats the fact discipline in the `init` pointer blocks (`agent-integration`) on purpose, so an agent that never received the pasted block still sees it. The two wordings stay aligned.

#### Scenario: Read-side rule
- **WHEN** `corvee explain` runs
- **THEN** the `FACTS` section tells the reader to check `fact search` before asserting something uncertain and names `brief` as listing the newest facts

### Requirement: Stale facts are re-verified
The `FACTS` section SHALL say `fact list --stale <duration>` shows verified facts whose verification is older than the duration, SHALL show it with a long duration such as `30d`, and SHALL say `fact verify` with fresh proof re-checks one.

The default `4h` window is shorter than most facts live, so the example gives a longer one.

#### Scenario: Stale pointer
- **WHEN** `corvee explain` runs
- **THEN** the `FACTS` section shows `fact list --stale` with a duration of days and mentions re-verifying with `fact verify`

### Requirement: Claims and output conventions
The block SHALL say a claim goes stale after 4h of silence and that re-running `task claim` refreshes it. It SHALL state that `-o json` is always passed and yields an array on stdout or an `{"error": {"code": ...}}` object on stderr, and SHALL point to `corvee <command> --help` for flags.

#### Scenario: Staleness note
- **WHEN** `corvee explain` runs
- **THEN** the text mentions the 4h stale window and the `--help` pointer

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
