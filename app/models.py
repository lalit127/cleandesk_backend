"""
models.py
---------
SQLAlchemy ORM models that map directly to database tables.

Tables:
  - users       : Seeded employees and managers
  - attendance  : Daily check-in / check-out records
"""

import enum
import uuid
from datetime import datetime, date, timezone

from sqlalchemy import (
    Column, String, Float, Enum, ForeignKey,
    DateTime, Date, UniqueConstraint
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    employee = "employee"
    manager = "manager"


class AttendanceStatus(str, enum.Enum):
    present = "present"       # Checked in, not yet checked out
    checked_out = "checked_out"  # Fully completed the day
    absent = "absent"         # No check-in recorded


# ---------------------------------------------------------------------------
# Users table
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # One user → many attendance records
    attendance_records = relationship("Attendance", back_populates="user")

    def __repr__(self):
        return f"<User id={self.id} name={self.name} role={self.role}>"


# ---------------------------------------------------------------------------
# Attendance table
# ---------------------------------------------------------------------------

class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)

    # One record per user per calendar date
    date = Column(Date, nullable=False)

    # Check-in fields (always present once record exists)
    checkin_time = Column(DateTime, nullable=True)
    checkin_lat = Column(Float, nullable=True)
    checkin_lng = Column(Float, nullable=True)

    # Check-out fields (nullable until checkout happens)
    checkout_time = Column(DateTime, nullable=True)
    checkout_lat = Column(Float, nullable=True)
    checkout_lng = Column(Float, nullable=True)

    status = Column(
        Enum(AttendanceStatus),
        nullable=False,
        default=AttendanceStatus.absent,
    )

    # Enforce: one attendance record per user per day
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_user_date"),
    )

    # Many attendance records → one user
    user = relationship("User", back_populates="attendance_records")

    def __repr__(self):
        return f"<Attendance user={self.user_id} date={self.date} status={self.status}>"
