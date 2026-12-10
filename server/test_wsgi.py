import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server
import wsgi


class WSGIAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="social-wsgi-test-")
        root = Path(self.temp.name)
        server.DATA_DIR = root
        server.UPLOAD_DIR = root / "uploads"
        server.DB_PATH = root / "social.sqlite3"
        wsgi._initialized = False
        self.response = {}

    def tearDown(self):
        self.temp.cleanup()

    def call(self, path, method="GET", data=b"", content_type=None, token=None):
        environ = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "QUERY_STRING": "",
            "REMOTE_ADDR": "127.0.0.1",
            "wsgi.input": io.BytesIO(data),
            "CONTENT_LENGTH": str(len(data)),
        }
        if content_type:
            environ["CONTENT_TYPE"] = content_type
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token

        def start_response(status, headers):
            self.response["status"] = status
            self.response["headers"] = dict(headers)

        result = wsgi.application(environ, start_response)
        return self.response["status"], b"".join(result)

    def test_wsgi_is_disabled_without_explicit_opt_in(self):
        with patch.dict(os.environ, {}, clear=True):
            status, body = self.call("/posts")
        self.assertEqual(status, "503 Service Unavailable")
        self.assertIn(b"operator opt-in required", body)

    def test_explicit_opt_in_registers_and_serves_feed(self):
        with patch.dict(os.environ, {"SOCIAL_SERVER_WSGI_ENABLE": "yes-i-understand"}):
            payload = json.dumps({"username": "WSGIUser", "password": "long-test-passphrase"}).encode()
            status, body = self.call("/auth/register", "POST", payload, "application/json")
            self.assertEqual(status, "201 Created")
            self.assertIn("token", json.loads(body))
            status, body = self.call("/posts")
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(body), [])
        self.assertEqual(self.response["headers"].get("Cache-Control"), "no-store")


if __name__ == "__main__":
    unittest.main(verbosity=2)
