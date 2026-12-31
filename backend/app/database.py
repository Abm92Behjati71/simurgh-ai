from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    database_url: str = "sqlite:///./simurgh.db"
    model_config = SettingsConfigDict(env_prefix="SIMURGH_", env_file=".env", extra="ignore")


db_settings = DatabaseSettings()
connect_args = {"check_same_thread": False} if db_settings.database_url.startswith("sqlite") else {}
engine = create_engine(db_settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
