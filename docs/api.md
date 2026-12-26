# API guide

The base path is `/api`. Use the [local OpenAPI UI](http://127.0.0.1:8000/docs) with the [loopback setup](../README.md#windows-quick-start). Keep that server private. Cloud sessions belong to the browser which created them. Use the demo UI for cloud testing. Never put session values in URLs or reports.

## Local example

These PowerShell calls create a bundled example and one scan on a new disposable **local** installation. Wait for completion before generating a report. The example bounds polling and submits each write only once.

```powershell
$base = 'http://127.0.0.1:8000/api'
$repo = Invoke-RestMethod "$base/repositories" -Method Post -ContentType application/json -Body '{"demo":"seeded"}'
$scan = Invoke-RestMethod "$base/repositories/$($repo.id)/scans" -Method Post -ContentType application/json -Body '{}'
$url = "$base/scans/$($scan.id)"
for ($i = 0; $i -lt 90; $i++) {
  $result = Invoke-RestMethod $url
  if ($result.finished) { break }
  Start-Sleep -Seconds 2
}
if (-not $result.finished) { throw 'Check scan history before trying again.' }
Invoke-RestMethod "$url/report" -Method Post -ContentType application/json -Body '{}'
```

## Route groups

| Method and path | Behavior |
| --- | --- |
| GET /health | Service status, deployment revision and public feature flags |
| GET /dashboard, /repositories, /scans | Visible summaries and history |
| POST /repositories, POST /repositories/{id}/scans | Creates a repository (201) then queues work (202). Guests can use only seeded or improved. |
| GET /scans/{id}, /scans/{id}/findings, /findings/{id} | Recorded revision, execution status and individual evidence |
| GET /scans/{id}/release, /scans/{id}/comparison | Stored decision and compatible change counts where available |
| GET /scans/{id}/intelligence, POST /scans/{id}/checklist | [Guidance and review state](intelligence.md) |
| POST /scans/{id}/report | [Versioned report and policy checks](reports.md) on a visible finished assessment |
| GET /account, GET /admin, POST /repository-requests | [Signed-in access](authentication.md), administrator data and repository requests |
| POST /scans/{id}/cancel | Authorized cancellation under [job rules](scanner-execution.md) |

Production uses an opaque guest session header or a validated Supabase bearer token. Authorization, approval and quotas apply server-side. Check missing or invalid sessions (401), denied operations (403), invisible records (404), conflicts (409), validation (422) and throttling (429) before attempting a new request. A 202 means only that work was accepted. Read the terminal coverage and release assessment separately. A successful HTTP response can contain BLOCKED or INCOMPLETE.

## Eligibility check

POST /api/eligibility with the signed-in session and a JSON url field containing a GitHub URL or owner/repository. The result reports Eligible, Metadata only, Already imported, Repository blocked or Public imports disabled. Only an existing visible import includes its repository ID. An eligible policy decision still requires GitHub verification on import and bounded Python selection during scanning. The endpoint allows twelve checks per developer per minute.

POST /api/repositories accepts the same url field, including a trailing .git. The server determines the scope. When metadata_only is true, info.details.discovery contains regular file and Python file counts or null when unavailable. No scan or report is created. POST /api/repositories/{id}/scans rejects unreviewed projects before revision lookup, including saved, repeat and independent requests. Public metadata admission stops at 32 workspace repositories. Existing per-minute limits remain three imports per developer and twenty globally.

POST /api/admin/public-imports requires the administrator role and a strict boolean enabled. GET /api/account and GET /api/admin expose public_imports. POST /api/admin/policy can block a canonical slug before import. Enabling a project through policy grants reviewed scan access after server verification.
