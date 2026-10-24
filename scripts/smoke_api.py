"""Bounded HTTP smoke check shared by CI and Staging; uses only the stdlib."""
import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SAMPLES = ([5.1, 3.5, 1.4, 0.2], [6.0, 2.9, 4.5, 1.5], [6.3, 3.3, 6.0, 2.5])


def post(base, path, payload, timeout=3):
    request = Request(base.rstrip("/") + path,
                      data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise AssertionError(f"{path}: unexpected status {response.status}")
        return json.load(response)


def check_service(base, wait_seconds=60):
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            post(base, "/predict", {"features": SAMPLES[0]},
                 timeout=min(2, max(0.1, deadline - time.monotonic())))
            break
        except (URLError, HTTPError, TimeoutError, OSError) as error:
            if time.monotonic() >= deadline:
                raise AssertionError("Service did not become ready") from error
            time.sleep(min(1, max(0, deadline - time.monotonic())))
    singles = [post(base, "/predict", {"features": row})["prediction"] for row in SAMPLES]
    if any(type(value) is not int or value not in (0, 1, 2) for value in singles):
        raise AssertionError("Invalid Iris class in single response")
    order = [2, 0, 1, 2]
    batch = post(base, "/predict_batch", {"features": [SAMPLES[i] for i in order]})
    predictions = batch.get("predictions")
    if not isinstance(predictions, list) or any(type(value) is not int for value in predictions):
        raise AssertionError("Invalid batch class types")
    if predictions != [singles[i] for i in order]:
        raise AssertionError("Batch predictions differ from input-order single predictions")
    print("PASS readiness, integer classes and single/batch ordering")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--wait-seconds", type=float, default=60)
    args = parser.parse_args()
    check_service(args.url, args.wait_seconds)
