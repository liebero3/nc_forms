# Architecture

## Overview

The repository is split into two Python packages:

1. `packages/ncforms-core`
   - Nextcloud client creation
   - Retry wrapper
   - Generic Forms API operations
   - Root CLI (`ncforms`)

2. `packages/ncforms-school`
   - School-specific AG workflows
   - `.dat` parsing and roster generation
   - Report export logic

## Dependency direction

`ncforms-school` depends on `ncforms-core`, never the other way around.

## External dependency strategy

`ncforms-core` integrates `nc-py-api` via:

1. range contract in `packages/ncforms-core/pyproject.toml` (`>=0.24,<0.25`)
2. reproducible pin in `constraints/nc-py-api.txt`
3. runtime compatibility guard in `ncforms_core.client.version_guard`
4. centralized raw HTTP adapter in `ncforms_core.client.raw_http`

## CLI model

- `ncforms form ...`
- `ncforms system ...`
- `ncforms school ag ...`

## Local-only data policy

All non-anonymized personal data stays in `local_data/` (gitignored).
Generated outputs go to `artifacts/` (gitignored).
