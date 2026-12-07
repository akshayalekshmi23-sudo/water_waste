"""
AquaGuard AI - Machine Learning Model Training Pipeline.
Trains an Isolation Forest anomaly detector on campus water consumption patterns.
"""

import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix

from app.config import RAW_DATA_PATH, MODEL_PATH, BASELINE_STATS_PATH, MODEL_DIR
from app.utils.data_generator import save_synthetic_dataset
from app.ml.model_utils import (
    compute_zone_baselines,
    save_baselines,
    FEATURE_NAMES
)


def train_pipeline(data_path: str = str(RAW_DATA_PATH)) -> dict:
    """
    Executes the end-to-end model training workflow:
    1. Loads or generates synthetic sensor dataset.
    2. Computes behavioral baseline profiles.
    3. Builds training features.
    4. Trains Isolation Forest.
    5. Evaluates against synthetic ground-truth labels.
    6. Persists artifacts (model.joblib, baseline_stats.json).
    """
    print("=" * 60)
    print("AquaGuard AI - Training Anomaly Detection Model")
    print("=" * 60)

    # 1. Ensure dataset exists
    if not os.path.exists(data_path):
        print(f"[INFO] Raw dataset not found at {data_path}. Generating synthetic dataset...")
        save_synthetic_dataset(data_path)

    df = pd.read_csv(data_path)
    print(f"[INFO] Loaded dataset with {len(df):,} records across {df['zone_id'].nunique()} zones.")

    # 2. Compute zone baseline statistics
    print("[INFO] Computing hourly behavioral baselines per zone...")
    baselines = compute_zone_baselines(df)
    save_baselines(baselines, BASELINE_STATS_PATH)
    print(f"[SUCCESS] Baseline profiles saved to: {BASELINE_STATS_PATH}")

    # 3. Feature engineering
    print("[INFO] Engineering contextual features...")
    # Sort for time-series rolling computations
    df = df.sort_values(by=["sensor_id", "timestamp"]).reset_index(drop=True)
    
    # Sensor rolling metrics (window of 3 readings = 45 mins)
    df["rolling_mean_flow"] = df.groupby("sensor_id")["flow_rate_lpm"].transform(
        lambda x: x.rolling(3, min_periods=1).mean()
    )
    df["rolling_std_flow"] = df.groupby("sensor_id")["flow_rate_lpm"].transform(
        lambda x: x.rolling(3, min_periods=1).std().fillna(0.3)
    )
    df["flow_duration"] = df["duration_seconds"]
    df["night_time_indicator"] = df["hour"].apply(lambda h: 1 if (h >= 23 or h <= 5) else 0)

    # Compute baseline deviation z-score
    def get_zscore(row):
        z_key = str(int(row["zone_id"]))
        h_key = str(int(row["hour"]))
        z_stats = baselines.get("zones", {}).get(z_key, {}).get("hourly", {}).get(h_key, {"mean": 2.0, "std": 1.0})
        std = max(z_stats["std"], 0.4)
        return max(0.0, (row["flow_rate_lpm"] - z_stats["mean"]) / std)

    df["baseline_deviation_zscore"] = df.apply(get_zscore, axis=1)

    X = df[FEATURE_NAMES]
    y_true = df["is_simulated_leak"].values

    # Estimated leak percentage in training set
    contamination_rate = max(0.02, min(0.10, float(np.mean(y_true))))
    print(f"[INFO] Contamination rate for Isolation Forest: {contamination_rate:.4f}")

    # 4. Train Isolation Forest
    print("[INFO] Fitting Isolation Forest model...")
    model = IsolationForest(
        n_estimators=120,
        contamination=contamination_rate,
        max_samples="auto",
        random_state=42,
        n_jobs=-1
    )
    model.fit(X)

    # 5. Evaluate on synthetic labels
    raw_predictions = model.predict(X)  # -1 for anomaly, 1 for inlier
    y_pred = np.where(raw_predictions == -1, 1, 0)

    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    cm = confusion_matrix(y_true, y_pred).tolist()

    print("\n" + "-" * 50)
    print("PROTOTYPE MODEL EVALUATION METRICS")
    print("-" * 50)
    print(f"Total Records Tested : {len(y_true):,}")
    print(f"Simulated Leaks (True) : {int(np.sum(y_true)):,}")
    print(f"Detected Anomalies   : {int(np.sum(y_pred)):,}")
    print(f"Precision            : {precision:.4f} ({precision*100:.1f}%)")
    print(f"Recall               : {recall:.4f} ({recall*100:.1f}%)")
    print(f"F1-Score             : {f1:.4f}")
    print(f"Confusion Matrix     : [[TN={cm[0][0]}, FP={cm[0][1]}], [FN={cm[1][0]}, TP={cm[1][1]}]]")
    print("-" * 50)
    print("NOTICE: Metrics reflect detection on synthetic demonstration data.")
    print("Real-world deployment requires physical sensor calibration.")
    print("-" * 50 + "\n")

    # 6. Save model artifact
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"[SUCCESS] Trained model persisted to: {MODEL_PATH}")

    return {
        "dataset_records": len(df),
        "zones_count": df["zone_id"].nunique(),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "confusion_matrix": cm,
        "model_path": str(MODEL_PATH),
        "baseline_stats_path": str(BASELINE_STATS_PATH)
    }


if __name__ == "__main__":
    train_pipeline()
