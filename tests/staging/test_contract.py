import json
import os
from urllib.request import Request, urlopen


def test_classify_returns_one_prediction_per_record():
    url = os.environ["STAGING_URL"]
    request = Request(f"{url}/classify", data=json.dumps({"records": [{}, {}]}).encode())
    with urlopen(request, timeout=10) as response:
        assert len(json.load(response)["predictions"]) == 2
