# Cutover review and rollback

## Current scope

The recovery authorization gate remains closed. Administrator identity capture, approval storage, cutover execution and configuration changes are not implemented. The existing task stack still points at its managed task table.

The local `backend/cutover_observation.py` utility assesses supplied health observations and builds a history record. It never changes application configuration or executes rollback. Its records are not automatically persisted.

## Evidence assessment

The assessment requires distinct previous and restored tables, confirmation of the observed target and evidence that the previous table remains available. Three successful health samples are required by default. A failed health sample requests rollback review. Missing evidence produces an inconclusive result.

These checks cover supplied observations only. They do not establish administrator approval or full data equivalence.

## Planned cutover review

Before any approved cutover, retain the validation report, record the intended previous and restored table identities, and preserve the previous application configuration. The eventual integration must prevent repeated approval and repeated cutover. The old table must remain available throughout validation and the initial cutover.

## Rollback procedure

If health checks fail after a future approved cutover, pause further promotion and review the recorded configuration and observations. Restore the previous application configuration through the approved deployment process. Confirm the application is using the previous table, then repeat health and representative read checks. Record the outcome and notify operators.

If writes reached the restored table, assess the divergence before switching back. Configuration rollback does not reconcile those writes. Keep both tables for review. Do not delete either table automatically.

## Local checks

```powershell
python -m pytest backend/tests/test_cutover_observation.py
python -m pytest
python -m ruff check .
python -m mypy
```

No live configuration changes or cutovers are part of these checks.