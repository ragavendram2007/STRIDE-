"""
Flood-Adaptive Safe-Speed Advisor.

Recommends experimental simulation speed advisories per vehicle class.
Never returns an unjustified normal/safe speed when critical sensor data is unavailable.
"""

from typing import Any, Dict, Optional, Tuple

from app.config import settings
from app.models.db_models import SensorReading
from app.schemas.analysis_schema import (
    HazardResult,
    SensorTrustResult,
    SpeedAdvisoryDetail,
    VehicleRiskDetail,
)


def compute_speed_advisories(
    latest_reading: Optional[SensorReading],
    hazard: HazardResult,
    trust: SensorTrustResult,
    vehicle_details: Dict[str, VehicleRiskDetail],
) -> Tuple[Dict[str, Any], Dict[str, SpeedAdvisoryDetail]]:
    """
    Generate compact dashboard speed map (e.g. two_wheeler_kmph) and detailed
    per-vehicle speed recommendations.
    """
    compact: Dict[str, Any] = {}
    details: Dict[str, SpeedAdvisoryDetail] = {}

    water_depth = latest_reading.water_depth_cm if latest_reading else None

    for vehicle_type, profile in settings.vehicle_profiles.items():
        v_detail = vehicle_details[vehicle_type]

        # If monitoring is unavailable or confidence is too low without confirmed hazard
        if hazard.level == "UNKNOWN" or trust.confidence < settings.risk_weights.min_confidence_for_known:
            caution_speed = round(profile.max_nominal_speed_kmph * 0.4, 0)
            avoid = vehicle_type == "ambulance"
            compact[f"{vehicle_type}_kmph"] = None if hazard.level == "UNKNOWN" else caution_speed
            details[vehicle_type] = SpeedAdvisoryDetail(
                recommended_speed_kmph=None if hazard.level == "UNKNOWN" else caution_speed,
                category="UNKNOWN" if hazard.level == "UNKNOWN" else "CAUTION",
                avoid_road=avoid,
                reason=(
                    "Critical sensor data unavailable or unreliable; cannot recommend a normal safe speed "
                    "(experimental simulation advisory)."
                ),
            )
            continue

        if v_detail.score >= profile.avoid_risk_threshold or hazard.score >= settings.BLOCKED_HAZARD_THRESHOLD:
            recommended = 0.0
            category = "AVOID"
            avoid = True
            reason = (
                f"Vehicle risk score ({v_detail.score}) exceeds threshold ({profile.avoid_risk_threshold}); "
                "route avoidance recommended (experimental simulation output)."
            )
        else:
            # Scale speed down smoothly with vehicle risk and water depth
            risk_factor = max(0.2, 1.0 - (v_detail.score / 110.0))
            water_factor = 1.0
            if water_depth is not None and water_depth > 0:
                water_factor = max(0.25, 1.0 - (water_depth / 40.0))
            confidence_factor = max(0.6, trust.confidence)

            raw_speed = profile.max_nominal_speed_kmph * risk_factor * water_factor * confidence_factor
            recommended = float(max(10, round(raw_speed / 5.0) * 5))
            avoid = False

            if v_detail.risk in {"HIGH", "CRITICAL"} or recommended <= 20:
                category = "SLOW"
                reason = "Elevated flood/subsurface risk; reduced speed advised (experimental simulation)."
            elif v_detail.risk == "MEDIUM" or trust.confidence < 0.85:
                category = "CAUTION"
                reason = "Moderate risk or partial sensor confidence; proceed with caution."
            else:
                category = "NORMAL"
                reason = "Simulated conditions within nominal advisory bounds (not a certified limit)."

        compact[f"{vehicle_type}_kmph"] = recommended
        details[vehicle_type] = SpeedAdvisoryDetail(
            recommended_speed_kmph=recommended,
            category=category,
            avoid_road=avoid,
            reason=reason,
        )

    return compact, details
