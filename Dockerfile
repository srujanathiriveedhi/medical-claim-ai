# Dockerfile

FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

**Location: `D:\medical-claim-ai\.dockerignore`**
```
venv/
__pycache__/
*.pyc
*.pyo
.git/
*.db
```

---

**Location: `D:\medical-claim-ai\.gitignore`**
```
venv/
__pycache__/
*.pyc
*.pyo
*.db
.env
*.egg-info/
dist/
build/
.DS_Store