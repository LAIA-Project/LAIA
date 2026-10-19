#!/usr/bin/env bash
# MOCK deploy script: snapshot | preflight | up | rollout | verify-route | running-image
set -euo pipefail

cmd="${1:?usage: deploy.sh <command> [options]}"
shift

project="" image="" release_id="" compose="" url=""
while [ $# -gt 0 ]; do
  case "$1" in
    --project) project="$2"; shift 2 ;;
    --image) image="$2"; shift 2 ;;
    --release-id) release_id="$2"; shift 2 ;;
    --compose) compose="$2"; shift 2 ;;
    --url) url="$2"; shift 2 ;;
    *) shift ;;
  esac
done

running_image() {
  local id
  id="$(docker compose -p "$project" ps -q api 2>/dev/null | head -n1)"
  if [ -n "$id" ]; then docker inspect --format '{{.Config.Image}}' "$id"; else echo none; fi
}

case "$cmd" in
  snapshot)
    mkdir -p deploy/state
    running_image > deploy/state/previous_image
    echo "previous image: $(cat deploy/state/previous_image)" >&2
    ;;
  preflight)
    df -h . >&2
    ;;
  up | rollout)
    SERVING_IMAGE="$image" RELEASE_ID="$release_id" \
      docker compose -p "$project" -f "$compose" up -d --remove-orphans >&2
    ;;
  verify-route)
    curl -fsS "$url/ready" >&2
    ;;
  running-image)
    running_image
    ;;
  *)
    echo "unknown command: $cmd" >&2
    exit 2
    ;;
esac
