"""
Sensor telemetry and ingestion endpoints (compatible with ESP32 microcontrollers).
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import Sensor, Reading, Anomaly, Zone
from app.schemas import (
    SensorDataIngest,
    ReadingResponse,
    AnomalyResponse,
    SensorResponse
)
from app.services.anomaly_service import AnomalyService


router = APIRouter(prefix="/api", tags=["Sensors & Telemetry"])


@router.get("/sensors", response_model=List[SensorResponse])
def get_sensors(db: Session = Depends(get_db)):
    """Lists all configured campus flow sensors and their current operational status."""
    return db.query(Sensor).all()


@router.post("/sensor-data", status_code=status.HTTP_201_CREATED)
def ingest_sensor_data(data: SensorDataIngest, db: Session = Depends(get_db)):
    """
    Primary ingestion endpoint for ESP32 hardware or simulated sensor streams.
    Accepts:
    {
      "sensor_id": "S001",
      "timestamp": "2026-11-13T10:30:00",
      "flow_rate_lpm": 14.2
    }
    """
    sensor = db.query(Sensor).filter(Sensor.sensor_code == data.sensor_id).first()
    if not sensor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sensor code '{data.sensor_id}' not found in campus registry. Please verify sensor hardware ID."
        )

    reading_time = data.timestamp or datetime.utcnow()
    duration_sec = data.duration_seconds or 15.0
    volume_liters = round(data.flow_rate_lpm * (duration_sec / 60.0), 3)

    reading = Reading(
        sensor_id=sensor.id,
        timestamp=reading_time,
        flow_rate_lpm=data.flow_rate_lpm,
        volume_liters=volume_liters,
        duration_seconds=duration_sec
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)

    # Process through ML Anomaly Service
    evaluation = AnomalyService.process_reading(db=db, sensor=sensor, reading=reading)

    return {
        "status": "success",
        "message": "Telemetry reading ingested and analyzed.",
        "reading_id": reading.id,
        "sensor_id": data.sensor_id,
        "flow_rate_lpm": data.flow_rate_lpm,
        "volume_liters": volume_liters,
        "evaluation": evaluation
    }


@router.get("/readings", response_model=List[ReadingResponse])
def get_readings(
    sensor_id: Optional[str] = Query(None, description="Optional sensor code to filter"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Fetches recent water flow readings, newest first."""
    query = db.query(Reading)
    if sensor_id:
        sensor = db.query(Sensor).filter(Sensor.sensor_code == sensor_id).first()
        if sensor:
            query = query.filter(Reading.sensor_id == sensor.id)
        else:
            return []
    return query.order_by(desc(Reading.timestamp)).limit(limit).all()


@router.get("/readings/latest")
def get_latest_readings_per_sensor(db: Session = Depends(get_db)):
    """Retrieves the single latest reading for every registered sensor."""
    sensors = db.query(Sensor).all()
    results = []
    for s in sensors:
        latest = (
            db.query(Reading)
            .filter(Reading.sensor_id == s.id)
            .order_by(desc(Reading.timestamp))
            .first()
        )
        results.append({
            "sensor_id": s.id,
            "sensor_code": s.sensor_code,
            "zone_id": s.zone_id,
            "zone_name": s.zone.name if s.zone else None,
            "latest_reading": {
                "id": latest.id,
                "timestamp": latest.timestamp.isoformat(),
                "flow_rate_lpm": latest.flow_rate_lpm,
                "volume_liters": latest.volume_liters
            } if latest else None
        })
    return results


@router.get("/anomalies", response_model=List[AnomalyResponse])
def get_anomalies(
    limit: int = Query(25, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Retrieves detected anomaly events ordered by creation timestamp."""
    anomalies = db.query(Anomaly).order_by(desc(Anomaly.created_at)).limit(limit).all()
    output = []
    for a in anomalies:
        zone_name = a.zone.name if a.zone else f"Zone {a.zone_id}"
        reading = a.reading
        sensor_code = reading.sensor.sensor_code if (reading and reading.sensor) else None
        output.append(AnomalyResponse(
            id=a.id,
            reading_id=a.reading_id,
            zone_id=a.zone_id,
            zone_name=zone_name,
            sensor_code=sensor_code,
            anomaly_score=a.anomaly_score,
            status=a.status,
            reason=a.reason,
            created_at=a.created_at
        ))
    return output
