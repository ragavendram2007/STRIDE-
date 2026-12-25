# TerraProbe Sentinel Tile v1.0 — End-to-End Integration Guide

## 1. Connection Architecture

```text
TerraProbe Sentinel Tile v1.0  ──(HTTP POST JSON)──▶  FastAPI (/api/sensor-data)
                                                            │
                                                   terraprobe_adapter.py
                                                            │
                                                   Engines + SQLite (stride.db)
                                                            │
React Dashboard (Vite :5173)  ◀──(HTTP GET / 30s poll)──────┘
```

## 2. Direct Simulator HTTP Integration

If your teammate's TerraProbe Sentinel Tile v1.0 simulator runs in a browser (JS/React) or Python, add a single HTTP POST call whenever a control or sensor state changes:

**Endpoint:** `POST http://127.0.0.1:8000/api/sensor-data`  
**Content-Type:** `application/json`

### Example JavaScript (`fetch`) snippet for a web-based simulator:

```javascript
async function pushToStride(tileState) {
  const res = await fetch("http://127.0.0.1:8000/api/sensor-data", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      road_id: tileState.roadId || "R001",
      timestamp: new Date().toISOString(),
      form_subsurface_trench: tileState.trenchActive,
      rain_and_flood_water: tileState.rainFloodActive,
      spring_plunger_rod: tileState.plungerPosition,   // "EXTENDED" | "RETRACTED"
      internal_micro_switch: tileState.microswitch,    // "OPEN" | "CLOSED" | "FAULT"
      flood_ultrasonic: tileState.floodSensor,         // "DRY" | "WET" | null
      water_depth_cm: tileState.waterDepthCm ?? null,  // never fabricate 0 if unavailable
      probe_depth_cm: tileState.probeDepthCm ?? null,
      battery_percent: tileState.batteryPercent ?? null,
      esp32_power_mode: tileState.powerMode,           // "DEEP_SLEEP" | "ACTIVE"
      sensor_status: tileState.sensorStatus,           // "ACTIVE" | "FAULT" | "OFFLINE"
      xray_cutaway_view: tileState.xrayView            // ignored as visualization-only
    })
  });
  return res.json();
}
```

## 3. Using the Python Bridge (`terraprobe_bridge.py`)

If the simulator exports JSON to a file or stdout instead of making HTTP requests directly:

```powershell
cd C:\Users\Ragavendra M\.gemini\antigravity\scratch\STRIDE
.\backend\.venv\Scripts\python.exe .\integration\terraprobe_bridge.py --file sample_payload.json
```

## 4. Dashboard Refresh Behavior

- **Command Center** and **Rider Safety** poll the backend every **30 seconds** (explicitly labeled in the UI) and also provide a manual **Refresh** button in the top bar.
- Updates are **not** claimed as WebSocket push; they reflect the latest persisted SQLite analysis on each poll or manual refresh.
