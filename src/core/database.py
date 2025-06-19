from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.core.configs import settings

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
SessionLocal = sessionmaker(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
