# STRIDE Part 3 — End-to-End Validation Report

**Date:** 2026-12-25  
**Target Road Segment:** `R001` (MG Road Main Corridor)  
**Integration Path:** TerraProbe JSON Payload → `POST /api/sensor-data` → `terraprobe_adapter.py` → Intelligence Engines + SQLite (`stride.db`) → `GET /api/analysis/R001` & `GET /api/dashboard/summary` → React Dashboard (`http://127.0.0.1:5173`)

---

## Scenario Test Results (Observed)

| # | Scenario | Key Simulator Input | SQLite History Count | Hazard Score & Level | Sensor Trust & Confidence | Vehicle Risk (`2W / Car / HV / Amb`) | Speed Advisory (`km/h`) | Dashboard Behaviour |
|---|---|---|---:|---|---|---|---|---|
| 1 | **Normal dry-road condition** | `tile_id="R001"`, `form_subsurface_trench="OFF"`, `rain_and_flood_water="OFF"`, `spring_plunger_rod="RETRACTED (UP)"`, `internal_micro_switch="OPEN"`, `flood_ultrasonic="DRY (0)"`, `water_depth_cm=0.0`, `probe_depth_cm=0.0`, `battery_percent=92`, `xray_cutaway_view="ON"` | 1 | `3.8` (`SAFE`) | `TRUSTED` (`1.0`) | `LOW / LOW / LOW / LOW` | `50 / 60 / 45 / 65` | `R001` updates to `SAFE`; `xray_cutaway_view` ignored with adapter note |
| 2 | **Rain and flood activated** | `rain_flood_active=true`, `flood_sensor_state="WET"`, `water_depth_cm=18.0` | 2 | `37.5` (`WARNING`) | `TRUSTED` (`1.0`) | `MEDIUM / LOW / MEDIUM / MEDIUM` | `15 / 25 / 15 / 25` | `R001` turns `WARNING` on schematic graph & alerts |
| 3 | **Trench activated with flood** | `trench_active=true`, `rain_flood_active=true`, `plunger_position="EXTENDED"`, `microswitch_state="CLOSED"`, `flood_sensor_state="WET"`, `water_depth_cm=24.0`, `probe_depth_cm=null` | 3 | `88.3` (`DANGER`) | `PARTIAL` (`0.95`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` | `0 / 0 / 0 / 0` (AVOID) | `R001` turns `DANGER`; speed advisor recommends `AVOID` |
| 4 | **Micro-switch fault** | `microswitch_state="FAULT"`, `sensor_status="DEGRADED"`, `flood_sensor_state="DRY"`, `trench_active=true`, `plunger_position="EXTENDED"` | 4 | `65.8` (`DANGER`) | `FAULTY` (`0.35`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` | `20 / 24 / 18 / 28` | Trust drops to `FAULTY`; anomalies list `DEGRADED` & `FAULT` |
| 5 | **Flood sensor unavailable** | `flood_sensor_state=null`, `water_depth_cm=null`, `probe_depth_cm=null`, `power_mode="DEEP_SLEEP"` | 5 | `26.9` (`WARNING`) | `PARTIAL` (`0.62`) | `MEDIUM / LOW / LOW / LOW` | `20 / 30 / 20 / 30` | Not marked `SAFE` despite `DEEP_SLEEP` and missing flood sensor |
| 6 | **ESP32 offline** | `sensor_status="OFFLINE"`, all sensor states `null`, `power_mode="DEEP_SLEEP"` | 6 | `71.0` (`UNKNOWN`) | `OFFLINE` (`0.0`) | `CRITICAL / HIGH / CRITICAL / CRITICAL` | `null` (UNKNOWN) | Road turns `UNKNOWN`; Rider Safety hides normal speed |
| 7 | **Low battery** | `battery_percent=12.0`, `flood_sensor_state="DRY"`, `water_depth_cm=0.0` | 7 | `6.0` (`SAFE`) | `PARTIAL` (`0.85`) | `LOW / LOW / LOW / LOW` | `40 / 50 / 35 / 55` | Low-battery anomaly flagged (`12.0% < 20.0%`) |
| 8 | **Recovery to normal** | `battery_percent=95.0`, `sensor_status="ACTIVE"`, `flood_sensor_state="DRY"`, `plunger_position="RETRACTED"`, `microswitch_state="OPEN"` | 8 | `3.8` (`SAFE`) | `TRUSTED` (`1.0`) | `LOW / LOW / LOW / LOW` | `50 / 60 / 45 / 65` | `R001` recovers to `SAFE` / `TRUSTED` (`100%`) |

### Duplicate Timestamp Verification
- Re-sending Scenario 8 with the exact same `(road_id, timestamp)` returned `reading_id: 8` with adapter note `"Updated existing reading for matching (road_id, timestamp) to avoid duplicates."` and kept `history_count_after_dup = 8`.

### Live Browser Verification (`http://127.0.0.1:5173`)
- Command Center displayed `Backend Online`, `10` Monitored Roads (`1` Safe, `0` Warning, `0` Dangerous, `9` Unknown), `1` Active Sensor, with zero console/page errors.
- Sensor Intelligence (`/sensors`) displayed `R001` as `TRUSTED` (`100%` confidence), `Trench: OFF · Rain: OFF`, `RETRACTED / OPEN`, `DRY`, `0.0 cm / 0.0 cm`, `95% (ACTIVE)`, and the historical telemetry chart.
