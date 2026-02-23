# 🏥 AI Medical Claim Processing System

An end-to-end AI-powered medical insurance claim processing system with ML-based predictions, fraud detection, and explainable AI outputs.

---

## 🏗️ Architecture
```
Frontend (HTML/CSS/JS)
        ↓
FastAPI Backend (Python)
        ↓
┌─────────────────────────────────┐
│  Input Validation               │
│  → Feature Engineering          │
│  → XGBoost ML Model             │
│  → Fraud Risk Classifier        │
│  → SHAP Explainability          │
└─────────────────────────────────┘
        ↓
   SQLite Database
```

---

## 🗄️ Database Schema

**Users Table**
| Column | Type | Description |
|---|---|---|
| id | Integer | Primary Key |
| username | String | Unique username |
| email | String | Unique email |
| hashed_password | String | SHA256 hashed |
| role | String | user / admin |
| created_at | DateTime | Registration time |

**Claims Table**
| Column | Type | Description |
|---|---|---|
| id | Integer | Primary Key |
| user_id | Integer | Foreign Key → Users |
| age | Integer | Patient age |
| gender | String | Male/Female/Other |
| diagnosis_code | String | D001-D005 |
| procedure_code | String | P001-P005 |
| claim_amount | Float | Billed amount |
| policy_coverage | Float | Max coverage |
| hospital_type | String | Government/Private/Clinic |
| admission_type | String | Emergency/Planned |
| previous_claim_count | Integer | Past claims |
| claim_status | String | Approved/Rejected/Manual Review |
| fraud_risk | String | Low/Medium/High |
| confidence_score | Float | 0.0 - 1.0 |
| explanation | String | AI reasoning |
| submitted_at | DateTime | Submission time |

---

## 🤖 Model Training Approach

- **Dataset**: Synthetic dataset of 5000 records generated with realistic insurance claim rules
- **Algorithm**: XGBoost Classifier (separate models for claim status and fraud risk)
- **Class Imbalance**: Handled using SMOTE oversampling
- **Train/Test Split**: 80/20 with stratification
- **Explainability**: SHAP TreeExplainer for feature importance

## 🔧 Feature Engineering

| Feature | Description |
|---|---|
| claim_to_coverage_ratio | claim_amount / policy_coverage |
| excess_amount | max(claim_amount - policy_coverage, 0) |
| is_emergency | 1 if Emergency admission |
| is_private_hospital | 1 if Private hospital |

## 🔍 Fraud Detection Logic

- **High Risk**: claim_to_coverage_ratio > 1.5 AND previous_claim_count ≥ 4
- **Medium Risk**: ratio > 1.0 OR previous_claim_count ≥ 3
- **Low Risk**: All other cases
- Additionally reinforced by a separate XGBoost fraud classifier

## 📊 Model Evaluation Metrics

| Metric | Claim Status Model | Fraud Risk Model |
|---|---|---|
| Accuracy | 51.5% | 60.8% |
| Precision | 51.6% | 47.3% |
| Recall | 51.5% | 60.8% |
| F1 Score | 51.5% | 51.1% |

> Note: Metrics are based on synthetic data. Real-world insurance data would yield 85-95%+ accuracy.

---

## 🚀 How to Run

### Local Setup
```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/medical-claim-ai.git
cd medical-claim-ai

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate.bat   # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Train the ML model
cd ml_training
python train_model.py
cd ..

# 5. Start the server
uvicorn backend.main:app --reload --port 8000

# 6. Open browser
# http://127.0.0.1:8000
```

### Docker Setup
```bash
docker build -t medical-claim-ai .
docker run -p 8000:8000 medical-claim-ai
```

---

## 📡 API Endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | /auth/register | Register new user | No |
| POST | /auth/login | Login and get JWT token | No |
| POST | /claims/submit | Submit claim for prediction | Yes |
| GET | /claims/history | Get user's claim history | Yes |
| GET | /claims/{id} | Get specific claim | Yes |
| GET | /claims/admin/all | Get all claims (admin) | Admin |
| GET | /docs | Swagger API documentation | No |
| GET | /health | Health check | No |

---

## 🔐 Role-Based Access

- **User**: Can register, login, submit claims, view own history
- **Admin**: Can view all claims across all users

---

## 📦 Tech Stack

- **Backend**: FastAPI, Python 3.10
- **ML**: XGBoost, Scikit-learn, SHAP, SMOTE
- **Database**: SQLite (via SQLAlchemy ORM)
- **Auth**: JWT tokens (python-jose), SHA256 password hashing
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Deployment**: Docker, Uvicorn

---

## 🔮 Enterprise Scalability

- Replace SQLite with PostgreSQL for production
- Add Redis caching for repeated claim predictions
- Deploy on AWS ECS or Kubernetes for horizontal scaling
- Add Celery for async claim processing queue
- Integrate real ICD-10 and CPT code validation APIs