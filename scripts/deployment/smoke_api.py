"""Bounded HTTP smoke check shared by CI, Staging and rollout; uses only the stdlib."""
import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

CLASSES = ("on_time", "moderate_delay", "severe_delay")
# Raw BTS-named, pre-departure records. The last uses airports no training run
# is guaranteed to have seen, exercising the unseen-category requirement.
SAMPLES = (
    {"FL_DATE": "2023-03-15", "OP_UNIQUE_CARRIER": "AA", "ORIGIN": "JFK", "DEST": "LAX",
     "CRS_DEP_TIME": 800, "CRS_ARR_TIME": 1050, "CRS_ELAPSED_TIME": 350, "DISTANCE": 2475},
    {"FL_DATE": "2023-07-04", "OP_UNIQUE_CARRIER": "DL", "ORIGIN": "ATL", "DEST": "ORD",
     "CRS_DEP_TIME": 1745, "CRS_ARR_TIME": 1850, "CRS_ELAPSED_TIME": 125, "DISTANCE": 606},
    {"FL_DATE": "2023-09-30", "OP_UNIQUE_CARRIER": "ZZ", "ORIGIN": "QQQ", "DEST": "XXX",
     "CRS_DEP_TIME": 2359, "CRS_ARR_TIME": 59, "CRS_ELAPSED_TIME": 60, "DISTANCE": 300},
)


def request_json(base, path, payload=None, timeout=3, expect=200):
    """GET, or POST when a payload is given; return the decoded JSON body."""
    request = Request(base.rstrip("/") + path,
                      data=None if payload is None else json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"},
                      method="GET" if payload is None else "POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            status, body = response.status, response.read()
    except HTTPError as error:
        status, body = error.code, error.read()
    if status != expect:
        raise AssertionError(f"{path}: expected status {expect}, got {status}")
    return json.loads(body)


def classify(base, rows):
    return request_json(base, "/classify", {"instances": list(rows)}).get("classifications")


def check_service(base, wait_seconds=60):
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            # /health is 503 until a trained predictor is loaded, so this waits for a usable model.
            request_json(base, "/health", timeout=min(2, max(0.1, deadline - time.monotonic())))
            break
        except (URLError, HTTPError, AssertionError, TimeoutError, OSError) as error:
            if time.monotonic() >= deadline:
                raise AssertionError("Service did not become ready") from error
            time.sleep(min(1, max(0, deadline - time.monotonic())))
    singles = [classify(base, [row])[0] for row in SAMPLES]
    if any(value not in CLASSES for value in singles):
        raise AssertionError("Invalid class label in single response")
    order = [2, 0, 1, 2]
    batch = classify(base, [SAMPLES[i] for i in order])
    if not isinstance(batch, list) or len(batch) != len(order):
        raise AssertionError("Batch must return one classification per instance")
    if batch != [singles[i] for i in order]:
        raise AssertionError("Batch classifications differ from input-order single classifications")
    if classify(base, [None, SAMPLES[0]]) != ["on_time", singles[0]]:
        raise AssertionError("Invalid rows must receive an ordered fallback result")
    bad = request_json(base, "/classify", {"instances": {}}, expect=400)
    if bad.get("error") != "invalid_input":
        raise AssertionError("Invalid input must be rejected with a structured error")
    print("PASS readiness, valid classes, single/batch ordering and input validation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--wait-seconds", type=float, default=60)
    args = parser.parse_args()
    check_service(args.url, args.wait_seconds)
