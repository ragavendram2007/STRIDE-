"""Tests for Sensor-Trust-Aware Risk Engine, Vehicle Risk, and Speed Advisor."""

from datetime import datetime, timezone

from app.engines.risk_engine import evaluate_road_risk
from app.engines.sensor_trust_engine import evaluate_sensor_trust
from app.engines.speed_advisor import compute_speed_advisories
from app.engines.vehicle_risk_engine import evaluate_vehicle_risks
from app.models.db_models import RoadSegment, SensorReading


def _road(weakness: float = 0.2) -> RoadSegment:
    return RoadSegment(
        road_id="R001",
        name="Test Road",
        start_node="N1",
        end_node="N2",
        length_km=1.0,
        pre_existing_weakness=weakness,
        is_manually_blocked=False,
    )


def test_missing_sensor_readings_never_result_in_safe():
    road = _road()
    trust = evaluate_sensor_trust(None, [])
    hazard, _, _ = evaluate_road_risk(road, None, trust, [])
    assert hazard.level != "SAFE"
    assert hazard.level == "UNKNOWN"


def test_failed_flood_sensor_is_not_interpreted_as_dry():
    now = datetime.now(timezone.utc)
    road = _road()
    reading = SensorReading(
        road_id="R001",
        timestamp=now,
        trench_active=False,
        rain_flood_active=False,
        plunger_position="RETRACTED",
        microswitch_state="OPEN",
        flood_sensor_state="DRY",  # Even if raw field says DRY, node is FAULT
        water_depth_cm=0.0,
        probe_depth_cm=0.0,
        battery_percent=80.0,
        power_mode="ACTIVE",
        sensor_status="FAULT",
    )
    trust = evaluate_sensor_trust(reading, [reading], now=now)
    hazard, explanation, _ = evaluate_road_risk(road, reading, trust, [reading])
    assert hazard.level != "SAFE"
    assert any("not assumed DRY" in e for e in explanation)


def test_dry_road_with_trusted_sensors_is_safe():
    now = datetime.now(timezone.utc)
    road = _road(weakness=0.1)
    reading = SensorReading(
        road_id="R001",
        timestamp=now,
        trench_active=False,
        rain_flood_active=False,
        plunger_position="RETRACTED",
        microswitch_state="OPEN",
        flood_sensor_state="DRY",
        water_depth_cm=0.0,
        probe_depth_cm=0.0,
        battery_percent=95.0,
        power_mode="ACTIVE",
        sensor_status="ACTIVE",
    )
    trust = evaluate_sensor_trust(reading, [reading], now=now)
    hazard, _, _ = evaluate_road_risk(road, reading, trust, [reading])
    assert hazard.level == "SAFE"
    assert hazard.score < 30.0


def test_different_vehicles_receive_different_risk_classifications():
    now = datetime.now(timezone.utc)
    road = _road(weakness=0.35)
    reading = SensorReading(
        road_id="R001",
        timestamp=now,
        trench_active=False,
        rain_flood_active=True,
        plunger_position="RETRACTED",
        microswitch_state="OPEN",
        flood_sensor_state="WET",
        water_depth_cm=15.0,
        probe_depth_cm=0.0,
        battery_percent=90.0,
        power_mode="ACTIVE",
        sensor_status="ACTIVE",
    )
    trust = evaluate_sensor_trust(reading, [reading], now=now)
    hazard, _, _ = evaluate_road_risk(road, reading, trust, [reading])
    compact, details = evaluate_vehicle_risks(road, reading, hazard, trust)

    # Two-wheelers are more sensitive to water than cars
    assert details["two_wheeler"].score > details["car"].score
    assert len(set(compact.values())) >= 2

    _, speed_details = compute_speed_advisories(reading, hazard, trust, details)
    assert speed_details["two_wheeler"].recommended_speed_kmph <= speed_details["car"].recommended_speed_kmph
