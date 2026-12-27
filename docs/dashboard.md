# Dashboard API connection

The dashboard reads operational records from the configured API. It no longer uses demo records. The read handler contract is described in [dashboard-read-api.md](dashboard-read-api.md).

## Local development

Set the API base address to an available local implementation of the read API contract. The address is a build-time Vite setting. The default is `http://localhost:3000`.

```powershell
$env:VITE_API_BASE_URL = "http://localhost:3000"
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

The local server must provide the documented GET routes and allow requests from the Vite development origin. Without an API, the dashboard displays a retryable error. The repository does not start a local API server automatically.

## Checks

```powershell
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

## Behavior and scope

History pages load bounded pages and support loading the next cursor. Filtering applies to records already loaded. Recovery records in STARTED or PENDING state show an indeterminate progress indicator because the API does not provide a percentage. Refresh re-reads the current page.

The overview reports the task table health check, the first deployment and backup records, and failures from the first audit page. It does not infer a current Lambda version or count available recovery points from incomplete history.

The dashboard is read-only. The recovery and rollback review dialogs explain that actions are unavailable and never initiate operations. Cognito sign-in, administrator actions and live API routing remain unimplemented. No AWS resources were deployed or changed.