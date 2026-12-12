# Employee Leave Management System

A two-app Flask implementation for the graded employee leave management assignment. The API owns authentication, authorization, database operations, caching, and business rules. The browser client stores no API token in JavaScript and uses server-side Flask sessions plus jQuery AJAX.

## Project Structure

- `api_app/` - REST API, SQLAlchemy models, authentication, caching, and API tests
- `client_app/` - separate Flask UI, server-side sessions, CSRF protection, AJAX, and client tests
- `pytest.ini` - root pytest configuration
- `venv/` - local virtual environment, excluded from source control

## Prerequisites

- Python 3.10+
- The supplied virtual environment at `venv/`

Install dependencies:

```bash
venv/bin/python -m pip install -r requirements.txt
```

## Environment Variables

Set production/development secrets through environment variables:

- `API_SECRET_KEY` - Flask API secret
- `JWT_SECRET_KEY` - JWT signing key; use at least 32 bytes
- `CLIENT_SECRET_KEY` - Flask client session secret
- `DATABASE_URL` - SQLAlchemy database URL; defaults to SQLite
- `API_BASE_URL` - client-to-API URL; defaults to `http://127.0.0.1:5001`
- `COOKIE_SECURE=1` - enables the Secure cookie flag for HTTPS deployments
- `LOG_DIR` - optional directory for `api.log` and `client.log`

Example development secrets must be replaced in real deployments:

```bash
export API_SECRET_KEY='replace-with-a-random-secret'
export JWT_SECRET_KEY='replace-with-a-random-jwt-secret'
export CLIENT_SECRET_KEY='replace-with-another-random-secret'
```

For local HTTP execution, Secure cookies are disabled by default. HTTPS is required for deployed use.

## Database and Seed Accounts

The API creates the SQLite database and exactly two business tables automatically at startup:

- `employee`
- `leave_request`

Development seed accounts:

- Admin: `admin@example.com` / `Admin123!`
- Employee: `employee@example.com` / `Employee123!`

These are predictable classroom credentials, not real credentials. Do not reuse them or commit real credentials.

## Running the Applications

Start the API in terminal 1:

```bash
cd '/home/labuser/Gokul Ganesh D_Assignment 5'
venv/bin/python api_app/run.py
```

Start the client in terminal 2:

```bash
cd '/home/labuser/Gokul Ganesh D_Assignment 5'
venv/bin/python client_app/run.py
```

Open `http://127.0.0.1:5000`.

## API Endpoints

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/api/auth/login` | Verify credentials and issue JWT | Public |
| GET | `/api/auth/me` | Return current user | Authenticated |
| GET | `/api/leaves` | List scoped leave requests | Admin/Employee |
| POST | `/api/leaves` | Create a leave request | Employee |
| GET | `/api/leaves/<id>` | Retrieve a leave request | Admin/Owner |
| PUT/PATCH | `/api/leaves/<id>` | Update permitted fields while Pending | Owner |
| DELETE | `/api/leaves/<id>` | Cancel while Pending | Owner |
| PATCH | `/api/leaves/<id>/decision` | Approve or reject while Pending | Admin |

API authentication uses `Authorization: Bearer <token>`.

## Caching and Invalidation

The API uses Flask-Caching `SimpleCache` with a 60-second TTL. Leave-list cache keys include the user role and user ID, with optional status/employee filters. Employee keys cannot reuse administrator or another employee's private data. Cache entries are cleared after create, update, delete, approval, or rejection.

To demonstrate:

1. Request `GET /api/leaves` twice as Admin; the second response should contain `"cache_hit": true`.
2. Create or decide a leave request.
3. Request the list again; it should contain `"cache_hit": false` and fresh data.

## Security and Logging

- Werkzeug password hashing
- JWT authentication and expiration
- Server-side API role and ownership authorization
- Client-side signed Flask sessions
- HttpOnly and SameSite cookies; Secure cookie support for HTTPS
- CSRF token validation for state-changing client AJAX routes
- Parameterized SQLAlchemy queries
- Structured application logs without passwords, password hashes, tokens, or secrets

Set `LOG_DIR` to write rotated API and client logs to `api.log` and `client.log`. API startup and authentication, authorization, business activity, and errors are logged at INFO/WARNING/ERROR levels. Logs rotate daily and retain 14 versions in the configured directory; without `LOG_DIR`, logs use the application console.

## Running Tests

Run the complete suite:

```bash
cd '/home/labuser/Gokul Ganesh D_Assignment 5'
venv/bin/python -m pytest -q
```

Run one area:

```bash
venv/bin/python -m pytest -v api_app/tests/test_permissions.py
venv/bin/python -m pytest -v client_app/tests/test_client_routes.py
```

The suite uses isolated in-memory SQLite test databases and currently includes 22 meaningful tests covering authentication, CRUD, validation, ownership, role decisions, caching, logout/session behavior, and protected client routes.

## Submission Evidence

- `Screenshots/employee-dashboard.png` - Employee dashboard with a Pending request and Edit/Cancel actions.
- `Screenshots/admin-dashboard-before-decision.png` - Admin dashboard showing Pending and Approved requests with decision controls.
- `Screenshots/admin-dashboard-after-decision.png` - Admin dashboard after approving a request.
- `Screenshots/api-page.png` - API application running and exposing its login endpoint.
- `Screenshots/cache-evidence.txt` - Live cache invalidation after a mutation, followed by a cache hit.
- `Screenshots/application-logs-evidence.txt` - API and client startup, authentication, and logout log excerpts.
- `logs/api.log` - API startup, authentication, authorization, business, and decision events.
- `logs/client.log` - Client login, logout, and API proxy events.
