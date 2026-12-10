# Experimental social-feed API

This prototype uses Python's standard library and has basic account authentication, but it is **not ready for public or adult-user-generated-content hosting**. It has no age verification, moderation/reporting, rate limits, abuse prevention, privacy controls, backup policy, or production monitoring. Content is public; credentials and media are not a substitute for professional security review. Do not upload sensitive/private content or expose it to untrusted users.

The built-in HTTP server binds to `127.0.0.1`; non-loopback binding is blocked unless `SOCIAL_SERVER_ALLOW_REMOTE=yes-i-understand` is set. That override does not add TLS and must not be used as a public deployment method. The Android app is not a security boundary.

## Local run

Python 3.10+; no third-party packages:

```sh
cd social_server
python server.py
```

Default address: `http://127.0.0.1:8000`. `SOCIAL_SERVER_PORT` changes the port. `SOCIAL_SERVER_DATA_DIR` selects the directory for SQLite and uploads (default: `social_server/data/`). Keep that directory private and ensure it is backed up only under an intentional privacy/retention policy.

## WSGI compatibility (adapter only; not approval to deploy)

`wsgi.py` adapts the existing request handler for WSGI hosts such as PythonAnywhere or alwaysdata. It does not change the core API or add security controls. It fails closed with HTTP 503 unless the host's WSGI configuration explicitly sets:

```python
os.environ["SOCIAL_SERVER_WSGI_ENABLE"] = "yes-i-understand"
```

Before importing `application`, the host configuration must add this directory to `sys.path`, set `SOCIAL_SERVER_DATA_DIR` to a private, persistent writable directory outside any public/static-file mapping, then import `application` from `wsgi`. Use the host's HTTPS front end; never enable the built-in remote-bind override. WSGI hosting exposes the API publicly once the opt-in is enabled, so do not enable it for public users until the service has had a full security, moderation, age-policy, privacy, and operational review.

Hosting limitations matter: SQLite and uploaded files both live on disk, so the account needs persistent writable storage and backup/retention planning. [PythonAnywhere's free-account documentation](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) lists 512 MiB storage, one web app/worker, and a one-month expiry; this is a poor match for a persistent UGC service. [Alwaysdata's free-plan guidance](https://help.alwaysdata.com/en/docs/admin-billing/profile/suspension/) warns that free accounts are for personal use and can be suspended for resource-heavy apps; its [publisher legal requirements](https://help.alwaysdata.com/en/docs/web-hosting/sites/legal-requirements-on-internet/) place moderation/reporting duties on site publishers. Neither host's reviewed pages establish permission for this adult UGC use; check current terms and get written approval before any deployment.

## API

- `POST /auth/register` and `POST /auth/login` — JSON username/password; username 3–40 letters/numbers/dot/underscore/hyphen, password 10–256 characters; returns a bearer token.
- `POST /auth/logout` — revokes the bearer token.
- `GET /posts` — public feed, newest first.
- `POST /posts` — bearer-authenticated `multipart/form-data` with `caption`, `hashtags`, and `file`; identity comes from the account session.
- `PATCH /posts/{id}` or `POST /posts/{id}/edit` — bearer-authenticated caption/hashtag edit, only by the author.
- `POST /posts/{id}/view` — increments views.
- `GET /media/{generated-name}` — serves uploaded media publicly.

Passwords use salted PBKDF2-HMAC-SHA256 and sessions store token hashes. Uploads are limited to 10 MiB and checked against basic file signatures. These prototype safeguards are not a security audit and do not ensure that user media is safe.

## Tests

```sh
python -m unittest -v
```

Smoke tests cover the API and loopback guard; `test_wsgi.py` checks the adapter's default-off gate and a basic WSGI request. They do not establish public-hosting readiness.
