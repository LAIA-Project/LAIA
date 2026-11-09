# Serving a trusted flight model

Created 8 November 2026. The service accepts **raw scheduled-flight inputs**, not
pre-encoded features, and applies the fitted predictor's saved transforms.

## Host-process inference

For an exported model from your own trusted training:

```bash
python flight_app.py \
  --model artifacts/my-reviewed-experiment/selected/predictor.joblib \
  --config artifacts/my-reviewed-experiment/selected/feature_config.json \
  --host 127.0.0.1 --port 8001
```

`--config` is optional: without it the model's embedded configuration is used.
If provided, it must fingerprint-match the model. Do not edit a serving config
to try different encodings; retrain/export a new matched bundle.
Without `--model`, the process starts for contract/input validation but is unready:
`/health` returns 503 and valid classification requests cannot predict.

## HTTP contract

```bash
curl --fail-with-body -sS http://127.0.0.1:8001/classify \
  -H 'Content-Type: application/json' \
  -d '{"instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}'
```

Response shape (the example label is not a claim of a predicted outcome):

```json
{"classifications":["on_time"]}
```

One classification per input, original order, including repeated rows.
Allowed labels are `on_time` (<15 arrival-delay minutes), `moderate_delay`
(15 to <60), `severe_delay` (>=60). The actual outcome is not supplied to classify.

Runtime default requires eight raw sources: flight date, carrier, origin, destination,
scheduled departure, scheduled arrival (`CRS_ARR_TIME`), duration and distance.
Only explicitly excluded sources may be omitted from a newly trained recipe.
Older fitted artifacts retain their original input contract. Check the **loaded**
`/openapi.json` for the actual profile,
aliases and validation; static documentation is not a substitute for the fitted
bundle's contract.

Raw numeric clocks use BTS HHMM: `800` means 08:00, not 800 elapsed minutes.
Date is ISO `YYYY-MM-DD`; duration is scheduled minutes, distance is miles.
String values follow configured carrier/airport patterns; invalid times, dates,
non-finite numbers and conflicting aliases fail.

| Route/status | Meaning |
| --- | --- |
| `GET /health`,200 | Predictor ready; enabled monitoring storage also checked |
| `GET /health`,503 | Process is reachable but predictor/storage not ready |
| `GET /openapi.json` | Dynamic contract for loaded config |
| `POST /classify`,200 | Entire valid ordered batch classified |
| 400 | Malformed JSON or input validation details; batch atomic, no partial success |
| 413 | Request exceeds configured byte limit |
| 415 | Use `application/json` |
| 503 | Model unready or enabled monitoring cannot durably persist |

Root body must contain only `instances`. The current runtime source caps batches
at 1,000 and request bytes at 2,000,000. Extra **row** fields are ignored under the
default contract, not adopted as predictors. Optional flight number metadata may
assist delayed-label matching when monitoring is enabled; it is not a model input.

## Synthetic local Docker smoke

These commands build a trusted tiny fixture, **not a useful trained flight model**:

```bash
LAIA_WORK=$(mktemp -d)
python -m scripts.fixtures.train_flight_fixture --output "$LAIA_WORK/model.pkl"
python -m scripts.deployment.prepare_build_context \
  --model "$LAIA_WORK/model.pkl" --output "$LAIA_WORK/context"
docker build --tag laia:local "$LAIA_WORK/context"
docker run -d --name laia-local \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL --security-opt no-new-privileges \
  --cpus 1 --memory 1g --pids-limit 256 \
  -p 127.0.0.1:8000:8000 laia:local
python -m scripts.deployment.smoke_api --url http://127.0.0.1:8000
```

If `laia-local` exists, inspect ownership before stopping/removing it. Inspect with
`docker logs --tail 100 laia-local`; remove only your own named container/image/
temporary directory after use. Do not prune shared Docker data.

For a real trusted export, context preparation additionally accepts its exact
`--config`; it copies recursive runtime Python, pinned requirements, Dockerfile/
ignore, entry point, supplied model and config only. **Never build/publish from
a credential-bearing whole checkout.** Docs/Git/data/MLflow clients are excluded.
Generated models may retain `.pkl` packaging names even though the historical
Iris pickle was retired; extension is not proof of trust.

The image uses UID/GID 10001 and native `libgomp1`; model loaded once at startup,
no retraining. The Flask server is the current implementation, not final
production WSGI/TLS acceptance. Loopback examples do not expose a VM publicly.

## Monitoring and production

Host inference enables monitoring only with `--monitor-db` and a writable SQLite
path. Optional `--monitor-read-token-file` enables authenticated producer metrics.
Monitoring failure is surfaced as 503, not silently accepted predictions.
For initialization/forwarding/label imports, use [operations](5_OPERATIONS.md).

Production uses an exact admitted **image digest**, not local source edits or an
MLflow alias lookup. Staging verifies model/config/source/version identity before
approving its matching registry version. Main promotion deploys the already staged
image; it does not refit. Real rollback/network/monitoring/latency acceptance remains
separately commissioned.
