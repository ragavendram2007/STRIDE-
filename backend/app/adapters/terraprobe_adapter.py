"""
TerraProbe Sentinel Tile v1.0 Adapter.

Maps external simulator JSON payloads (and future MQTT messages) to STRIDE's
StandardSensorInput schema without fabricating missing measurements.
"""

import json
from typing import Any, Dict, List, Tuple

from app.schemas.sensor_schema import StandardSensorInput

# Configurable field alias mapping: external simulator field -> standard field
FIELD_ALIAS_MAP: Dict[str, str] = {
    "road_id": "road_id",
    "tile_id": "road_id",
    "segment_id": "road_id",
    "timestamp": "timestamp",
    "trench_active": "trench_active",
    "form_subsurface_trench": "trench_active",
    "trench": "trench_active",
    "rain_flood_active": "rain_flood_active",
    "rain_and_flood_water": "rain_flood_active",
    "rain_flood": "rain_flood_active",
    "plunger_position": "plunger_position",
    "spring_plunger_rod": "plunger_position",
    "plunger": "plunger_position",
    "microswitch_state": "microswitch_state",
    "internal_micro_switch": "microswitch_state",
    "microswitch": "microswitch_state",
    "flood_sensor_state": "flood_sensor_state",
    "flood_ultrasonic": "flood_sensor_state",
    "flood_sensor": "flood_sensor_state",
    "water_depth_cm": "water_depth_cm",
    "probe_depth_cm": "probe_depth_cm",
    "battery_percent": "battery_percent",
    "battery": "battery_percent",
    "power_mode": "power_mode",
    "esp32_power_mode": "power_mode",
    "sensor_status": "sensor_status",
}

# Visualization-only simulator controls that must NOT be treated as physical hazards
IGNORED_VISUAL_FIELDS = {"xray_cutaway_view", "xray_view", "cutaway_view"}


def _coerce_bool(val: Any) -> Any:
    if isinstance(val, bool) or val is None:
        return val
    if isinstance(val, str):
        upper = val.strip().upper()
        if upper in {"ON", "TRUE", "1", "YES"}:
            return True
        if upper in {"OFF", "FALSE", "0", "NO"}:
            return False
    return val


def _normalize_plunger(val: Any) -> Any:
    if val is None or not isinstance(val, str):
        return val
    upper = val.strip().upper()
    if upper in {"EXTENDED", "DOWN", "EXTENDED (DOWN)"}:
        return "EXTENDED"
    if upper in {"RETRACTED", "UP", "RETRACTED (UP)"}:
        return "RETRACTED"
    return upper


def _normalize_microswitch(val: Any) -> Any:
    if val is None or not isinstance(val, str):
        return val
    return val.strip().upper()


def _normalize_flood_state(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (int, float)) and val == 0:
        return "DRY"
    if isinstance(val, str):
        upper = val.strip().upper()
        if upper in {"DRY", "DRY (0)", "0"}:
            return "DRY"
        if upper in {"WET", "FLOODED", "1"}:
            return "WET"
        return upper
    return val


def _normalize_power_mode(val: Any) -> Any:
    if val is None or not isinstance(val, str):
        return val
    upper = val.strip().upper().replace(" ", "_")
    if upper == "DEEPSLEEP":
        return "DEEP_SLEEP"
    return upper


def adapt_terraprobe_payload(raw_payload: Dict[str, Any]) -> Tuple[StandardSensorInput, List[str]]:
    """
    Adapt a raw TerraProbe Sentinel Tile v1.0 JSON dictionary into a validated
    StandardSensorInput object, returning (validated_input, adapter_notes).
    Raises pydantic.ValidationError on invalid data.
    """
    notes: List[str] = []
    mapped: Dict[str, Any] = {}

    for key, value in raw_payload.items():
        lower_key = key.strip().lower()
        if lower_key in IGNORED_VISUAL_FIELDS:
            notes.append(f"Ignored visualization-only setting '{key}' (not a physical hazard).")
            continue
        target_key = FIELD_ALIAS_MAP.get(lower_key)
        if target_key is None:
            notes.append(f"Unmapped field '{key}' preserved in raw_payload only.")
            continue
        if target_key not in mapped:
            mapped[target_key] = value

    if "trench_active" in mapped:
        mapped["trench_active"] = _coerce_bool(mapped["trench_active"])
    if "rain_flood_active" in mapped:
        mapped["rain_flood_active"] = _coerce_bool(mapped["rain_flood_active"])
    if "plunger_position" in mapped:
        mapped["plunger_position"] = _normalize_plunger(mapped["plunger_position"])
    if "microswitch_state" in mapped:
        mapped["microswitch_state"] = _normalize_microswitch(mapped["microswitch_state"])
    if "flood_sensor_state" in mapped:
        mapped["flood_sensor_state"] = _normalize_flood_state(mapped["flood_sensor_state"])
    if "power_mode" in mapped:
        mapped["power_mode"] = _normalize_power_mode(mapped["power_mode"])
    if "sensor_status" in mapped and isinstance(mapped["sensor_status"], str):
        mapped["sensor_status"] = mapped["sensor_status"].strip().upper()

    validated = StandardSensorInput(**mapped)
    return validated, notes


def adapt_mqtt_message(topic: str, payload_bytes: bytes) -> Tuple[StandardSensorInput, List[str]]:
    """
    Future MQTT integration entrypoint.
    Parses JSON bytes from an MQTT broker and delegates to adapt_terraprobe_payload.
    """
    raw = json.loads(payload_bytes.decode("utf-8"))
    if "road_id" not in raw and "tile_id" not in raw:
        # Derive road_id from topic suffix like stride/tiles/R001/telemetry
        parts = [p for p in topic.split("/") if p]
        if len(parts) >= 2:
            raw["road_id"] = parts[-2] if parts[-1] == "telemetry" else parts[-1]
    return adapt_terraprobe_payload(raw)
