from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.core.configs import settings

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
SessionLocal = sessionmaker(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_session() -> Session:
    """Create and return a new database session (remember to close it manually)."""
    return SessionLocal()
