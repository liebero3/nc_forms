# ncforms-school

School-specific workflows (AG build/export) using `ncforms-core`.

## Scope

`ncforms-school` contains project-specific logic for AG feedback workflows:

1. Parsing `SchuelerLernabschnittsdaten.dat` and deriving latest student state.
2. Generating class-wise AG feedback forms.
3. Exporting class reports (CSV/PDF) with deduplication and status normalization.

The supported CLI entry point is `ncforms` only.

## Module layout

1. `ncforms_school.ag`
   - `data_loader.py`: parsing, normalization, roster building.
   - `build_forms.py`: class form provisioning and registry updates.
   - `export_reports.py`: submissions processing and report generation.
2. `ncforms_school.cli`
   - `school.py`: registers `ncforms school ag ...` command tree.

## CLI entry points

```bash
ncforms school ag build-forms --halfyear 2026-H1 --dry-run
ncforms school ag export --registry forms_registry.json --out artifacts/reports/2026-H1
```
