"""
config.py
---------
All application settings are loaded from environment variables (or .env file).
Never hard-code secrets or environment-specific values in source code.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./attendance.db"

    # Geofence — default coordinates: New Delhi
    OFFICE_LAT: float = 28.6139
    OFFICE_LNG: float = 77.2090

    # Allowed radius in metres.
    # Set to 10000 during development so testing works from any location.
    GEOFENCE_RADIUS_METRES: float = 10000.0

    # Application environment: "development" | "production"
    APP_ENV: str = "development"

    class Config:
        # Reads from a .env file if present (optional — env vars take priority)
        env_file = ".env"
        env_file_encoding = "utf-8"


# Single shared instance — import this everywhere
settings = Settings()
