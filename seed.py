"""
seed.py
-------
Populates the database with the three required demo users.

Run once after setting up the database:

    python seed.py

It is safe to run multiple times — existing users are skipped (matched
by email), so the script will not create duplicates.
"""

import sys
from pathlib import Path

# Allow imports from the app package regardless of where this script is called from
sys.path.insert(0, str(Path(__file__).parent))

from app.database import engine, SessionLocal, Base
from app.models import User, UserRole

# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SEED_USERS = [
    {
        "name": "Rahul Sharma",
        "email": "rahul@demo.com",
        "role": UserRole.employee,
    },
    {
        "name": "Priya Mehta",
        "email": "priya@demo.com",
        "role": UserRole.employee,
    },
    {
        "name": "Amit Verma",
        "email": "amit@demo.com",
        "role": UserRole.manager,
    },
]


def seed():
    # Create tables if they don't exist yet
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    created = 0
    skipped = 0

    try:
        for user_data in SEED_USERS:
            # Check if user already exists (idempotent)
            existing = db.query(User).filter(User.email == user_data["email"]).first()
            if existing:
                print(f"  ⏭  Skipping '{user_data['name']}' — already exists (id={existing.id})")
                skipped += 1
                continue

            user = User(**user_data)
            db.add(user)
            db.flush()  # Get the auto-generated ID before commit
            print(f"  ✅ Created  '{user.name}' ({user.role.value}) → id={user.id}")
            created += 1

        db.commit()
        print(f"\nSeed complete: {created} created, {skipped} skipped.")

    except Exception as exc:
        db.rollback()
        print(f"\n❌ Seed failed: {exc}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    print("Seeding database...\n")
    seed()
