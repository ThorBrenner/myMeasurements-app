from sqlalchemy import Column, DateTime, String

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    # Version of the photo-processing consent accepted, and when (UTC).
    consent_version = Column(String)
    consented_at = Column(DateTime)
