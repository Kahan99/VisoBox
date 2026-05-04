"""
database.py

SQLAlchemy wiring — engine, session factory, and the dependency that
hands a fresh session to every request and closes it when the request ends.
Nothing else should live here.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DATABASE_URL

# The engine owns the connection pool. One engine for the whole app lifetime —
# don't create a new one per request or you'll exhaust file descriptors fast.
engine = create_engine(DATABASE_URL)

# Each HTTP request (or WS message) gets its own session through get_db().
# autocommit=False means we control when data actually lands in Postgres.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Every ORM model class in models.py inherits from this.
# SQLAlchemy uses it to know which tables belong to this app.
Base = declarative_base()


def init_db() -> None:
    """
    Creates any missing tables on first boot.
    Safe to call repeatedly — CREATE TABLE IF NOT EXISTS under the hood.
    We import models here (not at the top) to avoid circular imports at module load time.
    """
    from . import models  # noqa: F401 — side-effect import registers models against Base
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    FastAPI dependency that yields one database session per request.
    The finally block guarantees the session closes even if an exception is raised mid-request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
