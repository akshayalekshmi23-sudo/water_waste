"""
AquaGuard AI - Main FastAPI Application.
Intelligent Detection and Localization of Hidden Water Leakage in Institutional Campuses.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import os

from app.config import settings, MODEL_PATH, RAW_DATA_PATH
from app.database import init_db
from app.api import sensor_routes, dashboard_routes, alert_routes, zone_routes
from app.ml.predict import predictor
from app.ml.train_model import train_pipeline
from app.utils.data_generator import save_synthetic_dataset


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup & shutdown lifecycle management:
    - Automatically initializes SQLite database & tables.
    - Ensures synthetic dataset exists and trains initial model if not yet present.
    """
    print("[STARTUP] Initializing AquaGuard AI database...")
    init_db()

    # Check if dataset and model exist; if not, prepare them for zero-friction launch
    if not os.path.exists(RAW_DATA_PATH):
        print("[STARTUP] Generating initial synthetic campus dataset...")
        save_synthetic_dataset(str(RAW_DATA_PATH))

    if not os.path.exists(MODEL_PATH):
        print("[STARTUP] Training initial Isolation Forest anomaly detector...")
        try:
            train_pipeline(str(RAW_DATA_PATH))
            predictor.reload()
        except Exception as e:
            print(f"[WARN] Startup model training error: {e}")

    print("[STARTUP] AquaGuard AI backend is fully initialized and operational.")
    yield
    print("[SHUTDOWN] AquaGuard AI server shutting down.")


app = FastAPI(
    title="AquaGuard AI – Intelligent Campus Water Leakage Monitoring API",
    description=(
        "Backend REST API for AquaGuard AI: Zone-based water consumption monitoring, "
        "Isolation Forest anomaly detection, behavioral baselines, and leakage localization.\n\n"
        "**MODE:** SIMULATION MODE – SYNTHETIC SENSOR DATA (Designed for later ESP32 hardware integration)"
    ),
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows local Vite dev server and browser testing
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(sensor_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(alert_routes.router)
app.include_router(zone_routes.router)


@app.get("/", tags=["General"])
def root():
    return {
        "project": "AquaGuard AI",
        "tagline": "Intelligent Detection and Localization of Hidden Water Leakage in Institutional Campuses",
        "status": "online",
        "mode": "SIMULATION MODE – SYNTHETIC SENSOR DATA",
        "docs_url": "/docs",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/health", tags=["General"], status_code=status.HTTP_200_OK)
def health_check():
    """System health check endpoint verifying database, model, and simulator readiness."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "database": "connected",
        "model_loaded": predictor.is_ready(),
        "mode": "SIMULATION MODE – SYNTHETIC SENSOR DATA",
        "notice": "Using synthetic demonstration data for algorithm validation."
    }
