"""Pydantic schemas for data validation and API contracts."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, ConfigDict


# ==========================================
# ZONE & SENSOR SCHEMAS
# ==========================================

class ZoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    building: str
    floor: str
    description: Optional[str] = None


class SensorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_code: str
    zone_id: int
    sensor_type: str
    status: str
    zone: Optional[ZoneResponse] = None


# ==========================================
# INGESTION SCHEMAS (ESP32 & SIMULATOR)
# ==========================================

class SensorDataIngest(BaseModel):
    sensor_id: str = Field(..., description="Sensor code e.g. 'S001', 'S002'")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)
    flow_rate_lpm: float = Field(..., ge=0.0, description="Flow rate in Liters Per Minute")
    duration_seconds: Optional[float] = Field(default=15.0, ge=0.0)

    @field_validator("flow_rate_lpm")
    @classmethod
    def validate_flow_rate(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Flow rate cannot be negative")
        if v > 500.0:
            raise ValueError("Flow rate exceeds realistic physical pipe capacity (> 500 LPM)")
        return round(v, 2)


class ReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    timestamp: datetime
    flow_rate_lpm: float
    volume_liters: float
    duration_seconds: float


# ==========================================
# ANOMALY & ALERT SCHEMAS
# ==========================================

class AnomalyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reading_id: Optional[int] = None
    zone_id: int
    zone_name: Optional[str] = None
    sensor_code: Optional[str] = None
    anomaly_score: float
    status: str
    reason: str
    created_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    zone_id: int
    zone_name: Optional[str] = None
    severity: str
    message: str
    status: str
    created_at: datetime


class AlertAcknowledgeRequest(BaseModel):
    status: str = Field("ACKNOWLEDGED", description="New status for alert: ACKNOWLEDGED or RESOLVED")


# ==========================================
# DASHBOARD SCHEMAS
# ==========================================

class ZoneStatusItem(BaseModel):
    zone_id: int
    zone_name: str
    building: str
    floor: str
    sensor_code: str
    current_flow_lpm: float
    baseline_expected_lpm: float
    baseline_std: float
    anomaly_score: float
    status: str
    is_probable_leak: bool
    diagnostic_reason: str
    last_updated: Optional[datetime] = None


class DashboardSummary(BaseModel):
    total_water_today_liters: float
    active_sensors_count: int
    monitored_zones_count: int
    active_alerts_count: int
    highest_risk_zone: Optional[str] = None
    highest_risk_score: float = 0.0
    highest_risk_severity: str = "NORMAL"
    current_system_status: str  # NORMAL, WATCH, POSSIBLE LEAK, SEVERE LEAK
    last_updated: datetime
    mode: str = "SIMULATION MODE – SYNTHETIC SENSOR DATA"


# ==========================================
# SIMULATION & ML CONTROL SCHEMAS
# ==========================================

class SimulationStartRequest(BaseModel):
    interval_seconds: Optional[float] = 2.5


class LeakageInjectionRequest(BaseModel):
    sensor_id: Optional[str] = "S002"  # Hostel A - First Floor
    severity: Optional[str] = "SEVERE"  # WATCH, POSSIBLE, SEVERE
    abnormal_flow_lpm: Optional[float] = 16.5


class SimulationStatusResponse(BaseModel):
    is_running: bool
    tick_count: int
    interval_seconds: float
    injected_leak: Optional[dict] = None
    mode: str = "SIMULATION MODE – SYNTHETIC SENSOR DATA"


class ModelStatusResponse(BaseModel):
    is_trained: bool
    model_type: str
    model_path: str
    baseline_stats_path: str
    trained_zones_count: int
    last_trained: Optional[str] = None


class TrainModelResponse(BaseModel):
    status: str
    message: str
    dataset_records: int
    metrics: dict
