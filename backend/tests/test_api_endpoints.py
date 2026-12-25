"""End-to-end API tests for STRIDE FastAPI endpoints and SQLite persistence."""

from datetime import datetime, timedelta, timezone


def test_health_and_root_endpoints(client):
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["status"] == "RUNNING"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"


def test_ingest_valid_and_invalid_sensor_data(client):
    now = datetime.now(timezone.utc).isoformat()
    valid_payload = {
        "road_id": "R001",
        "timestamp": now,
        "trench_active": True,
        "rain_flood_active": False,
        "plunger_position": "EXTENDED",
        "microswitch_state": "OPEN",
        "flood_sensor_state": "DRY",
        "water_depth_cm": 0,
        "probe_depth_cm": None,
        "battery_percent": 85,
        "power_mode": "DEEP_SLEEP",
        "sensor_status": "ACTIVE",
    }
    res = client.post("/api/sensor-data", json=valid_payload)
    assert res.status_code == 201
    body = res.json()
    assert body["road_id"] == "R001"
    assert body["analysis_summary"]["hazard"]["level"] in {"WARNING", "DANGER"}

    # Invalid negative water depth must be rejected safely with 422
    bad_payload = dict(valid_payload)
    bad_payload["water_depth_cm"] = -10
    bad_res = client.post("/api/sensor-data", json=bad_payload)
    assert bad_res.status_code == 422


def test_full_analysis_forecast_routing_and_municipal_endpoints(client):
    base_ts = datetime.now(timezone.utc) - timedelta(minutes=20)
    for i in range(4):
        client.post(
            "/api/sensor-data",
            json={
                "road_id": "R002",
                "timestamp": (base_ts + timedelta(minutes=i * 5)).isoformat(),
                "trench_active": True,
                "rain_flood_active": True,
                "plunger_position": "EXTENDED",
                "microswitch_state": "CLOSED",
                "flood_sensor_state": "WET",
                "water_depth_cm": 5.0 + i * 5.0,
                "probe_depth_cm": 2.0 + i * 2.0,
                "battery_percent": 75.0,
                "power_mode": "ACTIVE",
                "sensor_status": "ACTIVE",
            },
        )

    assert client.get("/api/sensor-data/latest").status_code == 200
    assert len(client.get("/api/sensor-data/history/R002").json()) == 4
    assert client.get("/api/roads").status_code == 200
    assert client.get("/api/roads/R002/risk").status_code == 200

    analysis = client.get("/api/analysis/R002")
    assert analysis.status_code == 200
    data = analysis.json()
    assert data["hazard"]["level"] == "DANGER"
    assert "two_wheeler" in data["vehicle_risk"]
    assert "two_wheeler_kmph" in data["speed_advisory"]

    assert client.get("/api/analysis/R002/vehicles").status_code == 200
    assert client.get("/api/analysis/R002/speed").status_code == 200

    forecast = client.get("/api/forecast/R002")
    assert forecast.status_code == 200
    assert forecast.json()["status"] != "INSUFFICIENT HISTORICAL DATA"

    # R003 has no readings -> insufficient historical data
    f_r003 = client.get("/api/forecast/R003")
    assert f_r003.status_code == 200
    assert f_r003.json()["status"] == "INSUFFICIENT HISTORICAL DATA"

    route_res = client.post(
        "/api/routes/calculate",
        json={"start_node": "N1", "end_node": "N7", "vehicle_type": "car"},
    )
    assert route_res.status_code == 200
    assert "selected_route" in route_res.json()

    prio_res = client.get("/api/municipal/repair-priority")
    assert prio_res.status_code == 200
    assert prio_res.json()["total_roads"] >= 10

    dash_res = client.get("/api/dashboard/summary")
    assert dash_res.status_code == 200
    assert dash_res.json()["total_roads"] >= 10
