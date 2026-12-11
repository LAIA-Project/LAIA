# Hierarchical research artifacts in CI

José Nuno Monsanto selected the five saved hierarchical seeds for DVC-backed
CI checks, without retraining. This is a separate **research-only** path:
the existing finalist, Delivery, staging and deployment workflows remain
unchanged. No release authorization follows from a successful check.

The [manifest](../../configs/hierarchical-research/manifest.json) records
the five model SHA-256 values, source-tree identity, dependency versions and
synthetic prediction references. The
[DVC pointer](../../models/hierarchical-research.dvc) covers those models,
the original feature configuration and the full-run report. The models
include their fitted preprocessing, two classifiers, calibrator and decision
policy. The records retain simulated schedule/receipt limitations and do not
establish production data availability or trustworthy live feature parity.

## Checks and trust boundaries

- On pull requests to `develop`, the existing finalist-contract CI job also
  validates the new manifest and checks that the manifest and DVC pointer
  are Git-tracked. It does **not** pull or deserialize the research models.
- An explicitly selected `verify_hierarchical` manual CI dispatch on
  `develop` pulls the pointer from the runner's local VM1 DVC store,
  verifies all artifact hashes and report provenance, requires the recorded
  source tree and runtime, then loads the trusted models and compares
  calibrated predictions and decisions against synthetic references.
  A mismatch or unavailable DVC object fails the job. The runner must have
  DVC 3.67.1 and Python 3.12.13 available.
- This manual check is skipped by default; a skipped job is not model
  verification. Do not load PR-supplied joblib files on a self-hosted runner:
  deserialization can execute code. The manual path is limited to the
  reviewed `develop` branch, but still depends on repository and DVC-store
  access controls and review of any change to the trusted manifest.
- The source-tree equality check is intentionally strict. Source changes
  require a separate compatibility review and a new approved provenance
  policy; do not silently replace the recorded training identity.

The DVC cache has been populated locally, **not uploaded**. A separate
authorization and successful DVC push are required before the manual job
can pull from VM1. The manifest, DVC pointer, source and workflow changes
must be reviewed and committed through the normal branch policy. A manual
CI dispatch is itself a separate GitHub operation requiring authorization.
No Q4 data, production model, MLflow publication or deployment is involved
in these checks. Existing Delivery still has its own Q4 and publication
behavior and does not consume these research candidates.
