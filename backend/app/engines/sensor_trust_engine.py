"""
Sensor Failure and Trust Engine.

Assesses whether TerraProbe Sentinel Tile readings are complete, fresh,
consistent, and trustworthy. Explicitly enforces STRIDE's core principle:
'A road with unavailable monitoring must not silently become a safe road.'
"""

from datetime import datetime, timezone
from typing import List, Optional

from app.config import settings
from app.models.db_models import SensorReading
from app.schemas.analysis_schema import SensorTrustResult


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_sensor_trust(
    latest_reading: Optional[SensorReading],
    history: List[SensorReading],
    now: Optional[datetime] = None,
) -> SensorTrustResult:
    """
    Evaluate sensor reliability and confidence contribution from the latest reading
    and recent historical readings (ordered oldest -> newest).
    """
    current_time = _ensure_utc(now or datetime.now(timezone.utc))

    if latest_reading is None:
        return SensorTrustResult(
            confidence=0.0,
            status="OFFLINE",
            reliability_score=0.0,
            last_seen_timestamp=None,
            missing_fields=[
                "flood_sensor_state",
                "microswitch_state",
                "plunger_position",
                "water_depth_cm",
                "probe_depth_cm",
            ],
            anomalies=["No sensor telemetry received for this road segment."],
            fault_explanation=(
                "No readings available. Road monitoring is offline; cannot assume road is safe."
            ),
        )

    confidence = 1.0
    missing_fields: List[str] = []
    anomalies: List[str] = []
    explanations: List[str] = []

    # 1. Check critical discrete & optional numerical fields
    if latest_reading.flood_sensor_state is None:
        missing_fields.append("flood_sensor_state")
        confidence -= 0.25
        explanations.append("Flood sensor state unavailable (cannot confirm road is DRY).")

    if latest_reading.microswitch_state is None:
        missing_fields.append("microswitch_state")
        confidence -= 0.20
        explanations.append("Micro-switch state unavailable.")

    if latest_reading.plunger_position is None:
        missing_fields.append("plunger_position")
        confidence -= 0.15
        explanations.append("Spring plunger position unavailable.")

    if latest_reading.water_depth_cm is None:
        missing_fields.append("water_depth_cm")
        confidence -= 0.08
    if latest_reading.probe_depth_cm is None:
        missing_fields.append("probe_depth_cm")
        confidence -= 0.05

    # 2. Check reported sensor status & micro-switch FAULT (OPEN is valid, not a fault)
    reported_status = (latest_reading.sensor_status or "ACTIVE").upper()
    if reported_status == "OFFLINE":
        confidence -= 0.60
        anomalies.append("Sensor node reported OFFLINE status.")
    elif reported_status == "FAULT":
        confidence -= 0.50
        anomalies.append("Sensor node reported FAULT status.")
    elif reported_status == "DEGRADED":
        confidence -= 0.25
        anomalies.append("Sensor node reported DEGRADED status.")

    if latest_reading.microswitch_state == settings.sensor_semantics.microswitch_fault_state:
        confidence -= 0.35
        anomalies.append("Internal micro-switch reported FAULT state.")

    # 3. Check stale reading
    reading_ts = _ensure_utc(latest_reading.timestamp)
    age_seconds = (current_time - reading_ts).total_seconds()
    if age_seconds > settings.SENSOR_STALE_SECONDS:
        confidence -= 0.25
        anomalies.append(
            f"Stale telemetry: last reading is {int(age_seconds)}s old "
            f"(threshold {settings.SENSOR_STALE_SECONDS}s)."
        )

    # 4. Check low battery
    if latest_reading.battery_percent is not None:
        if latest_reading.battery_percent < settings.LOW_BATTERY_THRESHOLD:
            confidence -= 0.15
            anomalies.append(
                f"Low battery ({latest_reading.battery_percent:.1f}% < "
                f"{settings.LOW_BATTERY_THRESHOLD:.1f}%)."
            )
    else:
        missing_fields.append("battery_percent")
        confidence -= 0.05

    # 5. Note DEEP_SLEEP power mode (valid power state, not proof of safety)
    if latest_reading.power_mode == "DEEP_SLEEP":
        explanations.append(
            "ESP32 is in DEEP_SLEEP power mode (low-power standby, not proof of road safety)."
        )

    # 6. Contradictory combinations
    if latest_reading.flood_sensor_state == "DRY" and (
        latest_reading.water_depth_cm is not None and latest_reading.water_depth_cm > 1.0
    ):
        confidence -= 0.25
        anomalies.append(
            f"Contradictory water readings: flood_sensor_state=DRY but water_depth_cm={latest_reading.water_depth_cm}."
        )
    if latest_reading.flood_sensor_state == "WET" and (
        latest_reading.water_depth_cm is not None and latest_reading.water_depth_cm == 0.0
    ):
        confidence -= 0.15
        anomalies.append(
            "Contradictory water readings: flood_sensor_state=WET but water_depth_cm=0.0."
        )
    if latest_reading.rain_flood_active is True and latest_reading.flood_sensor_state == "DRY":
        confidence -= 0.15
        anomalies.append(
            "Contradiction: rain_flood_active=True while flood_sensor_state=DRY."
        )

    # 7. Historical checks: repeated unchanged readings & sudden unrealistic jumps
    if len(history) >= 2:
        prev = history[-2]
        if (
            latest_reading.water_depth_cm is not None
            and prev.water_depth_cm is not None
            and abs(latest_reading.water_depth_cm - prev.water_depth_cm)
            > settings.risk_weights.max_water_depth_jump_cm
        ):
            confidence -= 0.20
            anomalies.append(
                f"Sudden water_depth_cm jump: {prev.water_depth_cm} -> {latest_reading.water_depth_cm} cm."
            )
        if (
            latest_reading.probe_depth_cm is not None
            and prev.probe_depth_cm is not None
            and abs(latest_reading.probe_depth_cm - prev.probe_depth_cm)
            > settings.risk_weights.max_probe_depth_jump_cm
        ):
            confidence -= 0.20
            anomalies.append(
                f"Sudden probe_depth_cm jump: {prev.probe_depth_cm} -> {latest_reading.probe_depth_cm} cm."
            )

    limit = settings.REPEATED_READING_LIMIT
    if len(history) >= limit:
        recent = history[-limit:]
        signatures = {
            (
                r.trench_active,
                r.rain_flood_active,
                r.plunger_position,
                r.microswitch_state,
                r.flood_sensor_state,
                r.water_depth_cm,
                r.probe_depth_cm,
            )
            for r in recent
        }
        if len(signatures) == 1:
            confidence -= 0.15
            anomalies.append(
                f"Last {limit} readings are identical; sensor may be frozen or stuck."
            )

    confidence = round(max(0.0, min(1.0, confidence)), 2)

    if reported_status == "OFFLINE":
        status = "OFFLINE"
    elif reported_status == "FAULT" or latest_reading.microswitch_state == "FAULT":
        status = "FAULTY"
    elif confidence < 0.45:
        status = "UNRELIABLE"
    elif confidence < 0.85 or missing_fields or anomalies:
        status = "PARTIAL"
    else:
        status = "TRUSTED"

    all_notes = anomalies + explanations
    fault_explanation = " ".join(all_notes) if all_notes else "All active sensors nominal."

    return SensorTrustResult(
        confidence=confidence,
        status=status,
        reliability_score=confidence,
        last_seen_timestamp=reading_ts,
        missing_fields=missing_fields,
        anomalies=anomalies,
        fault_explanation=fault_explanation,
    )
