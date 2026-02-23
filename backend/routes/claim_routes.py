# backend/routes/claim_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.database.database import get_db
from backend.database.models import Claim, User
from backend.schemas.schemas import ClaimInput, PredictionResponse, ClaimHistory
from backend.services.auth_service import get_current_user, require_admin
from backend.services.prediction_service import predict_claim

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.post("/submit", response_model=PredictionResponse)
def submit_claim(
    claim: ClaimInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = predict_claim(claim.dict())

    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    new_claim = Claim(
        user_id=current_user.id,
        age=claim.age,
        gender=claim.gender,
        diagnosis_code=claim.diagnosis_code,
        procedure_code=claim.procedure_code,
        claim_amount=claim.claim_amount,
        policy_coverage=claim.policy_coverage,
        hospital_type=claim.hospital_type,
        admission_type=claim.admission_type,
        previous_claim_count=claim.previous_claim_count,
        claim_status=result["claim_status"],
        fraud_risk=result["fraud_risk"],
        confidence_score=result["confidence_score"],
        explanation=result["explanation"]
    )
    db.add(new_claim)
    db.commit()
    db.refresh(new_claim)

    return PredictionResponse(
        claim_id=new_claim.id,
        claim_status=result["claim_status"],
        fraud_risk=result["fraud_risk"],
        confidence_score=result["confidence_score"],
        explanation=result["explanation"]
    )


@router.get("/history", response_model=List[ClaimHistory])
def get_claim_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claims = db.query(Claim).filter(
        Claim.user_id == current_user.id
    ).order_by(Claim.submitted_at.desc()).all()
    return claims


@router.get("/{claim_id}", response_model=ClaimHistory)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    return claim


@router.get("/admin/all", response_model=List[ClaimHistory])
def get_all_claims(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    return db.query(Claim).order_by(Claim.submitted_at.desc()).all()