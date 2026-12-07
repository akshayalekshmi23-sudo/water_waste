"""
Alert routes for maintenance notifications and acknowledgment.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import Alert
from app.schemas import AlertResponse, AlertAcknowledgeRequest
from app.services.alert_service import AlertService


router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


@router.get("", response_model=List[AlertResponse])
def get_alerts(
    active_only: bool = Query(False, description="Filter for active alerts only"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Retrieves campus leakage alerts ordered by newest first."""
    query = db.query(Alert)
    if active_only:
        query = query.filter(Alert.status == "ACTIVE")
    alerts = query.order_by(desc(Alert.created_at)).limit(limit).all()

    output = []
    for a in alerts:
        output.append(AlertResponse(
            id=a.id,
            zone_id=a.zone_id,
            zone_name=a.zone.name if a.zone else None,
            severity=a.severity,
            message=a.message,
            status=a.status,
            created_at=a.created_at
        ))
    return output


@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert(
    alert_id: int,
    payload: AlertAcknowledgeRequest,
    db: Session = Depends(get_db)
):
    """Allows maintenance personnel to mark an alert as ACKNOWLEDGED or RESOLVED."""
    alert = AlertService.acknowledge_alert(db=db, alert_id=alert_id, new_status=payload.status)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert #{alert_id} not found."
        )
    return AlertResponse(
        id=alert.id,
        zone_id=alert.zone_id,
        zone_name=alert.zone.name if alert.zone else None,
        severity=alert.severity,
        message=alert.message,
        status=alert.status,
        created_at=alert.created_at
    )


@router.post("/clear-all")
def clear_all_alerts(db: Session = Depends(get_db)):
    """Helper for testing: marks all active alerts as RESOLVED."""
    active_alerts = db.query(Alert).filter(Alert.status == "ACTIVE").all()
    for a in active_alerts:
        a.status = "RESOLVED"
    db.commit()
    return {"status": "success", "resolved_count": len(active_alerts)}
