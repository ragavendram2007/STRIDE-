# STRIDE — Sub-surface Trench & Road Integrity Detection Ecosystem

A sensor-trust-aware, vehicle-specific road-risk intelligence platform combining subsurface trench & flood telemetry (**TerraProbe Sentinel Tile v1.0**), a FastAPI + NetworkX + SQLite intelligence backend, and a React command-centre dashboard.

---

## 1. Theme and Problem

**Theme:** Smart Urban Infrastructure, Disaster Resilience & Road Safety

Heavy rainfall, drainage failures, and hidden subsurface soil erosion create dangerous road cavities, sinkholes, and flooded corridors—often invisible beneath standing water. Traditional road-monitoring systems suffer from three critical flaws:
- **False-Safe Blind Spots:** Missing, offline, or faulty sensor readings are frequently treated as `0` (safe), silently marking unmonitored roads as `SAFE`.
- **One-Size-Fits-All Alerts:** A flooded or undermined road poses vastly different risks to a two-wheeler, passenger car, heavy truck, and emergency ambulance.
- **No Trust Diagnostics:** Hardware states such as low-power `DEEP_SLEEP` or a normally-open micro-switch (`OPEN`) are often misclassified without configurable sensor semantics.

---

## 2. Solution Overview

**STRIDE** detects surface flooding and subsurface trench/void hazards while explicitly modeling **sensor reliability and uncertainty**.

### What It Does
- **Ingests & Adapts Hardware Telemetry:** Normalizes discrete states (`EXTENDED`/`RETRACTED`, `OPEN`/`CLOSED`/`FAULT`, `DRY`/`WET`, `DEEP_SLEEP`/`ACTIVE`) and optional numerical measurements from the **TerraProbe Sentinel Tile v1.0** simulator without fabricating missing numbers.
- **Sensor-Trust-Aware Risk Scoring:** Computes `0–100` hazard scores and `SAFE` / `WARNING` / `DANGER` / `UNKNOWN` classifications; unmonitored or faulted roads never silently become `SAFE`.
- **Vehicle-Specific Risk & Speed Advisories:** Evaluates separate risks and experimental speed advisories for **Two-wheelers**, **Cars**, **Heavy vehicles**, and **Ambulances**.
- **Risk-Aware NetworkX Routing:** Compares shortest-distance vs lowest-risk routes and enforces a conservative routing policy for ambulances (avoiding `DANGER`, high-risk, and `UNKNOWN` segments when alternatives exist).
- **Municipal Repair Prioritisation & Erosion Forecasting:** Ranks inspection priorities (without letting missing sensors lower priority) and tracks historical deterioration trends in SQLite.

### Who Uses It
- **Municipal & Road Maintenance Teams:** Prioritize inspections, monitor sensor health, and track progressive erosion.
- **Emergency Dispatch & Ambulances:** Plan conservative routes that avoid hazardous or unmonitored corridors.
- **Drivers & Two-Wheeler Riders:** Receive clear, vehicle-specific speed advisories and browser-based Web Speech voice alerts.

---

## 3. How It Works

### System Architecture

```text
┌────────────────────────────────────┐
│  TerraProbe Sentinel Tile v1.0     │  (External Hardware Simulator)
│  - Spring Plunger Rod              │
│  - Internal Micro-Switch           │
│  - Flood / Ultrasonic Sensor       │
│  - ESP32 Power & Battery           │
└─────────────────┬──────────────────┘
                  │ HTTP POST /api/sensor-data
                  ▼
┌────────────────────────────────────┐
│  STRIDE Intelligence Backend       │  (FastAPI + SQLite + NetworkX)
│  1. TerraProbe Adapter             │
│  2. Sensor Failure & Trust Engine  │
│  3. Sensor-Trust-Aware Risk Engine │
│  4. Vehicle-Specific Risk Engine   │
│  5. Flood-Adaptive Speed Advisor   │
│  6. Progressive Erosion Forecast   │
│  7. NetworkX Routing & Repair Rank │
└─────────────────┬──────────────────┘
                  │ REST API (JSON / CORS)
                  ▼
┌────────────────────────────────────┐
│  STRIDE Command Platform           │  (React + Vite + Tailwind + Recharts)
│  - Command Center (/)              │
│  - Intelligent Routing (/routing)  │
│  - Municipal Intel (/municipal)    │
│  - Rider Safety (/rider)           │
│  - Sensor Intel (/sensors)         │
└────────────────────────────────────┘
```

### Core Components
- **Backend (`backend/`):** Python 3.11+, FastAPI, Pydantic, SQLAlchemy (SQLite), NumPy, Pandas, NetworkX, Uvicorn, Pytest.
- **Frontend (`frontend/`):** React 18, Vite, Tailwind CSS (Espresso Oak & Cashmere Taupe theme), React Router, Axios, Lucide React, Recharts, Web Speech API.
- **Integration (`integration/`):** `terraprobe_bridge.py` CLI/Python forwarder and `validate_e2e_scenarios.py` test runner.

---

## 4. Setup and Run

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm

### Step 1 — Start the Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Backend API Root:** `http://127.0.0.1:8000/`
- **Swagger Docs:** `http://127.0.0.1:8000/docs`

### Step 2 — Start the Frontend

```powershell
cd frontend
npm install
npm run dev
```

- **Web Application:** `http://127.0.0.1:5173/`

### Step 3 — Connect Simulator / Run E2E Bridge

```powershell
cd integration
..\backend\.venv\Scripts\python.exe .\validate_e2e_scenarios.py
```

Or forward a simulator JSON payload file:

```powershell
..\backend\.venv\Scripts\python.exe .\terraprobe_bridge.py --file payload.json
```

---

## 5. Data or Components

### Datasets & Simulated Network
- **Simulated Road Network (`road_network_seed.py`):** 10 connected road segments (`R001`–`R010`) across 7 intersection nodes (`N1`–`N7`) with configurable segment length and pre-existing structural weakness.
- **Initial Telemetry Coverage:** `R001`–`R008` are seeded with representative stored readings (`SAFE`, `WARNING`, `DANGER`, `PARTIAL`, `FAULTY`), while `R009` and `R010` remain unmonitored (`OFFLINE` / `UNKNOWN`) to demonstrate anti-false-safe behavior.
- **Historical Storage:** Persisted in SQLite (`stride.db`) across tables for `sensor_readings`, `sensor_reliability_history`, `risk_analysis_history`, `vehicle_risk_history`, `speed_recommendation_history`, `forecast_history`, `routing_results`, and `repair_priority_history`.

### Hardware / Simulator Components (TerraProbe Sentinel Tile v1.0)

| Component | Role in Tile | Output / Signal | Est. Prototype Cost (INR) |
|---|---|---|---|
| ESP32 Microcontroller | Telemetry processing & `ACTIVE`/`DEEP_SLEEP` control | Node status, power mode | ~450 |
| Spring Plunger Rod + Internal Micro-Switch | Mechanical subsurface trench/void detection | `EXTENDED`/`RETRACTED`, `OPEN`/`CLOSED`/`FAULT` | ~150 |
| Ultrasonic / Flood Water Sensor | Surface water detection & depth (when available) | `DRY`/`WET`, `water_depth_cm` | ~180 |
| Li-Po Battery & Power Circuit | Field power & battery telemetry | `battery_percent` | ~300 |
| Tile Enclosure & Springs | Roadbed mechanical housing | Structural assembly | ~220 |

*(Prototype component costs are approximate hackathon estimates for a single TerraProbe Sentinel Tile v1.0 unit.)*

---

## 6. Results

### Automated Backend Tests (`pytest -v`)
- **15 / 15 tests passing** (`0.68s`–`1.23s`), proving:
  - Missing sensor readings never classify a road as `SAFE`.
  - A `FAULT` flood sensor is never assumed `DRY`.
  - `OPEN` micro-switch is not auto-treated as a fault; `DEEP_SLEEP` is not proof of safety.
  - Different vehicles receive distinct risk scores and speed advisories.
  - Erosion forecasting returns `INSUFFICIENT HISTORICAL DATA` when fewer than 4 observations exist.
  - Ambulance routing avoids `DANGER` and `UNKNOWN` roads when safe alternatives exist.
  - Invalid telemetry (e.g., negative water depth, battery `> 100%`) is rejected with HTTP `422`.

### End-to-End Simulator Validation (8 Scenarios on `R001`)

| Scenario | Hazard Score & Level | Sensor Trust & Confidence | Vehicle Risk (`2W / Car / HV / Amb`) |
|---|---|---|---|
| 1. Normal dry-road | `3.8` (`SAFE`) | `TRUSTED` (`1.0`) | `LOW / LOW / LOW / LOW` |
| 2. Rain and flood (`18 cm`) | `37.5` (`WARNING`) | `TRUSTED` (`1.0`) | `MEDIUM / LOW / MEDIUM / MEDIUM` |
| 3. Trench + flood (`24 cm`) | `88.3` (`DANGER`) | `PARTIAL` (`0.95`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` |
| 4. Micro-switch `FAULT` | `65.8` (`DANGER`) | `FAULTY` (`0.35`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` |
| 5. Flood sensor unavailable (`null`) | `26.9` (`WARNING`) | `PARTIAL` (`0.62`) | `MEDIUM / LOW / LOW / LOW` |
| 6. ESP32 `OFFLINE` | `71.0` (`UNKNOWN`) | `OFFLINE` (`0.0`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` |
| 7. Low battery (`12%`) | `6.0` (`SAFE`) | `PARTIAL` (`0.85`) | `LOW / LOW / LOW / LOW` |
| 8. Recovery to normal | `3.8` (`SAFE`) | `TRUSTED` (`1.0`) | `LOW / LOW / LOW / LOW` |

### Frontend Build & Browser Verification
- **Vite Production Build (`npm run build`):** Succeeded in `13.12s` with 0 errors.
- **Live Browser QA:** All 5 pages verified with 0 console errors and 0 failed HTTP requests.

### Where It Fails / Current Limitations
- **Simulation Assumptions:** Risk weights, vehicle vulnerability profiles, speed advisories, and linear erosion slopes are configurable simulation assumptions—not scientifically calibrated civil-engineering or certified road-safety limits.
- **Abstract Network Topology:** NetworkX nodes (`N1`–`N7`) are schematic graph nodes without GPS coordinates or live traffic feeds.
- **Polling vs Real-Time Push:** Dashboard updates use 30-second polling and a manual Refresh button rather than WebSockets.
- **Forecasting History Requirement:** Erosion trend estimation intentionally refuses to predict when fewer than `MIN_FORECAST_POINTS` (`4`) historical readings are stored.

---

## 7. Demo and Pitch Links

- **Live Demo Video:** *Add video link here (e.g., YouTube / Google Drive)*
- **Pitch Deck:** *Add presentation deck link here*
- **GitHub Repository:** https://github.com/ragavendram2007/STRIDE-

---

## 8. Team

| Member | Role & Contributions |
|---|---|
| **Ragavendra M** | System Architecture, FastAPI Intelligence Backend (Sensor Trust, Risk, Vehicle Risk, Speed Advisory, Erosion Forecast, NetworkX Routing, Repair Priority), SQLite Persistence, React Command Platform, E2E Integration |
| **Hardware / Simulator Teammate** | TerraProbe Sentinel Tile v1.0 Hardware Simulation & Sensor Logic |
