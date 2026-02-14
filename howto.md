# How to use this repository

This repository is organized as a monorepo with:

- `packages/ncforms-core` (generic Nextcloud Forms API + CLI)
- `packages/ncforms-school` (school-specific AG workflows)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -c constraints/nc-py-api.txt -e packages/ncforms-core -e packages/ncforms-school
```

Create local credentials file:

```bash
cp .env.example .env
```

Fill local values for:

- `NEXTCLOUD_SERVER_URL`
- `NEXTCLOUD_USERNAME`
- `NEXTCLOUD_PASSWORD`

## Main CLI

```bash
ncforms form list
ncforms form get --form-id 263
ncforms form create --from-json fixtures/forms/sample_form.json
```

## AG workflow

Build class forms (dry run):

```bash
ncforms school ag build-forms \
  --source local_data/SchuelerLernabschnittsdaten.dat \
  --classes 05,06,07,08,09,10,EF,Q1,Q2 \
  --halfyear 2026-H1 \
  --dry-run
```

Export reports:

```bash
ncforms school ag export \
  --registry forms_registry.json \
  --out artifacts/reports/2026-H1
```

## Legacy wrappers

The old script names still work and forward to the new CLI:

- `make_form.py`
- `get_form.py`
- `list_forms.py`
- `check_apps.py`
- `build_class_forms.py`
- `export_class_reports.py`

## Security / DSGVO before publish

Run this before publishing:

```bash
python scripts/prepublish_check.py
```

See `docs/security.md` for details.
