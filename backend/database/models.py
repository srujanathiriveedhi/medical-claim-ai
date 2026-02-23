# backend/database/models.py

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user")  # "user" or "admin"
    created_at = Column(DateTime, default=datetime.utcnow)

    claims = relationship("Claim", back_populates="owner")


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Input fields
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)
    diagnosis_code = Column(String, nullable=False)
    procedure_code = Column(String, nullable=False)
    claim_amount = Column(Float, nullable=False)
    policy_coverage = Column(Float, nullable=False)
    hospital_type = Column(String, nullable=False)
    admission_type = Column(String, nullable=False)
    previous_claim_count = Column(Integer, nullable=False)

    # Prediction results
    claim_status = Column(String, nullable=True)
    fraud_risk = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=True)
    explanation = Column(String, nullable=True)

    submitted_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="claims")