"""Intelligent road-network routing endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.engines.routing_engine import calculate_routes
from app.models.db_models import RoadSegment, RoutingResultRecord
from app.schemas.routing_schema import RouteComparisonResponse, RouteRequest
from app.services.analysis_service import analyze_all_roads

router = APIRouter(prefix="/api/routes", tags=["Intelligent Routing"])


@router.post(
    "/calculate",
    response_model=RouteComparisonResponse,
    summary="Calculate risk-aware and shortest routes between two nodes",
)
def post_calculate_route(request: RouteRequest, db: Session = Depends(get_db)):
    roads = db.query(RoadSegment).all()
    analyses = analyze_all_roads(db)

    try:
        result = calculate_routes(
            roads=roads,
            analyses=analyses,
            start_node=request.start_node,
            end_node=request.end_node,
            vehicle_type=request.vehicle_type,
            prefer_lowest_risk=request.prefer_lowest_risk,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    db.add(
        RoutingResultRecord(
            start_node=result.start_node,
            end_node=result.end_node,
            vehicle_type=result.vehicle_type,
            selected_route=result.selected_route.model_dump(),
            total_distance_km=result.selected_route.total_distance_km,
            aggregate_risk=result.selected_route.aggregate_risk,
            reason=result.selected_route.reason,
        )
    )
    db.commit()
    return result
