"""
Zone management, simulation orchestration, and model lifecycle routes.
"""

import os
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Zone, Sensor
from app.schemas import (
    ZoneResponse,
    SimulationStartRequest,
    LeakageInjectionRequest,
    SimulationStatusResponse,
    ModelStatusResponse,
    TrainModelResponse
)
from app.services.simulation_service import simulator
from app.ml.predict import predictor
from app.ml.train_model import train_pipeline
from app.config import MODEL_PATH, BASELINE_STATS_PATH


router = APIRouter(prefix="/api", tags=["Zones & System Control"])


@router.get("/zones", response_model=List[ZoneResponse])
def get_zones(db: Session = Depends(get_db)):
    """Lists all monitored campus zones and buildings."""
    return db.query(Zone).all()


@router.get("/zones/{zone_id}", response_model=ZoneResponse)
def get_zone_by_id(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found.")
    return zone


# ==========================================
# SIMULATION ORCHESTRATION
# ==========================================

@router.post("/simulation/start", response_model=SimulationStatusResponse)
def start_simulation(payload: SimulationStartRequest = SimulationStartRequest()):
    """Starts the real-time background sensor telemetry simulator."""
    simulator.start(interval_seconds=payload.interval_seconds)
    return simulator.get_status()


@router.post("/simulation/stop", response_model=SimulationStatusResponse)
def stop_simulation():
    """Halts the real-time sensor telemetry simulator."""
    simulator.stop()
    return simulator.get_status()


@router.post("/simulation/leak-event")
def inject_leak_event(payload: LeakageInjectionRequest = LeakageInjectionRequest()):
    """
    Triggers a controlled synthetic leakage event for the live demo.
    Defaults to Hostel A - First Floor (sensor S002).
    """
    result = simulator.inject_leak(
        sensor_code=payload.sensor_id or "S002",
        severity=payload.severity or "SEVERE",
        abnormal_flow_lpm=payload.abnormal_flow_lpm or 16.5
    )
    return {
        "status": "success",
        "message": f"Simulated leakage event injected into {payload.sensor_id}. System will detect anomaly on next tick.",
        "details": result
    }


@router.post("/simulation/clear-leak")
def clear_leak_event():
    """Removes the active simulated leak, returning all sensors to normal baseline."""
    simulator.clear_leak()
    return {"status": "success", "message": "Injected leak cleared. Sensor flows will return to normal baseline."}


@router.get("/simulation/status", response_model=SimulationStatusResponse)
def get_simulation_status():
    """Checks whether the background sensor simulator is currently active."""
    return simulator.get_status()


# ==========================================
# MODEL TRAINING & HEALTH
# ==========================================

@router.get("/model/status", response_model=ModelStatusResponse)
def get_model_status():
    """Checks the status and paths of the Isolation Forest model and baseline stats."""
    is_trained = os.path.exists(MODEL_PATH) and os.path.exists(BASELINE_STATS_PATH)
    zones_count = len(predictor.baselines.get("zones", {})) if predictor.baselines else 0
    return ModelStatusResponse(
        is_trained=is_trained,
        model_type="IsolationForest (Scikit-Learn)",
        model_path=str(MODEL_PATH),
        baseline_stats_path=str(BASELINE_STATS_PATH),
        trained_zones_count=zones_count,
        last_trained="Ready" if is_trained else "Not yet trained"
    )


@router.post("/model/train", response_model=TrainModelResponse)
def trigger_model_training():
    """Triggers the machine learning model training pipeline on the synthetic dataset."""
    try:
        metrics = train_pipeline()
        predictor.reload()
        return TrainModelResponse(
            status="success",
            message="Model successfully trained and persisted. New baselines loaded into predictor.",
            dataset_records=metrics.get("dataset_records", 0),
            metrics=metrics
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model training pipeline failed: {str(e)}"
        )
