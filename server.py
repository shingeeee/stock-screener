#!/usr/bin/env python3
"""Lightweight HTTP server serving the stock screener API and web dashboard."""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from config import BASE_DIR, RESULTS_CSV_PATH, RESULTS_JSON_PATH
from crawler import add_to_watchlist, load_universe, remove_from_watchlist, run_crawl

WEB_DIR = BASE_DIR / "web"
_crawl_lock = threading.Lock()
_crawl_status = {"running": False, "last_error": None}


class ScreenerHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: dict | list, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        data = path.read_bytes()
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype == "application/javascript":
            ctype += "; charset=utf-8"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/stocks":
            if not RESULTS_JSON_PATH.exists():
                self._send_json(
                    {"error": "No crawl results yet. Run crawl first.", "stocks": []},
                    status=HTTPStatus.NOT_FOUND,
                )
                return
            self._send_file(RESULTS_JSON_PATH, "application/json; charset=utf-8")
            return

        if path == "/api/watchlist":
            self._send_json({"items": load_universe("ALL")})
            return

        if path == "/api/status":
            self._send_json(_crawl_status)
            return

        if path == "/api/export.csv":
            if not RESULTS_CSV_PATH.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "CSV not found")
                return
            self.send_response(HTTPStatus.OK)
            data = RESULTS_CSV_PATH.read_bytes()
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="stock_screener.csv"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        # Static files under web/
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())):
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return
        self._send_file(target)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            req = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            req = {}

        if parsed.path == "/api/watchlist":
            action = req.get("action", "add")
            ticker = str(req.get("ticker", "")).strip()
            if not ticker:
                self._send_json({"error": "ticker is required"}, status=HTTPStatus.BAD_REQUEST)
                return
            if action == "remove":
                items = remove_from_watchlist(ticker)
            else:
                items = add_to_watchlist(
                    ticker,
                    str(req.get("name", ticker)),
                    str(req.get("market", "JP" if ticker.upper().endswith(".T") else "US")),
                    str(req.get("sector", "カスタム")),
                )
            self._send_json({"status": "ok", "count": len(items)})
            return

        if parsed.path != "/api/refresh":
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
            return

        if not _crawl_lock.acquire(blocking=False):
            self._send_json(
                {"status": "already_running", "message": "クローラーがすでに実行中です。"},
                status=HTTPStatus.CONFLICT,
            )
            return

        market = req.get("market", "ALL")
        force_refresh = bool(req.get("force_refresh", False))

        def _worker() -> None:
            _crawl_status["running"] = True
            _crawl_status["last_error"] = None
            try:
                run_crawl(market=market, force_refresh=force_refresh)
            except Exception as exc:
                _crawl_status["last_error"] = str(exc)
            finally:
                _crawl_status["running"] = False
                _crawl_lock.release()

        threading.Thread(target=_worker, daemon=True).start()
        self._send_json({"status": "started", "market": market}, status=HTTPStatus.ACCEPTED)

    def log_message(self, format: str, *args) -> None:
        print(f"[HTTP] {self.address_string()} - {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the Stock Screener web server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ScreenerHandler)
    print(f"Stock Screener server listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        server.server_close()


if __name__ == "__main__":
    main()
