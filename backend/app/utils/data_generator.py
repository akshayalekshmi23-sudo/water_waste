"""
AquaGuard AI - Synthetic Water Consumption Dataset Generator.

IMPORTANT TRUTHFULNESS NOTICE:
This module generates SYNTHETIC DEMONSTRATION DATA for campus water flow monitoring.
It simulates realistic student residency, laboratory, academic, and kitchen water consumption
patterns along with simulated hidden leaks, night-time pipe trickles, and pipe cracks.
This data is used exclusively to train and evaluate the prototype machine learning model
prior to physical ESP32 sensor deployment.
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from app.config import RAW_DATA_PATH, DATA_DIR


# Campus zone definitions matching institutional layout
ZONES_CONFIG = [
    {
        "zone_id": 1,
        "sensor_id": "S001",
        "zone_name": "Hostel A - Ground Floor",
        "type": "hostel",
        "base_capacity": 20.0
    },
    {
        "zone_id": 2,
        "sensor_id": "S002",
        "zone_name": "Hostel A - First Floor",
        "type": "hostel",
        "base_capacity": 18.0
    },
    {
        "zone_id": 3,
        "sensor_id": "S003",
        "zone_name": "Hostel A - Second Floor",
        "type": "hostel",
        "base_capacity": 16.0
    },
    {
        "zone_id": 4,
        "sensor_id": "S004",
        "zone_name": "Hostel B",
        "type": "hostel",
        "base_capacity": 22.0
    },
    {
        "zone_id": 5,
        "sensor_id": "S005",
        "zone_name": "Laboratory Complex",
        "type": "lab",
        "base_capacity": 15.0
    },
    {
        "zone_id": 6,
        "sensor_id": "S006",
        "zone_name": "Academic Block",
        "type": "academic",
        "base_capacity": 25.0
    },
    {
        "zone_id": 7,
        "sensor_id": "S007",
        "zone_name": "Campus Canteen",
        "type": "canteen",
        "base_capacity": 45.0
    }
]


def get_expected_zone_flow(zone_type: str, hour: int, minute: int, is_weekend: bool) -> float:
    """
    Calculates expected realistic baseline flow rate (in LPM) based on campus zone behavior.
    """
    time_float = hour + (minute / 60.0)

    if zone_type == "hostel":
        # Morning peak (Showers & Washrooms)
        morning_peak_center = 8.5 if is_weekend else 7.25
        morning_factor = np.exp(-0.5 * ((time_float - morning_peak_center) / 1.1) ** 2)

        # Lunch return peak
        lunch_center = 13.0
        lunch_factor = np.exp(-0.5 * ((time_float - lunch_center) / 0.8) ** 2)

        # Evening peak (Post-classes / pre-dinner)
        evening_center = 20.0
        evening_factor = np.exp(-0.5 * ((time_float - evening_center) / 1.4) ** 2)

        # Base night idle: between midnight and 5:30 am
        if 0.0 <= time_float < 5.5:
            idle_flow = 0.3
        elif 9.0 <= time_float < 12.0 and not is_weekend:
            idle_flow = 1.8  # Students in classes
        else:
            idle_flow = 3.5

        flow = idle_flow + (18.0 * morning_factor) + (7.0 * lunch_factor) + (14.0 * evening_factor)
        return max(0.0, float(flow))

    elif zone_type == "lab":
        # Active only between 8:30 AM and 5:30 PM on weekdays
        if is_weekend:
            return 0.1  # Minimal weekend standby
        if 8.5 <= time_float <= 17.5:
            # Active experimental testing flow
            return 9.0 + (3.5 * np.sin(time_float * 1.5))
        return 0.2  # Closed night

    elif zone_type == "academic":
        # Restroom usage concentrated around lecture switch times (hourly intervals 9:00 - 17:00)
        if is_weekend or time_float < 8.5 or time_float > 18.0:
            return 0.1
        # Hourly peak spikes for class dismissals
        minute_in_hour = minute
        break_spike = 12.0 if (minute_in_hour <= 10 or minute_in_hour >= 50) else 2.5
        return break_spike

    elif zone_type == "canteen":
        # Cooking & Dishwashing prep schedule
        breakfast_prep = np.exp(-0.5 * ((time_float - 7.0) / 0.9) ** 2) * 28.0
        lunch_prep = np.exp(-0.5 * ((time_float - 13.0) / 1.2) ** 2) * 42.0
        dinner_prep = np.exp(-0.5 * ((time_float - 19.5) / 1.1) ** 2) * 35.0
        cleaning_peak = np.exp(-0.5 * ((time_float - 21.75) / 0.6) ** 2) * 18.0

        if 23.0 <= time_float or time_float < 5.0:
            return 0.2  # Closed night
        return 2.0 + breakfast_prep + lunch_prep + dinner_prep + cleaning_peak

    return 1.0


def generate_synthetic_dataset(
    days: int = 21,
    interval_minutes: int = 15,
    random_seed: int = 42
) -> pd.DataFrame:
    """
    Generates a realistic multi-week synthetic dataset covering all campus zones.
    Includes normal fluctuations, random sensor noise, brief legitimate spikes,
    and distinct simulated leakage events (hidden pinhole leak, burst, night continuous).
    """
    np.random.seed(random_seed)
    random.seed(random_seed)

    records = []
    start_date = datetime.now() - timedelta(days=days)
    total_steps = (days * 24 * 60) // interval_minutes

    print(f"[INFO] Generating synthetic dataset for {days} days ({total_steps} timestamps per sensor)...")

    for step in range(total_steps):
        current_time = start_date + timedelta(minutes=step * interval_minutes)
        hour = current_time.hour
        minute = current_time.minute
        day_of_week = current_time.weekday()
        is_weekend = (day_of_week >= 5)
        day_num = step // (24 * (60 // interval_minutes))

        for zone in ZONES_CONFIG:
            z_id = zone["zone_id"]
            s_id = zone["sensor_id"]
            z_name = zone["zone_name"]
            z_type = zone["type"]

            # Calculate normal expected flow
            expected_flow = get_expected_zone_flow(z_type, hour, minute, is_weekend)

            # Add Gaussian noise
            noise = np.random.normal(0.0, 0.4 if expected_flow < 2.0 else 1.2)
            actual_flow = max(0.0, expected_flow + noise)

            # Occasional legitimate short flush / wash spike (NOT a leak)
            if random.random() < 0.03 and actual_flow < 3.0:
                actual_flow += random.uniform(3.0, 6.0)

            is_leak = 0

            # -------------------------------------------------------------
            # SIMULATED ANOMALY SCENARIOS (Ground Truth labels for training)
            # -------------------------------------------------------------
            # Scenario 1: Hidden continuous pipe trickle in Hostel A First Floor (S002)
            # Occurring late night (01:00 - 05:00) during Days 14 to 17
            if s_id == "S002" and 14 <= day_num <= 17 and 1 <= hour <= 5:
                leak_flow = random.uniform(5.5, 8.5)  # Steady abnormal night trickle
                actual_flow += leak_flow
                is_leak = 1

            # Scenario 2: Main pipe burst / severe joint rupture in Hostel B (S004)
            # Occurring on Day 9 between 14:00 and 22:00
            elif s_id == "S004" and day_num == 9 and 14 <= hour <= 22:
                burst_flow = random.uniform(22.0, 32.0)
                actual_flow += burst_flow
                is_leak = 1

            # Scenario 3: Lab washroom tap left running overnight in Laboratory (S005)
            # Occurring on Day 6 between 22:00 and 06:00
            elif s_id == "S005" and day_num == 6 and (hour >= 22 or hour <= 6):
                tap_leak = random.uniform(7.0, 11.0)
                actual_flow += tap_leak
                is_leak = 1

            # Scenario 4: Canteen kitchen valve failure overnight in Canteen (S007)
            # Occurring on Day 18 between 00:00 and 04:30
            elif s_id == "S007" and day_num == 18 and 0 <= hour <= 4:
                valve_leak = random.uniform(14.0, 19.0)
                actual_flow += valve_leak
                is_leak = 1

            actual_flow = round(actual_flow, 2)
            duration_sec = interval_minutes * 60
            volume_l = round(actual_flow * (duration_sec / 60.0), 2)

            records.append({
                "timestamp": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "sensor_id": s_id,
                "zone_id": z_id,
                "zone_name": z_name,
                "flow_rate_lpm": actual_flow,
                "duration_seconds": duration_sec,
                "volume_liters": volume_l,
                "hour": hour,
                "day_of_week": day_of_week,
                "is_simulated_leak": is_leak
            })

    df = pd.DataFrame(records)
    print(f"[INFO] Generated {len(df)} total records. Simulated leak events: {df['is_simulated_leak'].sum()} ({df['is_simulated_leak'].mean()*100:.2f}%).")
    return df


def save_synthetic_dataset(output_path: str = str(RAW_DATA_PATH)) -> str:
    """Generates and saves the synthetic dataset to CSV."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df = generate_synthetic_dataset(days=21, interval_minutes=15)
    df.to_csv(output_path, index=False)
    print(f"[SUCCESS] Synthetic dataset written to: {output_path}")
    return output_path


if __name__ == "__main__":
    save_synthetic_dataset()
