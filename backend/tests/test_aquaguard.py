"""
Automated unit and integration test suite for AquaGuard AI.
Tests database, data ingestion, ML anomaly scoring, alert triggers, and simulation control.
"""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from app.main import app
from app.database import init_db
from app.ml.predict import predictor


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Ensure database and models are initialized before running tests."""
    init_db()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_health_check(client):
    """Verifies that the /api/health endpoint returns healthy status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "SIMULATION MODE" in data["mode"]


def test_zones_retrieval(client):
    """Verifies that pre-populated campus zones exist in the database."""
    response = client.get("/api/zones")
    assert response.status_code == 200
    zones = response.json()
    assert len(zones) >= 7
    
    zone_names = [z["name"] for z in zones]
    assert any("Hostel A - Ground Floor" in name for name in zone_names)
    assert any("Hostel A - First Floor" in name for name in zone_names)
    assert any("Laboratory" in name for name in zone_names)
    assert any("Canteen" in name for name in zone_names)


def test_sensor_data_validation_valid(client):
    """Tests valid sensor telemetry ingestion (simulating ESP32 payload)."""
    payload = {
        "sensor_id": "S001",
        "timestamp": datetime.utcnow().isoformat(),
        "flow_rate_lpm": 3.5,
        "duration_seconds": 15.0
    }
    response = client.post("/api/sensor-data", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["sensor_id"] == "S001"
    assert "evaluation" in data
    assert "anomaly_score" in data["evaluation"]


def test_sensor_data_validation_negative_flow(client):
    """Tests that negative flow rate is rejected by Pydantic validator."""
    payload = {
        "sensor_id": "S001",
        "flow_rate_lpm": -5.0
    }
    response = client.post("/api/sensor-data", json=payload)
    assert response.status_code == 422


def test_sensor_data_validation_excessive_flow(client):
    """Tests that unrealistic pipe flow (> 500 LPM) is rejected."""
    payload = {
        "sensor_id": "S001",
        "flow_rate_lpm": 999.0
    }
    response = client.post("/api/sensor-data", json=payload)
    assert response.status_code == 422


def test_sensor_data_invalid_sensor_id(client):
    """Tests that non-registered sensor hardware ID returns 404."""
    payload = {
        "sensor_id": "S_NON_EXISTENT_999",
        "flow_rate_lpm": 5.0
    }
    response = client.post("/api/sensor-data", json=payload)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_anomaly_detection_logic():
    """
    Directly tests that high abnormal night flow yields high anomaly score,
    while normal baseline flow yields low anomaly score.
    """
    # 1. Normal morning hostel reading (e.g. 18 LPM at 7 AM in Hostel A)
    normal_eval = predictor.predict(
        flow_rate_lpm=18.0,
        hour=7,
        day_of_week=2,
        zone_id=1,
        duration_seconds=15.0
    )
    assert normal_eval["anomaly_score"] < 40.0, f"Expected normal score, got {normal_eval['anomaly_score']}"
    assert normal_eval["status"] in ["NORMAL", "WATCH"]

    # 2. Abnormal night flow (e.g. 18 LPM at 2:30 AM in Hostel A)
    abnormal_eval = predictor.predict(
        flow_rate_lpm=18.0,
        hour=2,
        day_of_week=2,
        zone_id=2,
        duration_seconds=15.0
    )
    assert abnormal_eval["anomaly_score"] >= 56.0, f"Expected leak score >= 56, got {abnormal_eval['anomaly_score']}"
    assert abnormal_eval["status"] in ["POSSIBLE LEAK", "SEVERE LEAK"]
    assert "night" in abnormal_eval["reason"].lower() or "abnormal" in abnormal_eval["reason"].lower()


def test_alert_generation_and_acknowledgment(client):
    """Tests that a simulated leak event creates an alert and can be acknowledged."""
    # Ingest a severe abnormal flow to force alert creation
    leak_payload = {
        "sensor_id": "S002",
        "flow_rate_lpm": 25.0,
        "duration_seconds": 30.0
    }
    ingest_res = client.post("/api/sensor-data", json=leak_payload)
    assert ingest_res.status_code == 201

    # Fetch alerts
    alerts_res = client.get("/api/alerts?active_only=true")
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()
    assert len(alerts) > 0

    target_alert = alerts[0]
    alert_id = target_alert["id"]
    assert target_alert["status"] == "ACTIVE"

    # Acknowledge alert
    ack_res = client.post(f"/api/alerts/{alert_id}/acknowledge", json={"status": "ACKNOWLEDGED"})
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"


def test_simulation_controls(client):
    """Tests start, leak event injection, and stop of the simulation engine."""
    # Start
    start_res = client.post("/api/simulation/start", json={"interval_seconds": 1.0})
    assert start_res.status_code == 200
    assert start_res.json()["is_running"] is True

    # Inject leak event
    leak_res = client.post("/api/simulation/leak-event", json={"sensor_id": "S002", "severity": "SEVERE", "abnormal_flow_lpm": 20.0})
    assert leak_res.status_code == 200
    assert leak_res.json()["status"] == "success"

    # Stop
    stop_res = client.post("/api/simulation/stop")
    assert stop_res.status_code == 200
    assert stop_res.json()["is_running"] is False


def test_dashboard_summary_and_zone_status(client):
    """Verifies that dashboard aggregation endpoints return valid structures."""
    summary_res = client.get("/api/dashboard/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert "total_water_today_liters" in summary
    assert "active_sensors_count" in summary
    assert "monitored_zones_count" in summary
    assert "current_system_status" in summary

    zone_status_res = client.get("/api/dashboard/zone-status")
    assert zone_status_res.status_code == 200
    zone_statuses = zone_status_res.json()
    assert len(zone_statuses) >= 7
    for zs in zone_statuses:
        assert "zone_name" in zs
        assert "anomaly_score" in zs
        assert "status" in zs
