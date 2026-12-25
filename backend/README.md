# STRIDE — Sub-surface Trench & Road Integrity Detection Ecosystem
## Part 1: Intelligence Backend

A modular, sensor-trust-aware, vehicle-specific road-risk intelligence backend built with **FastAPI**, **SQLAlchemy (SQLite)**, **Pydantic**, **NumPy**, **Pandas**, and **NetworkX**.

> **Disclaimer:** All risk weights, thresholds, vehicle vulnerability profiles, speed advisories, and deterioration forecasts are **configurable simulation assumptions** for hackathon prototyping. They are not scientifically calibrated or certified road-safety limits.

---

## Key Capabilities

1. **TerraProbe Sentinel Tile v1.0 Adapter (`app/adapters/terraprobe_adapter.py`)**
   - Maps discrete hardware simulator states (`EXTENDED`/`RETRACTED`, `OPEN`/`CLOSED`/`FAULT`, `DRY`/`WET`, `DEEP_SLEEP`/`ACTIVE`) and optional numerical measurements (`water_depth_cm`, `probe_depth_cm`, `battery_percent`).
   - Ignores visualization-only settings such as `xray_cutaway_view`.
   - Never fabricates missing numerical readings (`null` stays `None`).
   - Includes a ready-to-wire `adapt_mqtt_message` hook for future MQTT integration.

2. **Sensor Failure & Trust Engine (`app/engines/sensor_trust_engine.py`)**
   - Detects missing fields, stale readings, low battery, sensor faults/offline states, repeated frozen readings, sudden unrealistic jumps, and contradictory combinations.
   - Enforces configurable switch semantics (`OPEN` is not treated as a fault; `DEEP_SLEEP` is not proof of safety).

3. **Sensor-Trust-Aware Risk Engine (`app/engines/risk_engine.py`)**
   - Core STRIDE principle: **a road with unavailable monitoring never silently becomes `SAFE`**.
   - Distinguishes a confirmed `DRY` road from an unavailable/faulted flood sensor.

4. **Vehicle-Specific Risk & Flood-Adaptive Speed Advisor (`app/engines/vehicle_risk_engine.py`, `app/engines/speed_advisor.py`)**
   - Computes distinct risk scores and speed advisories for `two_wheeler`, `car`, `heavy_vehicle`, and `ambulance`.

5. **Progressive Erosion Forecasting (`app/engines/erosion_forecast.py`)**
   - Separates actual SQLite observations from simulated linear trend estimates.
   - Returns `"INSUFFICIENT HISTORICAL DATA"` when fewer than `MIN_FORECAST_POINTS` readings exist.

6. **NetworkX Road-Network Routing & Municipal Repair Prioritisation (`app/engines/routing_engine.py`, `app/engines/repair_priority.py`)**
   - Compares shortest-distance vs lowest-risk routes across a 10-segment simulated network (`N1`–`N7`).
   - Enforces conservative ambulance routing (avoids `DANGER`, high-risk, and `UNKNOWN` roads when alternatives exist).
   - Ranks municipal inspection/repair priorities without letting missing sensor readings lower a road's priority.

---

## Installation (Windows / VS Code)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running the Server

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **API Root:** `http://127.0.0.1:8000/`
- **Swagger UI:** `http://127.0.0.1:8000/docs`

## Running Tests

```powershell
pytest -v
```

## Sample Simulator JSON Request (`POST /api/sensor-data`)

```json
{
  "road_id": "R001",
  "timestamp": "2026-12-25T18:30:00Z",
  "trench_active": true,
  "rain_flood_active": false,
  "plunger_position": "EXTENDED",
  "microswitch_state": "OPEN",
  "flood_sensor_state": "DRY",
  "water_depth_cm": 0,
  "probe_depth_cm": null,
  "battery_percent": 85,
  "power_mode": "DEEP_SLEEP",
  "sensor_status": "ACTIVE"
}
```
