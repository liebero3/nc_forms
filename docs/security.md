# Security & DSGVO publishing policy

## Hard rules

1. Never commit `.env` or any credential-bearing file.
2. Never commit DSGVO-sensitive real data (names, birthdates, contact data, IDs, submissions).
3. Data-like files (`.dat`, `.csv`, `.tsv`, `.xlsx`, `.xls`, `.ods`) are blocked by default.
4. Only explicitly anonymized fixture samples are publishable: `fixtures/**/**.sample.<ext>`.

## Local data layout

- `local_data/` holds real exports/source data and is gitignored.
- `artifacts/` holds generated reports and is gitignored.

## Required checks before publish

Run:

```bash
python scripts/prepublish_check.py
```

This check validates:

1. Forbidden tracked paths are absent (`.env`, `local_data/`, raw dumps, reports/artifacts).
2. High-risk data files are only allowed as anonymized fixture samples.
3. Potential DSGVO-sensitive content patterns (including person/name metadata) are not present in tracked content.
3. `gitleaks` scan is clean.

## Credential rotation

If credentials were ever committed or exposed:

1. Rotate Nextcloud app password immediately.
2. Rewrite git history using `git filter-repo`.
3. Force-push cleaned history.
4. Re-run prepublish check.

## History cleanup fallback

Example approach (adapt carefully):

```bash
git filter-repo --path .env --invert-paths
git filter-repo --path-glob 'local_data/**' --invert-paths
git push --force --all
git push --force --tags
```

Re-run secret and DSGVO checks after rewriting history.
