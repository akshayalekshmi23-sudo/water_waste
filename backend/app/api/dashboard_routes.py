"""
Dashboard aggregation routes for AquaGuard AI.
Provides unified summary KPIs, zone comparison tables, and chart datasets.
"""

from datetime import datetime, date
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import get_db
from app.models import Zone, Sensor, Reading, Anomaly, Alert
from app.schemas import DashboardSummary, ZoneStatusItem
from app.ml.predict import predictor


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Computes high-level campus monitoring metrics for the main executive overview."""
    today_start = datetime.combine(date.today(), datetime.min.time())
    
    # 1. Total water consumption today
    total_volume = (
        db.query(func.sum(Reading.volume_liters))
        .filter(Reading.timestamp >= today_start)
        .scalar() or 0.0
    )

    # 2. Sensor and Zone counts
    active_sensors = db.query(Sensor).filter(Sensor.status == "ACTIVE").count()
    monitored_zones = db.query(Zone).count()

    # 3. Active alerts count
    active_alerts = db.query(Alert).filter(Alert.status == "ACTIVE").count()

    # 4. Highest risk zone identification
    # Query latest anomaly for each zone within recent period
    zones = db.query(Zone).all()
    highest_score = 0.0
    highest_zone_name = "None"
    highest_severity = "NORMAL"

    for z in zones:
        latest_anomaly = (
            db.query(Anomaly)
            .filter(Anomaly.zone_id == z.id)
            .order_by(desc(Anomaly.created_at))
            .first()
        )
        if latest_anomaly and latest_anomaly.anomaly_score > highest_score:
            highest_score = latest_anomaly.anomaly_score
            highest_zone_name = z.name
            highest_severity = latest_anomaly.status

    # 5. Overall System Health Status
    if highest_score >= 76.0:
        system_status = "SEVERE LEAK"
    elif highest_score >= 56.0:
        system_status = "POSSIBLE LEAK"
    elif highest_score >= 31.0:
        system_status = "WATCH"
    else:
        system_status = "NORMAL"

    return DashboardSummary(
        total_water_today_liters=round(float(total_volume), 1),
        active_sensors_count=active_sensors,
        monitored_zones_count=monitored_zones,
        active_alerts_count=active_alerts,
        highest_risk_zone=highest_zone_name if highest_score > 0 else "All Zones Nominal",
        highest_risk_score=highest_score,
        highest_risk_severity=highest_severity,
        current_system_status=system_status,
        last_updated=datetime.utcnow(),
        mode="SIMULATION MODE – SYNTHETIC SENSOR DATA"
    )


@router.get("/zone-status", response_model=List[ZoneStatusItem])
def get_zone_statuses(db: Session = Depends(get_db)):
    """Provides current operational telemetry and anomaly status for each zone."""
    zones = db.query(Zone).all()
    now = datetime.utcnow()
    current_hour = now.hour
    results = []

    for z in zones:
        sensor = db.query(Sensor).filter(Sensor.zone_id == z.id).first()
        sensor_code = sensor.sensor_code if sensor else "N/A"

        # Fetch latest reading
        latest_reading = (
            db.query(Reading)
            .filter(Reading.sensor_id == sensor.id)
            .order_by(desc(Reading.timestamp))
            .first()
        ) if sensor else None

        current_flow = latest_reading.flow_rate_lpm if latest_reading else 0.0

        # Fetch latest anomaly
        latest_anomaly = (
            db.query(Anomaly)
            .filter(Anomaly.zone_id == z.id)
            .order_by(desc(Anomaly.created_at))
            .first()
        )

        score = latest_anomaly.anomaly_score if latest_anomaly else 0.0
        status_val = latest_anomaly.status if latest_anomaly else "NORMAL"
        reason_val = latest_anomaly.reason if latest_anomaly else "Nominal operation within baseline."

        # Expected baseline for current hour
        z_key = str(z.id)
        h_key = str(current_hour)
        b_stats = predictor.baselines.get("zones", {}).get(z_key, {}).get("hourly", {}).get(h_key, {
            "mean": 2.5,
            "std": 1.0
        })

        results.append(ZoneStatusItem(
            zone_id=z.id,
            zone_name=z.name,
            building=z.building,
            floor=z.floor,
            sensor_code=sensor_code,
            current_flow_lpm=current_flow,
            baseline_expected_lpm=b_stats["mean"],
            baseline_std=b_stats["std"],
            anomaly_score=score,
            status=status_val,
            is_probable_leak=status_val in ["POSSIBLE LEAK", "SEVERE LEAK"],
            diagnostic_reason=reason_val,
            last_updated=latest_reading.timestamp if latest_reading else None
        ))

    # Sort descending by anomaly score so the probable leak zone floats to the top
    results.sort(key=lambda item: item.anomaly_score, reverse=True)
    return results


@router.get("/charts")
def get_dashboard_charts(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Returns structured timeseries payloads formatted directly for Recharts / Chart.js:
    - Recent flow rates per sensor over the last 20 timestamps
    - Zone anomaly score comparison
    - Total hourly consumption today
    """
    # 1. Flow history for the last 20 readings per sensor
    sensors = db.query(Sensor).all()
    flow_history = []
    
    # Query last 25 readings across sensors
    recent_readings = (
        db.query(Reading)
        .order_by(desc(Reading.timestamp))
        .limit(100)
        .all()
    )
    # Group by timestamp (formatted)
    time_map = {}
    for r in reversed(recent_readings):
        t_str = r.timestamp.strftime("%H:%M:%S")
        if t_str not in time_map:
            time_map[t_str] = {"time": t_str}
        s_code = r.sensor.sensor_code if r.sensor else f"S_{r.sensor_id}"
        time_map[t_str][s_code] = r.flow_rate_lpm

    flow_history = list(time_map.values())[-20:]

    # 2. Zone comparison data (current flow vs baseline vs anomaly score)
    zone_comparison = []
    now = datetime.utcnow()
    current_hour = str(now.hour)

    for s in sensors:
        z = s.zone
        if not z:
            continue
        latest_reading = (
            db.query(Reading)
            .filter(Reading.sensor_id == s.id)
            .order_by(desc(Reading.timestamp))
            .first()
        )
        latest_anomaly = (
            db.query(Anomaly)
            .filter(Anomaly.zone_id == z.id)
            .order_by(desc(Anomaly.created_at))
            .first()
        )
        b_stats = predictor.baselines.get("zones", {}).get(str(z.id), {}).get("hourly", {}).get(current_hour, {
            "mean": 2.5
        })

        zone_comparison.append({
            "zone_name": z.name,
            "sensor_code": s.sensor_code,
            "current_flow": latest_reading.flow_rate_lpm if latest_reading else 0.0,
            "baseline_mean": b_stats["mean"],
            "anomaly_score": latest_anomaly.anomaly_score if latest_anomaly else 0.0,
            "status": latest_anomaly.status if latest_anomaly else "NORMAL"
        })

    return {
        "flow_timeseries": flow_history,
        "zone_comparison": zone_comparison,
        "thresholds": {
            "watch": 31.0,
            "possible_leak": 56.0,
            "severe_leak": 76.0
        }
    }
