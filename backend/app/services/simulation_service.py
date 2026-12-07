"""
AquaGuard AI - Real-Time Sensor Stream Simulator.
Simulates live water flow telemetry across all campus zones and supports controlled leak injection
for reliable live demonstration.
"""

import time
import random
import threading
from datetime import datetime
from typing import Optional, Dict, Any

from app.database import SessionLocal
from app.models import Sensor, Zone, Reading
from app.utils.data_generator import get_expected_zone_flow
from app.services.anomaly_service import AnomalyService
from app.config import settings


class SimulationEngine:
    _instance: Optional["SimulationEngine"] = None

    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.is_running: bool = False
        self.interval_seconds: float = settings.SIMULATION_INTERVAL_SECONDS
        self.tick_count: int = 0
        self.injected_leak: Optional[Dict[str, Any]] = None
        self.lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> "SimulationEngine":
        if cls._instance is None:
            cls._instance = SimulationEngine()
        return cls._instance

    def start(self, interval_seconds: Optional[float] = None) -> bool:
        with self.lock:
            if self.is_running:
                return False  # Already running

            if interval_seconds and interval_seconds > 0.5:
                self.interval_seconds = interval_seconds

            self._stop_event.clear()
            self.is_running = True
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()
            print(f"[INFO] Simulation loop started with interval {self.interval_seconds}s.")
            return True

    def stop(self) -> bool:
        with self.lock:
            if not self.is_running:
                return False

            self._stop_event.set()
            self.is_running = False
            self.injected_leak = None
            print("[INFO] Simulation loop stopped.")
            return True

    def inject_leak(
        self,
        sensor_code: str = "S002",
        severity: str = "SEVERE",
        abnormal_flow_lpm: float = 16.5
    ) -> Dict[str, Any]:
        """
        Injects a synthetic abnormal leakage into a designated zone (default: Hostel A - First Floor).
        Guarantees that on the subsequent simulation ticks, the anomaly score spikes and triggers an alert.
        """
        with self.lock:
            self.injected_leak = {
                "sensor_code": sensor_code,
                "severity": severity,
                "abnormal_flow_lpm": abnormal_flow_lpm,
                "injected_at": datetime.utcnow().isoformat(),
                "zone_target": "Hostel A - First Floor"
            }
            # If simulation isn't running, automatically start it so the user sees immediate results
            if not self.is_running:
                self._stop_event.clear()
                self.is_running = True
                self._thread = threading.Thread(target=self._run_loop, daemon=True)
                self._thread.start()
                
            print(f"[DEMO EVENT] Injected controlled {severity} leak into {sensor_code} (+{abnormal_flow_lpm} LPM).")
            return self.injected_leak

    def clear_leak(self):
        with self.lock:
            self.injected_leak = None
            print("[INFO] Cleared injected leakage event.")

    def get_status(self) -> Dict[str, Any]:
        return {
            "is_running": self.is_running,
            "tick_count": self.tick_count,
            "interval_seconds": self.interval_seconds,
            "injected_leak": self.injected_leak,
            "mode": "SIMULATION MODE – SYNTHETIC SENSOR DATA"
        }

    def _run_loop(self):
        while not self._stop_event.is_set():
            try:
                self._generate_tick()
            except Exception as e:
                print(f"[ERROR] Simulation tick error: {e}")
            
            # Sleep in short increments to allow rapid interruption
            sleep_chunks = int(self.interval_seconds / 0.2)
            for _ in range(max(1, sleep_chunks)):
                if self._stop_event.is_set():
                    break
                time.sleep(0.2)

    def _generate_tick(self):
        db = SessionLocal()
        try:
            sensors = db.query(Sensor).filter(Sensor.status == "ACTIVE").all()
            if not sensors:
                return

            now = datetime.utcnow()
            hour = now.hour
            minute = now.minute
            day_of_week = now.weekday()
            is_weekend = (day_of_week >= 5)

            for sensor in sensors:
                zone = sensor.zone
                z_name = zone.name.lower() if zone else ""

                # Determine zone profile type
                if "hostel" in z_name:
                    z_type = "hostel"
                elif "lab" in z_name:
                    z_type = "lab"
                elif "academic" in z_name:
                    z_type = "academic"
                elif "canteen" in z_name:
                    z_type = "canteen"
                else:
                    z_type = "hostel"

                # Calculate standard expected flow
                expected_flow = get_expected_zone_flow(z_type, hour, minute, is_weekend)
                noise = random.gauss(0.0, 0.3 if expected_flow < 2.0 else 0.8)
                current_flow = max(0.0, expected_flow + noise)

                # Check if this sensor is currently targeted by the injected leak
                if self.injected_leak and sensor.sensor_code == self.injected_leak.get("sensor_code"):
                    # Add substantial continuous abnormal flow
                    leak_boost = float(self.injected_leak.get("abnormal_flow_lpm", 16.5))
                    current_flow += leak_boost

                current_flow = round(current_flow, 2)
                volume_l = round(current_flow * (self.interval_seconds / 60.0), 2)

                # Create reading record
                reading = Reading(
                    sensor_id=sensor.id,
                    timestamp=now,
                    flow_rate_lpm=current_flow,
                    volume_liters=volume_l,
                    duration_seconds=self.interval_seconds
                )
                db.add(reading)
                db.flush()

                # Process through ML Anomaly Service
                AnomalyService.process_reading(db=db, sensor=sensor, reading=reading)

            db.commit()
            self.tick_count += 1
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()


simulator = SimulationEngine.get_instance()
