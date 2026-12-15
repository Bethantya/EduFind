"""Web server for the EduFind search engine interface.

Runs on FastAPI + Uvicorn when installed, and gracefully falls back to
Python's built-in ThreadingHTTPServer so the UI works immediately in any
Python 3 environment.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, unquote, urlparse

INTERFACE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = INTERFACE_DIR / "templates"
STATIC_DIR = INTERFACE_DIR / "static"

if str(INTERFACE_DIR) not in sys.path:
    sys.path.insert(0, str(INTERFACE_DIR))

from search_adapter import EduFindSearchEngine  # noqa: E402

engine = EduFindSearchEngine()


def _create_fastapi_app() -> Optional[Any]:
    """Create a FastAPI app instance if fastapi is installed."""
    try:
        from fastapi import FastAPI, HTTPException, Query
        from fastapi.responses import FileResponse, HTMLResponse
        from fastapi.staticfiles import StaticFiles
    except ImportError as exc:
        print("FASTAPI IMPORT ERROR:", repr(exc))
        return None

    app = FastAPI(title="EduFind Search Engine", version="1.0.0")
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", response_class=HTMLResponse)
    def home() -> FileResponse:
        return FileResponse(TEMPLATES_DIR / "index.html")

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "documents": len(engine.documents)}

    @app.get("/api/stats")
    def stats() -> Dict[str, Any]:
        return engine.get_stats()

    @app.get("/api/search")
    def search(
        q: str = Query("", description="Search query"),
        mode: str = Query("hybrid", description="Retrieval mode: hybrid, bm25, dense"),
        topic: str = Query("", description="Topic filter"),
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=50),
    ) -> Dict[str, Any]:
        return engine.search(
            query=q,
            mode=mode,
            topic=topic,
            page=page,
            page_size=page_size,
        )

    @app.get("/api/document/{doc_id}")
    def document_detail(doc_id: str) -> Dict[str, Any]:
        doc = engine.get_document(doc_id)
        if doc is None:
            raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
        return doc

    return app


app = _create_fastapi_app()
print("FASTAPI APP:", app)


class _StdlibHandler(BaseHTTPRequestHandler):
    """Zero-dependency HTTP handler mirroring the FastAPI routes."""

    server_version = "EduFindHTTP/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        mime_type, _ = mimetypes.guess_type(str(file_path))
        content_type = mime_type or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = f"{content_type}; charset=utf-8"
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/":
            self._send_file(TEMPLATES_DIR / "index.html")
            return

        if path.startswith("/static/"):
            rel = path[len("/static/") :]
            safe_path = (STATIC_DIR / rel).resolve()
            if STATIC_DIR.resolve() not in safe_path.parents and safe_path != STATIC_DIR.resolve():
                self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
                return
            self._send_file(safe_path)
            return

        if path == "/api/health":
            self._send_json({"status": "ok", "documents": len(engine.documents)})
            return

        if path == "/api/stats":
            self._send_json(engine.get_stats())
            return

        if path == "/api/search":
            q = params.get("q", [""])[0]
            mode = params.get("mode", ["hybrid"])[0]
            topic = params.get("topic", [""])[0]
            try:
                page = max(1, int(params.get("page", ["1"])[0]))
            except ValueError:
                page = 1
            try:
                page_size = max(1, min(50, int(params.get("page_size", ["10"])[0])))
            except ValueError:
                page_size = 10

            result = engine.search(
                query=q,
                mode=mode,
                topic=topic,
                page=page,
                page_size=page_size,
            )
            self._send_json(result)
            return

        if path.startswith("/api/document/"):
            doc_id = unquote(path[len("/api/document/") :]).strip()
            doc = engine.get_document(doc_id)
            if doc is None:
                self._send_json(
                    {"detail": "Dokumen tidak ditemukan."},
                    status=HTTPStatus.NOT_FOUND,
                )
                return
            self._send_json(doc)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the EduFind web server."""
    if app is not None:
        try:
            import uvicorn

            print(f"EduFind UI (FastAPI) berjalan di http://{host}:{port}")
            uvicorn.run(app, host=host, port=port, log_level="info")
            return
        except ImportError:
            pass

    server = ThreadingHTTPServer((host, port), _StdlibHandler)
    print(f"EduFind UI berjalan di http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    host = os.environ.get("EDUFIND_HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", os.environ.get("EDUFIND_PORT", "8000")))
    run_server(host=host, port=port)
