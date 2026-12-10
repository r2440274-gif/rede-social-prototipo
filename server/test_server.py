import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import server


class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="social-api-test-")
        root = Path(cls.temp.name)
        server.DATA_DIR = root
        server.UPLOAD_DIR = root / "uploads"
        server.DB_PATH = root / "social.sqlite3"
        cls.httpd = server.make_server("127.0.0.1", 0)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=3)
        cls.temp.cleanup()

    def request(self, path, method="GET", data=None, content_type=None, token=None):
        headers = {}
        if content_type:
            headers["Content-Type"] = content_type
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(self.base + path, data=data, headers=headers, method=method)
        with urlopen(req, timeout=3) as response:
            return response.status, response.headers, response.read()

    def register(self, username="test-user", password="test-only-passphrase-123"):
        _, _, body = self.request("/auth/register", "POST", json.dumps({"username": username, "password": password}).encode(), "application/json")
        return json.loads(body)

    def upload(self, token, filename="test.png", payload=b"\x89PNG\r\n\x1a\nprototype image bytes", caption="hello"):
        boundary = "test-boundary-123"
        fields = {"caption": caption, "hashtags": "#demo, testing"}
        parts = []
        for key, value in fields.items():
            parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n').encode())
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: image/png\r\n\r\n').encode() + payload + b"\r\n")
        body = b"".join(parts) + f"--{boundary}--\r\n".encode()
        return self.request("/posts", "POST", body, f"multipart/form-data; boundary={boundary}", token)

    def test_create_list_media_patch_and_view(self):
        account = self.register()
        token = account["token"]
        status, _, body = self.upload(token)
        self.assertEqual(status, 201)
        post = json.loads(body)
        self.assertEqual(post["username"], "test-user")
        self.assertEqual(post["hashtags"], ["demo", "testing"])
        self.assertEqual(post["media_type"], "image/png")
        status, _, media = self.request(post["media_url"])
        self.assertEqual(status, 200)
        self.assertTrue(media.startswith(b"\x89PNG"))
        status, _, body = self.request(f"/posts/{post['id']}", "PATCH", json.dumps({"caption": "updated", "hashtags": ["one", "two"]}).encode(), "application/json", token)
        updated = json.loads(body)
        self.assertEqual(updated["caption"], "updated")
        self.assertEqual(updated["hashtags"], ["one", "two"])
        status, _, body = self.request(f"/posts/{post['id']}/view", "POST", b"")
        self.assertEqual(json.loads(body)["views"], 1)
        status, _, body = self.request("/posts")
        entries = json.loads(body)
        self.assertEqual(status, 200)
        own = next(item for item in entries if item["id"] == post["id"])
        self.assertEqual(own["views"], 1)
        self.assertEqual(own["caption"], "updated")

    def test_bad_media_and_missing_post(self):
        token = self.register("MediaUser")["token"]
        with self.assertRaises(HTTPError) as caught:
            self.upload(token, "not-allowed.txt", b"plain text")
        self.assertEqual(caught.exception.code, 415)
        with self.assertRaises(HTTPError) as caught:
            self.request("/posts/99999/view", "POST", b"")
        self.assertEqual(caught.exception.code, 404)
        with self.assertRaises(HTTPError) as caught:
            self.request("/media/../../social.sqlite3")
        self.assertEqual(caught.exception.code, 404)

    def test_request_size_limit(self):
        token = self.register("LargeUser")["token"]
        with self.assertRaises(HTTPError) as caught:
            self.upload(token, "large.png", b"x" * (10 * 1024 * 1024 + 1))
        self.assertEqual(caught.exception.code, 413)

    def test_auth_and_only_author_can_edit(self):
        with self.assertRaises(HTTPError) as caught:
            self.upload("", "test.png")
        self.assertEqual(caught.exception.code, 401)
        alice = self.register("Alice")
        with self.assertRaises(HTTPError) as caught:
            self.request("/auth/register", "POST", json.dumps({"username":"alice", "password":"another-password"}).encode(), "application/json")
        self.assertEqual(caught.exception.code, 409)
        with self.assertRaises(HTTPError) as caught:
            self.request("/auth/login", "POST", json.dumps({"username":"Alice", "password":"wrong-password"}).encode(), "application/json")
        self.assertEqual(caught.exception.code, 401)
        other = self.register("Bob")
        post = json.loads(self.upload(alice["token"])[2])
        with self.assertRaises(HTTPError) as caught:
            self.request(f"/posts/{post['id']}", "PATCH", json.dumps({"caption":"takeover"}).encode(), "application/json", other["token"])
        self.assertEqual(caught.exception.code, 403)
        _, _, body = self.request("/posts/" + str(post["id"]), "PATCH", json.dumps({"caption":"mine"}).encode(), "application/json", alice["token"])
        self.assertEqual(json.loads(body)["caption"], "mine")

    def test_login_and_logout_revoke_session(self):
        self.register("SessionUser", "my-long-passphrase")
        _, _, logged_in = self.request("/auth/login", "POST", json.dumps({"username":"SessionUser", "password":"my-long-passphrase"}).encode(), "application/json")
        token = json.loads(logged_in)["token"]
        status, _, _ = self.request("/auth/logout", "POST", b"", token=token)
        self.assertEqual(status, 200)
        with self.assertRaises(HTTPError) as caught:
            self.request("/posts", "POST", b"--b--", "multipart/form-data; boundary=b", token)
        self.assertEqual(caught.exception.code, 401)

    def test_password_minimum(self):
        with self.assertRaises(HTTPError) as caught:
            self.request("/auth/register", "POST", json.dumps({"username":"ShortPass", "password":"123"}).encode(), "application/json")
        self.assertEqual(caught.exception.code, 400)

    def test_remote_bind_is_blocked_by_default(self):
        with self.assertRaises(RuntimeError):
            server.make_server("0.0.0.0", 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
