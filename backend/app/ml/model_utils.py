"""
AquaGuard AI - Machine Learning Utilities and Feature Engineering.
Provides baseline computation, feature generation, anomaly score normalization,
and contextual rule fusion.
"""

import json
from pathlib import Path
from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd
from app.config import BASELINE_STATS_PATH, settings


FEATURE_NAMES = [
    "flow_rate_lpm",
    "rolling_mean_flow",
    "rolling_std_flow",
    "flow_duration",
    "hour",
    "day_of_week",
    "baseline_deviation_zscore",
    "night_time_indicator",
    "zone_id"
]


def compute_zone_baselines(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes statistical profiles for each campus zone broken down by hour of day.
    Uses only presumed normal historical data (is_simulated_leak == 0 if present)
    to establish clean behavioral baselines.
    """
    clean_df = df[df["is_simulated_leak"] == 0] if "is_simulated_leak" in df.columns else df

    baselines: Dict[str, Any] = {
        "zones": {},
        "global_mean": float(clean_df["flow_rate_lpm"].mean()),
        "global_std": float(clean_df["flow_rate_lpm"].std())
    }

    zone_ids = clean_df["zone_id"].unique()
    for z_id in zone_ids:
        z_df = clean_df[clean_df["zone_id"] == z_id]
        zone_name = z_df["zone_name"].iloc[0] if "zone_name" in z_df.columns else f"Zone_{z_id}"
        
        hours_stats = {}
        for h in range(24):
            h_df = z_df[z_df["hour"] == h]["flow_rate_lpm"]
            if len(h_df) > 0:
                mean_val = float(h_df.mean())
                std_val = float(h_df.std()) if len(h_df) > 1 else 0.5
                p95_val = float(h_df.quantile(0.95))
            else:
                mean_val = 1.0
                std_val = 0.5
                p95_val = 2.5
            
            hours_stats[str(h)] = {
                "mean": round(mean_val, 3),
                "std": round(max(std_val, 0.3), 3),  # minimum standard deviation floor
                "p95": round(p95_val, 3)
            }

        baselines["zones"][str(z_id)] = {
            "zone_id": int(z_id),
            "zone_name": zone_name,
            "overall_mean": round(float(z_df["flow_rate_lpm"].mean()), 3),
            "overall_std": round(float(z_df["flow_rate_lpm"].std()), 3),
            "hourly": hours_stats
        }

    return baselines


def save_baselines(baselines: Dict[str, Any], filepath: Path = BASELINE_STATS_PATH):
    """Saves baseline statistics dictionary to JSON."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(baselines, f, indent=2)


def load_baselines(filepath: Path = BASELINE_STATS_PATH) -> Dict[str, Any]:
    """Loads baseline statistics from JSON. Returns empty structure if missing."""
    if not filepath.exists():
        return {"zones": {}, "global_mean": 5.0, "global_std": 3.0}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_features(
    flow_rate_lpm: float,
    hour: int,
    day_of_week: int,
    zone_id: int,
    duration_seconds: float,
    rolling_mean: float,
    rolling_std: float,
    baselines: Dict[str, Any]
) -> pd.DataFrame:
    """
    Extracts structured feature vector for model prediction.
    """
    # Lookup zone hourly baseline
    z_key = str(zone_id)
    h_key = str(hour)
    
    if "zones" in baselines and z_key in baselines["zones"]:
        z_stats = baselines["zones"][z_key]["hourly"].get(h_key, {"mean": 2.0, "std": 1.0})
        exp_mean = z_stats["mean"]
        exp_std = max(z_stats["std"], 0.4)
    else:
        exp_mean = 3.0
        exp_std = 1.5

    # Z-score deviation above baseline
    z_score = max(0.0, (flow_rate_lpm - exp_mean) / exp_std)
    night_time = 1 if (hour >= 23 or hour <= 5) else 0

    row = {
        "flow_rate_lpm": float(flow_rate_lpm),
        "rolling_mean_flow": float(rolling_mean),
        "rolling_std_flow": float(rolling_std),
        "flow_duration": float(duration_seconds),
        "hour": int(hour),
        "day_of_week": int(day_of_week),
        "baseline_deviation_zscore": round(float(z_score), 3),
        "night_time_indicator": int(night_time),
        "zone_id": int(zone_id)
    }

    return pd.DataFrame([row])[FEATURE_NAMES]


def calculate_hybrid_anomaly_score(
    ml_raw_score: float,
    flow_rate_lpm: float,
    hour: int,
    zone_id: int,
    duration_seconds: float,
    baselines: Dict[str, Any]
) -> Tuple[float, str, str]:
    """
    Combines Isolation Forest ML output with domain physics:
    - ML Anomaly Score (0 - 100)
    - Contextual Baseline Deviation Score (0 - 100)
    - Unusual Time Factor (0 - 100)
    - Continuous Flow Duration Factor (0 - 100)

    Returns:
        (final_score: float, status: str, diagnostic_reason: str)
    """
    # 1. Normalize ML Isolation Forest Decision Function score
    # Scikit-learn decision_function: normal points ~ +0.10 to +0.25; anomalies < 0
    # Map from [-0.35, +0.20] to [100, 0]
    ml_scaled = np.clip((0.15 - ml_raw_score) / 0.40 * 100.0, 0.0, 100.0)

    # 2. Contextual Baseline Deviation
    z_key = str(zone_id)
    h_key = str(hour)
    z_stats = baselines.get("zones", {}).get(z_key, {}).get("hourly", {}).get(h_key, {"mean": 2.0, "std": 1.0})
    exp_mean = z_stats["mean"]
    exp_std = max(z_stats["std"], 0.4)
    z_score = max(0.0, (flow_rate_lpm - exp_mean) / exp_std)
    dev_score = float(np.clip(z_score * 16.0, 0.0, 100.0))

    # 3. Unusual Time Factor (Night or off-peak hours)
    is_night = (hour >= 23 or hour <= 5)
    if is_night and flow_rate_lpm > (exp_mean + 1.5):
        # Continuous flow at night is highly suspect in hostels/labs
        excess = flow_rate_lpm - exp_mean
        time_factor = float(np.clip(40.0 + (excess * 8.0), 0.0, 100.0))
    elif flow_rate_lpm > (exp_mean * 2.5) and flow_rate_lpm > 6.0:
        time_factor = float(np.clip(45.0 + (z_score * 3.0), 0.0, 100.0))
    else:
        time_factor = 5.0

    # 4. Continuous Flow Duration Factor
    # Longer persistent non-zero flow escalates leakage probability
    if flow_rate_lpm > 1.0:
        dur_factor = float(np.clip((duration_seconds / 60.0) * 15.0 + 15.0, 0.0, 100.0))
    else:
        dur_factor = 0.0

    # 5. Weighted Final Score Combination
    w_ml = settings.WEIGHT_ML
    w_dev = settings.WEIGHT_BASELINE_DEV
    w_dur = settings.WEIGHT_DURATION
    w_time = settings.WEIGHT_UNUSUAL_TIME

    final_score = (w_ml * ml_scaled) + (w_dev * dev_score) + (w_dur * dur_factor) + (w_time * time_factor)
    final_score = round(float(np.clip(final_score, 0.0, 100.0)), 1)

    # 6. Classification based on configurable thresholds
    th_watch = settings.ANOMALY_THRESHOLD_WATCH
    th_possible = settings.ANOMALY_THRESHOLD_POSSIBLE_LEAK
    th_severe = settings.ANOMALY_THRESHOLD_SEVERE_LEAK

    if final_score < th_watch:
        status = "NORMAL"
        reason = f"Flow rate ({flow_rate_lpm} LPM) matches expected behavioral baseline ({exp_mean:.1f} ± {exp_std:.1f} LPM)."
    elif final_score < th_possible:
        status = "WATCH"
        reason = f"Elevated usage ({flow_rate_lpm} LPM) slightly above baseline ({exp_mean:.1f} LPM, +{z_score:.1f}σ). Monitoring trend."
    elif final_score < th_severe:
        status = "POSSIBLE LEAK"
        if is_night:
            reason = f"Continuous abnormal flow ({flow_rate_lpm} LPM) during night hours. Baseline is only {exp_mean:.1f} LPM (+{z_score:.1f}σ deviation)."
        else:
            reason = f"Sustained abnormal flow ({flow_rate_lpm} LPM) exceeding 95th percentile baseline (+{z_score:.1f}σ deviation)."
    else:
        status = "SEVERE LEAK"
        reason = f"Critical continuous water loss ({flow_rate_lpm} LPM)! Significant deviation (+{z_score:.1f}σ) from normal {exp_mean:.1f} LPM profile."

    return final_score, status, reason
