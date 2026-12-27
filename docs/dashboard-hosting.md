# Dashboard hosting preparation

## Build locally

From the repository root in PowerShell:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run preview
```

The production output is in `frontend/dist`. The preview command serves the local build. API requests require an available implementation of the dashboard read contract.

## API address

Production builds default to same-origin requests under `/dashboard/`. Development defaults to `http://localhost:3000`. To build for a separate public API address, set `VITE_API_BASE_URL` in the current shell before building.

```powershell
$env:VITE_API_BASE_URL = "https://api.example.com"
npm.cmd --prefix frontend run build
Remove-Item Env:VITE_API_BASE_URL
```

Vite embeds these values in the browser bundle. Use only public configuration values. The example address is a placeholder.

## Routing and cache components

`infrastructure/dashboard-delivery-behaviors.yaml` contains reusable CloudFront routing and cache components. It defines a viewer-request SPA rewrite function and separate entry and asset cache policies. It does not create a distribution, bucket, user pool or API. The dashboard currently uses hash navigation, so direct links already work with static hosting. The rewrite also supports future extensionless SPA paths.

The entry policy has a zero default TTL so new HTML can be observed promptly. Vite-generated hashed assets can use longer caching. Keep API routes separate from SPA rewrites and asset caching. Reported API status must come from the API rather than the SPA entry document.

## Release handoff and invalidation

A release consists of the contents of `frontend/dist`. Publish the reviewed bundle through the approved hosting process. Preserve previous hashed assets while older browser sessions may still reference them. After publishing, the hosting operator can invalidate the entry document and any cached SPA paths when needed. Hashed assets generally do not require invalidation. Verify the entry page, a deep link, asset loading and API responses in the target environment.

No hosting changes or invalidations have been performed.

## Custom domain and certificate

A custom domain and certificate require a separate hosting review. The domain owner, certificate coverage, DNS ownership and renewal responsibility must be established before a custom domain is enabled. No domain or certificate is configured in this repository.

## Remaining work

Private S3 origin access, HTTPS enforcement, Cognito integration and API Gateway routing are not configured by the supplied components. The dashboard remains read-only and has no live hosting deployment. Complete the hosting and access review before any deployment.