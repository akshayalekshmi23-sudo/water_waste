# AquaGuard AI – Intelligent Detection & Localization of Hidden Water Leakage in Institutional Campuses

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com)
[![Scikit-Learn](https://img.shields.io/badge/ML-Isolation%20Forest-F7931E.svg)](https://scikit-learn.org)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20Vite-61DAFB.svg)](https://vitejs.dev)
[![Status](https://img.shields.io/badge/Prototype-Runnable%20PoC-success.svg)](#)

> **IMPORTANT TRUTHFULNESS NOTICE:**  
> This prototype currently runs in **SIMULATION MODE using SYNTHETIC SENSOR DATA**. It demonstrates algorithmic feasibility, behavioral baseline computation, Isolation Forest anomaly scoring, and zone localization prior to physical hardware deployment. It must **not** be presented as detecting physical leakage from real campus pipes until connected to physical ESP32 flow sensors.

---

## 1. Project Overview & Problem Statement

Educational institutions consume vast quantities of municipal water across student residencies (hostels), laboratory complexes, dining facilities, and lecture halls. 

### The Problem
Traditional water monitoring setups either:
1. Rely on a **single campus-wide meter** (unable to pinpoint which building or floor is losing water), or
2. Use **fixed universal thresholds** (e.g. `flow > 25 LPM = alert`). Fixed thresholds cause catastrophic failure in institutional settings:
   - A flow of **20 LPM** is completely normal in a 300-student hostel during morning rush (07:30 AM).
   - The same **20 LPM** flow in an Academic Block at 02:30 AM is a catastrophic pipe burst or running restroom valve.
   - A continuous **5 LPM** underground pinhole leak never breaches a 25 LPM threshold, wasting tens of thousands of liters of treated water every week.

### The AquaGuard AI Solution
AquaGuard AI establishes **zone-specific behavioral baselines** combined with **temporal machine learning anomaly detection** (Isolation Forest) and **contextual physics rules**. It understands normal diurnal usage rhythms for each campus zone, localizes anomalies to the probable affected zone, calculates severity scores (0–100), and alerts maintenance personnel with clear diagnostic reasoning.

---

## 2. Key Innovation: Contextual Behavioral Baselines

Instead of asking *"Is flow rate high?"*, AquaGuard AI evaluates:
$$\text{Final Anomaly Score} = w_1 S_{\text{ML}} + w_2 S_{\text{BaselineDev}} + w_3 S_{\text{Duration}} + w_4 S_{\text{UnusualTime}}$$

```
┌────────────────────────────────────────────────────────────────────────┐
│ AquaGuard AI Anomaly Fusion Engine                                     │
├────────────────────────────┬───────────────────────────────────────────┤
│ 1. ML Isolation Forest     │ Detects multidimensional outlier feature  │
│    Anomaly Score (S_ML)    │ vectors (flow, rolling mean/std, hour).   │
├────────────────────────────┼───────────────────────────────────────────┤
│ 2. Contextual Baseline     │ Z-score deviation above hourly mean:      │
│    Deviation (S_dev)       │ Z = (Flow - μ_zone,hour) / σ_zone,hour    │
├────────────────────────────┼───────────────────────────────────────────┤
│ 3. Continuous Duration     │ Sustained non-zero flow escalates score   │
│    Factor (S_dur)          │ (distinguishes short flush vs pipe leak). │
├────────────────────────────┼───────────────────────────────────────────┤
│ 4. Unusual Time Rhythm     │ Off-peak / deep night flow multiplier     │
│    Factor (S_time)         │ (penalizes unexpected 02:00 AM flow).     │
└────────────────────────────┴───────────────────────────────────────────┘
```

### Anomaly Score Scale & Classification
- **0 – 30: NORMAL** (Flow complies with zone diurnal baseline)
- **31 – 55: WATCH** (Mild elevation above baseline; trend is tracked)
- **56 – 75: POSSIBLE LEAK** (Abnormal continuous flow or significant off-peak deviation; Warning alert triggered)
- **76 – 100: SEVERE LEAK** (Critical continuous pipe loss or burst; Critical alert dispatched)

---

## 3. Campus Zone Hierarchy & Virtual Sensors

AquaGuard AI organizes campus infrastructure into a hierarchical tree:

```
Institutional Campus
├── Hostel A
│   ├── Ground Floor       ── [Sensor S001]
│   ├── First Floor        ── [Sensor S002]  <-- Target for 2-Minute Demo Leak
│   └── Second Floor       ── [Sensor S003]
├── Hostel B               ── [Sensor S004]
├── Laboratory Complex     ── [Sensor S005]
├── Academic Block         ── [Sensor S006]
└── Campus Canteen         ── [Sensor S007]
```

---

## 4. System Architecture

```
                       [ SIMULATION ENGINE ]             [ FUTURE HARDWARE ]
                     (Multi-zone synthetic)          (ESP32 + YF-S201 Sensor)
                                │                                │
                                └───► POST /api/sensor-data ◄────┘
                                              │
                                              ▼
                             ┌─────────────────────────────────┐
                             │       FastAPI REST Backend      │
                             │   (Pydantic Schema Validation)  │
                             └────────────────┬────────────────┘
                                              │
                      ┌───────────────────────┴───────────────────────┐
                      ▼                                               ▼
         ┌─────────────────────────┐                     ┌─────────────────────────┐
         │   SQLite Database       │                     │ Machine Learning Engine │
         │   (SQLAlchemy ORM)      │                     │ (Isolation Forest +     │
         │ - zones      - readings │                     │  Contextual Baselines)  │
         │ - sensors    - alerts   │                     └────────────┬────────────┘
         │ - anomalies             │                                  │
         └─────────────────────────┘                                  ▼
                      ▲                                  ┌─────────────────────────┐
                      │                                  │  Alert & Classification │
                      └──────────────────────────────────┤  0-30:   NORMAL         │
                                                         │  31-55:  WATCH          │
                                                         │  56-75:  POSSIBLE LEAK  │
                                                         │  76-100: SEVERE LEAK    │
                                                         └────────────┬────────────┘
                                                                      │
                                                                      ▼
                                                         ┌─────────────────────────┐
                                                         │   React + Vite UI       │
                                                         │ - Real-time Telemetry   │
                                                         │ - Risk Localization     │
                                                         │ - 2-Min Demo Controls   │
                                                         └─────────────────────────┘
```

---

## 5. Technology Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic v2
- **Database & ORM:** SQLite 3, SQLAlchemy 2.0
- **Data Science & ML:** Scikit-learn (Isolation Forest), Pandas, NumPy, Joblib
- **Testing:** Pytest, HTTPX TestClient
- **Frontend:** React 18, Vite 5, Recharts, Lucide Icons, Custom Responsive CSS
- **Future IoT Hardware:** ESP32 DevKit V1, YF-S201 Hall-Effect Flow Sensor

---

## 6. Project Structure

```
water_waste/
├── README.md                          # Comprehensive documentation & presentation guide
├── .gitignore                         # Standard git ignore definitions
│
├── backend/
│   ├── requirements.txt               # Locked Python dependencies
│   ├── .env.example                   # Environment configuration template
│   ├── .env                           # Active environment settings
│   │
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI entrypoint & lifecycle manager
│   │   ├── config.py                  # Pydantic settings & file paths
│   │   ├── database.py                # SQLite engine & table auto-seeder
│   │   ├── models.py                  # SQLAlchemy entities (Zone, Sensor, Reading, etc.)
│   │   ├── schemas.py                 # Pydantic v2 request/response contracts
│   │   │
│   │   ├── api/
│   │   │   ├── sensor_routes.py       # Ingestion endpoint (ESP32 / Simulator)
│   │   │   ├── dashboard_routes.py    # Summary metrics, charts, & zone matrix
│   │   │   ├── alert_routes.py        # Alert query & acknowledgment
│   │   │   └── zone_routes.py         # Zone registry & simulation orchestration
│   │   │
│   │   ├── services/
│   │   │   ├── anomaly_service.py     # Evaluation orchestration & persistence
│   │   │   ├── baseline_service.py    # Statistical baseline access
│   │   │   ├── alert_service.py       # Alert creation & deduplication
│   │   │   └── simulation_service.py  # Thread-safe multi-sensor telemetry streamer
│   │   │
│   │   ├── ml/
│   │   │   ├── model_utils.py         # Feature engineering & score fusion logic
│   │   │   ├── train_model.py         # Isolation Forest training pipeline
│   │   │   └── predict.py             # Live inference singleton
│   │   │
│   │   └── utils/
│   │       └── data_generator.py      # Realistic synthetic dataset generator
│   │
│   ├── data/
│   │   ├── raw/                       # water_usage.csv (>14,000 synthetic records)
│   │   └── processed/
│   │
│   ├── models/
│   │   ├── isolation_forest.joblib    # Serialized trained model
│   │   └── baseline_stats.json        # Zone-by-hour statistical profiles
│   │
│   └── tests/
│       ├── __init__.py
│       └── test_aquaguard.py          # Pytest automated test suite
│
├── frontend/
│   ├── package.json                   # Node npm dependencies
│   ├── vite.config.js                 # Vite dev server & proxy settings
│   ├── index.html                     # HTML root template
│   └── src/
│       ├── main.jsx                   # React DOM entrypoint
│       ├── App.jsx                    # Root view
│       ├── api/
│       │   └── api.js                 # API client wrapper
│       ├── components/
│       │   ├── Dashboard.jsx          # Main executive dashboard
│       │   ├── ZoneCard.jsx           # 4 KPI metric cards
│       │   ├── FlowChart.jsx          # Live flow telemetry line chart
│       │   ├── AnomalyChart.jsx       # Zone baseline vs anomaly chart
│       │   ├── ZoneTable.jsx          # Anomaly localization status table
│       │   ├── AlertPanel.jsx         # Real-time maintenance alert drawer
│       │   ├── SystemStatus.jsx       # System health & simulator badges
│       │   └── HardwareModal.jsx      # ESP32 wiring and Arduino C++ guide
│       └── styles/
│           └── global.css             # High-contrast engineering dark UI
│
└── scripts/
    └── run_demo.py                    # Automated 2-minute CLI demonstration script
```

---

## 7. Installation & Setup on Windows

### Prerequisites
- **Python 3.10+** (Confirm with: `python --version`)
- **Node.js v18+ and npm** (Confirm with: `node --version` and `npm --version`)

---

### Step 1: Backend Setup

Open a PowerShell or Command Prompt terminal:

```powershell
# Navigate to project backend
cd C:\Users\<YOUR_USERNAME>\Documents\water_waste\backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Upgrade pip
python -m pip install --upgrade pip

# Install all backend dependencies
pip install -r requirements.txt
```

---

### Step 2: Synthetic Dataset Generation & Model Training

You can manually generate the 14,000+ record synthetic dataset and train the model before launching the server:

```powershell
# In the active backend virtual environment:
python app/utils/data_generator.py
python app/ml/train_model.py
```

*(Note: If you skip this, the backend automatically generates the dataset and trains the initial model during startup).*

---

### Step 3: Run the Backend Server

```powershell
# In the active backend virtual environment:
uvicorn app.main:app --reload --port 8000
```

- **Backend API:** `http://localhost:8000`
- **Interactive Swagger Docs:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/api/health`

---

### Step 4: Frontend Setup

Open a **second** PowerShell terminal:

```powershell
# Navigate to project frontend
cd C:\Users\<YOUR_USERNAME>\Documents\water_waste\frontend

# Install npm dependencies
npm install

# Start Vite development server
npm run dev
```

- **Frontend Dashboard:** `http://localhost:5173`

*(If port 5173 is occupied, Vite will automatically select port 5174; you can also specify `npm run dev -- --port 3000`).*

---

## 8. Running Automated Tests

AquaGuard AI includes an automated test suite verifying database tables, sensor validation rules, anomaly calculations, alert generation, and simulation controls:

```powershell
# In the backend terminal (with venv active):
cd C:\Users\<YOUR_USERNAME>\Documents\water_waste\backend
pytest -v
```

All tests will execute and report passing status.

---

## 9. Reproducible 2-Minute Demonstration Scenario

Follow this exact script for college project reviews and faculty evaluations:

### Step 1: Establish Nominal Baseline
1. Open the dashboard at `http://localhost:5173`.
2. Notice the top banner: **`SIMULATION MODE – SYNTHETIC SENSOR DATA`**.
3. Click **"Start Simulation"** (green button).
4. Watch the **Live Flow Telemetry** chart begin streaming readings every 2.5 seconds.
5. All 7 campus zones show status **`NORMAL`** (Anomaly score < 30).
6. Point out: Canteen has 25+ LPM and Hostels have 15+ LPM, but **zero alerts** are triggered because the model understands these match the normal hourly baseline!

### Step 2: Inject Controlled Hidden Leak
1. Click the red button: **`Generate Leakage Event (Hostel A - 1st Floor)`**.
2. This injects an abnormal continuous flow (+16.5 LPM) specifically into sensor `S002` (Hostel A – First Floor).

### Step 3: Observe Real-Time Detection & Localization
1. Within 2 ticks (3–5 seconds), observe the **Hostel A 1F** line spike in the telemetry chart.
2. In the **Zone Status Table**, Hostel A – First Floor moves to the top row:
   - Anomaly Score escalates: `22 -> 68 (POSSIBLE LEAK) -> 82 (SEVERE LEAK)`.
   - Probable Affected Zone indicator updates: **Hostel A – First Floor**.
   - Diagnostic Reason displays: *"Continuous abnormal flow (17.8 LPM) during off-peak period. Significant deviation (+28.4σ) from expected baseline."*

### Step 4: Verify Maintenance Alert Dispatch
1. An alert appears in the **Campus Leakage Alerts** panel:
   - Severity: `CRITICAL`
   - Zone: `Hostel A - First Floor`
   - Message details the abnormal volume and cause.
2. Click **"Acknowledge"** to show alert lifecycle management.

### Step 5: Return to Normal Operation
1. Click **"Clear Injected Leak"** (amber button).
2. Within 2 ticks, flows return to baseline, anomaly scores subside to `< 30`, and status returns to `NORMAL`.

---

## 10. Automated CLI Demo Script

Alternatively, you can run the entire 2-minute demonstration automated directly in PowerShell without touching the browser:

```powershell
cd C:\Users\<YOUR_USERNAME>\Documents\water_waste
python scripts/run_demo.py
```

---

## 11. REST API Contract & Hardware Integration

AquaGuard AI is ready for physical hardware. The exact same API endpoint used by the software simulator accepts real-world ESP32 telemetry.

### Physical Ingestion Endpoint
- **Method:** `POST /api/sensor-data`
- **Request Body:**
```json
{
  "sensor_id": "S001",
  "flow_rate_lpm": 14.25,
  "duration_seconds": 15.0
}
```

### Response:
```json
{
  "status": "success",
  "reading_id": 412,
  "sensor_id": "S001",
  "evaluation": {
    "anomaly_score": 24.1,
    "status": "NORMAL",
    "reason": "Flow rate matches expected behavioral baseline.",
    "alert_triggered": false
  }
}
```

---

## 12. Future Physical Hardware Specification

When deploying physical sensors to campus pipelines:

### Hardware List:
1. **ESP32 DevKit V1:** Dual-core 32-bit MCU with 2.4 GHz 802.11 b/g/n Wi-Fi.
2. **YF-S201 Water Flow Sensor:** Hall-effect turbine sensor (1/2" inline thread, 1–30 LPM, 450 pulses/liter).
3. **Resistor Voltage Divider:** 1kΩ and 2kΩ resistors to step down 5V sensor pulses to 3.3V GPIO.

### Schematic:
```
  YF-S201 Sensor              ESP32 DevKit V1
 ┌──────────────┐            ┌────────────────┐
 │ Red (5V)     ├───────────►│ VIN (5V Supply)│
 │ Black (GND)  ├───────────►│ GND            │
 │ Yellow (Data)├──[1kΩ]────►│ GPIO 4 (INT)   │
 └──────────────┘    │       └────────────────┘
                   [2kΩ]
                     │
                    GND
```

A complete Arduino C++ client is accessible directly in the web dashboard under the **"ESP32 Hardware Guide"** modal.

---

## 13. Limitations & Future Improvements

- **Current Prototype Scope:** Evaluated using synthetic demonstration data simulating campus behavioral patterns.
- **Future Physical Calibration:** Sensor pulse calibration (`Q = f / 7.5`) will require physical tank calibration when deployed.
- **Acoustic / Vibration Sensor Fusion:** Future hardware iterations can add piezoelectric contact microphones to detect pipe cavitation and pinpoint leaks within smaller pipe segments.
- **Automated Solenoid Cut-off:** Backend alerts can trigger relay-driven motorized ball valves to isolate leaking zones automatically.

---

## 14. Academic & Innovation Summary

| Traditional Water Loggers | AquaGuard AI |
|---|---|
| Single bulk meter at campus boundary | Multi-zone hierarchical sub-metering |
| Fixed universal threshold (e.g. `flow > 25 LPM`) | Dynamic baseline learned per zone & time |
| Ignores night-time trickles & slow leaks | Flags persistent off-peak continuous flows |
| Requires manual inspection of entire campus | Localizes leak directly to specific building & floor |

