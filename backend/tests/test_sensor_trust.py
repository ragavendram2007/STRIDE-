"""Tests for Sensor Failure and Trust Engine."""

from datetime import datetime, timedelta, timezone

from app.engines.sensor_trust_engine import evaluate_sensor_trust
from app.models.db_models import SensorReading


def test_missing_reading_is_offline_with_zero_confidence():
    trust = evaluate_sensor_trust(None, [])
    assert trust.status == "OFFLINE"
    assert trust.confidence == 0.0
    assert "flood_sensor_state" in trust.missing_fields


def test_open_microswitch_is_not_treated_as_fault():
    now = datetime.now(timezone.utc)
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
        battery_percent=90.0,
        power_mode="ACTIVE",
        sensor_status="ACTIVE",
    )
    trust = evaluate_sensor_trust(reading, [reading], now=now)
    assert trust.status == "TRUSTED"
    assert trust.confidence == 1.0
    assert trust.anomalies == []


def test_unavailable_sensor_and_low_battery_reduce_confidence():
    now = datetime.now(timezone.utc)
    reading = SensorReading(
        road_id="R001",
        timestamp=now - timedelta(seconds=600),
        trench_active=False,
        rain_flood_active=False,
        plunger_position=None,
        microswitch_state="OPEN",
        flood_sensor_state=None,
        water_depth_cm=None,
        probe_depth_cm=None,
        battery_percent=12.0,
        power_mode="DEEP_SLEEP",
        sensor_status="ACTIVE",
    )
    trust = evaluate_sensor_trust(reading, [reading], now=now)
    assert trust.confidence < 0.5
    assert "flood_sensor_state" in trust.missing_fields
    assert any("Low battery" in a for a in trust.anomalies)
    assert any("Stale telemetry" in a for a in trust.anomalies)
