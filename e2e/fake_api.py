"""Stands in for automatio.ai in CI: the same paths and shapes."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def send(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send({"jobId": "j1"})

    def do_GET(self):
        self.send({"status": "completed", "result": "Le chien dort."})


HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
