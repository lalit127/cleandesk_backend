"""
main.py
-------
FastAPI application entry point.

Responsibilities:
  - Create the FastAPI app with metadata (title, version, docs URL)
  - Create all database tables on startup
  - Register all route groups (users, attendance)
  - Add CORS middleware so Flutter (running on any device) can reach the API
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import users, attendance

# ---------------------------------------------------------------------------
# Create tables
# ---------------------------------------------------------------------------
# In production you would use Alembic migrations instead of create_all().
# For this demo SQLite setup, create_all() is the simplest approach.
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Mini Attendance & GPS Check-In API",
    version="1.0.0",
    description=(
        "REST API for the attendance tracking module. "
        "Supports employee check-in/out with GPS geofence validation "
        "and a manager team-view dashboard."
    ),
)

# ---------------------------------------------------------------------------
# CORS — allow Flutter app running on any origin (Android emulator, real device)
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(users.router)
app.include_router(attendance.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def health_check():
    """Quick health-check endpoint — useful for confirming the server is up."""
    return {"status": "ok", "message": "Attendance API is running."}
