#!/usr/bin/env python3
import http.client
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


PORT = int(os.getenv("PORT", "8000"))
MODEL = os.getenv("OLLAMA_MODEL", "")
READY_FILE = "/tmp/qwen-model-ready"
UPSTREAM_HOST = "127.0.0.1"
UPSTREAM_PORT = 11434
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _health(self):
        if os.path.exists(READY_FILE):
            self._json(200, {"status": "healthy", "model": MODEL})
            return
        self.send_response(204)
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

    def _request_body(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        return self.rfile.read(length) if length else b""

    def _rewrite_model(self, body):
        if not MODEL or not body or not self.path.startswith("/v1/"):
            return body
        content_type = self.headers.get("Content-Type", "")
        if "application/json" not in content_type:
            return body
        try:
            payload = json.loads(body)
        except (TypeError, ValueError):
            return body
        if isinstance(payload, dict):
            payload["model"] = MODEL
            return json.dumps(payload, separators=(",", ":")).encode("utf-8")
        return body

    def _proxy(self):
        body = self._rewrite_model(self._request_body())
        headers = {
            key: value
            for key, value in self.headers.items()
            if key.lower() not in HOP_BY_HOP
            and key.lower() not in {"host", "authorization", "content-length"}
        }
        if body:
            headers["Content-Length"] = str(len(body))

        upstream = http.client.HTTPConnection(UPSTREAM_HOST, UPSTREAM_PORT, timeout=330)
        try:
            upstream.request(self.command, self.path, body=body or None, headers=headers)
            response = upstream.getresponse()
            self.send_response(response.status, response.reason)
            for key, value in response.getheaders():
                if key.lower() not in HOP_BY_HOP and key.lower() != "content-length":
                    self.send_header(key, value)
            self.send_header("Connection", "close")
            self.end_headers()
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:
            if not self.wfile.closed:
                self._json(502, {"error": f"Ollama upstream failed: {exc}"})
        finally:
            self.close_connection = True
            upstream.close()

    def do_GET(self):
        if self.path == "/ping":
            self._health()
        else:
            self._proxy()

    def do_POST(self):
        self._proxy()

    def do_DELETE(self):
        self._proxy()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "authorization, content-type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, fmt, *args):
        print(f"{self.client_address[0]} - {fmt % args}", flush=True)


ThreadingHTTPServer(("0.0.0.0", PORT), ProxyHandler).serve_forever()
