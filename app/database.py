"""
database.py
-----------
Sets up the SQLAlchemy engine, session factory, and declarative base.

All models import `Base` from here and all routes import `get_db` to
get a database session via FastAPI dependency injection.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

# SQLite needs check_same_thread=False because FastAPI runs in async context.
# For PostgreSQL or MySQL you can remove connect_args entirely.
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,          # Set echo=True to log every SQL statement for debugging
)

# Each request gets its own session via get_db()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """All SQLAlchemy models inherit from this base class."""
    pass


def get_db():
    """
    FastAPI dependency that provides a database session.
    The session is automatically closed after the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
