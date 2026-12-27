# Development delivery pipeline

## Components

The pipeline template in `pipelines/template.yaml` references an existing GitHub connection, artifact bucket and execution roles. It creates a CodeBuild project and a CodePipeline when a future authorized deployment is performed.

Source retrieves the selected GitHub branch. CodeBuild installs dependencies, runs Ruff, pytest, mypy, ESLint, Vitest and the frontend build, then builds the SAM application. The packaging step uploads application artifacts to the supplied bucket and emits a packaged template. The pipeline waits for manual approval before its CloudFormation development action.

The stack name ends in `-dev`. No production stage is defined. The frontend build is checked but its static output is not published by this pipeline.

## Integration prerequisites

The platform owner must supply an existing GitHub connection ARN, repository identifier, branch, artifact bucket and role ARNs. GitHub credentials are never stored in these files. Connection provisioning and role permission review remain with the platform owner. The template does not create or verify permissions.

## Files

- `buildspec.yml` defines build commands and artifact paths.
- `pipelines/deployment-dev.json` contains development stack parameter values.
- `scripts/test-local.ps1` runs local checks.
- `scripts/build-local.ps1` builds the SAM application locally.

## Local checks

From the repository root in PowerShell

```powershell
python -m pip install --no-user -r requirements.txt
Set-Location frontend
npm.cmd ci
Set-Location ..
powershell -NoProfile -File scripts/test-local.ps1
powershell -NoProfile -File scripts/build-local.ps1
```

The build script requires the SAM CLI. Pipeline packaging writes to S3 when the pipeline runs. Do not start a pipeline or deploy either stack without explicit approval.
## Build artifacts and deployment metadata

The build checks for the compiled Lambda handler, frontend index and packaged SAM resources. It records the SHA-256 digest of the packaged template, the full Git commit ID, the version from `pyproject.toml` and the UTC build timestamp in `deployment-metadata.json`. The timestamp records the build, not the deployment time.

The generated development configuration passes the commit, version and timestamp to the application stack. After a successful stack update, CloudFormation outputs expose these values for a future dashboard integration. The dashboard does not yet read them. A failed or unapproved build does not update the stack outputs.

CodePipeline stores its build artifact in the existing S3 artifact bucket. The packaged Lambda assets are also uploaded there by SAM. Retention depends on the bucket lifecycle configuration managed by the platform owner. The metadata and packaged template should be retained together for traceability.

## Test reports and notifications

Pytest and Vitest produce JUnit XML for CodeBuild report groups. A failed build emits a CodeBuild state-change event. The template routes failure, fault, timeout and stopped events to the supplied existing SNS topic. The platform owner must ensure the topic and service integrations are ready before use. Delivery has not been tested in AWS.

## Approval and failed pipeline recovery

The existing manual approval stage gates the development deployment. A rejected or expired approval prevents that deployment. There is no production stage.

For a failed build, review the build status and test reports, fix the source issue, and submit a new commit. For a failed deployment, review the CloudFormation stack events and current stack status before retrying. Wait for any stack rollback to finish. If rollback is incomplete, refer the stack to the platform owner. Verify the intended commit and version before approving a new execution. Do not retry a deployment while stack state is uncertain.

## Local verification

```powershell
python -m pytest
python -m ruff check .
python -m mypy
```

The metadata unit tests run without AWS access. End-to-end packaging and notification delivery require an explicitly approved AWS environment.
