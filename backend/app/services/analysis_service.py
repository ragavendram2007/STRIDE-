"""
Analysis Service.

Orchestrates sensor ingestion, historical SQLite persistence, and all
intelligence engines (Sensor Trust, Risk, Vehicle Risk, Speed Advisory,
and Progressive Erosion Forecasting).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.adapters.terraprobe_adapter import adapt_terraprobe_payload
from app.engines.erosion_forecast import forecast_road_erosion
from app.engines.repair_priority import rank_repair_priorities
from app.engines.risk_engine import evaluate_road_risk
from app.engines.sensor_trust_engine import evaluate_sensor_trust
from app.engines.speed_advisor import compute_speed_advisories
from app.engines.vehicle_risk_engine import evaluate_vehicle_risks
from app.models.db_models import (
    ForecastRecord,
    RepairPriorityRecord,
    RiskAnalysisRecord,
    RoadSegment,
    SensorReading,
    SensorReliabilityRecord,
    SpeedRecommendationRecord,
    VehicleRiskRecord,
)
from app.schemas.analysis_schema import CombinedRoadAnalysis
from app.schemas.municipal_schema import DashboardSummaryResponse, RepairPriorityResponse
from app.schemas.sensor_schema import SensorIngestResponse


def get_or_create_road(db: Session, road_id: str) -> RoadSegment:
    road = db.query(RoadSegment).filter(RoadSegment.road_id == road_id).first()
    if road is not None:
        return road
    # Allow dynamic registration of new simulated tiles while keeping topology valid
    road = RoadSegment(
        road_id=road_id,
        name=f"Simulated Segment {road_id}",
        start_node=f"EXT_{road_id}_A",
        end_node=f"EXT_{road_id}_B",
        length_km=1.0,
        pre_existing_weakness=0.2,
        is_manually_blocked=False,
    )
    db.add(road)
    db.commit()
    db.refresh(road)
    return road


def analyze_road(
    db: Session,
    road: RoadSegment,
    persist_history: bool = False,
    now: Optional[datetime] = None,
) -> CombinedRoadAnalysis:
    """Run all intelligence engines for a single road segment."""
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.road_id == road.road_id)
        .order_by(SensorReading.timestamp.asc(), SensorReading.id.asc())
        .all()
    )
    latest = readings[-1] if readings else None

    trust = evaluate_sensor_trust(latest, readings, now=now)
    hazard, explanation, missing_or_suspicious = evaluate_road_risk(road, latest, trust, readings)
    vehicle_compact, vehicle_details = evaluate_vehicle_risks(road, latest, hazard, trust)
    speed_compact, speed_details = compute_speed_advisories(latest, hazard, trust, vehicle_details)

    risk_history = (
        db.query(RiskAnalysisRecord)
        .filter(RiskAnalysisRecord.road_id == road.road_id)
        .order_by(RiskAnalysisRecord.timestamp.asc(), RiskAnalysisRecord.id.asc())
        .all()
    )

    if persist_history:
        ts = latest.timestamp if latest else datetime.now(timezone.utc)
        new_risk_rec = RiskAnalysisRecord(
            road_id=road.road_id,
            timestamp=ts,
            hazard_score=hazard.score,
            hazard_level=hazard.level,
            sensor_confidence=trust.confidence,
            explanation=explanation,
            missing_or_suspicious=missing_or_suspicious,
        )
        db.add(new_risk_rec)
        db.add(
            SensorReliabilityRecord(
                road_id=road.road_id,
                timestamp=ts,
                sensor_status=trust.status,
                reliability_score=trust.reliability_score,
                confidence_contribution=trust.confidence,
                last_seen_timestamp=trust.last_seen_timestamp,
                missing_fields=trust.missing_fields,
                anomalies=trust.anomalies,
                fault_explanation=trust.fault_explanation,
            )
        )
        db.add(
            VehicleRiskRecord(
                road_id=road.road_id,
                timestamp=ts,
                results={k: v.model_dump() for k, v in vehicle_details.items()},
            )
        )
        db.add(
            SpeedRecommendationRecord(
                road_id=road.road_id,
                timestamp=ts,
                recommendations={k: v.model_dump() for k, v in speed_details.items()},
            )
        )
        db.flush()
        risk_history.append(new_risk_rec)

    forecast = forecast_road_erosion(readings, risk_history)

    if persist_history:
        db.add(
            ForecastRecord(
                road_id=road.road_id,
                timestamp=latest.timestamp if latest else datetime.now(timezone.utc),
                status=forecast.status,
                trend=forecast.observed_water_trend,
                early_warning=forecast.early_warning,
                details=forecast.model_dump(),
            )
        )
        db.commit()

    return CombinedRoadAnalysis(
        road_id=road.road_id,
        road_name=road.name,
        timestamp=latest.timestamp if latest else None,
        hazard=hazard,
        sensor_trust=trust,
        vehicle_risk=vehicle_compact,
        vehicle_risk_details=vehicle_details,
        speed_advisory=speed_compact,
        speed_advisory_details=speed_details,
        forecast=forecast,
        explanation=explanation,
        missing_or_suspicious=missing_or_suspicious,
    )


def ingest_sensor_payload(db: Session, raw_payload: Dict[str, Any]) -> SensorIngestResponse:
    """Validate/adapt TerraProbe payload, store without duplicates, and run analysis."""
    standard, notes = adapt_terraprobe_payload(raw_payload)
    road = get_or_create_road(db, standard.road_id)

    ts = standard.timestamp
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)

    existing = (
        db.query(SensorReading)
        .filter(SensorReading.road_id == standard.road_id, SensorReading.timestamp == ts)
        .first()
    )

    if existing is not None:
        # Update existing record for same (road_id, timestamp) to avoid duplicates
        existing.trench_active = standard.trench_active
        existing.rain_flood_active = standard.rain_flood_active
        existing.plunger_position = standard.plunger_position
        existing.microswitch_state = standard.microswitch_state
        existing.flood_sensor_state = standard.flood_sensor_state
        existing.water_depth_cm = standard.water_depth_cm
        existing.probe_depth_cm = standard.probe_depth_cm
        existing.battery_percent = standard.battery_percent
        existing.power_mode = standard.power_mode
        existing.sensor_status = standard.sensor_status
        existing.raw_payload = raw_payload
        db.commit()
        db.refresh(existing)
        reading = existing
        notes.append("Updated existing reading for matching (road_id, timestamp) to avoid duplicates.")
    else:
        reading = SensorReading(
            road_id=standard.road_id,
            timestamp=ts,
            trench_active=standard.trench_active,
            rain_flood_active=standard.rain_flood_active,
            plunger_position=standard.plunger_position,
            microswitch_state=standard.microswitch_state,
            flood_sensor_state=standard.flood_sensor_state,
            water_depth_cm=standard.water_depth_cm,
            probe_depth_cm=standard.probe_depth_cm,
            battery_percent=standard.battery_percent,
            power_mode=standard.power_mode,
            sensor_status=standard.sensor_status,
            raw_payload=raw_payload,
        )
        db.add(reading)
        db.commit()
        db.refresh(reading)

    analysis = analyze_road(db, road, persist_history=True, now=ts)

    return SensorIngestResponse(
        status="INGESTED",
        road_id=standard.road_id,
        timestamp=ts,
        reading_id=reading.id,
        adapter_notes=notes,
        analysis_summary={
            "hazard": analysis.hazard.model_dump(),
            "sensor_trust": {
                "confidence": analysis.sensor_trust.confidence,
                "status": analysis.sensor_trust.status,
            },
            "vehicle_risk": analysis.vehicle_risk,
            "speed_advisory": analysis.speed_advisory,
        },
    )


def analyze_all_roads(db: Session) -> Dict[str, CombinedRoadAnalysis]:
    roads = db.query(RoadSegment).order_by(RoadSegment.road_id.asc()).all()
    return {road.road_id: analyze_road(db, road, persist_history=False) for road in roads}


def get_repair_priorities(db: Session, persist: bool = True) -> RepairPriorityResponse:
    roads = db.query(RoadSegment).order_by(RoadSegment.road_id.asc()).all()
    analyses = {road.road_id: analyze_road(db, road, persist_history=False) for road in roads}

    persistence_counts: Dict[str, int] = {}
    for road in roads:
        count = (
            db.query(RiskAnalysisRecord)
            .filter(
                RiskAnalysisRecord.road_id == road.road_id,
                RiskAnalysisRecord.hazard_level.in_(["WARNING", "DANGER", "UNKNOWN"]),
            )
            .count()
        )
        persistence_counts[road.road_id] = count

    response = rank_repair_priorities(roads, analyses, persistence_counts)

    if persist:
        for item in response.priorities:
            db.add(
                RepairPriorityRecord(
                    road_id=item.road_id,
                    priority_level=item.priority_level,
                    priority_score=item.priority_score,
                    main_reason=item.main_reason,
                    suggested_action=item.suggested_action,
                )
            )
        db.commit()

    return response


def get_dashboard_summary(db: Session) -> DashboardSummaryResponse:
    roads = db.query(RoadSegment).order_by(RoadSegment.road_id.asc()).all()
    analyses = {road.road_id: analyze_road(db, road, persist_history=False) for road in roads}
    priorities = get_repair_priorities(db, persist=False)

    counts = {"SAFE": 0, "WARNING": 0, "DANGER": 0, "UNKNOWN": 0}
    confidences: List[float] = []
    early_warnings: List[str] = []
    road_summaries: List[Dict[str, Any]] = []

    for road in roads:
        a = analyses[road.road_id]
        counts[a.hazard.level] = counts.get(a.hazard.level, 0) + 1
        confidences.append(a.sensor_trust.confidence)
        if a.forecast.early_warning:
            early_warnings.append(road.road_id)
        road_summaries.append(
            {
                "road_id": road.road_id,
                "road_name": road.name,
                "start_node": road.start_node,
                "end_node": road.end_node,
                "length_km": road.length_km,
                "hazard": a.hazard.model_dump(),
                "sensor_trust": {
                    "confidence": a.sensor_trust.confidence,
                    "status": a.sensor_trust.status,
                },
                "vehicle_risk": a.vehicle_risk,
                "speed_advisory": a.speed_advisory,
                "forecast_status": a.forecast.status,
            }
        )

    avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

    return DashboardSummaryResponse(
        generated_at=datetime.now(timezone.utc),
        total_roads=len(roads),
        counts_by_hazard_level=counts,
        average_sensor_confidence=avg_conf,
        roads_with_early_warning=early_warnings,
        top_priority_repairs=priorities.priorities[:5],
        roads=road_summaries,
    )
