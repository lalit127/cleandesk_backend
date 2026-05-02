# Attendance API — Backend (FastAPI + SQLite)

A REST API for GPS-based employee attendance check-in and check-out.  
Built with **FastAPI** + **SQLite**. No Docker, no cloud setup required — runs locally in minutes.

---

## Prerequisites

- Python 3.10+
- pip

---

## 1. First-Time Setup

Run these commands **once** when setting up for the first time:

```bash
# Step 1: Go into the backend folder
cd backend

# Step 2: Create a virtual environment
python -m venv venv

# Step 3: Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Step 4: Install all dependencies
pip install -r requirements.txt

# Step 5: Create your environment config file
copy .env.example .env        # Windows
# cp .env.example .env        # Mac/Linux

# Step 6: Seed the database with demo users (employees + managers)
python seed.py

# Step 7: Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

✅ Server is now running at: `http://localhost:8000`  
📖 Interactive API docs: `http://localhost:8000/docs`

---

## 2. Understanding the Geofence

The API validates that the user is physically near the office before allowing check-in/check-out.

### For Testing (default — works out of the box)

Your `.env` file already has:

```env
APP_ENV=development
GEOFENCE_RADIUS_METRES=10000
```

> **In `development` mode, the geofence check is completely skipped.**  
> You can check in from anywhere — your home, a cafe, anywhere. This is intentional for testing.

### For Production (before real deployment)

Update your `.env` with your actual office coordinates and switch the environment:

```env
APP_ENV=production

# Your real office GPS coordinates
OFFICE_LAT=23.0225
OFFICE_LNG=72.5714

# Recommended radius: 100–200 metres for a single office building
GEOFENCE_RADIUS_METRES=200
```

> ⚠️ Only change `APP_ENV=production` when deploying for real use.  
> In production, check-in will fail if the user is more than 200 m from the office.

---

## 3. How to Test Check-In and Check-Out

### Step 1 — Get the list of seeded users

Call this endpoint to see all demo users (you need a `user_id` to check in):

```
GET http://localhost:8000/users
```

You'll get a response like:

```json
[
  { "id": "abc-123", "name": "Alice", "role": "employee" },
  { "id": "def-456", "name": "Bob",   "role": "manager"  }
]
```

Copy any `id` — you'll use it in the next steps.

---

### Step 2 — Check In

```
POST http://localhost:8000/attendance/checkin
```

**Request body:**
```json
{
  "user_id": "abc-123",
  "lat": 28.6139,
  "lng": 77.2090
}
```

> In `development` mode, the `lat` and `lng` values don't matter — any coordinates will work.

**Success response (`200 OK`):**
```json
{
  "message": "Check-in successful",
  "checkin_time": "2026-05-02T07:30:00"
}
```

---

### Step 3 — Check Out

```
POST http://localhost:8000/attendance/checkout
```

**Request body:**
```json
{
  "user_id": "abc-123",
  "lat": 28.6139,
  "lng": 77.2090
}
```

**Success response (`200 OK`):**
```json
{
  "message": "Check-out successful",
  "checkout_time": "2026-05-02T17:00:00"
}
```

---

### Step 4 — View Today's Record

```
GET http://localhost:8000/attendance/today/{userId}
```

Example: `GET http://localhost:8000/attendance/today/abc-123`

---

### Step 5 — View History

```
GET http://localhost:8000/attendance/history/{userId}
```

---

### Step 6 — Manager: View Team Attendance

```
GET http://localhost:8000/attendance/team?manager_id=def-456
```

> Only works if the `manager_id` belongs to a user with `role: manager`.

---

## 4. Re-Testing (Reset Today's Records)

The system only allows **one check-in per user per day**.  
If you want to test again, just call the reset API — no terminal or database access needed.

### Reset via API (easiest)

```
DELETE http://localhost:8000/attendance/reset/today
```

**Success response:**
```json
{
  "message": "Deleted 2 attendance record(s) for 2026-05-02. Ready to test again!"
}
```

> ⚠️ This endpoint only works when `APP_ENV=development` (your default setting).  
> It will return **403 Forbidden** in production — so it's safe to leave in the code.

You can also hit it directly in the browser docs:  
👉 `http://localhost:8000/docs` → find **[DEV ONLY] Reset today's attendance records** → click **Try it out**

---

### Reset via terminal (alternative)

```powershell
.\venv\Scripts\python.exe -c "
import sqlite3
from datetime import date

conn = sqlite3.connect('attendance.db')
cursor = conn.cursor()
today = date.today().isoformat()
cursor.execute('DELETE FROM attendance WHERE date = ?', (today,))
deleted = cursor.rowcount
conn.commit()
conn.close()
print(f'Deleted {deleted} record(s) for {today}. You can now test check-in and check-out again!')
"
```

✅ After either reset method, you can check in and check out fresh again.

---


## 5. API Endpoints — Quick Reference

| Method | Endpoint | Who can use | Description |
|--------|----------|-------------|-------------|
| GET | `/users` | Anyone | List all seeded users |
| POST | `/attendance/checkin` | Employee | Check in with GPS |
| POST | `/attendance/checkout` | Employee | Check out with GPS |
| GET | `/attendance/today/{userId}` | Anyone | Today's record for a user |
| GET | `/attendance/history/{userId}` | Anyone | Full attendance history |
| GET | `/attendance/team?manager_id=` | Manager only | View team attendance |
| DELETE | `/attendance/reset/today` | Dev only ⚠️ | Delete today's records for re-testing |

---

## 6. Production Checklist

Before going live, make sure you've done all of these:

- [ ] Set `APP_ENV=production` in `.env`
- [ ] Set `OFFICE_LAT` and `OFFICE_LNG` to your real office coordinates
- [ ] Set `GEOFENCE_RADIUS_METRES=200` (or appropriate for your building)
- [ ] Replace SQLite with PostgreSQL for multi-user production use (`DATABASE_URL`)
- [ ] Add authentication (JWT or API key) — currently the API is open to anyone

---

## 7. Folder Structure

```
backend/
├── app/
│   ├── main.py         ← FastAPI app, CORS, router registration
│   ├── config.py       ← Settings loaded from .env
│   ├── database.py     ← SQLAlchemy engine + session
│   ├── models.py       ← ORM models (User, Attendance)
│   ├── schemas.py      ← Pydantic request/response models
│   ├── utils.py        ← Haversine formula + geofence validation
│   └── routers/
│       ├── users.py       ← GET /users
│       └── attendance.py  ← All /attendance/* endpoints
├── seed.py             ← Creates demo users in the database
├── requirements.txt    ← Python dependencies
└── .env.example        ← Template for your .env file
```
