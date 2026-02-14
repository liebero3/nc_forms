# ncforms-core

Reusable core package for Nextcloud Forms access and generic CLI commands.

## Scope

`ncforms-core` contains all generic functionality that is not school-specific:

1. Nextcloud client construction and retry handling.
2. Nextcloud Forms API wrappers (forms/submissions/system).
3. Core CLI commands under `ncforms form ...` and `ncforms system ...`.

The supported CLI entry point is `ncforms` only.

## Module layout

1. `ncforms_core.client`
   - `factory.py`: env loading + client creation.
   - `retry.py`: bounded retry helper for OCS calls.
   - `version_guard.py`: runtime compatibility check for `nc-py-api`.
   - `raw_http.py`: centralized fallback for raw adapter requests.
2. `ncforms_core.api`
   - `forms.py`: CRUD-like form operations.
   - `submissions.py`: submissions JSON/CSV access.
   - `system.py`: enabled apps checks.
3. `ncforms_core.cli`
   - `app.py`: root parser and command dispatch.
   - `form.py`, `system.py`: subcommand handlers.
4. `ncforms_core.models`
   - typed lightweight references for forms/submissions.

## Dependency policy

- `nc-py-api` compatibility range is declared in `pyproject.toml`
- exact pins are managed via repo-level `constraints/nc-py-api.txt`
- runtime version is validated by `ncforms_core.client.version_guard`

## Quick usage

```bash
pip install -c ../../constraints/nc-py-api.txt -e .
ncforms form list
```
