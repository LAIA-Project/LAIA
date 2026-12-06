#!/usr/bin/env bash
# Daily export of complete UTC days of labelled live predictions from the VM3 central ledger.
#
# Run by /etc/cron.d/laia-rounds-export (deploy/monitoring/cron/laia-rounds-export) as root.
# It takes one consistent copy of the ledger, then writes rounds-<day>.csv.gz and
# rounds-<day>.csv.gz.meta.json into $OUT_DIR for each of the last three days not exported yet.
# Nothing is versioned here: registering the files with DVC is a manual, reviewed step
# (docs/dvc/1_ROUNDS_VERSIONING_GUIDE.md).
#
# Needs a monitoring image built from a commit that has `export-labelled`; set IMAGE in
# /etc/laia/config/rounds-export.env. Backfill a missing day: DAYS=2026-12-01 export-rounds.sh
set -euo pipefail

CONFIG=${LAIA_EXPORT_ENV:-/etc/laia/config/rounds-export.env}
if [ -r "$CONFIG" ]; then
  # shellcheck disable=SC1090
  . "$CONFIG"
fi
: "${IMAGE:?set IMAGE (monitoring image id) in $CONFIG}"
VOL=${VOL:-laia-monitoring_monitor-data}
OUT_DIR=${OUT_DIR:-/srv/laia/rounds-exports}
WORK_ROOT=${WORK_ROOT:-/srv/laia/monitoring-backups}
OUT_OWNER=${OUT_OWNER:-root}
MIN_FREE_MB=${MIN_FREE_MB:-2048}
DAYS=${DAYS:-$(for n in 3 2 1; do date -u -d "$n days ago" +%F; done)}

log() { echo "$(date -u +%FT%TZ) laia-rounds-export: $*"; }

# One run at a time, even if a previous run is still going.
exec 9>/run/lock/laia-rounds-export.lock
flock -n 9 || { log "another export is running"; exit 0; }

missing=()
for day in $DAYS; do
  [[ "$day" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { log "bad day: $day"; exit 2; }
  [ -e "$OUT_DIR/rounds-$day.csv.gz" ] || missing+=("$day")
done
if [ "${#missing[@]}" -eq 0 ]; then
  log "nothing to export"
  exit 0
fi

install -d -m 0750 -o "$OUT_OWNER" "$OUT_DIR"
install -d -m 0750 "$WORK_ROOT"
free_mb=$(df --output=avail -m "$WORK_ROOT" | tail -n 1 | tr -d ' ')
if [ "$free_mb" -lt "$MIN_FREE_MB" ]; then
  log "only ${free_mb} MB free under $WORK_ROOT, need $MIN_FREE_MB"
  exit 1
fi

# The container user owns the work directory; it holds evaluator rows, so remove it on exit.
WORK=$(mktemp -d "$WORK_ROOT/rounds-export.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
chown 10001:10001 "$WORK"
chmod 0750 "$WORK"

log "copying the ledger for: ${missing[*]}"
docker run --rm --user 10001:10001 --network none -v "$VOL":/state -v "$WORK":/work \
  --entrypoint python "$IMAGE" -m scripts.monitoring.monitoring backup \
  --db /state/events.sqlite3 --output /work/ledger.sqlite3 > /dev/null

status=0
for day in "${missing[@]}"; do
  name="rounds-$day.csv.gz"
  if docker run --rm --user 10001:10001 --network none -v "$WORK":/work \
      --entrypoint python "$IMAGE" -m scripts.monitoring.monitoring export-labelled \
      --db /work/ledger.sqlite3 --output "/work/$name" --day "$day" \
      --as-of "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$WORK/$day.out"; then
    # The data file goes last: its presence is what marks the day as done.
    install -m 0640 -o "$OUT_OWNER" "$WORK/$name.meta.json" "$OUT_DIR/.$name.meta.json.part"
    install -m 0640 -o "$OUT_OWNER" "$WORK/$name" "$OUT_DIR/.$name.part"
    mv "$OUT_DIR/.$name.meta.json.part" "$OUT_DIR/$name.meta.json"
    mv "$OUT_DIR/.$name.part" "$OUT_DIR/$name"
    log "exported $day: $(grep -o '"rows": [0-9]*' "$WORK/$day.out" | head -n 1), $(du -h "$OUT_DIR/$name" | cut -f 1)"
  else
    log "export failed for $day"
    status=1
  fi
done
exit $status
