# Attendance API — Backend (FastAPI + SQLite)

Python FastAPI REST API for the Mini Attendance & GPS Check-In module.

---

## Prerequisites

- Python 3.10+
- pip

---

## Setup & Run

```bash
# 1. Enter backend directory
cd backend

# 2. Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy env file and adjust if needed
cp .env.example .env

# 5. Seed the database with demo users
python seed.py

# 6. Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API is now live at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

## Changing the geofence for local testing

Edit `.env`:

```env
# Set a large radius so check-in works from anywhere
GEOFENCE_RADIUS_METRES=10000

# Or change the office coordinates entirely
OFFICE_LAT=23.0225
OFFICE_LNG=72.5714
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/users` | List all seeded users |
| POST | `/attendance/checkin` | Check in with GPS |
| POST | `/attendance/checkout` | Check out with GPS |
| GET | `/attendance/today/{userId}` | Today's record for a user |
| GET | `/attendance/history/{userId}` | Paginated history |
| GET | `/attendance/team?manager_id=` | Team attendance (manager only) |

---

## Folder structure

```
backend/
├── app/
│   ├── main.py         ← FastAPI app, CORS, router registration
│   ├── config.py       ← Settings from environment variables
│   ├── database.py     ← SQLAlchemy engine + session
│   ├── models.py       ← ORM models (User, Attendance)
│   ├── schemas.py      ← Pydantic request/response models
│   ├── utils.py        ← Haversine formula + geofence validation
│   └── routers/
│       ├── users.py       ← GET /users
│       └── attendance.py  ← All /attendance/* endpoints
├── seed.py             ← Database seeder
├── requirements.txt
└── .env.example
```

---

## Testing Attendance (Reset Records)

If you want to re-test check-in and check-out, you need to delete today's attendance records from the database first (since only **one record per user per day** is allowed).

### View today's records

```powershell
.\venv\Scripts\python.exe -c "
import sqlite3
from datetime import date

conn = sqlite3.connect('attendance.db')
cursor = conn.cursor()
today = date.today().isoformat()
print(f'Today: {today}')
cursor.execute('SELECT id, user_id, checkin_time, checkout_time, status FROM attendance WHERE date = ?', (today,))
rows = cursor.fetchall()
for row in rows:
    print(row)
conn.close()
"
```

### Delete today's records (reset for re-testing)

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

After running the delete command, you can check-in and check-out again from the app.

---
