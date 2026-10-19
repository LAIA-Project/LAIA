import json
from http.server import HTTPServer
from threading import Thread
from urllib.request import Request, urlopen

from flight_delay.serving.app import Handler


def test_classify_returns_one_prediction_per_record():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        request = Request(
            f"http://127.0.0.1:{server.server_port}/classify",
            data=json.dumps({"records": [{}, {}, {}]}).encode(),
        )
        with urlopen(request, timeout=5) as response:
            assert len(json.load(response)["predictions"]) == 3
    finally:
        server.shutdown()
