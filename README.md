# Halyk Pro Backend

FastAPI backend for the Halyk Pro MVP. It replaces the frontend's direct Supabase
usage with a versioned REST + WebSocket API. The full integration contract for the
frontend lives in **[`BACKEND.md`](./BACKEND.md)**.

## Architecture

Layered by responsibility (`app/`):

```
core/        config, database engine/session, JWT security
models/      SQLAlchemy ORM (deal, message, review, payment, upload, catalog)
schemas/     Pydantic request/response models
services/    business logic — deals (state machine), messages, payments,
             reviews, uploads, catalog, ai/ (consult + match)
realtime/    in-process WebSocket connection manager + event publishing
api/         FastAPI routers (auth, deals, catalog, ai, uploads, ws, system)
seed.py      reference data (categories / problems / experts)
main.py      application factory (CORS, static /files, exception handler)
```

Routers call services; services own the rules and persistence; the ORM is never
touched from routers directly. Every deal/message mutation publishes the full row
over WebSocket after commit (see `realtime/`).

## Run

```bash
python -m pip install -e ".[dev]"        # add ".[dev,ai]" for the OpenAI client
python -m uvicorn app.main:app --reload
```

- API health: http://127.0.0.1:8000/api/v1/health
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

## Auth (Bearer JWT, full registration)

Register once (sets a password), then log in to obtain a token and send it as
`Authorization: Bearer <token>`:

```bash
# 1. register (also returns a token so you're logged in immediately)
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"client-demo","password":"s3cret"}'
# -> 201 {"access_token":"<jwt>","token_type":"bearer"}

# 2. later logins verify the stored password
curl -X POST http://127.0.0.1:8000/api/v1/auth/token -d "username=client-demo&password=s3cret"
# -> {"access_token":"<jwt>","token_type":"bearer"}
```

`username` is the user id / JWT subject. The password is hashed (PBKDF2-SHA256) and
**verified on every login** — there is no passwordless access, and unknown users or
wrong passwords get `401`. In Swagger, click **Authorize** and enter a registered
`user_id` + password.

- Seeded **demo experts** (already verified): `exp-1` … `exp-6`, password `expert123`
  (e.g. `exp-5` is a lawyer). Real experts register their own password.
- Seeded **admin** (manual expert verification): `admin@halyk.kz` / `pass123123`.

> These seed credentials are MVP placeholders committed to the repo — change them
> (and `JWT_SECRET`) before any non-local deployment.

Roles: every user is a `client` by default; applying via `POST /users/me/become-expert`
creates a **pending** expert profile (with documents) that an admin approves at
`POST /admin/experts/{id}/approve` before the user can claim/offer deals.
Set `AUTH_REQUIRED=false` to open all endpoints.

## Configuration

See [`.env.example`](./.env.example). Key variables: `DATABASE_URL`, `CORS_ORIGINS`,
`AUTH_REQUIRED`, `JWT_SECRET`, `OPENAI_API_KEY` (optional — deterministic fallback
when unset), `DEFAULT_COMMISSION_PCT`, `UPLOADS_DIR`.

## Reference data

`app/seed.py` holds the categories / problems / experts. The placeholder values are
realistic but **not** the production dataset — replace the `CATEGORIES`, `PROBLEMS`
and `EXPERTS` lists with the objects from the frontend's `lib/mock-data.ts` (field
names match 1:1). Seeding runs once on startup if the catalog is empty.

## Quality gate

```bash
python -m pytest          # 39 tests: auth/registration, lifecycle, atomic claim, AI, realtime, uploads
python -m ruff check .
python -m mypy app tests
```
