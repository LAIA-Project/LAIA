"""MOCK serving app (stdlib HTTP): /health, /ready, /identity, /classify."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any


class Handler(BaseHTTPRequestHandler):
    def send_json(self, body: dict[str, Any], code: int = 200) -> None:
        payload = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        if self.path in ("/health", "/ready"):
            self.send_json({"status": "ok", "ready": True})
        elif self.path == "/identity":
            self.send_json({"release_id": os.environ.get("RELEASE_ID", "unknown")})
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        if self.path != "/classify":
            self.send_json({"error": "not found"}, 404)
            return
        length = int(self.headers.get("Content-Length", 0))
        records = json.loads(self.rfile.read(length) or b"{}").get("records", [])
        self.send_json({"predictions": ["on_time"] * len(records)})


def main() -> None:
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
