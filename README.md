# DropLife Web Application

This repository contains the DropLife platform with a **FastAPI** backend and a **React/Vite** frontend.

## Overview
- **Backend**: Python, FastAPI, SQLAlchemy, SQLite
- **Frontend**: React, Vite, Tailwind CSS
- **SMS**: Twilio integration for emergency notifications

## Running the Project

1. **Backend**
   ```bash
   cd droplife/backend
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   pip install -r requirements.txt
   # run the application on localhost (127.0.0.1) so the frontend can reach it
   # start the application
```bash
# development with autoreload watching only the backend package
uvicorn droplife.backend.main:app \
    --host 127.0.0.1 --port 8000 --reload \
    --reload-dir droplife/backend
```

> **Note:** specifying `127.0.0.1` (instead of `localhost`) avoids potential
> host‑resolution or firewall issues on some Windows setups. The extra
> `--reload-dir` argument limits file‑watching to the backend directory; by
> default uvicorn will watch the entire workspace, which causes reloads when
> unrelated scripts (e.g. `test_blood_group_filtering.py`) are executed. If
> you prefer to run tests against a stable server you can omit `--reload`.

Ensure the address and port match whatever you configure on the
frontend (`VITE_API_BASE` defaults to `http://127.0.0.1:8000`).

   > **Role redirection:** the `/login` endpoint now returns a `redirect_url` along
   > with the JWT. Clients should use this (or the user's `role` field) to send
   > users to their appropriate dashboard after a successful sign-in.

2. **Frontend**
   ```bash
   cd droplife/frontend
   npm install
   npm run dev
   ```

## Environment Variables

### Minimal backend example

For reference, the following `main.py` is a stripped‑down version of the
real server showing the health check, CORS middleware, and login redirect
behaviour. It's enough to verify that the frontend can talk to an API:

```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/login")
def login(credentials: dict):
    # validate credentials here...
    if credentials.get("email") != "test":
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"success": True, "access_token": "fake", "user": {"role": "Donor"}, "redirect_url": "/donor-dashboard"}
```

Having this running at `http://127.0.0.1:8000` allows the frontend to pass
the health check and avoid the "Cannot reach backend" banner.

## Environment Variables

The backend uses the following environment variables (can be stored in a `.env` file):

```env
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=+1234567890   # must be a valid Twilio number
DATABASE_URL=sqlite:///droplife.db  # optional, defaults to SQLite file
JWT_SECRET=your_jwt_secret
```

### Frontend configuration

Create a `.env` file in `droplife/frontend` (Vite picks this up automatically).
Most development setups use the proxy defined in `vite.config.js` so the
frontend talks to `/api`.  If your backend is running elsewhere, set:

```env
VITE_API_BASE=https://my-backend.example.com      # full URL, no trailing slash
VITE_WS_BASE=wss://my-backend.example.com         # optional websocket base
```

In development the app will default to `http://localhost:8000` if
`VITE_API_BASE` is not provided, which helps avoid a missing proxy
causing silent network failures.

- **SMS CONFIGURATION**: If any of the `TWILIO_*` values are missing or Twilio is not installed, the SMS service enters _mock mode_.  In mock mode, SMS sending returns success (`SMS_MOCK_SUCCESS`) and logs the message to the console. This is convenient for local development without incurring SMS charges.

## Emergency Request Flow & SMS
1. Hospital admin creates an emergency blood request via `/admin/create-request` (the legacy `/emergency-request` endpoint is still supported).
   - The form now includes a numeric `priority` field; if omitted the server computes a score based on emergency level and units.
2. If the blood group is a rare type (`O-`, `AB-`, `B-`, `A-`), all donors with that group are automatically marked available.
3. Backend queries available donors with **exact blood group match**, sorts them by proximity (location string) and sends WebSocket + in‑app notifications.
4. The response payload includes `matched_count` and, for admin callers, a `matched_donors` list.
5. A background task also attempts to send an SMS to each matching donor using the Twilio service.
6. SMS delivery attempts are logged in the `sms_logs` table with status `SENT` or `FAILED`.
7. Donors see a red banner on their dashboard showing urgent requests.

## Centre Admin Dashboard
Blood donation centres can now manage their inventory and fulfil hospital requests.

### Relevant API endpoints
- `GET /centre/blood-stock` – list current stock items
- `POST /centre/donate-blood` – add units (accepts `blood_group`, `units`, optional `expiry_date` and `location`)
- `POST /centre/accept-request` – accept a pending request from a hospital (body: `{ request_id: <id> }`)
- `GET /centre/requests` – view all hospital requests
- `GET /centre/redistribution-suggestions` – returns units expiring within 7 days for redistribution

> **Access control**: all centre routes require a valid `CentreAdmin` token; hospital
> endpoints require `HospitalAdmin`; donor routes require `Donor`. Attempts to hit
> the wrong endpoint will return 403. Frontend RoleGuard components also redirect
> to the appropriate dashboard.

Hospitals can interact with these too:
- `POST /hospital/request-centre` – hospital creates a request for stock
- `GET /hospital/centre-requests` – hospital views its own centre requests

### Stock prediction
Items include `expiry_date` and `location` fields. The redistribution endpoint helps identify soon-to-expire units so centres can transfer them to nearby hospitals/centres before they go bad.

Logs for transfers and suggestions may be added later.

## Database Migration
The backend auto-creates tables using `Base.metadata.create_all(bind=engine)`. New columns/tables are added automatically (e.g. `sms_logs`).

## Testing
You can manually test the SMS flow by creating a donor user with a phone number and then creating an emergency blood request for that blood group. Observe the `sms_logs` table for entries.

A small Python script at the repository root (`test_blood_group_filtering.py`) exercises the blood
request/donor matching logic automatically. Before running it, make sure the backend
requirements are installed and include the `requests` library:

```bash
cd droplife/backend
pip install -r requirements.txt
# (requests is now included in the requirements file)

cd ../..
python test_blood_group_filtering.py
```

The script will create a hospital user and two donors (O+ and A+), post an emergency
request and verify that only the O+ donor is matched. If the database already contains
multiple O+ donors the match count may be higher; the important part is that A+ donors
are **not** matched. The script prints status messages and exits with a non‑zero code on failure.

---

Feel free to extend or modify the platform as needed.