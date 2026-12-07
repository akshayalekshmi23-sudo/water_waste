"""
AquaGuard AI - Anomaly Prediction Engine.
Loads the trained Isolation Forest model and baseline profiles to evaluate live sensor readings.
"""

import os
import joblib
from typing import Dict, Any, Optional
from app.config import MODEL_PATH, BASELINE_STATS_PATH
from app.ml.model_utils import (
    load_baselines,
    extract_features,
    calculate_hybrid_anomaly_score
)


class AnomalyPredictor:
    """Manages model loading and inference for real-time sensor streams."""
    _instance: Optional["AnomalyPredictor"] = None

    def __init__(self):
        self.model = None
        self.baselines = None
        self.load()

    @classmethod
    def get_instance(cls) -> "AnomalyPredictor":
        if cls._instance is None:
            cls._instance = AnomalyPredictor()
        return cls._instance

    def load(self):
        """Loads model and baseline profiles from disk, or prepares fallback if not yet trained."""
        # Load baseline statistics
        if os.path.exists(BASELINE_STATS_PATH):
            self.baselines = load_baselines(BASELINE_STATS_PATH)
        else:
            self.baselines = {"zones": {}, "global_mean": 5.0, "global_std": 3.0}

        # Load Isolation Forest model
        if os.path.exists(MODEL_PATH):
            try:
                self.model = joblib.load(MODEL_PATH)
            except Exception as e:
                print(f"[WARN] Failed to load Isolation Forest from {MODEL_PATH}: {e}")
                self.model = None
        else:
            self.model = None

    def reload(self):
        """Reloads artifacts after retraining."""
        self.load()

    def is_ready(self) -> bool:
        return self.model is not None and bool(self.baselines.get("zones"))

    def predict(
        self,
        flow_rate_lpm: float,
        hour: int,
        day_of_week: int,
        zone_id: int,
        duration_seconds: float = 15.0,
        rolling_mean: Optional[float] = None,
        rolling_std: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Calculates the hybrid anomaly score and classification for a single reading.
        Gracefully falls back to baseline rules if ML model artifact is missing.
        """
        # Lookup hourly baseline stats
        z_key = str(zone_id)
        h_key = str(hour)
        z_stats = self.baselines.get("zones", {}).get(z_key, {}).get("hourly", {}).get(h_key, {
            "mean": 3.0,
            "std": 1.5,
            "p95": 6.0
        })
        exp_mean = z_stats["mean"]
        exp_std = max(z_stats["std"], 0.4)

        # Fallback rolling values if not provided
        r_mean = rolling_mean if rolling_mean is not None else flow_rate_lpm
        r_std = rolling_std if rolling_std is not None else 0.5

        # 1. Isolation Forest inference
        if self.model is not None:
            try:
                X = extract_features(
                    flow_rate_lpm=flow_rate_lpm,
                    hour=hour,
                    day_of_week=day_of_week,
                    zone_id=zone_id,
                    duration_seconds=duration_seconds,
                    rolling_mean=r_mean,
                    rolling_std=r_std,
                    baselines=self.baselines
                )
                raw_decision_score = float(self.model.decision_function(X)[0])
            except Exception as e:
                print(f"[WARN] Isolation Forest inference error: {e}. Using baseline heuristic.")
                raw_decision_score = 0.05
        else:
            # Fallback heuristic if model not yet trained:
            # high flow relative to baseline behaves like a negative decision function
            z_dev = (flow_rate_lpm - exp_mean) / exp_std
            raw_decision_score = 0.15 - (z_dev * 0.08)

        # 2. Combine with contextual baseline physics
        score, status, reason = calculate_hybrid_anomaly_score(
            ml_raw_score=raw_decision_score,
            flow_rate_lpm=flow_rate_lpm,
            hour=hour,
            zone_id=zone_id,
            duration_seconds=duration_seconds,
            baselines=self.baselines
        )

        return {
            "anomaly_score": score,
            "status": status,
            "reason": reason,
            "raw_ml_score": round(raw_decision_score, 4),
            "expected_mean": exp_mean,
            "expected_std": exp_std,
            "is_probable_leak": status in ["POSSIBLE LEAK", "SEVERE LEAK"]
        }


# Global singleton instance
predictor = AnomalyPredictor.get_instance()
