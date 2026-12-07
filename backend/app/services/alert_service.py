"""
AquaGuard AI - Alert Management Service.
Handles alert generation, severity escalation, and status tracking for campus maintenance.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import Alert, Zone


class AlertService:
    @staticmethod
    def process_anomaly_alert(
        db: Session,
        zone_id: int,
        anomaly_score: float,
        status: str,
        reason: str
    ) -> Optional[Alert]:
        """
        Creates or updates maintenance alert when anomaly score indicates potential leakage.
        Only generates alerts for 'POSSIBLE LEAK' (>= 56) or 'SEVERE LEAK' (>= 76).
        """
        if status not in ["POSSIBLE LEAK", "SEVERE LEAK"]:
            return None

        severity = "CRITICAL" if status == "SEVERE LEAK" or anomaly_score >= 76.0 else "WARNING"

        # Check for existing ACTIVE alert for this zone to avoid duplicate flood
        existing_alert = (
            db.query(Alert)
            .filter(Alert.zone_id == zone_id, Alert.status == "ACTIVE")
            .order_by(desc(Alert.created_at))
            .first()
        )

        zone = db.query(Zone).filter(Zone.id == zone_id).first()
        zone_name = zone.name if zone else f"Zone #{zone_id}"

        alert_message = f"[{status}] in {zone_name} (Score: {anomaly_score:.1f}). Reason: {reason}"

        if existing_alert:
            # Upgrade severity if worsening
            if severity == "CRITICAL" and existing_alert.severity != "CRITICAL":
                existing_alert.severity = "CRITICAL"
            existing_alert.message = alert_message
            existing_alert.created_at = datetime.utcnow()
            db.commit()
            db.refresh(existing_alert)
            return existing_alert

        # Create fresh alert
        new_alert = Alert(
            zone_id=zone_id,
            severity=severity,
            message=alert_message,
            status="ACTIVE",
            created_at=datetime.utcnow()
        )
        db.add(new_alert)
        db.commit()
        db.refresh(new_alert)
        return new_alert

    @staticmethod
    def get_recent_alerts(db: Session, limit: int = 10, active_only: bool = False) -> List[Alert]:
        query = db.query(Alert)
        if active_only:
            query = query.filter(Alert.status == "ACTIVE")
        return query.order_by(desc(Alert.created_at)).limit(limit).all()

    @staticmethod
    def acknowledge_alert(db: Session, alert_id: int, new_status: str = "ACKNOWLEDGED") -> Optional[Alert]:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            return None
        alert.status = new_status
        db.commit()
        db.refresh(alert)
        return alert
