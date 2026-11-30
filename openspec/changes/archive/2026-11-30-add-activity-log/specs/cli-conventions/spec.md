# Spec Delta

## MODIFIED Requirements

### Requirement: Command tree
corvee SHALL expose `task`, `fact`, and `mcp` subcommand groups plus the top-level commands `init`, `brief`, `log`, `explain`, `export`, `import`, `doctor`, `completion`, and `--version`.

```
corvee
├── --version
├── init / brief / log / explain / export / import / doctor / completion
├── task
│   ├── add / list / ready / search / mine / show / update
│   ├── claim / unclaim / start / assign / unassign / claims
│   ├── label / labels / comment / link / unlink / tree
│   └── purge
├── fact
│   ├── add / revise / verify / unverify / retract / delete
│   └── list / search / show
└── mcp
    └── serve
```

#### Scenario: Unknown command
- **WHEN** `corvee task frobnicate` runs
- **THEN** the exit code is 2 and stderr holds a JSON error object
