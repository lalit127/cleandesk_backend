"""
utils.py
--------
Shared utility functions used across the application.

Includes:
  - Haversine formula for calculating GPS distance between two coordinates
  - Geofence validation against the configured office location
"""

import math
from fastapi import HTTPException, status

from app.config import settings


# ---------------------------------------------------------------------------
# Haversine formula
# ---------------------------------------------------------------------------

def haversine_distance_metres(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate the great-circle distance in metres between two GPS coordinates
    using the Haversine formula.

    This is accurate to within ~0.5% for distances relevant to geofencing.

    Args:
        lat1, lng1: Origin point (e.g. device GPS)
        lat2, lng2: Destination point (e.g. office location)

    Returns:
        Distance in metres as a float.
    """
    EARTH_RADIUS_METRES = 6_371_000  # Mean radius of the Earth

    # Convert degrees → radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    # Haversine formula
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_METRES * c


# ---------------------------------------------------------------------------
# Geofence validation
# ---------------------------------------------------------------------------

def validate_within_geofence(lat: float, lng: float) -> None:
    """
    Raise HTTP 422 if the given coordinates are outside the configured
    office geofence radius.

    In 'development' mode, the check is skipped to allow local testing.
    """
    if settings.APP_ENV == "development":
        # Skip validation for easier local testing
        return

    distance = haversine_distance_metres(
        lat, lng,
        settings.OFFICE_LAT,
        settings.OFFICE_LNG,
    )

    if distance > settings.GEOFENCE_RADIUS_METRES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"You are too far from the office location. "
                f"Distance: {distance:.0f} m, "
                f"Allowed: {settings.GEOFENCE_RADIUS_METRES:.0f} m."
            ),
        )
