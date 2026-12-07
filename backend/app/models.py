"""SQLAlchemy Database Models for AquaGuard AI."""
from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    building = Column(String(100), nullable=False)
    floor = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)

    # Relationships
    sensors = relationship("Sensor", back_populates="zone", cascade="all, delete-orphan")
    anomalies = relationship("Anomaly", back_populates="zone", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="zone", cascade="all, delete-orphan")


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sensor_code = Column(String(50), unique=True, nullable=False, index=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)
    sensor_type = Column(String(50), default="water_flow_yfs201", nullable=False)
    status = Column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, INACTIVE, FAULT

    # Relationships
    zone = relationship("Zone", back_populates="sensors")
    readings = relationship("Reading", back_populates="sensor", cascade="all, delete-orphan")


class Reading(Base):
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sensor_id = Column(Integer, ForeignKey("sensors.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    flow_rate_lpm = Column(Float, nullable=False)
    volume_liters = Column(Float, default=0.0, nullable=False)
    duration_seconds = Column(Float, default=15.0, nullable=False)

    # Relationships
    sensor = relationship("Sensor", back_populates="readings")
    anomalies = relationship("Anomaly", back_populates="reading")


class Anomaly(Base):
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    reading_id = Column(Integer, ForeignKey("readings.id"), nullable=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False, index=True)
    anomaly_score = Column(Float, nullable=False)  # 0.0 - 100.0 scale
    status = Column(String(30), nullable=False)  # NORMAL, WATCH, POSSIBLE LEAK, SEVERE LEAK
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    reading = relationship("Reading", back_populates="anomalies")
    zone = relationship("Zone", back_populates="anomalies")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False, index=True)
    severity = Column(String(20), nullable=False)  # INFO, WARNING, CRITICAL
    message = Column(Text, nullable=False)
    status = Column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, ACKNOWLEDGED, RESOLVED
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    zone = relationship("Zone", back_populates="alerts")
