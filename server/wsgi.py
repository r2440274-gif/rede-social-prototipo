"""Fail-closed WSGI bridge for the experimental social API.

This only adapts the existing HTTP handler to WSGI; it does not make the API
safe for public or adult-content hosting. Requests are disabled unless the
operator explicitly sets SOCIAL_SERVER_WSGI_ENABLE=yes-i-understand.
"""
from __future__ import annotations

import io
import os
import threading
from email.message import Message
from http import HTTPStatus
from typing import Callable, Iterable

import server

_init_lock = threading.Lock()
_initialized = False


class _WSGIHandler(server.Handler):
    """Run the existing routes with small WSGI-backed transport shims."""

    def send_response(self, code: int, message: str | None = None) -> None:
        self._wsgi_status = code

    def send_header(self, keyword: str, value: str) -> None:
        self._wsgi_headers.append((keyword, value))

    def end_headers(self) -> None:
        # The captured headers are emitted by application() after dispatch.
        pass


def _ensure_store() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if not _initialized:
            server.init_store()
            _initialized = True


def application(environ: dict, start_response: Callable) -> Iterable[bytes]:
    """WSGI entry point. Remains unavailable without an explicit opt-in."""
    if os.environ.get("SOCIAL_SERVER_WSGI_ENABLE", "").lower() != "yes-i-understand":
        body = b'{"error":"WSGI hosting is disabled; operator opt-in required"}'
        start_response("503 Service Unavailable", [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ])
        return [body]

    try:
        _ensure_store()
        handler = _WSGIHandler.__new__(_WSGIHandler)
        handler.command = str(environ.get("REQUEST_METHOD", "GET")).upper()
        handler.path = str(environ.get("PATH_INFO", "/"))
        query = str(environ.get("QUERY_STRING", ""))
        if query:
            handler.path += "?" + query
        handler.headers = Message()
        content_type = environ.get("CONTENT_TYPE")
        content_length = environ.get("CONTENT_LENGTH")
        if content_type is not None:
            handler.headers["Content-Type"] = str(content_type)
        if content_length is not None:
            handler.headers["Content-Length"] = str(content_length)
        for key, value in environ.items():
            if key.startswith("HTTP_"):
                name = key[5:].replace("_", "-").title()
                handler.headers[name] = str(value)
        handler.rfile = environ.get("wsgi.input", io.BytesIO())
        handler.wfile = io.BytesIO()
        handler.client_address = (str(environ.get("REMOTE_ADDR", "")), 0)
        handler._wsgi_headers = []
        handler._wsgi_status = 500

        dispatch = {
            "GET": handler.do_GET,
            "POST": handler.do_POST,
            "PATCH": handler.do_PATCH,
            "OPTIONS": handler.do_OPTIONS,
            "PUT": handler.do_PUT,
            "DELETE": handler.do_DELETE,
        }.get(handler.command)
        if dispatch is None:
            handler.send_json(405, {"error": "method not allowed"})
        else:
            dispatch()

        status = handler._wsgi_status
        reason = HTTPStatus(status).phrase if status in HTTPStatus._value2member_map_ else "Unknown"
        start_response(f"{status} {reason}", handler._wsgi_headers)
        return [handler.wfile.getvalue()]
    except Exception:
        # Do not disclose filesystem, database, or request details to clients.
        body = b'{"error":"internal server error"}'
        start_response("500 Internal Server Error", [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ])
        return [body]
