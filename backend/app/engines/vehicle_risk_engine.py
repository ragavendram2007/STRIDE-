"""
Vehicle-Specific Risk Engine.

Calculates distinct risk scores and classifications for two-wheelers, cars,
heavy vehicles, and ambulances using configurable vulnerability profiles
(simulation assumptions).
"""

from typing import Dict, Optional, Tuple

from app.config import settings
from app.models.db_models import RoadSegment, SensorReading
from app.schemas.analysis_schema import HazardResult, SensorTrustResult, VehicleRiskDetail


def _classify_vehicle_score(score: float, is_unknown: bool) -> str:
    if is_unknown and score < 60.0:
        return "UNKNOWN"
    if score >= 80.0:
        return "CRITICAL"
    if score >= 60.0:
        return "HIGH"
    if score >= 35.0:
        return "MEDIUM"
    return "LOW"


def evaluate_vehicle_risks(
    road: RoadSegment,
    latest_reading: Optional[SensorReading],
    hazard: HazardResult,
    trust: SensorTrustResult,
) -> Tuple[Dict[str, str], Dict[str, VehicleRiskDetail]]:
    """Return compact {vehicle: risk} map and detailed per-vehicle risk breakdown."""
    compact: Dict[str, str] = {}
    details: Dict[str, VehicleRiskDetail] = {}

    is_wet = latest_reading is not None and latest_reading.flood_sensor_state == "WET"
    has_subsurface = latest_reading is not None and (
        latest_reading.trench_active is True
        or latest_reading.plunger_position == settings.sensor_semantics.plunger_extended_state
        or road.pre_existing_weakness >= 0.4
    )
    uncertainty_factor = (1.0 - trust.confidence) * 25.0

    for vehicle_type, profile in settings.vehicle_profiles.items():
        if hazard.level == "UNKNOWN" and latest_reading is None:
            score = round(min(100.0, hazard.score * profile.uncertainty_sensitivity), 1)
            compact[vehicle_type] = "UNKNOWN"
            details[vehicle_type] = VehicleRiskDetail(
                risk="UNKNOWN",
                score=score,
                reason="Monitoring offline; vehicle risk cannot be verified safe.",
            )
            continue

        score = hazard.score * profile.base_vulnerability
        reasons = []

        if is_wet:
            water_bonus = 12.0 * (profile.water_sensitivity - 1.0)
            score += water_bonus
            if profile.water_sensitivity > 1.1:
                reasons.append("High sensitivity to surface water/hydroplaning.")
        if has_subsurface:
            sub_bonus = 15.0 * (profile.subsurface_sensitivity - 1.0)
            score += sub_bonus
            if profile.subsurface_sensitivity > 1.1:
                reasons.append("High axle/load sensitivity to subsurface trench or void.")

        if trust.confidence < 0.7:
            score += uncertainty_factor * (profile.uncertainty_sensitivity - 0.8)
            reasons.append("Reduced sensor confidence increases uncertainty risk.")

        final_score = round(max(0.0, min(100.0, score)), 1)
        risk_label = _classify_vehicle_score(final_score, is_unknown=(hazard.level == "UNKNOWN"))
        if not reasons:
            reasons.append(f"Derived from road hazard ({hazard.score}) and {vehicle_type} profile.")

        compact[vehicle_type] = risk_label
        details[vehicle_type] = VehicleRiskDetail(
            risk=risk_label,
            score=final_score,
            reason=" ".join(reasons),
        )

    return compact, details
