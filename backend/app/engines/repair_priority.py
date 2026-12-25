"""
Municipal Repair Prioritisation Engine.

Ranks road segments for inspection and repair based on hazard score,
subsurface weakness, deterioration trend, sensor confidence, and persistence.
Missing sensor readings never reduce a road's priority automatically.
"""

from datetime import datetime, timezone
from typing import Dict, List

from app.models.db_models import RoadSegment
from app.schemas.analysis_schema import CombinedRoadAnalysis
from app.schemas.municipal_schema import RepairPriorityItem, RepairPriorityResponse


def rank_repair_priorities(
    roads: List[RoadSegment],
    analyses: Dict[str, CombinedRoadAnalysis],
    persistence_counts: Dict[str, int],
) -> RepairPriorityResponse:
    """Rank all road segments from highest to lowest municipal repair/inspection priority."""
    scored_items: List[RepairPriorityItem] = []

    for road in roads:
        analysis = analyses.get(road.road_id)
        if analysis is None:
            continue

        hazard_score = analysis.hazard.score
        hazard_level = analysis.hazard.level
        confidence = analysis.sensor_trust.confidence
        weakness = road.pre_existing_weakness * 100.0
        persistence_bonus = min(15.0, persistence_counts.get(road.road_id, 0) * 3.0)
        trend_bonus = 12.0 if analysis.forecast.early_warning else 0.0

        # Anti-false-safe guarantee: low sensor confidence INCREASES inspection priority
        # rather than letting missing readings lower priority.
        blind_spot_bonus = (1.0 - confidence) * 20.0

        priority_score = round(
            min(
                100.0,
                0.50 * hazard_score
                + 0.20 * weakness
                + persistence_bonus
                + trend_bonus
                + blind_spot_bonus,
            ),
            1,
        )

        if priority_score >= 75.0 or hazard_level == "DANGER":
            level = "CRITICAL"
            action = "Dispatch structural & drainage inspection crew immediately; consider temporary restriction."
        elif priority_score >= 55.0 or hazard_level == "UNKNOWN":
            level = "HIGH"
            action = (
                "Inspect sensor hardware and subsurface integrity on-site."
                if hazard_level == "UNKNOWN"
                else "Schedule urgent subsurface probe and drainage check within 24 hours."
            )
        elif priority_score >= 35.0:
            level = "MEDIUM"
            action = "Monitor telemetry closely and include in next municipal maintenance cycle."
        else:
            level = "LOW"
            action = "Routine monitoring."

        reasons = []
        if hazard_level == "UNKNOWN":
            reasons.append("Monitoring unavailable/unreliable (blind spot requires physical inspection)")
        else:
            reasons.append(f"Hazard {hazard_level} (score {hazard_score})")
        if analysis.forecast.early_warning:
            reasons.append("Worsening erosion trend detected")
        if road.pre_existing_weakness >= 0.35:
            reasons.append(f"High pre-existing structural weakness ({road.pre_existing_weakness:.2f})")
        if persistence_counts.get(road.road_id, 0) >= 2:
            reasons.append("Persistent elevated hazard across multiple readings")

        scored_items.append(
            RepairPriorityItem(
                rank=0,
                road_id=road.road_id,
                road_name=road.name,
                priority_level=level,
                priority_score=priority_score,
                hazard_score=hazard_score,
                hazard_level=hazard_level,
                sensor_confidence=confidence,
                main_reason="; ".join(reasons),
                suggested_action=action,
            )
        )

    scored_items.sort(key=lambda item: item.priority_score, reverse=True)
    for idx, item in enumerate(scored_items, start=1):
        item.rank = idx

    return RepairPriorityResponse(
        generated_at=datetime.now(timezone.utc),
        total_roads=len(scored_items),
        priorities=scored_items,
    )
