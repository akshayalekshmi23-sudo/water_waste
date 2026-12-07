"""
Baseline Service for querying and updating zone-specific water usage patterns.
"""

from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.ml.predict import predictor
from app.models import Zone, Sensor


class BaselineService:
    @staticmethod
    def get_all_baselines() -> Dict[str, Any]:
        """Returns currently loaded baseline statistical profiles."""
        return predictor.baselines or {"zones": {}}

    @staticmethod
    def get_zone_baseline(zone_id: int, hour: Optional[int] = None) -> Dict[str, Any]:
        """Returns baseline stats for a specific zone, optionally filtered by hour."""
        baselines = predictor.baselines or {"zones": {}}
        zone_data = baselines.get("zones", {}).get(str(zone_id), {})
        
        if not zone_data:
            return {
                "zone_id": zone_id,
                "overall_mean": 3.0,
                "overall_std": 1.5,
                "hourly": {str(h): {"mean": 3.0, "std": 1.5, "p95": 6.0} for h in range(24)}
            }

        if hour is not None:
            return zone_data.get("hourly", {}).get(str(hour), {"mean": 3.0, "std": 1.5, "p95": 6.0})
        
        return zone_data
