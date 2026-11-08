# Review of CI/CD summary

Reviewed 2026-10-20T20:26:42+01:00 for José Nuno Monsanto. Source: [2_CICD_SUMMARY.md](2_CICD_SUMMARY.md), supplied by the requester. Compared with all four current `.github/workflows/` files at local HEAD `005e067` and historical commit `4429874`. Static review only; no workflow runs, live runner state, PR protections or deployments verified. Original source preserved unchanged.

The summary broadly matches triggers, source checkout identity, runner labels, manifests, digest deployment and tree-based artifact selection. Historical removal of the three named workflows is confirmed by `git show 4429874`; the claim that diagnostics are “no longer needed” is an opinion rather than verified operational evidence.

| Source location | Finding | Clarification |
| --- | --- | --- |
| Lines 3, 74 | Describes a flight service, while current source remains Iris `/predict` and `/predict_batch`. | Distinguish scaffold pipeline from the unimplemented assignment `/classify` flight contract. |
| Lines 13, 35, 51 | “Always” writing/uploading records is too strong. | Staging record requires a populated RELEASE_ID and successful record-writing/storage commands; early download/admission failures can prevent it. Deployment recording/upload also requires RELEASE_ID; earlier lookup/validation failures may leave none. |
| Lines 14, 49 | Successful automatic rollback is implied. | Source attempts to restart the prior image only when available, does not probe restored readiness, and may label rolled_back without verifying recovery. |
| Line 57 | Says every manifest stores the previous hash. | Candidate sets previous_sha256 to null; staging hashes candidate, deployment hashes staging. This is a checksum chain, not independent proof of trusted execution. |
| Lines 31, 55 | Readiness and tested-content claims omit limits. | Thirty polls with sleeps do not enforce a strict 60-second wall-clock deadline because curl has no explicit timeout. Tree/digest checks and Iris smoke probes do not establish flight-model correctness or full production safety. |

Existing Dockerfile uses `COPY . .` and Delivery builds with context `.`. Since the authorized credential note is now tracked, this context can include it. Existing F06/build-context guidance still applies; no build, deployment or credential change is authorized by this review. Runner/record/artifact behavior above describes source intent, not observed successful execution.

No fixes applied to source or workflow files. Potential wording corrections and implementation follow-ups remain proposals; no GitHub issues created.
