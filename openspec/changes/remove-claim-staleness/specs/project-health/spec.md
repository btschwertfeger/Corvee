# Spec Delta

## MODIFIED Requirements

### Requirement: `doctor` reports one document
`corvee doctor [--stale <duration>] [-o table|json]` SHALL emit one JSON object with a top-level `schema_version` and a `local` and a `global` key. Each of those SHALL hold `db_path`, `tasks` (`total`, `by_state`, `claimed`), `facts` (`total`, `by_status`, `stale`), `labels` (a count), and `findings`.

#### Scenario: Shape
- **WHEN** `corvee doctor -o json` runs in a project
- **THEN** stdout is an object whose `local` entry has `db_path`, `tasks`, `facts`, `labels`, and `findings`, and whose `facts` has `total`, `by_status`, and `stale`

### Requirement: Findings are a list of integrity problems
`findings` SHALL be a list of objects, empty on a healthy project. Two kinds exist, `cycle` and `dangling_foreign_key`, because no count can reveal them.

#### Scenario: Healthy project
- **WHEN** `corvee doctor -o json` runs against a sound database
- **THEN** `local.findings` is `[]`

## REMOVED Requirements

### Requirement: `doctor --stale` sets the stale window
**Reason**: Task-claim staleness is being removed entirely; only the fact-staleness half of this requirement survives, as a new requirement below.
**Migration**: See the new "`doctor --stale` sets the fact stale window" requirement below. `local.tasks.stale` no longer appears in `doctor`'s output.

### Requirement: Shared-actor collisions are detected
**Reason**: Reused the same staleness-window concept the maintainer asked to remove entirely; keeping it on an independent window was considered and declined.
**Migration**: No replacement. `doctor` no longer detects two live sessions sharing one unconfigured `CORVEE_ACTOR` on the same claim. Set a distinct `--actor`/`CORVEE_ACTOR` per session to avoid the collision in the first place.

## ADDED Requirements

### Requirement: `doctor --stale` sets the fact stale window
`--stale` SHALL set the duration behind `facts.stale`, defaulting to `4h`. `facts.stale` counts the facts `fact list --stale` returns for that window, which are `verified` facts whose `verified_at` is older than it and never `unverified` or `retracted` ones.

#### Scenario: Stale fact
- **WHEN** a fact was verified 2 hours ago and `corvee doctor --stale 1h -o json` runs
- **THEN** `local.facts.stale` is 1

#### Scenario: Unverified fact never stale
- **WHEN** an `unverified` fact exists and `corvee doctor --stale 1h -o json` runs
- **THEN** `local.facts.stale` is 0
