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

## Known limitations / what I'd do with more time

- Switch to PostgreSQL + Alembic migrations for production
- Add JWT authentication instead of the demo user-picker flow
- Add rate limiting on check-in/out endpoints
- Containerise with Docker Compose (API + DB)
- Add proper logging middleware
