# FT - GitHub Write

`n8n/workflows/fittrack_github_write.json` — shared SHA-protected GitHub Contents API write workflow. It creates a file or updates an existing one using the blob SHA returned by `FT - GitHub Read`. It never retries a write on its own and never overwrites a file whose SHA it was not given.

**Phase:** 3A (shared infrastructure). Called by mutating tool sub-workflows; not registered with the agent directly.

## Why HTTP Request instead of the GitHub node

The built-in `n8n-nodes-base.github` file-update operation does not accept a caller-supplied blob SHA, so it cannot enforce optimistic concurrency. This workflow uses HTTP Request nodes with the same `githubApi` credential and sends `sha` in the `PUT` body. GitHub rejects the update with 409/422 when the file changed after the read.

## Nodes

| Node | Type | Purpose |
|------|------|---------|
| When Executed by Another Workflow | Execute Workflow Trigger (`inputSource: passthrough`) | Accepts the caller's single item. |
| Prepare Write Request | Code | Validates the operation, SHA rules, path and commit message; base64-encodes UTF-8 content; builds the `PUT` URL and body. |
| Update Existing File? | If | Routes `operation: update` to Update File, everything else to Create File. |
| Update File | HTTP Request (`PUT`) | Sends `{ message, content, branch, sha }`. |
| Create File | HTTP Request (`PUT`) | Sends `{ message, content, branch }` without `sha`. |
| Normalize Write Response | Code | Maps status codes and GitHub payloads to the standard envelope. |

Both HTTP nodes use `onError: continueRegularOutput` and `retryOnFail: false`, so a transport error reaches `Normalize Write Response` as an item instead of aborting the workflow, and n8n does not blindly repeat a commit.

## Input

Pass exactly one item.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `operation` | string | Yes | `create` or `update`. |
| `path` | string | Yes | Repository-relative, ends in `.yaml` or `.yml`, no leading/trailing `/`, no `.`/`..` segments or backslashes. |
| `content` | string | Yes | Non-empty serialized YAML (UTF-8). The workflow base64-encodes it; callers must not pre-encode. |
| `message` | string | Yes | Commit message, non-empty, at most 500 characters. |
| `sha` | string | update: yes, create: forbidden | 40 hexadecimal characters from the read that produced `content`. Case-insensitive; normalized to lower case. |
| `date` | string `YYYY-MM-DD` | No | Echoed to the response. Inferred from `logs/YYYY-MM-DD.yaml` when omitted. |
| `owner` | string | No | Default `HarishMunagapati`. |
| `repo` | string | No | Default `fittrack`. |
| `branch` | string | No | Default `master`; sent as the commit branch. |

Rules enforced before any request:

- `update` without a valid 40-hex `sha` → `INVALID_INPUT` (no request is sent).
- `create` with any `sha` → `INVALID_INPUT`. Read first; if the file exists, update it.
- Empty content, empty/oversized message, non-YAML path, traversal path, invalid owner/repo/branch/date → `INVALID_INPUT`.

## Output

Success:

```json
{
  "success": true,
  "operation": "update",
  "date": "2026-12-01",
  "path": "logs/2026-12-01.yaml",
  "branch": "master",
  "previous_sha": "3f2c…40-hex…",
  "sha": "9a71…40-hex…",
  "commit_url": "https://github.com/HarishMunagapati/fittrack/commit/abc123",
  "created": false,
  "updated": true,
  "retryable": false,
  "conflict": false
}
```

- `previous_sha` is the SHA supplied for an update; `null` for create.
- `sha` is the new blob SHA. Chain it into the next read-modify-write only after confirming it with a fresh read; do not reuse it as proof of content.
- `created`/`updated` reflect GitHub's HTTP status (201/200), not merely the requested operation.
- `commit_url` is `null` if GitHub omits it.

Failure:

```json
{
  "success": false,
  "operation": "update",
  "date": "2026-12-01",
  "path": "logs/2026-12-01.yaml",
  "branch": "master",
  "previous_sha": "3f2c…40-hex…",
  "sha": null,
  "commit_url": null,
  "created": false,
  "updated": false,
  "error_code": "GITHUB_SHA_CONFLICT",
  "error_message": "The file changed since it was read. Re-read it, reapply the change, and retry with the new SHA.",
  "retryable": false,
  "conflict": true
}
```

## Errors

| `error_code` | Cause | `conflict` | `retryable` | Caller action |
|--------------|-------|------------|-------------|---------------|
| `INVALID_INPUT` | Bad operation, path, content, message, date, or SHA presence/format; 422 that is not a SHA/existence error | `false` | `false` | Fix the caller; no commit was made. |
| `GITHUB_SHA_CONFLICT` | 409; 422 mentioning `sha`/`exists`/`already exists`/`does not match`; 404 on update | `true` | `false` | Re-read the file, reapply the change, retry with the new SHA. For create, switch to update. |
| `GITHUB_AUTH_ERROR` | 401 | `false` | `false` | Fix the credential; no commit was made. |
| `GITHUB_PERMISSION_ERROR` | 403 (not rate limit); 404 on create (repo/branch/token access) | `false` | `false` | Check contents-write permission and branch protection. |
| `GITHUB_NETWORK_ERROR` | 403 rate limit, 429, 5xx, transport error before a response | `false` | `false` | The commit may or may not have been applied. **Re-read the file before retrying**; never resend the same PUT. |
| `GITHUB_API_ERROR` | Unexpected status/body or missing new SHA | `false` | `false` | Inspect the message and re-read the file to establish state. |

Write failures use `retryable: false` even for rate limits and 5xx responses because the outcome of an in-flight commit is ambiguous. Only a fresh read can tell the caller whether the change landed. `retryOnFail` is disabled on both HTTP nodes for the same reason.

## Credential

`Update File` and `Create File` use `authentication: predefinedCredentialType`, `nodeCredentialType: githubApi`, credential ID `github-cred-id` in the export. After import into another instance, select that instance's GitHub API credential. The token needs **Contents: read and write** (fine-grained) or `repo` scope (classic), plus `Metadata: read`. No secret is stored in the workflow JSON.

## Calling expectations

- Always write the content produced by `FT - YAML` in `operation: serialize`, and only after it returned `success: true`.
- Pass the `sha` from the read that produced the base content. Do not substitute a SHA from a different date, branch or commit.
- One logical mutation per call. If a tool needs several fields changed, change them in one parsed object and make one write.
- Never retry the write node automatically. On `GITHUB_SHA_CONFLICT` or `GITHUB_NETWORK_ERROR`, call `FT - GitHub Read` again and reconcile before deciding whether the mutation is still needed. This is what prevents duplicate meals and lost updates.
- Do not create historical logs or rewrite past dates as part of ordinary tool use. `create` exists for today's missing log after an explicit read returned `FILE_NOT_FOUND`.
