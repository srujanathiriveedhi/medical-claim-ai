# backend/services/prediction_service.py

import numpy as np
import joblib
import os

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")

# Load all artifacts once at startup
status_model  = joblib.load(os.path.join(MODEL_DIR, "status_model.pkl"))
fraud_model   = joblib.load(os.path.join(MODEL_DIR, "fraud_model.pkl"))
scaler        = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
explainer     = joblib.load(os.path.join(MODEL_DIR, "shap_explainer.pkl"))
le_status     = joblib.load(os.path.join(MODEL_DIR, "le_status.pkl"))
le_fraud      = joblib.load(os.path.join(MODEL_DIR, "le_fraud.pkl"))
le_gender     = joblib.load(os.path.join(MODEL_DIR, "le_gender.pkl"))
le_diagnosis  = joblib.load(os.path.join(MODEL_DIR, "le_diagnosis.pkl"))
le_procedure  = joblib.load(os.path.join(MODEL_DIR, "le_procedure.pkl"))
le_hospital   = joblib.load(os.path.join(MODEL_DIR, "le_hospital.pkl"))
le_admission  = joblib.load(os.path.join(MODEL_DIR, "le_admission.pkl"))
FEATURES      = joblib.load(os.path.join(MODEL_DIR, "feature_names.pkl"))

FEATURE_DISPLAY_NAMES = {
    "age": "Patient Age",
    "gender_enc": "Gender",
    "diagnosis_enc": "Diagnosis Code",
    "procedure_enc": "Procedure Code",
    "claim_amount": "Claim Amount",
    "policy_coverage": "Policy Coverage",
    "hospital_enc": "Hospital Type",
    "admission_enc": "Admission Type",
    "previous_claim_count": "Previous Claim Count",
    "claim_to_coverage_ratio": "Claim-to-Coverage Ratio",
    "excess_amount": "Excess Amount",
    "is_emergency": "Emergency Admission",
    "is_private_hospital": "Private Hospital"
}


def safe_label_encode(encoder, value, default=0):
    """Encode unseen labels safely."""
    try:
        return int(encoder.transform([value])[0])
    except ValueError:
        return default


def build_features(data: dict) -> np.ndarray:
    """Build and scale feature vector from raw claim input."""
    claim_amount   = float(data["claim_amount"])
    policy_coverage = float(data["policy_coverage"])

    ratio  = claim_amount / policy_coverage if policy_coverage > 0 else 0
    excess = max(claim_amount - policy_coverage, 0)

    features = {
        "age": int(data["age"]),
        "gender_enc": safe_label_encode(le_gender, data["gender"]),
        "diagnosis_enc": safe_label_encode(le_diagnosis, data["diagnosis_code"]),
        "procedure_enc": safe_label_encode(le_procedure, data["procedure_code"]),
        "claim_amount": claim_amount,
        "policy_coverage": policy_coverage,
        "hospital_enc": safe_label_encode(le_hospital, data["hospital_type"]),
        "admission_enc": safe_label_encode(le_admission, data["admission_type"]),
        "previous_claim_count": int(data["previous_claim_count"]),
        "claim_to_coverage_ratio": ratio,
        "excess_amount": excess,
        "is_emergency": 1 if data["admission_type"] == "Emergency" else 0,
        "is_private_hospital": 1 if data["hospital_type"] == "Private" else 0,
    }

    vector = np.array([features[f] for f in FEATURES]).reshape(1, -1)
    return scaler.transform(vector), features


def generate_explanation(shap_values, feature_dict, predicted_class_idx: int) -> str:
    """Generate human-readable explanation from SHAP values."""
    try:
        # Handle both 2D and 3D SHAP value arrays
        if isinstance(shap_values, list):
            # Multi-class: list of arrays, one per class
            idx = min(predicted_class_idx, len(shap_values) - 1)
            sv = shap_values[idx][0]
        else:
            # Single array output
            if len(shap_values.shape) == 3:
                idx = min(predicted_class_idx, shap_values.shape[0] - 1)
                sv = shap_values[idx][0]
            elif len(shap_values.shape) == 2:
                sv = shap_values[0]
            else:
                sv = shap_values
    except Exception:
        return "Prediction based on overall claim profile."

    feature_impact = sorted(
        zip(FEATURES, sv), key=lambda x: abs(x[1]), reverse=True
    )

    reasons = []
    for fname, impact in feature_impact[:3]:
        display = FEATURE_DISPLAY_NAMES.get(fname, fname)
        value = feature_dict.get(fname, "N/A")

        if fname == "claim_to_coverage_ratio":
            reasons.append(
                f"Claim-to-Coverage Ratio is {value:.2f} "
                f"({'exceeds' if value > 1 else 'within'} policy limit)"
            )
        elif fname == "previous_claim_count":
            reasons.append(
                f"Previous Claim Count is {value} "
                f"({'high frequency' if value >= 3 else 'normal'})"
            )
        elif fname == "excess_amount":
            if value > 0:
                reasons.append(
                    f"Claim exceeds policy coverage by ₹{value:,.0f}"
                )
        elif fname == "claim_amount":
            direction = "high" if impact > 0 else "low"
            reasons.append(f"Claim Amount ₹{value:,.0f} is {direction}")
        else:
            reasons.append(f"{display} is a contributing factor")

    if not reasons:
        return "Prediction based on overall claim profile."

    return ". ".join(reasons) + "."


def predict_claim(data: dict) -> dict:
    """Full prediction pipeline."""
    # Validate required fields
    required = [
        "age", "gender", "diagnosis_code", "procedure_code",
        "claim_amount", "policy_coverage", "hospital_type",
        "admission_type", "previous_claim_count"
    ]
    for field in required:
        if field not in data or data[field] is None or str(data[field]).strip() == "":
            return {"error": "Insufficient data to evaluate this claim."}

    # Build features
    X_scaled, feature_dict = build_features(data)

    # Predict claim status
    status_probs = status_model.predict_proba(X_scaled)[0]
    status_idx   = int(np.argmax(status_probs))
    claim_status = le_status.inverse_transform([status_idx])[0]
    confidence   = round(float(status_probs[status_idx]), 4)

    # Predict fraud risk
    fraud_idx  = int(fraud_model.predict(X_scaled)[0])
    fraud_risk = le_fraud.inverse_transform([fraud_idx])[0]

    # SHAP explanation
    shap_values = explainer.shap_values(X_scaled)
    explanation = generate_explanation(shap_values, feature_dict, status_idx)

    return {
        "claim_status": claim_status,
        "fraud_risk": fraud_risk,
        "confidence_score": confidence,
        "explanation": explanation
    }