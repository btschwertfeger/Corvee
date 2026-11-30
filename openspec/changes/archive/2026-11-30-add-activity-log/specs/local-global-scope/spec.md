# Spec Delta

## MODIFIED Requirements

### Requirement: Listing merges both databases
Commands whose `--scope` defaults to `all` (`task list`, `task ready`, `task search`, `task mine`, `task claims`, `fact list`, `fact search`, `brief`, `log`) SHALL merge local and global results by default. `--scope local|global|all` SHALL narrow it. Each returned task or fact SHALL carry a `scope` key of `"local"` or `"global"` alongside its namespaced `id`, and each `log` event SHALL carry the same `scope` key alongside its record's `ref`.

#### Scenario: Default merge
- **WHEN** one local and one global task are open and `corvee task list -o json` runs
- **THEN** both are returned, with `scope` values `"local"` and `"global"`

#### Scenario: Narrowed to local
- **WHEN** `corvee task list --scope local -o json` runs
- **THEN** only local tasks are returned

#### Scenario: Merged event feed
- **WHEN** a local task and a global task each have a comment and `corvee log -o json` runs
- **THEN** both comments are returned, with `scope` values `"local"` and `"global"`
