# Phase 3A Test Report

**Scope:** shared GitHub/YAML infrastructure workflows for FitTrack.
**Date:** 2026-12-01
**Status:** implemented and locally verified; **not deployed and not tested against live GitHub**.

## Artifacts

| Artifact | Purpose |
|----------|---------|
| `n8n/workflows/fittrack_github_read.json` | `FT - GitHub Read` — file read with SHA, directory list |
| `n8n/workflows/fittrack_yaml.json` | `FT - YAML` — parse, validate, serialize |
| `n8n/workflows/fittrack_github_write.json` | `FT - GitHub Write` — SHA-protected create/update |
| `docs/workflow-github-read.md` | Read contract and configuration |
| `docs/workflow-yaml-parse-serialize.md` | YAML subset, validation and serialization contract |
| `docs/workflow-github-write.md` | Write contract, conflict handling, no-retry rule |
| `tests/workflow_harness.mjs` | Executes the exported Code nodes with mock inputs |
| `tests/test_workflows.py` | Export structure, credential, secret, docs and harness checks |

The existing 68-node `n8n/workflows/fittrack.json`, historical logs, website code, generated JSON, `.env`, `fittrack.json` and `update_env.py` were not modified.

## Environment

| Item | Value |
|------|-------|
| n8n | `n8nio/n8n:2.45.7` (Docker), isolated `N8N_USER_FOLDER` under `/tmp` |
| Code node runtime | Node.js 26.12.1 inside the n8n image (task runner) |
| YAML cross-check | Python 3.14.4 with PyYAML |
| Host | Linux; no host Node.js, so the JS harness was run through the n8n image |
| Credentials | None available in the isolated instance; no secret was read or used |

## Results

### 1. YAML parser, validator and serializer — 46/46

Harness: `docker run --rm -v /tmp/opencode/phase3a:/work -w /work --entrypoint node n8nio/n8n:2.45.7 test_cases.js`

Covered: valid minimal log, meal without ID, tab indentation, anchors, duplicate keys, unquoted colon in a plain scalar, unclosed quote/flow collection, filename mismatch, meals not a list, meal not a mapping, missing category, empty/duplicate meal ID, mismatched portion length, negative/boolean/fractional/string calories, boolean and fractional numeric fields, negative steps, zero `steps_goal`, activities/workouts type and range errors, literal/folded/strip/keep block scalars, comments in quoted scalars, block sequences, document marker, unknown fields, `schema: none`, and prototype-pollution keys.

Result: `46 passed, 0 failed`.

### 2. PyYAML compatibility and round-trip — 5/5 files

For `logs/2026-11-27.yaml`, `logs/2026-11-28.yaml`, `logs/2026-11-29.yaml` and both templates:

1. parsed with the workflow Code node,
2. compared field-for-field with `yaml.safe_load` (order-insensitive),
3. serialized by the workflow,
4. re-parsed and compared with the original parse.

The three historical logs used `schema: daily_log`; the templates used `schema: none` because `templates/daily-log.yaml` has a placeholder date and `sample-daily-log.yaml` does not match its filename. All five were semantically equal after round-trip.

### 3. Read and write logic (Node harness) — 48/48

Harness: `docker run --rm -v /tmp/opencode/phase3a:/work -w /work --entrypoint node n8nio/n8n:2.45.7 test_read_write.js`

Read: date → file URL, profile path, list URL, traversal rejection, malformed and calendar-invalid dates, branch with `/`, 200 decode, 404 `FILE_NOT_FOUND`, 401, 403 permission vs rate limit, 429, 5xx, transport error, directory-in-file-mode, empty file, bad encoding, missing SHA, list filtering/sorting, list-on-file.
Write: create body (no SHA), update body (SHA), missing/invalid SHA, create-with-SHA rejection, traversal and non-YAML rejection, empty content/message, uppercase SHA normalization, 201 create, 200 update, 409/422 conflicts, 404 update vs create, 401, 403, 5xx and transport errors marked non-retryable, success without new SHA.

Result: `48 passed, 0 failed`.

### 4. Workflow export/import — 3/3

Command: `n8n import:workflow --separate --input=/workflows` in an isolated `n8nio/n8n:2.45.7` container.

Result: `Successfully imported 3 workflows.` Re-exporting preserved node parameters, connections, `githubApi` credential ID, `onError: continueRegularOutput` and `retryOnFail: false`.

### 5. Real n8n execution — happy path

A temporary workflow in an isolated n8n state (`FT - Phase 3A execution test`, workflow ID `eBrTOpirTnlnfiRq`) used Manual Trigger + Set nodes to inject mock inputs, then ran the **exported** Code node bodies:

| Code node | Observed output |
|-----------|-----------------|
| YAML parse | `success: true`, parsed `date`, meal without an `id` |
| Read normalize (200, base64) | `success: true`, decoded content, 40-hex `sha`, `exists: true` |
| Write normalize (200) | `success: true`, `updated: true`, `previous_sha`, new `sha`, `commit_url` |

Execution status: `success`, `finished: true`. The n8n CLI does not honour `pinData`, which is why Set nodes were used.

### 6. Real n8n execution — failure paths

Temporary workflow `FT - Phase 3A error test` (workflow ID `1QAGzkrtttWL0kZF`) produced:

| Case | Output |
|------|--------|
| YAML anchor | `YAML_PARSE_ERROR`: `line 2: unsupported YAML feature '&'` |
| Boolean weight | `VALIDATION_ERROR`: `weight must be a number, not boolean` |
| Read 404 | `FILE_NOT_FOUND`, `exists: false` |
| Read 401 | `GITHUB_AUTH_ERROR` (unit harness) |
| Write 409 | `GITHUB_SHA_CONFLICT`, `conflict: true` |
| Update without SHA | `INVALID_INPUT` before any request |

All runs finished with status `success`; failures arrived as structured envelopes rather than Code-node crashes.

### 7. Repository test suite

`python3 -m unittest discover -s tests -v` — 76 tests, 75 passed, 1 skipped (the Code-node harness needs `node` on `PATH`; it was executed through the n8n image instead, result above).

## What was not tested

- **Live GitHub API.** No credential was available in the isolated instance, and no secret was read. No real file was read, created or updated; no commit was made.
- **Real SHA race.** Conflict handling was verified with simulated 409/422/404 responses, not two concurrent clients.
- **n8n UI credential assignment.** The export/import check confirms the `github-cred-id` reference survives, but selecting a credential in the UI was not performed.
- **Agent/tool registration.** These are infrastructure sub-workflows; `toolWorkflow` wiring is Phase 3B.
- **Production n8n instance.** All execution used throwaway containers and states.
- **Files over the 1 MB Contents API limit, non-UTF-8 content, symlinks/submodules.** Rejected by design in the normalize node, not exercised against GitHub.
- **Full YAML specification.** The parser intentionally supports only the repository subset and fails closed on anchors, aliases, tags, merge keys, directives, multiple documents and multi-line flow collections.
- **Comment preservation.** The serializer drops comments and normalizes formatting; this was accepted for tool-generated edits, and historical logs must not be rewritten through it.
- **Formal idempotency.** Not part of Phase 3A; retries after conflicts are the caller's responsibility.

## Known limitations

- `FT - GitHub Read` uses the Contents API, so file content is limited to 1 MB and the list endpoint is not recursive.
- The YAML validator mirrors the daily-log subset of `build.py`; `build.py` remains authoritative and still runs after commits.
- `FT - GitHub Write` reports `created`/`updated` from GitHub's HTTP status (201/200), not from the requested operation.
- Writes never retry automatically. After a conflict or ambiguous network failure the caller must re-read and reconcile.

## Reproduction

```bash
# Static/structural checks (Code-node harness is skipped without node)
python3 -m unittest tests.test_workflows -v

# Code-node harness with the n8n runtime
docker run --rm -v "$PWD":/repo:ro -w /repo --entrypoint node n8nio/n8n:2.45.7 tests/workflow_harness.mjs

# Import check
docker run --rm -v "$PWD/n8n/workflows":/workflows:ro --entrypoint n8n n8nio/n8n:2.45.7 \
  import:workflow --separate --input=/workflows
```

Manual installation steps are in [workflow-migration.md](workflow-migration.md#manual-n8n-configuration-phase-3a).
