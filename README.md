# Member resource prefill API

A FastAPI service that returns a private, one sentence resource draft. It writes only a hashed input audit record and does not create a published resource.

## Run

Requires Python 3.11+, PostgreSQL 16, and (for multi-worker deployments) Redis.

```sh
python -m pip install -r requirements.txt
export DATABASE_URL="$YOUR_DATABASE_URL"
alembic upgrade head
uvicorn app.main:app
```

The local default database URL targets `clawhunt_2162_test`. `PREFILL_MODEL_NAME` sets the gateway model label. Set `REDIS_URL` to enable atomic shared daily and minute counters; without it, the development/test process uses an in-memory limiter that resets on process restart and is not suitable for multiple workers. Do not put credentials in source control.

Authentication is an integration stub using `X-Mini-User-Id` (UUID) and `X-Mini-User-Role: member`. Replace `authenticated_member` with the platform's verified member-session dependency. The local `msg_sec_check` function simulates the content check; connect it to the approved platform API. `ModelGateway` simulates the unified platform model gateway; replace its `prefill` method with the platform client, read its model label and credentials from environment configuration, and enforce the 8 second deadline in the client. No external model service is called by this stub.

## Tests

Create an isolated PostgreSQL 16 test database, set `DATABASE_URL` to it, then run:

```sh
alembic upgrade head
python -m pytest
```

Tests use PostgreSQL, exercise the real HTTP route, and clear only rows from `prefill_logs` in that isolated database. They cover successful prefill, contact and content rejection, gateway timeout and error degradation, minute and daily limits, member isolation and role checks, hash-only audit data, and absence of a resource write path.

Delivery verification run (2026-12-04): `alembic upgrade head` exited successfully against the isolated PostgreSQL test database, followed by `python -m pytest -v` with `DATABASE_URL` set to that database. Result: **9 passed, 1 warning** on Python 3.14.3 and pytest 8.4.2. The warning is Starlette's deprecation notice about using `httpx` with `starlette.testclient`.

## Data handling and boundaries

The request text is validated at 10–200 characters, checked for contact data and simulated content risk, and sent to the stub gateway. `prefill_logs` stores the SHA-256 digest, member UUID, model label, elapsed milliseconds, token count, degraded flag, and nullable `adopted` marker; it never stores the input text. The endpoint only returns the draft in its response and writes no resource record. A publishing service can later set `adopted`. It is outside this service's scope. Authentication headers and organization/site identifiers are local integration stubs and must be replaced by trusted platform context before production use.
