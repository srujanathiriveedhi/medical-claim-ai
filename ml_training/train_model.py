import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix, classification_report
)
from imblearn.over_sampling import SMOTE
import xgboost as xgb
import shap
import joblib
import os
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# 1. GENERATE SYNTHETIC DATASET
# ─────────────────────────────────────────────
np.random.seed(42)
n = 5000

def generate_dataset(n):
    ages = np.random.randint(18, 80, n)
    genders = np.random.choice(["Male", "Female", "Other"], n)
    diagnosis_codes = np.random.choice(
        ["D001", "D002", "D003", "D004", "D005"], n
    )
    procedure_codes = np.random.choice(
        ["P001", "P002", "P003", "P004", "P005"], n
    )
    claim_amounts = np.random.randint(10000, 600000, n)
    policy_coverage = np.random.randint(50000, 500000, n)
    hospital_types = np.random.choice(
        ["Government", "Private", "Clinic"], n
    )
    admission_types = np.random.choice(["Emergency", "Planned"], n)
    prev_claim_counts = np.random.randint(0, 10, n)

    # Derived fraud signal
    ratio = claim_amounts / policy_coverage

    # Label generation logic (realistic rules)
    labels = []
    fraud_risks = []

    for i in range(n):
        r = ratio[i]
        p = prev_claim_counts[i]

        # Fraud risk
        if r > 1.5 and p >= 4:
            fraud = "High"
        elif r > 1.0 or p >= 3:
            fraud = "Medium"
        else:
            fraud = "Low"

        # Claim status
        if fraud == "High":
            status = np.random.choice(
                ["Rejected", "Manual Review"], p=[0.6, 0.4]
            )
        elif fraud == "Medium":
            status = np.random.choice(
                ["Manual Review", "Approved", "Rejected"],
                p=[0.5, 0.3, 0.2]
            )
        else:
            status = np.random.choice(
                ["Approved", "Manual Review"], p=[0.85, 0.15]
            )

        labels.append(status)
        fraud_risks.append(fraud)

    df = pd.DataFrame({
        "age": ages,
        "gender": genders,
        "diagnosis_code": diagnosis_codes,
        "procedure_code": procedure_codes,
        "claim_amount": claim_amounts,
        "policy_coverage": policy_coverage,
        "hospital_type": hospital_types,
        "admission_type": admission_types,
        "previous_claim_count": prev_claim_counts,
        "claim_status": labels,
        "fraud_risk": fraud_risks
    })
    return df

df = generate_dataset(n)
print("Dataset shape:", df.shape)
print(df["claim_status"].value_counts())
print(df["fraud_risk"].value_counts())

# ─────────────────────────────────────────────
# 2. FEATURE ENGINEERING
# ─────────────────────────────────────────────
df["claim_to_coverage_ratio"] = (
    df["claim_amount"] / df["policy_coverage"]
)
df["excess_amount"] = (
    df["claim_amount"] - df["policy_coverage"]
).clip(lower=0)
df["is_emergency"] = (df["admission_type"] == "Emergency").astype(int)
df["is_private_hospital"] = (
    df["hospital_type"] == "Private"
).astype(int)

# ─────────────────────────────────────────────
# 3. ENCODING
# ─────────────────────────────────────────────
le_gender = LabelEncoder()
le_diagnosis = LabelEncoder()
le_procedure = LabelEncoder()
le_hospital = LabelEncoder()
le_admission = LabelEncoder()
le_status = LabelEncoder()
le_fraud = LabelEncoder()

df["gender_enc"] = le_gender.fit_transform(df["gender"])
df["diagnosis_enc"] = le_diagnosis.fit_transform(df["diagnosis_code"])
df["procedure_enc"] = le_procedure.fit_transform(df["procedure_code"])
df["hospital_enc"] = le_hospital.fit_transform(df["hospital_type"])
df["admission_enc"] = le_admission.fit_transform(df["admission_type"])
df["status_enc"] = le_status.fit_transform(df["claim_status"])
df["fraud_enc"] = le_fraud.fit_transform(df["fraud_risk"])

# ─────────────────────────────────────────────
# 4. FEATURES & TARGETS
# ─────────────────────────────────────────────
FEATURES = [
    "age", "gender_enc", "diagnosis_enc", "procedure_enc",
    "claim_amount", "policy_coverage", "hospital_enc",
    "admission_enc", "previous_claim_count",
    "claim_to_coverage_ratio", "excess_amount",
    "is_emergency", "is_private_hospital"
]

X = df[FEATURES]
y_status = df["status_enc"]
y_fraud = df["fraud_enc"]

# ─────────────────────────────────────────────
# 5. SCALING
# ─────────────────────────────────────────────
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ─────────────────────────────────────────────
# 6. TRAIN / TEST SPLIT
# ─────────────────────────────────────────────
X_train, X_test, y_train_s, y_test_s = train_test_split(
    X_scaled, y_status, test_size=0.2, random_state=42, stratify=y_status
)
_, _, y_train_f, y_test_f = train_test_split(
    X_scaled, y_fraud, test_size=0.2, random_state=42, stratify=y_fraud
)

# ─────────────────────────────────────────────
# 7. SMOTE — Handle Class Imbalance
# ─────────────────────────────────────────────
sm = SMOTE(random_state=42)
X_train_res, y_train_s_res = sm.fit_resample(X_train, y_train_s)
X_train_res_f, y_train_f_res = sm.fit_resample(X_train, y_train_f)

# ─────────────────────────────────────────────
# 8. TRAIN CLAIM STATUS MODEL (XGBoost)
# ─────────────────────────────────────────────
print("\nTraining Claim Status Model...")
status_model = xgb.XGBClassifier(
    n_estimators=200,
    max_depth=6,
    learning_rate=0.1,
    use_label_encoder=False,
    eval_metric="mlogloss",
    random_state=42
)
status_model.fit(X_train_res, y_train_s_res)
y_pred_s = status_model.predict(X_test)

print("\n=== CLAIM STATUS MODEL EVALUATION ===")
print(f"Accuracy : {accuracy_score(y_test_s, y_pred_s):.4f}")
print(f"Precision: {precision_score(y_test_s, y_pred_s, average='weighted'):.4f}")
print(f"Recall   : {recall_score(y_test_s, y_pred_s, average='weighted'):.4f}")
print(f"F1 Score : {f1_score(y_test_s, y_pred_s, average='weighted'):.4f}")
print("\nClassification Report:")
print(classification_report(
    y_test_s, y_pred_s,
    target_names=le_status.classes_
))
print("Confusion Matrix:")
print(confusion_matrix(y_test_s, y_pred_s))

# ─────────────────────────────────────────────
# 9. TRAIN FRAUD RISK MODEL (XGBoost)
# ─────────────────────────────────────────────
print("\nTraining Fraud Risk Model...")
fraud_model = xgb.XGBClassifier(
    n_estimators=200,
    max_depth=6,
    learning_rate=0.1,
    use_label_encoder=False,
    eval_metric="mlogloss",
    random_state=42
)
fraud_model.fit(X_train_res_f, y_train_f_res)
y_pred_f = fraud_model.predict(X_test)

print("\n=== FRAUD RISK MODEL EVALUATION ===")
print(f"Accuracy : {accuracy_score(y_test_f, y_pred_f):.4f}")
print(f"Precision: {precision_score(y_test_f, y_pred_f, average='weighted'):.4f}")
print(f"Recall   : {recall_score(y_test_f, y_pred_f, average='weighted'):.4f}")
print(f"F1 Score : {f1_score(y_test_f, y_pred_f, average='weighted'):.4f}")
print("\nClassification Report:")
print(classification_report(
    y_test_f, y_pred_f,
    target_names=le_fraud.classes_
))
print("Confusion Matrix:")
print(confusion_matrix(y_test_f, y_pred_f))

# ─────────────────────────────────────────────
# 10. SHAP EXPLAINER
# ─────────────────────────────────────────────
print("\nBuilding SHAP Explainer...")
explainer = shap.TreeExplainer(status_model)

# ─────────────────────────────────────────────
# 11. SAVE ALL ARTIFACTS
# ─────────────────────────────────────────────
save_path = os.path.join(
    os.path.dirname(__file__), "..", "backend", "models"
)
os.makedirs(save_path, exist_ok=True)

joblib.dump(status_model,  os.path.join(save_path, "status_model.pkl"))
joblib.dump(fraud_model,   os.path.join(save_path, "fraud_model.pkl"))
joblib.dump(scaler,        os.path.join(save_path, "scaler.pkl"))
joblib.dump(explainer,     os.path.join(save_path, "shap_explainer.pkl"))
joblib.dump(le_status,     os.path.join(save_path, "le_status.pkl"))
joblib.dump(le_fraud,      os.path.join(save_path, "le_fraud.pkl"))
joblib.dump(le_gender,     os.path.join(save_path, "le_gender.pkl"))
joblib.dump(le_diagnosis,  os.path.join(save_path, "le_diagnosis.pkl"))
joblib.dump(le_procedure,  os.path.join(save_path, "le_procedure.pkl"))
joblib.dump(le_hospital,   os.path.join(save_path, "le_hospital.pkl"))
joblib.dump(le_admission,  os.path.join(save_path, "le_admission.pkl"))
joblib.dump(FEATURES,      os.path.join(save_path, "feature_names.pkl"))

print("\nAll model artifacts saved to backend/models/")
print("Files saved:")
for f in os.listdir(save_path):
    print(f"  - {f}")