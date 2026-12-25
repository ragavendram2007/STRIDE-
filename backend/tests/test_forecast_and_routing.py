"""Tests for Progressive Erosion Forecasting and NetworkX Intelligent Routing."""

from datetime import datetime, timedelta, timezone

from app.engines.erosion_forecast import forecast_road_erosion
from app.engines.routing_engine import calculate_routes
from app.models.db_models import RiskAnalysisRecord, RoadSegment, SensorReading
from app.services.analysis_service import analyze_all_roads, ingest_sensor_payload


def test_forecast_returns_insufficient_data_when_history_too_short():
    now = datetime.now(timezone.utc)
    readings = [
        SensorReading(road_id="R001", timestamp=now, water_depth_cm=2.0),
        SensorReading(road_id="R001", timestamp=now + timedelta(minutes=5), water_depth_cm=4.0),
    ]
    risks = [
        RiskAnalysisRecord(road_id="R001", timestamp=now, hazard_score=20.0, hazard_level="SAFE", sensor_confidence=1.0),
        RiskAnalysisRecord(road_id="R001", timestamp=now + timedelta(minutes=5), hazard_score=25.0, hazard_level="SAFE", sensor_confidence=1.0),
    ]
    forecast = forecast_road_erosion(readings, risks)
    assert forecast.status == "INSUFFICIENT HISTORICAL DATA"
    assert forecast.early_warning is False


def test_forecast_detects_worsening_trend_with_enough_history():
    now = datetime.now(timezone.utc)
    readings = [
        SensorReading(road_id="R001", timestamp=now + timedelta(minutes=i * 5), water_depth_cm=float(i * 5))
        for i in range(5)
    ]
    risks = [
        RiskAnalysisRecord(
            road_id="R001",
            timestamp=now + timedelta(minutes=i * 5),
            hazard_score=float(20 + i * 12),
            hazard_level="WARNING",
            sensor_confidence=0.9,
        )
        for i in range(5)
    ]
    forecast = forecast_road_erosion(readings, risks)
    assert forecast.status == "WORSENING_RAPIDLY"
    assert forecast.early_warning is True
    assert forecast.risk_slope_per_reading > 3.0


def test_ambulance_route_avoids_dangerous_and_unknown_roads_when_alternatives_exist(db_session):
    now = datetime.now(timezone.utc)
    # Mark N1->N3->N4->N7 (R003, R004, R009) as SAFE, while N1->N2->N4 (R001, R002) is DANGER/UNKNOWN
    for rid in ["R003", "R004", "R009"]:
        ingest_sensor_payload(
            db_session,
            {
                "road_id": rid,
                "timestamp": now.isoformat(),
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
        )

    # Make R001 (on shortest path N1->N2->N4->N7) very dangerous
    ingest_sensor_payload(
        db_session,
        {
            "road_id": "R001",
            "timestamp": now.isoformat(),
            "trench_active": True,
            "rain_flood_active": True,
            "plunger_position": "EXTENDED",
            "microswitch_state": "CLOSED",
            "flood_sensor_state": "WET",
            "water_depth_cm": 25.0,
            "battery_percent": 80.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
    )

    roads = db_session.query(RoadSegment).all()
    analyses = analyze_all_roads(db_session)
    result = calculate_routes(
        roads=roads,
        analyses=analyses,
        start_node="N1",
        end_node="N7",
        vehicle_type="ambulance",
        prefer_lowest_risk=True,
    )

    assert "R001" not in result.selected_route.road_ids
    assert result.selected_route.road_ids == ["R003", "R004", "R009"]
    assert result.selected_route.contains_unknown_roads is False
