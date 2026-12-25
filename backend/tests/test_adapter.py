"""Tests for TerraProbe Sentinel Tile v1.0 adapter."""

import pytest
from pydantic import ValidationError

from app.adapters.terraprobe_adapter import adapt_terraprobe_payload


def test_adapter_maps_terraprobe_aliases_and_ignores_xray():
    raw = {
        "tile_id": "r001",
        "form_subsurface_trench": "ON",
        "rain_and_flood_water": "OFF",
        "spring_plunger_rod": "EXTENDED (DOWN)",
        "internal_micro_switch": "OPEN",
        "flood_ultrasonic": "DRY (0)",
        "esp32_power_mode": "DEEP SLEEP",
        "xray_cutaway_view": "ON",
        "water_depth_cm": None,
        "probe_depth_cm": None,
        "battery": 85,
    }
    std, notes = adapt_terraprobe_payload(raw)
    assert std.road_id == "R001"
    assert std.trench_active is True
    assert std.rain_flood_active is False
    assert std.plunger_position == "EXTENDED"
    assert std.microswitch_state == "OPEN"
    assert std.flood_sensor_state == "DRY"
    assert std.power_mode == "DEEP_SLEEP"
    assert std.water_depth_cm is None
    assert std.probe_depth_cm is None
    assert any("xray_cutaway_view" in n for n in notes)


def test_adapter_rejects_invalid_values():
    with pytest.raises(ValidationError):
        adapt_terraprobe_payload({"road_id": "R001", "water_depth_cm": -5.0})

    with pytest.raises(ValidationError):
        adapt_terraprobe_payload({"road_id": "R001", "battery_percent": 150.0})

    with pytest.raises(ValidationError):
        adapt_terraprobe_payload({"road_id": "R001", "microswitch_state": "BROKEN_WIRE"})
