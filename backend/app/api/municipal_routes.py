"""Municipal repair prioritisation and dashboard summary endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.municipal_schema import DashboardSummaryResponse, RepairPriorityResponse
from app.services.analysis_service import get_dashboard_summary, get_repair_priorities

router = APIRouter(prefix="/api", tags=["Municipal & Dashboard"])


@router.get(
    "/municipal/repair-priority",
    response_model=RepairPriorityResponse,
    summary="Get ranked list of road segments for municipal inspection and repair",
)
def get_municipal_repair_priority(db: Session = Depends(get_db)):
    return get_repair_priorities(db, persist=True)


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryResponse,
    summary="Get aggregated summary for the React web dashboard",
)
def get_summary(db: Session = Depends(get_db)):
    return get_dashboard_summary(db)
