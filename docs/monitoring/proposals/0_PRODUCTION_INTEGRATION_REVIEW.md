# Proposed production monitoring integration

Status: the scoped patch has been applied to the local working tree after
review. The server integration remains a separate commissioning operation.
No commit, push or workflow dispatch is part of this scope.

## Existing files requiring approval

The scoped change contains only the following files. (The separate patch file
was removed after these changes were applied to the working tree, where it
duplicated their diff.)

- `scripts/rollout.py`: opt-in monitoring startup, a fixed persistent spool,
  preflight checks and preservation of the existing service on failed rollout.
- `.github/workflows/4_deployment.yml`: initialize/verify the independent
  shipper and pass the monitoring paths to the existing verified image rollout.
- `tests/test_rollout.py`: failure, input-validation and compatibility coverage.
- `tests/test_rollout_docker.py`: actual monitored rollout/recovery coverage.

The monitored candidate runs classification checks in isolation before
activation. The live monitored service uses GET readiness checks, so synthetic
smoke-test predictions do not enter its production ledger. Schema changes
require a coordinated maintenance operation rather than automatic migration
during an ordinary model release.

## Existing server configuration requiring approval

On production VM2, change only the upstream port in the existing enabled
Nginx site `/etc/nginx/sites-enabled/laia` (resolve its target before editing):

```diff
- proxy_pass http://127.0.0.1:8001;
+ proxy_pass http://127.0.0.1:8000;
```

First make a timestamped, permission-preserving backup, require exactly one
matching directive, validate the complete Nginx configuration and reload only
after validation. Restore the backup if validation or the HTTP health check
fails. Add the separately reviewed TLS metrics site as a new file; retain the
existing business route and its current external port.

## Existing prediction service requiring approval

Keep the currently deployed model byte-for-byte and retain its checksum.
Prepare a candidate image adding this monitoring integration, validate the
same feature configuration and model predictions before switching, and keep
the previous container available for rollback. The API/model/feature contract
remains the existing contract. The new spool is a separately named external
volume and is preserved across application replacements.

The training pipeline, model training, feature transformation and Staging
service are outside this change. Do not replace production with the local
synthetic fixture. Keep the uncommitted monitoring source identity distinct
from an approved GitHub release.

## Checks executed against the proposed patch

- 47 rollout unit tests passed.
- The new real Docker case passed: activation starts with an empty production
  ledger, and upgrade/failure rollback retain the same volume and existing row.
- 71 runtime/configuration/workflow-policy tests passed.
- Ruff and Mypy passed for the respective implementation changes.

These checks were executed before isolating the patch. After applying it,
146 focused tests passed again; Ruff and Mypy passed for all Python sources.
Live-server results belong in the commissioning validation evidence.

The independent new monitoring files and VM3 environment can be prepared
without applying this proposal to existing team code or replacing VM2's API.
