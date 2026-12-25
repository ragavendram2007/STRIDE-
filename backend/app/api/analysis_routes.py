"""Road risk, vehicle risk, speed advisory, and erosion forecast endpoints."""

from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.db_models import RoadSegment
from app.schemas.analysis_schema import CombinedRoadAnalysis, ForecastResult
from app.services.analysis_service import analyze_road

router = APIRouter(prefix="/api", tags=["Road Analysis & Forecasting"])


def _get_road_or_404(db: Session, road_id: str) -> RoadSegment:
    normalized = road_id.strip().upper()
    road = db.query(RoadSegment).filter(RoadSegment.road_id == normalized).first()
    if road is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Road segment '{normalized}' not found.",
        )
    return road


@router.get("/roads", summary="List all simulated road segments with current risk status")
def list_roads(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    roads = db.query(RoadSegment).order_by(RoadSegment.road_id.asc()).all()
    output = []
    for road in roads:
        analysis = analyze_road(db, road, persist_history=False)
        output.append(
            {
                "road_id": road.road_id,
                "name": road.name,
                "start_node": road.start_node,
                "end_node": road.end_node,
                "length_km": road.length_km,
                "pre_existing_weakness": road.pre_existing_weakness,
                "is_manually_blocked": road.is_manually_blocked,
                "hazard": analysis.hazard.model_dump(),
                "sensor_trust": {
                    "confidence": analysis.sensor_trust.confidence,
                    "status": analysis.sensor_trust.status,
                },
            }
        )
    return output


@router.get("/roads/{road_id}/risk", summary="Get sensor-trust-aware hazard risk for a road")
def get_road_risk(road_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    road = _get_road_or_404(db, road_id)
    analysis = analyze_road(db, road, persist_history=False)
    return {
        "road_id": analysis.road_id,
        "road_name": analysis.road_name,
        "timestamp": analysis.timestamp,
        "hazard": analysis.hazard.model_dump(),
        "sensor_trust": analysis.sensor_trust.model_dump(),
        "explanation": analysis.explanation,
        "missing_or_suspicious": analysis.missing_or_suspicious,
    }


@router.get(
    "/analysis/{road_id}",
    response_model=CombinedRoadAnalysis,
    summary="Get full dashboard-ready analysis for a road segment",
)
def get_full_analysis(road_id: str, db: Session = Depends(get_db)):
    road = _get_road_or_404(db, road_id)
    return analyze_road(db, road, persist_history=False)


@router.get("/analysis/{road_id}/vehicles", summary="Get vehicle-specific risk breakdown")
def get_vehicle_analysis(road_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    road = _get_road_or_404(db, road_id)
    analysis = analyze_road(db, road, persist_history=False)
    return {
        "road_id": analysis.road_id,
        "timestamp": analysis.timestamp,
        "vehicle_risk": analysis.vehicle_risk,
        "details": {k: v.model_dump() for k, v in analysis.vehicle_risk_details.items()},
        "simulation_disclaimer": (
            "Configurable vehicle vulnerability assumptions; not validated real-world safety predictions."
        ),
    }


@router.get("/analysis/{road_id}/speed", summary="Get flood-adaptive speed advisory per vehicle")
def get_speed_advisory(road_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    road = _get_road_or_404(db, road_id)
    analysis = analyze_road(db, road, persist_history=False)
    return {
        "road_id": analysis.road_id,
        "timestamp": analysis.timestamp,
        "speed_advisory": analysis.speed_advisory,
        "details": {k: v.model_dump() for k, v in analysis.speed_advisory_details.items()},
        "simulation_disclaimer": (
            "Experimental simulation speed advisories; not certified road-safety speed limits."
        ),
    }


@router.get(
    "/forecast/{road_id}",
    response_model=ForecastResult,
    summary="Get progressive erosion trend forecast for a road segment",
)
def get_erosion_forecast(road_id: str, db: Session = Depends(get_db)):
    road = _get_road_or_404(db, road_id)
    analysis = analyze_road(db, road, persist_history=False)
    return analysis.forecast
