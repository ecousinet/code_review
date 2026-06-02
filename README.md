# Dummy KYC Training Application

Small offline KYC web application used as a clean base repository for secure code-review training. It provides JWT authentication, protected identity-document upload and retrieval, deterministic mock OCR, deterministic mock open banking, and server-side scoring.

## Architecture

- `backend/`: Django 5, Django REST Framework, Simple JWT, SQLite.
- `backend/core/file_validation.py`: centralized upload validation for MIME allowlisting, size limits, and magic bytes.
- `backend/core/permissions.py`: centralized ownership filtering and reusable object permission.
- `backend/core/verification.py`: single KYC verification policy.
- `backend/core/scoring.py`: single server-side banking scoring policy.
- `backend/services/audit.py`: centralized structured compliance audit trail.
- `backend/services/`: deterministic in-process mocks. No network calls are made.
- `frontend/`: Vue 3, Vite, Vue Router, Pinia, and axios.

Uploaded files live under `backend/media/`, outside the static-file directory. They are only returned through the authenticated document file endpoint.

## Backend Setup

Requires Python 3.11 or newer.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Run backend tests with:

```bash
cd backend
source .venv/bin/activate
python manage.py test
```

## Frontend Setup

Requires Node.js and npm.

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend calls `http://localhost:8000/api` by default. Override this with `VITE_API_URL` if needed.

## Demo Logins

The `python manage.py seed` command recreates these accounts and prints their credentials:

| Email | Password | State |
| --- | --- | --- |
| `verified@example.com` | `DemoPass123!` | Verified KYC, high score |
| `pending@example.com` | `DemoPass123!` | Pending KYC, no bank connection |
| `rejected@example.com` | `DemoPass123!` | Rejected KYC, low score |

## Main API Endpoints

All endpoints require `Authorization: Bearer <access-token>` except registration, login, and refresh.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Register with email and password |
| `POST` | `/api/auth/login` | Obtain JWT access and refresh tokens |
| `POST` | `/api/auth/refresh` | Refresh the access token |
| `GET` | `/api/me` | Current user and KYC state |
| `POST`, `GET` | `/api/kyc/documents` | Upload or list owned documents |
| `GET` | `/api/kyc/documents/{id}` | Retrieve owned document metadata |
| `GET` | `/api/kyc/documents/{id}/file` | Download an owned document |
| `GET` | `/api/kyc/application` | Current KYC decision |
| `GET` | `/api/audit/events` | List recent audit events (staff only) |
| `POST` | `/api/banking/connect` | Import mock transactions and score |
| `GET` | `/api/banking/transactions` | List owned imported transactions |
| `GET` | `/api/banking/score` | Retrieve latest owned score |
