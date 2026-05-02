"""
routers/attendance.py
---------------------
All attendance-related endpoints:

  POST   /attendance/checkin          — Employee checks in with GPS coordinates
  POST   /attendance/checkout         — Employee checks out with GPS coordinates
  GET    /attendance/today/:userId    — Today's attendance record for one user
  GET    /attendance/history/:userId  — Paginated attendance history for one user
  GET    /attendance/team             — Manager view: all employees' attendance today
  DELETE /attendance/reset/today      — [DEV ONLY] Delete all of today's records for re-testing
"""

from datetime import datetime, date, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import User, Attendance, UserRole, AttendanceStatus
from app.schemas import (
    CheckInRequest,
    CheckOutRequest,
    AttendanceResponse,
    AttendanceWithUser,
    PaginatedAttendanceResponse,
    MessageResponse,
)
from app.utils import validate_within_geofence

router = APIRouter(prefix="/attendance", tags=["Attendance"])


# ---------------------------------------------------------------------------
# Helper: get today's date in UTC
# ---------------------------------------------------------------------------

def today_utc() -> date:
    return datetime.now(timezone.utc).date()


# ---------------------------------------------------------------------------
# Helper: look up a user and raise 404 if not found
# ---------------------------------------------------------------------------

def get_user_or_404(user_id: str, db: Session) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id '{user_id}' not found.",
        )
    return user


# ---------------------------------------------------------------------------
# POST /attendance/checkin
# ---------------------------------------------------------------------------

@router.post("/checkin", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
def check_in(body: CheckInRequest, db: Session = Depends(get_db)):
    """
    Record a check-in for the given user.

    Business rules enforced:
      - User must exist.
      - GPS coordinates must be within the configured office geofence.
      - User cannot check in twice on the same day (HTTP 409).
    """
    # 1. Validate user exists
    user = get_user_or_404(body.user_id, db)

    # 2. Validate GPS coordinates are within the office geofence
    #    Raises HTTP 422 if outside the allowed radius
    validate_within_geofence(body.lat, body.lng)

    today = today_utc()

    # 3. Check if the user already has an attendance record for today
    existing = (
        db.query(Attendance)
        .filter(Attendance.user_id == body.user_id, Attendance.date == today)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already checked in today.",
        )

    # 4. Use client-supplied timestamp if provided, otherwise use server time
    checkin_time = body.timestamp or datetime.now(timezone.utc)

    # 5. Create the attendance record
    record = Attendance(
        user_id=body.user_id,
        date=today,
        checkin_time=checkin_time,
        checkin_lat=body.lat,
        checkin_lng=body.lng,
        status=AttendanceStatus.present,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return record


# ---------------------------------------------------------------------------
# POST /attendance/checkout
# ---------------------------------------------------------------------------

@router.post("/checkout", response_model=AttendanceResponse)
def check_out(body: CheckOutRequest, db: Session = Depends(get_db)):
    """
    Record a check-out for the given user.

    Business rules enforced:
      - User must exist.
      - GPS coordinates must be within the configured office geofence.
      - User must have checked in first today (HTTP 400 if not).
      - Check-out time must be after check-in time.
      - User cannot check out twice (HTTP 409 if already checked out).
    """
    # 1. Validate user exists
    get_user_or_404(body.user_id, db)

    # 2. Validate GPS coordinates
    validate_within_geofence(body.lat, body.lng)

    today = today_utc()

    # 3. Find today's attendance record for this user
    record = (
        db.query(Attendance)
        .filter(Attendance.user_id == body.user_id, Attendance.date == today)
        .first()
    )

    if not record or record.checkin_time is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot check out before checking in.",
        )

    if record.status == AttendanceStatus.checked_out:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already checked out today.",
        )

    # 4. Use client-supplied timestamp if provided, otherwise use server time
    checkout_time = body.timestamp or datetime.now(timezone.utc)

    # 5. Ensure checkout is after checkin
    # DB stores naive datetimes; make checkin_time tz-aware (UTC) before comparing
    checkin_time_aware = (
        record.checkin_time.replace(tzinfo=timezone.utc)
        if record.checkin_time.tzinfo is None
        else record.checkin_time
    )
    if checkout_time <= checkin_time_aware:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Check-out time must be after check-in time.",
        )

    # 6. Update the record
    record.checkout_time = checkout_time
    record.checkout_lat = body.lat
    record.checkout_lng = body.lng
    record.status = AttendanceStatus.checked_out

    db.commit()
    db.refresh(record)

    return record


# ---------------------------------------------------------------------------
# GET /attendance/today/:userId
# ---------------------------------------------------------------------------

@router.get("/today/{user_id}", response_model=AttendanceResponse)
def get_today_attendance(user_id: str, db: Session = Depends(get_db)):
    """
    Return today's attendance record for the given user.

    Returns HTTP 404 if the user hasn't checked in yet today — the Flutter
    app uses this to determine whether to show the Check In or Check Out button.
    """
    get_user_or_404(user_id, db)

    today = today_utc()
    record = (
        db.query(Attendance)
        .filter(Attendance.user_id == user_id, Attendance.date == today)
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No attendance record found for today.",
        )

    return record


# ---------------------------------------------------------------------------
# GET /attendance/history/:userId
# ---------------------------------------------------------------------------

@router.get("/history/{user_id}", response_model=PaginatedAttendanceResponse)
def get_attendance_history(
    user_id: str,
    page: int = Query(default=1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(default=10, ge=1, le=50, description="Records per page"),
    db: Session = Depends(get_db),
):
    """
    Return paginated attendance history for the given user, ordered most-recent first.

    Query params:
      page      — 1-based page index
      page_size — number of records per page (max 50)
    """
    get_user_or_404(user_id, db)

    base_query = (
        db.query(Attendance)
        .filter(Attendance.user_id == user_id)
        .order_by(Attendance.date.desc())
    )

    total = base_query.count()
    offset = (page - 1) * page_size
    records = base_query.offset(offset).limit(page_size).all()

    return PaginatedAttendanceResponse(
        total=total,
        page=page,
        page_size=page_size,
        records=records,
    )


# ---------------------------------------------------------------------------
# GET /attendance/team
# ---------------------------------------------------------------------------

@router.get("/team", response_model=List[AttendanceWithUser])
def get_team_attendance(
    manager_id: str = Query(..., description="ID of the requesting manager"),
    db: Session = Depends(get_db),
):
    """
    Return today's attendance records for all employees (non-managers).

    Only accessible by managers — returns HTTP 403 if the requesting
    user is not a manager. Employees who haven't checked in today are
    not included in the result (they have no record yet).
    """
    # Verify the requesting user is a manager
    manager = get_user_or_404(manager_id, db)
    if manager.role != UserRole.manager:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only managers can access the team attendance dashboard.",
        )

    today = today_utc()

    # Fetch today's attendance for all employees (role = employee only)
    records = (
        db.query(Attendance)
        .join(User, Attendance.user_id == User.id)
        .options(joinedload(Attendance.user))
        .filter(
            Attendance.date == today,
            User.role == UserRole.employee,
        )
        .order_by(User.name)
        .all()
    )

    return records


# ---------------------------------------------------------------------------
# DELETE /attendance/reset/today  — DEV ONLY
# ---------------------------------------------------------------------------

@router.delete(
    "/reset/today",
    response_model=MessageResponse,
    summary="[DEV ONLY] Reset today's attendance records",
    description=(
        "Deletes **all** attendance records for today's date. "
        "Only available when `APP_ENV=development`. "
        "Use this to re-test check-in and check-out without manually touching the database."
    ),
)
def reset_today_attendance(db: Session = Depends(get_db)):
    """
    Delete all of today's attendance records so testers can re-run
    check-in and check-out from scratch.

    This endpoint is blocked in production (APP_ENV != development).
    """
    from app.config import settings

    # Guard: only allow in development mode
    if settings.APP_ENV != "development":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is only available in development mode.",
        )

    today = today_utc()

    deleted_count = (
        db.query(Attendance)
        .filter(Attendance.date == today)
        .delete(synchronize_session=False)
    )
    db.commit()

    return MessageResponse(
        message=f"Deleted {deleted_count} attendance record(s) for {today}. Ready to test again!"
    )
