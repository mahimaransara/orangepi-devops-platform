#!/usr/bin/env python3
"""hello-opi: tiny web service used to demo the Gitea -> CI -> registry -> k3s pipeline."""
import json, os, socket, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STARTED = time.time()


def payload():
    return {
        "app": "hello-opi",
        "version": os.environ.get("APP_VERSION", "dev"),
        "pod": socket.gethostname(),
        "uptime_s": round(time.time() - STARTED, 1),
        "message": "Deployed by Gitea Actions to k3s on an Orange Pi 4 Pro",
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            body, code = b"ok", 200
        elif self.path in ("/", "/api"):
            body, code = json.dumps(payload(), indent=1).encode(), 200
        else:
            body, code = b"not found", 404
        self.send_response(code)
        self.send_header("Content-Type", "application/json" if code == 200 and self.path != "/healthz" else "text/plain")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
