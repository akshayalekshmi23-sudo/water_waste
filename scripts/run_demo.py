"""
AquaGuard AI - Interactive Command-Line Demo Runner.
Simulates a full 2-minute demonstration flow directly in the terminal:
1. Verifies backend health.
2. Displays nominal campus baseline water flow.
3. Injects a hidden leak into Hostel A - First Floor (S002).
4. Watches anomaly score escalate from NORMAL -> SEVERE LEAK.
5. Displays localized zone alert and diagnostic reasoning.
"""

import sys
import time
import requests

API_BASE = "http://localhost:8000/api"


def print_banner(text: str):
    print("\n" + "=" * 65)
    print(f" {text}")
    print("=" * 65)


def run_demo():
    print_banner("AQUAGUARD AI – AUTOMATED 2-MINUTE DEMONSTRATION")
    print("Notice: Running in SIMULATION MODE – SYNTHETIC SENSOR DATA")
    print("Connecting to backend at:", API_BASE)

    # Step 1: Health check
    try:
        r = requests.get(f"{API_BASE}/health", timeout=5)
        if r.status_code != 200:
            print(f"[ERROR] Backend returned non-200 status: {r.status_code}")
            return
        print("[STEP 1] Backend is healthy and operational.")
    except Exception as e:
        print(f"[ERROR] Could not connect to backend at {API_BASE}.")
        print("Please start the backend first using: uvicorn app.main:app --reload --port 8000")
        return

    # Step 2: Start Simulation
    print_banner("STEP 2: Starting Normal Campus Simulation")
    requests.post(f"{API_BASE}/alerts/clear-all")
    requests.post(f"{API_BASE}/simulation/clear-leak")
    requests.post(f"{API_BASE}/simulation/start", json={"interval_seconds": 1.5})
    print("[INFO] Simulation active. Monitoring campus baseline across 7 zones...")
    time.sleep(3)

    # Fetch initial dashboard summary
    r_sum = requests.get(f"{API_BASE}/dashboard/summary").json()
    print(f"Current System Status : {r_sum['current_system_status']}")
    print(f"Active Alerts         : {r_sum['active_alerts_count']}")
    print(f"Monitored Zones       : {r_sum['monitored_zones_count']}")

    # Step 3: Trigger Controlled Hidden Leak
    print_banner("STEP 3: Triggering Controlled Simulated Leak")
    target_sensor = "S002"
    target_zone = "Hostel A - First Floor"
    print(f"[ACTION] Injecting continuous abnormal flow (+16.5 LPM) into {target_zone} ({target_sensor})...")
    requests.post(f"{API_BASE}/simulation/leak-event", json={
        "sensor_id": target_sensor,
        "severity": "SEVERE",
        "abnormal_flow_lpm": 16.5
    })

    # Step 4: Watch Anomaly Escalation
    print_banner("STEP 4: Observing Anomaly Detection & Zone Localization")
    print("Polling telemetry updates...")
    
    detected = False
    for attempt in range(8):
        time.sleep(2)
        r_zones = requests.get(f"{API_BASE}/dashboard/zone-status").json()
        target_info = next((z for z in r_zones if z["sensor_code"] == target_sensor), None)

        if target_info:
            score = target_info["anomaly_score"]
            status = target_info["status"]
            flow = target_info["current_flow_lpm"]
            print(f"  [Tick {attempt+1}] {target_zone} -> Flow: {flow} LPM | Score: {score}/100 | Status: {status}")

            if score >= 56.0:
                detected = True
                print("\n[SUCCESS] Anomaly detected by AquaGuard AI algorithm!")
                print(f"Probable Affected Zone : {target_info['zone_name']} ({target_info['building']} - {target_info['floor']})")
                print(f"Assigned Severity      : {status}")
                print(f"Diagnostic Reason      : {target_info['diagnostic_reason']}")
                break

    # Step 5: Check Alerts
    print_banner("STEP 5: Maintenance Alert Generated")
    r_alerts = requests.get(f"{API_BASE}/alerts?active_only=true").json()
    if r_alerts:
        alert = r_alerts[0]
        print(f"Alert ID    : #{alert['id']}")
        print(f"Severity    : {alert['severity']}")
        print(f"Zone Target : {alert['zone_name']}")
        print(f"Message     : {alert['message']}")
        print(f"Timestamp   : {alert['created_at']}")
    else:
        print("[WARN] No active alert found yet.")

    print_banner("DEMONSTRATION COMPLETE")
    print("Summary of Innovations Demonstrated:")
    print(" 1. Learned normal behavioral profile per zone without universal threshold.")
    print(" 2. Detected anomalous continuous flow during non-peak period.")
    print(" 3. Localized the probable anomaly directly to Hostel A - First Floor.")
    print(" 4. Generated prioritized alert for institutional maintenance.")
    print("\nNext: Open the web dashboard at http://localhost:5173 to view live charts!")


if __name__ == "__main__":
    run_demo()
