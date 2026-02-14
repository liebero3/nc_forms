# Dependency Management: `nc-py-api`

## Policy

1. `packages/ncforms-core/pyproject.toml` defines the supported API window:
   `nc-py-api>=0.24,<0.25`.
2. `constraints/nc-py-api.txt` pins exact runtime versions for reproducible
   CI/local installs.
3. Minor updates are treated as potentially breaking (`0.x` upstream).
4. No auto-merge for dependency PRs.

## Files

1. `packages/ncforms-core/pyproject.toml`: compatibility contract (range).
2. `constraints/nc-py-api.txt`: exact pins used by CI and recommended for local.
3. `.github/dependabot.yml`: weekly update PRs.
4. `.github/workflows/ci.yml`: compatibility gates.

## Update workflow (target: <15 minutes)

1. Open Dependabot PR.
2. Review upstream changelog:
   `https://raw.githubusercontent.com/cloud-py-api/nc_py_api/main/CHANGELOG.md`
3. Ensure CI is green:
   - `lint-and-test` with pinned constraints
   - `dependency-compat` with latest in supported range
4. Merge manually (no auto-merge).

## Minor jump outside current range

If Dependabot proposes e.g. `0.25.x` while range is `<0.25`:

1. Intentionally update range in `packages/ncforms-core/pyproject.toml`.
2. Update `SUPPORTED_NC_PY_API_SPEC` in
   `packages/ncforms-core/src/ncforms_core/client/version_guard.py`.
3. Update pin in `constraints/nc-py-api.txt`.
4. Run tests and smoke check against real Nextcloud instance before merge.
