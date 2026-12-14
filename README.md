# Supabase Auth API

A FastAPI service with sign up, log in, log out and protected routes. [Supabase Auth](https://supabase.com/docs/guides/auth) is the identity provider: it stores and hashes passwords and issues the JWT access tokens. This API never stores a password and never hashes anything itself. It sends credentials to Supabase and verifies the tokens Supabase hands back.

Built for the FlyRank Backend Track, Week 4 (Auth: Login & Protect), in the Python lane.

![Swagger UI with a padlock on every protected route](docs/swagger-ui.png)

## How it works

```
 Client ──(1) email + password──▶ this API ──▶ Supabase Auth
        ◀─(2) access_token (JWT)──         ◀──
 Client ──(3) Authorization: Bearer <token>──▶ this API
                                     (4) guard asks Supabase: is this token real?
        ◀─(5) 200 with the data, or 401──────
```

Every protected route uses one shared guard, the `require_user` dependency in [`app/auth_guard.py`](app/auth_guard.py). The route body only runs after the guard has pulled the token out of the `Authorization` header and Supabase has confirmed it.

## API reference

| Method | Path | Auth needed | Success | Errors |
|---|---|---|---|---|
| `POST` | `/auth/signup` | No | `201` with the user object | `400` missing email or password, or rejected by Supabase (e.g. already registered) |
| `POST` | `/auth/login` | No | `200` with `access_token` and `refresh_token` | `400` missing input · `401` `{"error": "Invalid login credentials"}` · `429` after 5 failed attempts |
| `POST` | `/auth/refresh` | No (sends a refresh token) | `200` with a new `access_token` | `400` no refresh token · `401` invalid, used or revoked refresh token |
| `POST` | `/auth/logout` | **Bearer token** | `204` no content | `401` missing or invalid token |
| `GET` | `/public/info` | No | `200` `{"message": "Welcome stranger! This info is public."}` | – |
| `GET` | `/protected/profile` | **Bearer token** | `200` with `id`, `email`, `created_at` | `401` `{"error": "Access token required"}` or `{"error": "Invalid or expired token"}` |
| `GET` | `/protected/dashboard` | **Bearer token** | `200` welcome message | `401` (same guard, no new auth code) |
| `GET` | `/protected/admin` | **Bearer token + admin role** | `200` admin greeting | `401` not logged in · `403` `{"error": "Admins only"}` |

Every error is JSON in the same shape: `{"error": "message"}`. If Supabase itself can't be reached, the API answers `503` instead of blaming the user.

## Setup (under 5 minutes)

**1. Create a Supabase project.** Sign up at [supabase.com](https://supabase.com), create a project, then open **Project Settings → API** and copy the **Project URL** and the **anon** key. Do not use the `service_role` key, because it bypasses all security.

**2. Turn off email confirmation for practice.** Open **Authentication → Sign In / Providers → Email** and switch off **Confirm email**, so a new account can log in straight away. In production you would leave it on.

**3. Clone and configure.**

```bash
git clone https://github.com/tousif9/supabase-auth-api.git
cd supabase-auth-api
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
```

Open `.env` and paste your own values:

```
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your-anon-key
PORT=8000
```

**4. Install and run.**

```bash
pip install -r requirements.txt
python main.py
```

The log shows `Server running and connected to Supabase`. The API is at http://localhost:8000 and Swagger UI at http://localhost:8000/docs.

## Try it with curl

On Windows PowerShell, type `curl.exe` instead of `curl`.

```bash
# Sign up -> 201
curl -i -X POST http://localhost:8000/auth/signup -H "Content-Type: application/json" -d '{"email":"test@example.com","password":"password123"}'

# Sign up with no password -> 400
curl -i -X POST http://localhost:8000/auth/signup -H "Content-Type: application/json" -d '{"email":"test@example.com"}'

# Log in -> 200 with "access_token"
curl -i -X POST http://localhost:8000/auth/login -H "Content-Type: application/json" -d '{"email":"test@example.com","password":"password123"}'

# Public route -> 200
curl -i http://localhost:8000/public/info

# Protected route with no token -> 401 "Access token required"
curl -i http://localhost:8000/protected/profile

# Protected route with your token -> 200 and your user details
curl -i http://localhost:8000/protected/profile -H "Authorization: Bearer <PASTE_YOUR_ACCESS_TOKEN_HERE>"

# Change one character of the token -> 401 "Invalid or expired token"

# Log out -> 204
curl -i -X POST http://localhost:8000/auth/logout -H "Authorization: Bearer <PASTE_YOUR_ACCESS_TOKEN_HERE>"
```

## Try it in Swagger UI

1. Open http://localhost:8000/docs.
2. Run **POST /auth/login** with "Try it out" and copy the `access_token` from the response.
3. Click **Authorize** (top right), paste the token without the word `Bearer`, and confirm.
4. Run **GET /protected/profile**. It returns `200` with your details. The padlock icons mark the routes that need a token.

## Project structure

```
main.py                  one command to start: python main.py
app/
  main.py                builds the app, checks the Supabase connection on startup
  config.py              reads SUPABASE_URL, SUPABASE_KEY and PORT from .env
  supabase_client.py     creates Supabase clients and pings Supabase Auth's health check
  auth_guard.py          the guard: extracts the Bearer token and verifies it with Supabase; admin check
  rate_limit.py          counts failed logins per email for the 429 limit
  errors.py              one error shape for every response
  docs.py                Swagger polish: real error examples, no 422
  routes/auth.py         /auth/signup, /auth/login, /auth/refresh, /auth/logout
  routes/public.py       /public/info
  routes/protected.py    /protected/profile, /protected/dashboard, /protected/admin
tests/
  fake_supabase.py       a stand-in for Supabase Auth so the tests need no network
  test_*.py              pytest tests for every route and status code
```

## Decisions worth explaining

- **A new Supabase client for every request.** The Python SDK keeps the last signed-in session inside the client object. On a server, one shared client would end up holding one user's session while it serves everybody else. A fresh client per request has no state to leak.
- **One message for a wrong password and an unknown email.** Login always answers `401 Invalid login credentials`. If the messages differed, anyone could test which emails have accounts.
- **Logout ends this session only.** The server has no stored session, so `/auth/logout` passes the caller's own token to Supabase's logout endpoint with scope `local`. Supabase revokes that session's refresh token. The call needs only the user's token, never the `service_role` key.
- **`400`, not `422`.** FastAPI answers bad input with `422` by default. The brief asks for `400`, so validation errors are converted, and the docs no longer promise a `422`.
- **`401` comes with `WWW-Authenticate: Bearer`.** That is the standard way to tell a client which kind of credential it should send.

## Tests

```bash
python -m pytest -q
```

59 tests cover every route and status code, the Bearer header parsing edge cases (`Bearer` with no token, a token with no `Bearer`, the wrong scheme, extra parts), the guard on every protected route, logout, the extras below, and the Swagger security setup. They run against [`tests/fake_supabase.py`](tests/fake_supabase.py), which returns the SDK's real `User` and `Session` types and raises its real error classes. That way the tests are fast and need no Supabase project. The live checks against a real project are the curl and Swagger steps above.

## Extras

These go beyond the six stages.

**A real 403.** `GET /protected/admin` is open only to users whose `app_metadata.role` is `admin`. A stranger with no token gets `401` ("I don't know you"). A logged-in user who isn't an admin gets `403` ("I know you, and no"). That difference is authentication versus authorization. The role comes from `app_metadata`, which only the project owner can change. It never comes from `user_metadata`, because users can edit that themselves. To make yourself an admin, run this in the Supabase SQL editor, then call the route again:

```sql
update auth.users
set raw_app_meta_data = raw_app_meta_data || '{"role": "admin"}'
where email = 'test@example.com';
```

**Refresh tokens.** `POST /auth/refresh` takes the `refresh_token` from login and returns a new access token without asking for the password again. Access tokens are short-lived (one hour by default), so a stolen one stops working soon. The refresh token covers the gap for the real user, and Supabase lets each refresh token be used only once.

**Brute-force protection.** After 5 failed logins for the same email within 15 minutes, `POST /auth/login` answers `429` with a `Retry-After` header, even if the next password is right. A successful login clears the count. It lives at the login route because that is the only door where an attacker can guess passwords. The counts are kept in memory, so they reset when the server restarts and are per process. A deployment with several servers would keep them in a shared store such as Redis.

**What is inside a JWT.** An access token has three base64 parts: a header, a payload with claims such as `sub` (the user id), `email`, `role`, `exp` (expiry) and `session_id`, and a signature. Anyone can decode the payload (paste a token into [jwt.io](https://jwt.io) to see it), so a JWT must never carry a secret. The signature only stops someone from changing it.

## Secrets

`.env` is in `.gitignore` and has never been committed. Only `.env.example` with placeholder values is in the repository. Check it yourself:

```bash
git log --all --oneline -- .env      # prints nothing
```

## Build history

One commit per stage, as the brief asks:

| Stage | Commit |
|---|---|
| 0 | Setup server and Supabase client |
| 1 | Signup and login routes working |
| 2 | Public route and unverified protected route |
| 3 | Profile route token verification |
| 4 | Auth middleware (FastAPI dependency) and logout endpoint |
| 5 | Swagger UI documentation with bearer auth |
| 6 | Publish to GitHub and write README |
| Extras | Refresh token endpoint, admin-only 403 route, 429 login limit |
