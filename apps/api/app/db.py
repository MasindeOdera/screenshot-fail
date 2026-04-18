"""SQLite engine + session helper shared across routes.

We intentionally keep this tiny and synchronous — SQLite is more than enough
for the MVP and both the API and the worker talk to the same file via the
shared /data volume.
"""
from sqlmodel import SQLModel, Session, create_engine
from .config import settings

# check_same_thread=False is required when FastAPI's thread pool hands sessions
# to request handlers.
_engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)


def init_db() -> None:
    """Create tables if they don't exist yet."""
    # Import models so SQLModel.metadata knows about them.
    from . import models  # noqa: F401

    SQLModel.metadata.create_all(_engine)


def get_session() -> Session:
    """Return a new session. Callers are responsible for closing it (use `with`)."""
    return Session(_engine)
