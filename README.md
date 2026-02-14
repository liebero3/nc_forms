# nc_forms

Monorepo for Nextcloud Forms automation with two packages:

- `ncforms-core`: generic Nextcloud Forms API + CLI (`ncforms ...`)
- `ncforms-school`: school-specific workflows (`ncforms school ...`)

## Repository structure

1. `packages/ncforms-core`: generic Nextcloud Forms integration, API wrappers, core CLI.
2. `packages/ncforms-school`: AG workflow logic on top of `ncforms-core`.
3. `constraints/`: reproducible dependency pins for CI/dev.
4. `docs/`: architecture, migration, security, dependency process.
5. `fixtures/`: publishable anonymized sample data.
6. `local_data/` and `artifacts/`: local-only data/output (gitignored).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -c constraints/nc-py-api.txt -e packages/ncforms-core -e packages/ncforms-school
```

Copy `.env.example` to `.env` and fill local credentials.

Legacy wrapper scripts are removed. The only supported entry point is
`ncforms`.

## CLI

```bash
ncforms form list
ncforms form get --form-id 123
ncforms form get --form-url https://nc.example/apps/forms/aoTrZaXaDgayyCPg/results
ncforms school ag build-forms --halfyear 2026-H1 --dry-run
ncforms school ag export --registry forms_registry.json --out artifacts/reports/2026-H1
```

## Security before publish

```bash
python scripts/prepublish_check.py
```

Important defaults:

- real `.dat/.csv/.tsv/.xlsx` data is gitignored by default
- only anonymized samples in `fixtures/**/**.sample.*` are publishable

See `docs/security.md` for full details.

## Dependency updates (`nc-py-api`)

`ncforms-core` declares a compatible range (`>=0.24,<0.25`) and CI/dev use
`constraints/nc-py-api.txt` for reproducible installs.

Weekly dependency PRs are managed via Dependabot (`.github/dependabot.yml`).
See `docs/dependencies.md` for the full update workflow.

## Module-specific readmes

1. Core package: `packages/ncforms-core/README.md`
2. School package: `packages/ncforms-school/README.md`
