"""
Sensor-Trust-Aware Risk Engine (Core Innovation of STRIDE).

Computes an explainable, uncertainty-aware road hazard score (0-100) and
classification (SAFE, WARNING, DANGER, UNKNOWN) using configurable
simulation-assumption weights.
"""

from typing import List, Optional, Tuple

from app.config import settings
from app.models.db_models import RoadSegment, SensorReading
from app.schemas.analysis_schema import HazardResult, SensorTrustResult


def _score_surface_water(reading: SensorReading, trust: SensorTrustResult) -> Tuple[float, List[str]]:
    """Return (0-100 component score, explanations) for surface water."""
    notes: List[str] = []

    # If sensor node itself is FAULT or OFFLINE, flood state cannot be trusted as DRY
    if trust.status in {"OFFLINE", "FAULTY"}:
        notes.append("Surface water state unreliable due to sensor fault/offline status (not assumed DRY).")
        return 55.0, notes

    if reading.flood_sensor_state is None:
        if reading.rain_flood_active is True:
            notes.append("Flood sensor unavailable while rain/flood simulation is active.")
            return 75.0, notes
        notes.append("Flood sensor state missing (cannot assume road is DRY).")
        return 50.0, notes

    if reading.flood_sensor_state == "WET":
        if reading.water_depth_cm is not None:
            # Map 0-30+ cm to 55-100 (simulation assumption)
            depth_score = min(100.0, 55.0 + (reading.water_depth_cm / 30.0) * 45.0)
            notes.append(f"Surface water detected (WET, {reading.water_depth_cm:.1f} cm).")
            return depth_score, notes
        notes.append("Surface water detected (WET; numerical depth unavailable).")
        return 75.0, notes

    # flood_sensor_state == "DRY"
    if reading.rain_flood_active is True:
        notes.append("Flood sensor reports DRY despite active rain/flood flag (contradiction).")
        return 45.0, notes

    notes.append("Flood sensor confirms DRY surface.")
    return 0.0, notes


def _score_subsurface(reading: SensorReading, trust: SensorTrustResult) -> Tuple[float, List[str]]:
    """Return (0-100 component score, explanations) for subsurface trench/void risk."""
    notes: List[str] = []
    semantics = settings.sensor_semantics

    if trust.status in {"OFFLINE", "FAULTY"}:
        notes.append("Subsurface monitoring impaired due to sensor fault/offline status.")
        return 60.0, notes

    score = 0.0
    if reading.trench_active is True:
        score += 45.0
        notes.append("Subsurface trench condition active.")
    elif reading.trench_active is None:
        score += 30.0
        notes.append("Subsurface trench state unknown.")

    if reading.plunger_position == semantics.plunger_extended_state:
        score += 30.0
        notes.append(
            "Spring plunger rod EXTENDED (indicates possible subsurface void; not a numerical depth)."
        )
    elif reading.plunger_position is None:
        score += 20.0
        notes.append("Plunger position unavailable.")

    if reading.microswitch_state == semantics.microswitch_trigger_state:
        score += 25.0
        notes.append(f"Internal micro-switch triggered ({reading.microswitch_state}).")
    elif reading.microswitch_state == semantics.microswitch_fault_state:
        score += 35.0
        notes.append("Internal micro-switch in FAULT state.")
    elif reading.microswitch_state is None:
        score += 15.0
        notes.append("Micro-switch state unavailable.")

    if reading.probe_depth_cm is not None and reading.probe_depth_cm > 0:
        score = max(score, min(100.0, 40.0 + reading.probe_depth_cm * 2.0))
        notes.append(f"Measured probe displacement: {reading.probe_depth_cm:.1f} cm.")

    return min(100.0, score), notes


def evaluate_road_risk(
    road: RoadSegment,
    latest_reading: Optional[SensorReading],
    trust: SensorTrustResult,
    history: List[SensorReading],
) -> Tuple[HazardResult, List[str], List[str]]:
    """
    Compute Sensor-Trust-Aware road hazard score, classification, explanations,
    and missing/suspicious reading list.
    """
    weights = settings.risk_weights
    missing_or_suspicious = list(dict.fromkeys(trust.missing_fields + trust.anomalies))

    if latest_reading is None:
        explanation = [
            "No sensor readings available for this road segment.",
            "Per STRIDE safety policy, unmonitored roads are never classified as SAFE.",
        ]
        base_unknown_score = round(
            min(100.0, 50.0 + road.pre_existing_weakness * 30.0), 1
        )
        return (
            HazardResult(score=base_unknown_score, level="UNKNOWN"),
            explanation,
            missing_or_suspicious,
        )

    water_score, water_notes = _score_surface_water(latest_reading, trust)
    subsurface_score, sub_notes = _score_subsurface(latest_reading, trust)
    weakness_score = max(0.0, min(100.0, road.pre_existing_weakness * 100.0))
    uncertainty_penalty = (1.0 - trust.confidence) * 100.0

    # Weighted combination (simulation assumptions)
    raw_score = (
        weights.surface_water_weight * water_score
        + weights.subsurface_weight * subsurface_score
        + weights.pre_existing_weakness_weight * weakness_score
        + weights.uncertainty_penalty_weight * uncertainty_penalty
    )

    # Compounding risk: water + subsurface trench together accelerate erosion hazard
    if water_score >= 55.0 and subsurface_score >= 45.0:
        raw_score = min(100.0, raw_score + 12.0)
        water_notes.append("Compounding hazard: surface water combined with subsurface instability.")

    # Historical escalation check: if recent readings show worsening, add small escalation note
    if len(history) >= 2:
        prev = history[-2]
        if (
            prev.water_depth_cm is not None
            and latest_reading.water_depth_cm is not None
            and latest_reading.water_depth_cm > prev.water_depth_cm + 5.0
        ):
            raw_score = min(100.0, raw_score + 5.0)
            water_notes.append("Water depth increased compared to previous reading.")

    hazard_score = round(max(0.0, min(100.0, raw_score)), 1)
    explanations = water_notes + sub_notes

    if road.pre_existing_weakness >= 0.4:
        explanations.append(
            f"Pre-existing road weakness factor ({road.pre_existing_weakness:.2f}) elevates baseline risk."
        )

    if trust.confidence < 0.85:
        explanations.append(
            f"Sensor confidence reduced ({trust.confidence:.2f}, status={trust.status}); uncertainty penalty applied."
        )

    # Classification rules enforcing STRIDE's anti-false-safe guarantee
    confirmed_high_hazard = (
        latest_reading.flood_sensor_state == "WET"
        or (latest_reading.water_depth_cm is not None and latest_reading.water_depth_cm >= 10.0)
        or (latest_reading.trench_active is True and latest_reading.plunger_position == "EXTENDED")
    )

    if trust.confidence < weights.min_confidence_for_known and not confirmed_high_hazard:
        level = "UNKNOWN"
        explanations.append(
            "Sensor confidence too low to confirm road state; classified as UNKNOWN rather than SAFE."
        )
    elif hazard_score >= weights.danger_threshold:
        level = "DANGER"
    elif hazard_score >= weights.warning_threshold:
        level = "WARNING"
    elif trust.confidence < weights.min_confidence_for_safe:
        level = "WARNING"
        explanations.append(
            "Sensor confidence below threshold for SAFE classification; downgraded to WARNING."
        )
    else:
        level = "SAFE"

    return HazardResult(score=hazard_score, level=level), explanations, missing_or_suspicious
