"""
Simple web UI server for Lab 06 FET Bias & Q-Point Analyzer.
No external dependencies (stdlib only).

Run:
  py src/web_app.py
Then open:
  http://127.0.0.1:8000
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from fet_model import analyze_fet, preset_cases, SUPPORTED_CASES, DEVICE_LABELS, BIAS_LABELS

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"


def json_bytes(obj: dict) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, obj: dict):
        self._send(status, json_bytes(obj), "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/" or path == "/index.html":
            return self._serve_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
        if path == "/api/presets":
            cases = preset_cases()
            out = {}
            for code, p in cases.items():
                item = dict(p)
                item["case"] = code
                item["device_label"] = DEVICE_LABELS.get(p["device"], p["device"])
                item["bias_label"] = BIAS_LABELS.get(p["bias"], p["bias"])
                out[code] = item
            supported = [
                {"case": code, "device": d, "bias": b, "device_label": DEVICE_LABELS[d], "bias_label": BIAS_LABELS[b]}
                for (d, b), code in SUPPORTED_CASES.items()
            ]
            return self._send_json(200, {"ok": True, "presets": out, "supported_cases": supported})
        if path == "/api/health":
            return self._send_json(200, {"ok": True})

        rel = path.lstrip("/")
        candidate = (WEB_DIR / rel).resolve()
        if WEB_DIR.resolve() in candidate.parents and candidate.is_file():
            ctype = "text/plain; charset=utf-8"
            if candidate.suffix == ".html":
                ctype = "text/html; charset=utf-8"
            elif candidate.suffix == ".css":
                ctype = "text/css; charset=utf-8"
            elif candidate.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif candidate.suffix == ".svg":
                ctype = "image/svg+xml"
            elif candidate.suffix == ".png":
                ctype = "image/png"
            return self._serve_file(candidate, ctype)
        return self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/analyze":
            return self._send_json(404, {"ok": False, "error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8"))
        except Exception as e:
            return self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})

        device = payload.get("device")
        bias = payload.get("bias")
        inputs = payload.get("inputs", {})
        try:
            result = analyze_fet(device, bias, inputs)
            return self._send_json(200, {"ok": True, "result": result.to_dict()})
        except Exception as e:
            return self._send_json(500, {"ok": False, "error": str(e)})

    def log_message(self, fmt, *args):
        print(f"[web] {self.address_string()} - {fmt % args}")

    def _serve_file(self, path: Path, content_type: str):
        if not path.exists() or not path.is_file():
            return self._send_json(404, {"ok": False, "error": "File not found"})
        self._send(200, path.read_bytes(), content_type)


def main():
    host = "127.0.0.1"
    port = 8000
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"FET Analyzer web UI running at http://{host}:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
