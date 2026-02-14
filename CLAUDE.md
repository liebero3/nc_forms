# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repository is organized as a monorepo with two Python packages:

- `packages/ncforms-core`: generic Nextcloud Forms API + shared CLI (`ncforms`)
- `packages/ncforms-school`: school-specific workflows (AG form generation/export)

Legacy root scripts still exist as thin compatibility wrappers (`make_form.py`, `get_form.py`, etc.) and delegate to the package CLI.

## Environment Setup

**Virtual Environment:** This project uses a Python virtual environment located at `.venv`. Always activate it before running scripts or installing dependencies:

```bash
source .venv/bin/activate
```

**Environment Variables:** All scripts require Nextcloud credentials configured in a `.env` file with these variables:
- `NEXTCLOUD_SERVER_URL` - Full URL to the Nextcloud instance
- `NEXTCLOUD_USERNAME` - Nextcloud username
- `NEXTCLOUD_PASSWORD` - App password or account password

## Key Scripts and Usage

Prefer the unified CLI:

```bash
ncforms form list
ncforms form get --form-id 123
ncforms school ag build-forms --halfyear 2026-H1 --dry-run
```

Legacy scripts remain for compatibility, but are deprecated.

### Creating Forms: make_form.py

Creates a Nextcloud form from a JSON definition file.

```bash
python make_form.py <json_file> [--group GROUP_ID]
```

**Workflow:**
1. Creates an empty form via POST to `/api/v3/forms`
2. Updates form properties (title, description) via PATCH
3. Creates each question via POST, then updates additional properties via PATCH
4. Adds options for choice-type questions (`multiple`, `multiple_unique`, `dropdown`)
5. Optionally shares the form with a specified group

**Important implementation details:**
- Uses `ocs_with_retry()` wrapper with 3 retries and exponential backoff
- Question properties like `description` and `isRequired` must be set via PATCH after creation (not in initial POST)
- Options are added via a single POST with `optionTexts` array
- Share type 1 = Group sharing

### Retrieving Forms: get_form.py

Downloads complete form details including questions, options, and shares.

```bash
python get_form.py <form_id> [-o OUTPUT_FILE]
```

Fetches from endpoint: `/api/v3/forms/{formId}`

### Listing Forms: list_forms.py

Lists all forms owned by the authenticated user.

```bash
python list_forms.py
```

Uses endpoint: `/api/v3/forms?type=owned`

### Checking Installation: check_apps.py

Verifies that the Forms app is installed and enabled in the Nextcloud instance.

```bash
python check_apps.py
```

## JSON Form Definition Structure

Forms are defined using a simplified JSON structure that gets translated to Nextcloud Forms API calls:

```json
{
  "title": "Form Title",
  "description": "Optional description",
  "share_with_group": "optional_group_id",
  "questions": [
    {
      "text": "Question text",
      "type": "question_type",
      "isRequired": true,
      "description": "Optional question description",
      "options": ["Option 1", "Option 2"]
    }
  ]
}
```

**Valid Question Types:**
- `short` - Single-line text
- `long` - Multi-line text
- `multiple` - Multiple checkboxes (requires `options`)
- `multiple_unique` - Radio buttons (requires `options`)
- `dropdown` - Dropdown select (requires `options`)
- `date` - Date picker
- `time` - Time picker
- `file` - File upload
- `linearscale` - Linear/Likert scale
- `color` - Color picker

## Architecture and API Integration

**Nextcloud Forms API v3:**
- Base URL: `<nextcloud_url>/ocs/v2.php/apps/forms`
- Requires header: `OCS-APIRequest: true`
- Returns OCS envelope: `{"ocs": {"meta": {...}, "data": {...}}}`
- The `nc_py_api` library handles OCS envelope wrapping/unwrapping automatically

**API Call Pattern:**
1. All API calls go through `nc.ocs(method, endpoint, json=payload)`
2. Response data is automatically extracted from the OCS envelope
3. Updates use PATCH with `keyValuePairs` dictionary
4. The API enforces restrictions on which properties can be updated (e.g., cannot update `id`, `hash`, `ownerId` except for ownership transfer)

## Reference Documentation

The repository includes official Nextcloud documentation:
- [API_v3.md](API_v3.md) - Complete API v3 endpoint reference
- [DataStructure.md](DataStructure.md) - Detailed data structure documentation for Forms, Questions, Options, Shares, and Submissions
- [Embedding.md](Embedding.md) - Guide for embedding forms in external websites
- [howto.md](howto.md) - German usage guide for make_form.py

## Claude Skill Integration

This repository includes a Claude skill (`nextcloud-forms`) for generating Nextcloud Forms JSON from natural language descriptions. The skill handles:
- Converting markdown/text form descriptions to JSON
- Intelligent question type inference
- Option extraction from lists and inline text
- Multi-language support (German/English)

When users ask to "create a form" or "convert this to Nextcloud Forms JSON", the skill should be invoked automatically.

## Sample Form Files

The repository contains several example JSON form definitions:
- `beispiel.json` - Example form structure
- `feedback.json` - Feedback form
- `elternsprechtag.json` - Parent-teacher conference form
- `anmeldung_5er.json` - 5th grade registration form

These serve as reference examples for form structure and question types.

## Dependencies

Key Python packages (managed via pip):
- `nc-py-api` (0.22.0) - Nextcloud API client
- `python-dotenv` (1.2.1) - Environment variable management
- `fastapi` (0.121.3) - Web framework (if needed for future extensions)
- Additional dependencies listed in `pip freeze` output

Install all dependencies with:
```bash
source .venv/bin/activate
pip install nc-py-api python-dotenv
```

## Working with the API

**Common Patterns:**

1. **Initialization:**
```python
from nc_py_api import Nextcloud
nc = Nextcloud(
    nextcloud_url=os.getenv("NEXTCLOUD_SERVER_URL"),
    nc_auth_user=os.getenv("NEXTCLOUD_USERNAME"),
    nc_auth_pass=os.getenv("NEXTCLOUD_PASSWORD")
)
```

2. **Making API Calls:**
```python
# GET request
data = nc.ocs("GET", "/ocs/v2.php/apps/forms/api/v3/forms/123")

# POST request
data = nc.ocs("POST", endpoint, json={"key": "value"})

# PATCH request (for updates)
data = nc.ocs("PATCH", endpoint, json={"keyValuePairs": {...}})
```

3. **Error Handling:**
- Check `e.response.status_code` and `e.response.text` for API error details
- API returns 400 for bad requests, 403 for forbidden access
- 412 indicates missing `OCS-APIRequest` header (handled by nc_py_api)
