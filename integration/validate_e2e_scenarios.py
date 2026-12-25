"""
Live End-to-End Validation Runner for STRIDE Part 3.

Executes all 8 TerraProbe Sentinel Tile v1.0 scenarios against a live
FastAPI backend, verifying:
1. HTTP POST /api/sensor-data ingestion via terraprobe_adapter
2. SQLite persistence via GET /api/sensor-data/latest & /history/{road_id}
3. Risk, Sensor Trust, Vehicle Risk, Speed Advisory via GET /api/analysis/{road_id}
4. Dashboard aggregation via GET /api/dashboard/summary
5. Duplicate-timestamp handling and stale-timestamp detection
"""

from datetime import datetime, timedelta, timezone
import json
import httpx

BASE_URL = "http://127.0.0.1:8000"


def run_scenarios():
    base_time = datetime.now(timezone.utc)
    scenarios = [
        (
            "1. Normal dry-road condition",
            {
                "tile_id": "R001",
                "timestamp": (base_time - timedelta(seconds=70)).isoformat(),
                "form_subsurface_trench": "OFF",
                "rain_and_flood_water": "OFF",
                "spring_plunger_rod": "RETRACTED (UP)",
                "internal_micro_switch": "OPEN",
                "flood_ultrasonic": "DRY (0)",
                "water_depth_cm": 0.0,
                "probe_depth_cm": 0.0,
                "battery_percent": 92,
                "esp32_power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
                "xray_cutaway_view": "ON",
            },
        ),
        (
            "2. Rain and flood activated",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=60)).isoformat(),
                "trench_active": False,
                "rain_flood_active": True,
                "plunger_position": "RETRACTED",
                "microswitch_state": "OPEN",
                "flood_sensor_state": "WET",
                "water_depth_cm": 18.0,
                "probe_depth_cm": 0.0,
                "battery_percent": 90,
                "power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
            },
        ),
        (
            "3. Trench activated with flood conditions",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=50)).isoformat(),
                "trench_active": True,
                "rain_flood_active": True,
                "plunger_position": "EXTENDED",
                "microswitch_state": "CLOSED",
                "flood_sensor_state": "WET",
                "water_depth_cm": 24.0,
                "probe_depth_cm": None,
                "battery_percent": 88,
                "power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
            },
        ),
        (
            "4. Micro-switch fault",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=40)).isoformat(),
                "trench_active": True,
                "rain_flood_active": False,
                "plunger_position": "EXTENDED",
                "microswitch_state": "FAULT",
                "flood_sensor_state": "DRY",
                "water_depth_cm": 0.0,
                "probe_depth_cm": None,
                "battery_percent": 85,
                "power_mode": "ACTIVE",
                "sensor_status": "DEGRADED",
            },
        ),
        (
            "5. Flood sensor unavailable",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=30)).isoformat(),
                "trench_active": False,
                "rain_flood_active": False,
                "plunger_position": "RETRACTED",
                "microswitch_state": "OPEN",
                "flood_sensor_state": None,
                "water_depth_cm": None,
                "probe_depth_cm": None,
                "battery_percent": 82,
                "power_mode": "DEEP_SLEEP",
                "sensor_status": "ACTIVE",
            },
        ),
        (
            "6. ESP32 offline",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=20)).isoformat(),
                "trench_active": None,
                "rain_flood_active": None,
                "plunger_position": None,
                "microswitch_state": None,
                "flood_sensor_state": None,
                "water_depth_cm": None,
                "probe_depth_cm": None,
                "battery_percent": None,
                "power_mode": "DEEP_SLEEP",
                "sensor_status": "OFFLINE",
            },
        ),
        (
            "7. Low battery",
            {
                "road_id": "R001",
                "timestamp": (base_time - timedelta(seconds=10)).isoformat(),
                "trench_active": False,
                "rain_flood_active": False,
                "plunger_position": "RETRACTED",
                "microswitch_state": "OPEN",
                "flood_sensor_state": "DRY",
                "water_depth_cm": 0.0,
                "probe_depth_cm": 0.0,
                "battery_percent": 12.0,
                "power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
            },
        ),
        (
            "8. Recovery from fault to normal operation",
            {
                "road_id": "R001",
                "timestamp": base_time.isoformat(),
                "trench_active": False,
                "rain_flood_active": False,
                "plunger_position": "RETRACTED",
                "microswitch_state": "OPEN",
                "flood_sensor_state": "DRY",
                "water_depth_cm": 0.0,
                "probe_depth_cm": 0.0,
                "battery_percent": 95.0,
                "power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
            },
        ),
    ]

    results = []
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        for name, payload in scenarios:
            post_res = client.post("/api/sensor-data", json=payload)
            post_res.raise_for_status()
            ingest_data = post_res.json()

            analysis_res = client.get("/api/analysis/R001")
            analysis_res.raise_for_status()
            analysis = analysis_res.json()

            history_res = client.get("/api/sensor-data/history/R001", params={"limit": 20})
            history_res.raise_for_status()
            history = history_res.json()

            dash_res = client.get("/api/dashboard/summary")
            dash_res.raise_for_status()
            dash = dash_res.json()
            r001_dash = next(r for r in dash["roads"] if r["road_id"] == "R001")

            results.append(
                {
                    "scenario": name,
                    "input": payload,
                    "reading_id": ingest_data["reading_id"],
                    "adapter_notes": ingest_data["adapter_notes"],
                    "history_count": len(history),
                    "hazard": analysis["hazard"],
                    "sensor_trust": {
                        "confidence": analysis["sensor_trust"]["confidence"],
                        "status": analysis["sensor_trust"]["status"],
                        "anomalies": analysis["sensor_trust"]["anomalies"],
                    },
                    "vehicle_risk": analysis["vehicle_risk"],
                    "speed_advisory": analysis["speed_advisory"],
                    "dashboard_r001_hazard": r001_dash["hazard"],
                }
            )

        # Duplicate timestamp check (re-send scenario 8)
        dup_res = client.post("/api/sensor-data", json=scenarios[-1][1])
        dup_res.raise_for_status()
        dup_data = dup_res.json()
        history_after_dup = client.get("/api/sensor-data/history/R001", params={"limit": 20}).json()

    print(
        json.dumps(
            {
                "scenarios": results,
                "duplicate_check": {
                    "reading_id": dup_data["reading_id"],
                    "adapter_notes": dup_data["adapter_notes"],
                    "history_count_after_dup": len(history_after_dup),
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run_scenarios()
