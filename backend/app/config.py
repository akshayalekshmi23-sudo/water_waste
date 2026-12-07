"""Configuration settings for AquaGuard AI."""
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

# Absolute paths based on this file's location
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_PATH = DATA_DIR / "raw" / "water_usage.csv"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "isolation_forest.joblib"
BASELINE_STATS_PATH = MODEL_DIR / "baseline_stats.json"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="allow"
    )

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/aquaguard.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    
    # Anomaly Thresholds
    ANOMALY_THRESHOLD_WATCH: float = 31.0
    ANOMALY_THRESHOLD_POSSIBLE_LEAK: float = 56.0
    ANOMALY_THRESHOLD_SEVERE_LEAK: float = 76.0
    
    # Anomaly Scoring Weights (Sum = 1.0)
    WEIGHT_ML: float = 0.35
    WEIGHT_BASELINE_DEV: float = 0.30
    WEIGHT_DURATION: float = 0.20
    WEIGHT_UNUSUAL_TIME: float = 0.15

    # Simulation loop timing
    SIMULATION_INTERVAL_SECONDS: float = 2.5

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()
