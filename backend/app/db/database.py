"""
database.py
───────────
Creates the SQLAlchemy engine and session factory.

Every route that needs the database calls get_db(), which opens
a session, hands it to the route, then closes it automatically
when the request is done — even if an error happens.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.core.config import settings

# The engine is the low-level connection to PostgreSQL.
# pool_pre_ping=True means SQLAlchemy checks the connection is alive
# before using it, which prevents "connection closed" errors overnight.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=settings.debug,   # logs every SQL statement when DEBUG=True
)

# SessionLocal is a factory — calling it creates one database session.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# All models inherit from this Base so SQLAlchemy knows about them.
class Base(DeclarativeBase):
    pass


def get_db():
    """
    FastAPI dependency — yields a database session per request.

    Usage in a route:
        from app.db.database import get_db
        from sqlalchemy.orm import Session
        from fastapi import Depends

        @router.get("/something")
        def my_route(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
