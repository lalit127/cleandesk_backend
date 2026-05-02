"""
schemas.py
----------
Pydantic schemas used for:
  - Request body validation (what the client sends)
  - Response serialisation  (what the API returns)

Keeping these separate from SQLAlchemy models means the API contract
can evolve independently from the database schema.
"""

from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field

from app.models import UserRole, AttendanceStatus


# ---------------------------------------------------------------------------
# User schemas
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    """Returned by GET /users and referenced in attendance responses."""
    id: str
    name: str
    email: str
    role: UserRole

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Check-in / check-out request schemas
# ---------------------------------------------------------------------------

class CheckInRequest(BaseModel):
    """Body sent by Flutter when the employee taps Check In."""
    user_id: str = Field(..., description="UUID of the user checking in")
    lat: float = Field(..., ge=-90, le=90, description="Device GPS latitude")
    lng: float = Field(..., ge=-180, le=180, description="Device GPS longitude")
    timestamp: Optional[datetime] = Field(
        default=None,
        description="Client timestamp — server will use its own time if omitted",
    )


class CheckOutRequest(BaseModel):
    """Body sent by Flutter when the employee taps Check Out."""
    user_id: str = Field(..., description="UUID of the user checking out")
    lat: float = Field(..., ge=-90, le=90, description="Device GPS latitude")
    lng: float = Field(..., ge=-180, le=180, description="Device GPS longitude")
    timestamp: Optional[datetime] = Field(default=None)


# ---------------------------------------------------------------------------
# Attendance response schemas
# ---------------------------------------------------------------------------

class AttendanceResponse(BaseModel):
    """Single attendance record returned by the API."""
    id: str
    user_id: str
    date: date
    checkin_time: Optional[datetime]
    checkin_lat: Optional[float]
    checkin_lng: Optional[float]
    checkout_time: Optional[datetime]
    checkout_lat: Optional[float]
    checkout_lng: Optional[float]
    status: AttendanceStatus

    model_config = {"from_attributes": True}


class AttendanceWithUser(AttendanceResponse):
    """Attendance record enriched with user details — used in manager dashboard."""
    user: UserResponse

    model_config = {"from_attributes": True}


class PaginatedAttendanceResponse(BaseModel):
    """Wrapper for paginated attendance history."""
    total: int
    page: int
    page_size: int
    records: List[AttendanceResponse]


# ---------------------------------------------------------------------------
# Generic API response
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    """Simple success / info message response."""
    message: str
