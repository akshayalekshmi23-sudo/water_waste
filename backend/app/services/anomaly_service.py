"""
AquaGuard AI - Anomaly Evaluation Service.
Orchestrates reading analysis, historical window calculation, persistence, and alert triggering.
"""

from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import Reading, Sensor, Anomaly, Zone
from app.ml.predict import predictor
from app.services.alert_service import AlertService


class AnomalyService:
    @staticmethod
    def process_reading(
        db: Session,
        sensor: Sensor,
        reading: Reading
    ) -> Dict[str, Any]:
        """
        Evaluates a newly stored sensor reading:
        1. Gathers rolling statistics from recent readings.
        2. Executes ML model + contextual baseline evaluation.
        3. Persists Anomaly record.
        4. Triggers Alert if status is POSSIBLE LEAK or SEVERE LEAK.
        """
        # Fetch last 3 readings for this sensor to compute short rolling window
        past_readings = (
            db.query(Reading)
            .filter(Reading.sensor_id == sensor.id)
            .order_by(desc(Reading.timestamp))
            .limit(3)
            .all()
        )
        flows = [r.flow_rate_lpm for r in past_readings] if past_readings else [reading.flow_rate_lpm]
        rolling_mean = float(sum(flows) / len(flows))
        rolling_std = float((sum((x - rolling_mean) ** 2 for x in flows) / len(flows)) ** 0.5) if len(flows) > 1 else 0.5

        reading_dt = reading.timestamp or datetime.utcnow()
        hour = reading_dt.hour
        day_of_week = reading_dt.weekday()

        # Run prediction
        result = predictor.predict(
            flow_rate_lpm=reading.flow_rate_lpm,
            hour=hour,
            day_of_week=day_of_week,
            zone_id=sensor.zone_id,
            duration_seconds=reading.duration_seconds or 15.0,
            rolling_mean=rolling_mean,
            rolling_std=rolling_std
        )

        # Persist anomaly record
        anomaly = Anomaly(
            reading_id=reading.id,
            zone_id=sensor.zone_id,
            anomaly_score=result["anomaly_score"],
            status=result["status"],
            reason=result["reason"],
            created_at=reading_dt
        )
        db.add(anomaly)
        db.commit()
        db.refresh(anomaly)

        # Trigger alert if leak detected
        alert = AlertService.process_anomaly_alert(
            db=db,
            zone_id=sensor.zone_id,
            anomaly_score=result["anomaly_score"],
            status=result["status"],
            reason=result["reason"]
        )

        return {
            "anomaly_id": anomaly.id,
            "zone_id": sensor.zone_id,
            "sensor_code": sensor.sensor_code,
            "anomaly_score": result["anomaly_score"],
            "status": result["status"],
            "reason": result["reason"],
            "expected_mean": result["expected_mean"],
            "expected_std": result["expected_std"],
            "alert_triggered": alert is not None
        }

    @staticmethod
    def get_recent_anomalies(db: Session, limit: int = 15) -> List[Anomaly]:
        return db.query(Anomaly).order_by(desc(Anomaly.created_at)).limit(limit).all()
