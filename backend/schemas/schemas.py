# backend/schemas/schemas.py

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime


# ─── AUTH SCHEMAS ───────────────────────────
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: Optional[str] = "user"


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


# ─── CLAIM INPUT SCHEMA ──────────────────────
class ClaimInput(BaseModel):
    age: int = Field(..., gt=0, lt=120, description="Patient age")
    gender: str = Field(..., description="Male / Female / Other")
    diagnosis_code: str = Field(..., description="e.g. D001")
    procedure_code: str = Field(..., description="e.g. P001")
    claim_amount: float = Field(..., gt=0, description="Billed claim amount")
    policy_coverage: float = Field(..., gt=0, description="Max policy coverage")
    hospital_type: str = Field(..., description="Government / Private / Clinic")
    admission_type: str = Field(..., description="Emergency / Planned")
    previous_claim_count: int = Field(..., ge=0, description="Number of past claims")

    @validator("gender")
    def validate_gender(cls, v):
        allowed = ["Male", "Female", "Other"]
        if v not in allowed:
            raise ValueError(f"gender must be one of {allowed}")
        return v

    @validator("hospital_type")
    def validate_hospital(cls, v):
        allowed = ["Government", "Private", "Clinic"]
        if v not in allowed:
            raise ValueError(f"hospital_type must be one of {allowed}")
        return v

    @validator("admission_type")
    def validate_admission(cls, v):
        allowed = ["Emergency", "Planned"]
        if v not in allowed:
            raise ValueError(f"admission_type must be one of {allowed}")
        return v


# ─── PREDICTION RESPONSE SCHEMA ──────────────
class PredictionResponse(BaseModel):
    claim_id: int
    claim_status: str
    fraud_risk: str
    confidence_score: float
    explanation: str


# ─── CLAIM HISTORY SCHEMA ────────────────────
class ClaimHistory(BaseModel):
    id: int
    age: int
    gender: str
    diagnosis_code: str
    procedure_code: str
    claim_amount: float
    policy_coverage: float
    hospital_type: str
    admission_type: str
    previous_claim_count: int
    claim_status: Optional[str]
    fraud_risk: Optional[str]
    confidence_score: Optional[float]
    explanation: Optional[str]
    submitted_at: datetime

    class Config:
        from_attributes = True