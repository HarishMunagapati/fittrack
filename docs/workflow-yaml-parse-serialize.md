# FT - YAML Parse, Validate, Serialize

`n8n/workflows/fittrack_yaml.json` — shared YAML workflow for daily logs and profile/config files. It parses text into JSON, validates daily logs against the `build.py` rules, and serializes a JSON value back to YAML. It does not call GitHub and does not generate meal IDs.

**Phase:** 3A (shared infrastructure). Called by read and tool sub-workflows; not registered with the agent directly.

## Why a YAML subset parser

n8n Code nodes cannot `require()` external npm packages, so this workflow cannot use `js-yaml`. It implements the subset used by this repository:

- block mappings and block sequences,
- plain, single-quoted and double-quoted scalars,
- single-line flow sequences/mappings (`[a, b]`, `{a: 1}`),
- literal (`|`) and folded (`>`) block scalars with `+`/`-` chomping and an optional indentation indicator,
- `null`/`~`, booleans (`true/false/yes/no/on/off`), integers, floats, ISO dates as strings.

It fails closed (`YAML_PARSE_ERROR`) on YAML it does not implement rather than guessing: anchors, aliases, tags, merge keys, directives, multiple documents, tabs for indentation, duplicate keys, `__proto__`/`constructor`/`prototype` keys, malformed quotes/escapes, multi-line flow collections, and mapping values with an unquoted `:`.

Comments and blank lines are accepted on input. **Serialization does not preserve comments or original formatting.** It preserves key order (insertion order as parsed or supplied), values, and unknown fields. Callers that need exact historical bytes must not rewrite a log.

## Nodes

| Node | Type | Purpose |
|------|------|---------|
| When Executed by Another Workflow | Execute Workflow Trigger (`inputSource: passthrough`) | Accepts the caller's single item. |
| Parse Validate Serialize YAML | Code | Dispatches on `operation`, validates, serializes, returns the standard envelope. |

## Input

Pass exactly one item.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `operation` | string | Yes | `parse` or `serialize`. |
| `content` | string | `parse` | YAML text; at most 1,048,576 characters (1 MiB). |
| `data` | any JSON value | `serialize` | Parsed YAML value. Objects/arrays are normalized to YAML; strings/numbers/booleans/null become a scalar document. |
| `schema` | string | No | `daily_log` (default) or `none`. Use `none` for `profile.yaml`, templates and ad-hoc YAML. |
| `source_path` | string | No | Repository path. When provided, validation requires the filename to be `<date>.yaml`, mirroring `build.py`. |
| `date` | string | No | Echoed to the response; otherwise the validated `date` field is returned. |
| `sha` | string | No | Echoed unchanged so read → YAML → write chains keep the SHA. |

## Output

Parse success:

```json
{
  "success": true,
  "operation": "parse",
  "date": "2026-12-01",
  "valid": true,
  "data": { "date": "2026-12-01", "weight": 74, "meals": [] },
  "errors": [],
  "sha": "3f2c…"
}
```

Serialize success:

```json
{
  "success": true,
  "operation": "serialize",
  "date": "2026-12-01",
  "content": "date: 2026-12-01\nweight: 74\nmeals: []\n",
  "errors": [],
  "sha": "3f2c…"
}
```

Failure:

```json
{
  "success": false,
  "operation": "parse",
  "date": null,
  "error_code": "VALIDATION_ERROR",
  "error_message": "weight must be a number, not boolean",
  "errors": ["weight must be a number, not boolean"],
  "retryable": false,
  "conflict": false,
  "sha": null
}
```

`YAML_PARSE_ERROR` has no `errors` array; its `error_message` includes the line number when available. `VALIDATION_ERROR` lists every rule violation in `errors`, with `error_message` equal to the first.

## Errors

| `error_code` | Cause | `retryable` | Action |
|--------------|-------|-------------|--------|
| `INVALID_INPUT` | Missing/unknown `operation`, non-string `content`, missing `data` | `false` | Fix the caller. |
| `YAML_PARSE_ERROR` | Unsupported or malformed YAML | `false` | Fix the YAML text; do not write it. |
| `VALIDATION_ERROR` | Daily-log schema violation or a value the serializer cannot represent | `false` | Fix the document; do not write it. |

Validation mirrors `build.py::parse()` for: filename/`date` match, numeric fields (booleans and fractions rejected, minima), meal category/ID/uniqueness, item/portion/calorie/protein length and value rules, activities, and workouts. It does not build `data.json`; `build.py` remains authoritative and runs after commits.

Reads never assign meal IDs: a meal without `id` stays without one after parse and serialize. ID assignment belongs to Phase 3C mutating tools.

## Calling expectations

- Typical chain: `FT - GitHub Read` → this workflow (`operation: parse`, `source_path` = read `path`, `sha` = read `sha`) → mutate `data` in the tool → this workflow (`operation: serialize`, same `sha`) → `FT - GitHub Write` (`operation: update`, same `sha`).
- Use `schema: none` for `profile.yaml`, `templates/*.yaml` and any file that is not a `logs/YYYY-MM-DD.yaml` daily log.
- Always serialize the full parsed object, including unknown fields, so unrelated data survives a rewrite.
- On any error, stop the chain. Never write after `YAML_PARSE_ERROR` or `VALIDATION_ERROR`.
- Comments are not preserved. Acceptable for tool-generated edits; not acceptable for reformatting historical logs, which must stay untouched.
