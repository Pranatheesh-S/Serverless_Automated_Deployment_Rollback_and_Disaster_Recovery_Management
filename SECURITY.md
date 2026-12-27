# Security boundaries

## Scope

This document records design ownership for the planned system. No live security controls have been configured or verified.

## Ownership

- The browser is an untrusted client. The API is responsible for deciding which operations a signed-in user may request.
- Application handlers own business data operations. Recovery orchestration owns restore coordination and records approval decisions.
- Administrators own recovery promotion decisions. The dashboard displays workflow state and must not treat a browser-only decision as authoritative.
- AWS service identities and regional data stores belong to the infrastructure layer. KMS key ownership and CloudTrail audit ownership belong to the platform operator.
- Primary and recovery environments have separate regional resources. Access and data handling requirements must be reviewed before implementation.

## Repository policy

Do not commit credentials, tokens, private keys, real account identifiers or local environment files. Use placeholders in examples. Report suspected exposure privately to the repository owner.

## Change approval

No AWS resource creation, modification or deletion is authorized by this repository scaffold. Obtain explicit approval before performing such actions.