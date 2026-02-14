# CLI reference

This project currently exposes one CLI entry point: `ncforms`.

## Help commands

- `ncforms --help`: shows the top-level command tree (`form`, `system`, `school`).
- `ncforms form --help`: shows available form commands.
- `ncforms system --help`: shows available system commands.
- `ncforms school --help`: shows school-specific command groups.
- `ncforms school ag --help`: shows AG workflow commands.

## Form commands

### `ncforms form create --from-json <path> [--submit-group <group>]`

Create a new Nextcloud form from a JSON definition file.

- `--from-json <path>`: path to the JSON form definition (required).
- `--submit-group <group>`: optional group that should get submit permission.

### `ncforms form get (--form-id <id> | --form-url <url>) [--submissions] [--csv] [--limit <n>] [--offset <n>] [--query <text>] [--output <path>]`

Fetch a form definition or its submissions.

- `--form-id <id>`: direct numeric form ID.
- `--form-url <url>`: full forms URL; the hash after `/apps/forms/<hash>` is used.
  Suffixes like `/submit`, `/edit`, `/results` are ignored.
- `--submissions`: return submissions JSON instead of form details.
- `--csv`: download submissions as CSV bytes.
- `--limit <n>`: limit number of submissions (JSON mode only).
- `--offset <n>`: offset for pagination (JSON mode only).
- `--query <text>`: search/filter query for submissions (JSON mode only).
- `--output <path>`: target output file path.

Behavior notes:

- `--form-id` and `--form-url` are mutually exclusive; one is required.
- `--csv` cannot be combined with `--limit`, `--offset`, or `--query`.
- Default output file names:
  - form details: `form_details_<id>.json`
  - submissions JSON: `form_submissions_<id>.json`
  - submissions CSV: `form_submissions_<id>.csv`

### `ncforms form list [--all]`

List forms visible to the authenticated user.

- default: lists owned forms.
- `--all`: include all visible forms, not only owned forms.

## System commands

### `ncforms system check-app <app_name>`

Check if a Nextcloud app is enabled.

- `<app_name>`: app identifier, for example `forms`.

Behavior notes:

- exit code `0`: app is enabled.
- exit code `1`: app is not enabled.

## School AG commands

### `ncforms school ag build-forms --halfyear <label> [--source <dat>] [--classes <csv>] [--registry <path>] [--submit-groups <csv>] [--results-groups <csv>] [--update-existing] [--dry-run]`

Create or update class-based AG feedback forms from master data.

- `--halfyear <label>`: label for form titles and registry metadata (required).
- `--source <dat>`: path to `SchuelerLernabschnittsdaten.dat`.
- `--classes <csv>`: comma-separated class scope filter.
- `--registry <path>`: registry JSON path.
- `--submit-groups <csv>`: groups that should receive submit permission.
- `--results-groups <csv>`: groups that should receive results permission.
- `--update-existing`: rebuild existing form IDs found in the registry.
- `--dry-run`: parse and plan only; no API writes.

### `ncforms school ag export --registry <path> --out <dir>`

Export AG reports per class as CSV and PDF using the registry and current submissions.

- `--registry <path>`: registry JSON path.
- `--out <dir>`: output directory for generated reports (required).
