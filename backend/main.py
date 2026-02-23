# backend/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.database.database import engine
from backend.database import models
from backend.routes import auth_routes, claim_routes
import os

# Create all DB tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Medical Claim Processing System",
    description="Evaluates insurance claims with ML-based predictions and fraud detection",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_routes.router)
app.include_router(claim_routes.router)

# Serve frontend static files
# FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
# app.mount("/static", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
FRONTEND_DIR = os.path.abspath(FRONTEND_DIR)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/", tags=["Frontend"])
def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy", "version": "1.0.0"}
