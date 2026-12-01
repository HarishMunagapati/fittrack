# FT - GitHub Read

`n8n/workflows/fittrack_github_read.json` — shared read-only GitHub Contents API workflow. It reads one file (with its blob SHA) or lists a directory. It performs no write and never modifies a log.

**Phase:** 3A (shared infrastructure). This workflow is called by other sub-workflows; it is not registered with the agent directly.

## Nodes

| Node | Type | Purpose |
|------|------|---------|
| When Executed by Another Workflow | Execute Workflow Trigger (`inputSource: passthrough`) | Accepts the caller's single item. |
| Prepare Read Request | Code | Validates input, resolves `path`, builds the Contents API URL. |
| Mode is File? | If | Routes to file or directory read. |
| Get File | HTTP Request (`GET`) | `GET /repos/{owner}/{repo}/contents/{path}?ref={branch}`. |
| List Directory | HTTP Request (`GET`) | Same endpoint with a directory path. |
| Normalize Read Response | Code | Maps status codes and GitHub payloads to the standard envelope; base64-decodes file content as UTF-8. |

## Input

Called from an Execute Workflow node (`source: database`, the workflow's n8n ID). Pass exactly one item.

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `mode` | string | No | `file` | `file` or `list`. |
| `date` | string `YYYY-MM-DD` | No | — | Calendar-valid date. Resolves `path` to `logs/<date>.yaml` when `path` is omitted. |
| `path` | string | file: yes unless `date` | `logs` in list mode | Repository-relative, no leading/trailing `/`, no `.`/`..` segments, no backslashes. Files must end in `.yaml` or `.yml`. |
| `owner` | string | No | `HarishMunagapati` | GitHub owner. |
| `repo` | string | No | `fittrack` | Repository name. |
| `branch` | string | No | `master` | Branch or tag passed as `ref`. |

Examples:

```json
{ "date": "2026-12-01" }
{ "path": "profile.yaml" }
{ "mode": "list", "path": "logs" }
```

## Output

File success:

```json
{
  "success": true,
  "operation": "read",
  "mode": "file",
  "date": "2026-12-01",
  "path": "logs/2026-12-01.yaml",
  "branch": "master",
  "exists": true,
  "content": "date: 2026-12-01\n…",
  "sha": "3f2c…40-hex…",
  "size": 512,
  "retryable": false,
  "conflict": false
}
```

Directory success (`mode: list`) replaces `content`/`sha`/`size` with:

| Field | Meaning |
|-------|---------|
| `entries` | Every directory entry as `{ name, path, sha, size, type }`. |
| `logs` | Entries whose name matches `YYYY-MM-DD.yaml`/`.yml`, sorted ascending by filename. |
| `count` | Number of `entries`. |

`sha` is the blob SHA the caller must pass to `FT - GitHub Write` for `operation: update`. Reads never generate meal IDs or change content.

Failure:

```json
{
  "success": false,
  "operation": "read",
  "mode": "file",
  "date": "2026-12-01",
  "path": "logs/2026-12-01.yaml",
  "branch": "master",
  "exists": false,
  "content": null,
  "sha": null,
  "error_code": "FILE_NOT_FOUND",
  "error_message": "File not found: logs/2026-12-01.yaml",
  "retryable": false,
  "conflict": false
}
```

`exists` is `false` only for a 404. It stays `null` for auth, permission, network and API errors, so a missing file is never confused with a broken credential.

## Errors

| `error_code` | HTTP / cause | `exists` | `retryable` | Caller action |
|--------------|--------------|----------|-------------|---------------|
| `INVALID_INPUT` | Bad mode/date/path/owner/repo/branch | `null` | `false` | Fix the input; do not retry. |
| `FILE_NOT_FOUND` | 404 | `false` | `false` | Treat as "no log for that date"; create it only through the Write workflow. |
| `GITHUB_AUTH_ERROR` | 401 | `null` | `false` | Fix the credential; retrying unchanged input will fail. |
| `GITHUB_PERMISSION_ERROR` | 403 (not rate limit) | `null` | `false` | Check token contents permission and repository access. |
| `GITHUB_NETWORK_ERROR` | 403 rate limit, 429, 5xx, transport error | `null` | `true` | A read is safe to retry after a delay. |
| `GITHUB_API_ERROR` | Unexpected status/body, directory where a file was expected (or vice versa), missing SHA, non-UTF-8 content, file over the 1 MB Contents API limit | `null` | `false` | Fix the request or use a supported file; inspect the message. |

A rate-limited 403 is reported as `GITHUB_NETWORK_ERROR` with `retryable: true`; a permission 403 is `GITHUB_PERMISSION_ERROR` with `retryable: false`.

## Credential

`Get File` and `List Directory` use authentication `predefinedCredentialType` with credential type `githubApi`. The export references an existing credential by ID `github-cred-id`; after importing into a fresh n8n instance, select the instance's GitHub API credential on both nodes. The token needs **Contents: read** (fine-grained) or `repo` scope (classic). No secret is stored in the workflow JSON.

Read-only use requires no environment variables and no additional n8n configuration.

## Calling expectations

- Call through Execute Workflow with **Wait for Sub-Workflow** enabled; read the first output item.
- Pass one item only. The trigger accepts all data, so extra fields are preserved into `Prepare Read Request` but ignored.
- For a read-modify-write, keep the returned `sha` next to the parsed content and pass it unchanged to `FT - GitHub Write` as `operation: update`. Never derive a SHA from a previous commit or cached value.
- On `GITHUB_NETWORK_ERROR`, a retry must be a fresh read, not a cached one.
- `mode: list` is for history/calendar tools; it returns metadata for every entry in one directory level (the Contents API is not recursive).
