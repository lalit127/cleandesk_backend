"""
routers/users.py
----------------
Endpoints related to users.

  GET /users  — Returns all seeded users so the Flutter login screen can
                display a user picker. No authentication required.
"""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=List[UserResponse])
def list_users(db: Session = Depends(get_db)):
    """
    Return all users in the database.

    The Flutter login screen fetches this list and displays it as a
    selectable user picker. No password or authentication is needed —
    this is a seed-based demo flow.
    """
    users = db.query(User).order_by(User.name).all()
    return users
