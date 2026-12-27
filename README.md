# Serverless Automated Deployment Rollback and Disaster Recovery Management Platform

A portfolio blueprint for deploying a serverless application, observing canary releases, and coordinating validated disaster recovery across AWS Regions.

## Status

Phase 1 local development tooling and configuration tests are available. Application features, infrastructure templates and pipelines remain planned. No cloud resources have been created.

## Regional design

- Primary — `ap-south-1` (Mumbai)
- Recovery — `ap-southeast-1` (Singapore)

## Repository map

| Path | Responsibility |
| --- | --- |
| `backend/` | Python 3.12 Lambda handlers and shared domain logic |
| `frontend/` | React and TypeScript operations dashboard |
| `infrastructure/` | SAM and CloudFormation definitions by concern and region |
| `pipelines/` | Build and delivery specifications |
| `workflows/` | Step Functions definitions and workflow contracts |
| `tests/` | Unit, integration and recovery scenario tests |
| `scripts/` | Local development utilities |
| `docs/` | Design decisions and operational runbooks |

See [architecture](ARCHITECTURE.md), [service roles](AWS_SERVICES.md), [security boundaries](SECURITY.md) and [cost planning](COST_ESTIMATE.md).

## Planned workflow

GitHub source changes enter CodePipeline. CodeBuild will build and test artifacts. SAM and CloudFormation will manage infrastructure updates and CodeDeploy will shift Lambda alias traffic during canaries. CloudWatch alarms can stop a deployment and trigger configured rollback. Separately, backup copies and a Step Functions workflow will support recovery with validation and administrator approval.

## Local conventions

No Python virtual environments or activation scripts are used. Future local Python commands will use an existing Python 3.12 installation. Copy `.env.example` to an ignored local file only when configuration is needed. Keep credentials and secrets out of the repository.

`PROJECT_PROGRESS.md` is an ignored local tracker. No AWS changes are authorized by this scaffold. Obtain explicit approval before any action that creates, changes or deletes AWS resources.
## Local development on Windows

Use Python 3.12 and Node.js 22.13 or newer with npm. Python packages install into the existing Python installation. No isolated Python environment is used.

From PowerShell, run the following from the repository root.

```powershell
python --version
node --version
npm.cmd --version
python -m pip install --no-user -r requirements.txt
python -m pytest
python -m ruff check .
python -m mypy
Set-Location frontend
npm.cmd ci
npm.cmd run test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
Set-Location ..
```

For the local dashboard shell, run `npm.cmd run dev` from `frontend`. Stop the server with Ctrl+C. The shell does not call AWS.

Backend settings are read from process environment variables. For example, use `$env:APP_ENV = "local"` in PowerShell. Vite reads `frontend/.env.local` for frontend overrides. The root `.env.example` documents both sets of values and is not automatically loaded. Use only public values for variables prefixed with `VITE_`.

Commit `frontend/package-lock.json` alongside `package.json` for repeatable npm installations. Python dependencies use version ranges and can vary across installations.

## Local environment checks

From the repository root in PowerShell, run

```powershell
$env:AWS_DEFAULT_REGION="ap-south-1"
python scripts/check_aws_environment.py
python -m pytest
python -m ruff check .
```

The checker reports local tool availability and the environment region. Docker requires a running engine. It does not verify AWS identity or read the CLI profile's region, and makes no AWS API calls. A nonzero exit indicates at least one failed check.

## Phase 2 task API

See [Task API](docs/tasks-api.md) for endpoints and configuration. The SAM template is `template.yaml`. It expects an existing Lambda execution role ARN supplied by the platform operator. No deployment has been performed.

Run locally from the repository root in PowerShell

```powershell
python -m pip install --no-user -r requirements.txt
python -m pytest
python -m ruff check .
python -m mypy
sam build
```

SAM build requires the SAM CLI and Python 3.12. The build packages local artifacts. It does not deploy the stack. Any AWS resource changes require explicit approval.

See [Task infrastructure](docs/task-infrastructure.md) for resource descriptions and template validation commands.

See [Development pipeline](docs/development-pipeline.md) for CI/CD files and local checks.

See [Lambda canary and rollback](docs/lambda-canary.md).

See [Rollback simulation](docs/rollback-simulation.md) for the isolated test design.

See [Centralized monitoring](docs/monitoring.md) for thresholds and scope.

See [Operational event history](docs/event-history.md) for the query contract and retention design.

See [Managed backups](docs/managed-backups.md) for the backup design and recovery mechanisms.

See [Backup job history](docs/backup-history.md) for API usage and troubleshooting.

See [Backup verification](docs/backup-verification.md) for the workflow and manual restore drill.

See [Recovery workflow](docs/recovery-workflow.md) for the blocked approval gates and test scope.

See [Cutover review](docs/cutover-review.md) for local assessment and rollback planning.

See [Operations dashboard](docs/dashboard.md) for local usage and integration boundaries.

See [Dashboard read API](docs/dashboard-read-api.md) for the local route contract.
