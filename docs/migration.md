# Migration guide

## Current state

Legacy wrapper scripts were removed. The supported interface is the `ncforms`
CLI only.

## Supported commands

1. `ncforms form create --from-json <json> [--submit-group <group>]`
2. `ncforms form get (--form-id <id> | --form-url <url>) [--submissions] [--csv] [--output <path>]`
3. `ncforms form list [--all]`
4. `ncforms system check-app <app_name>`
5. `ncforms school ag build-forms --halfyear <label> [--source <dat>] [--classes ...] [--dry-run]`
6. `ncforms school ag export --registry <path> --out <dir>`

## Migration checklist

1. Install editable packages from `packages/`.
2. Replace any script-based automation with `ncforms ...` commands.
3. Validate argument usage via `ncforms <command> --help`.
