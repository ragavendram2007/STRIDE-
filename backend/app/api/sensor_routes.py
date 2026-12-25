"""Sensor ingestion and historical telemetry endpoints."""

from typing import Any, Dict, List
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.db_models import RoadSegment, SensorReading
from app.schemas.sensor_schema import SensorIngestResponse, SensorReadingOut
from app.services.analysis_service import ingest_sensor_payload

router = APIRouter(prefix="/api/sensor-data", tags=["Sensor Data"])


@router.post(
    "",
    response_model=SensorIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest TerraProbe Sentinel Tile v1.0 sensor telemetry",
)
def post_sensor_data(
    payload: Dict[str, Any] = Body(
        ...,
        examples=[
            {
                "road_id": "R001",
                "timestamp": "2026-12-25T18:30:00Z",
                "trench_active": True,
                "rain_flood_active": False,
                "plunger_position": "EXTENDED",
                "microswitch_state": "OPEN",
                "flood_sensor_state": "DRY",
                "water_depth_cm": 0,
                "probe_depth_cm": None,
                "battery_percent": 85,
                "power_mode": "DEEP_SLEEP",
                "sensor_status": "ACTIVE",
            }
        ],
    ),
    db: Session = Depends(get_db),
):
    """Receive, adapt, validate, and store simulator sensor output, then compute risk."""
    try:
        return ingest_sensor_payload(db, payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc


@router.get(
    "/latest",
    response_model=List[SensorReadingOut],
    summary="Get latest sensor reading per road segment",
)
def get_latest_sensor_data(db: Session = Depends(get_db)):
    subq = (
        db.query(
            SensorReading.road_id,
            func.max(SensorReading.id).label("max_id"),
        )
        .group_by(SensorReading.road_id)
        .subquery()
    )
    readings = (
        db.query(SensorReading)
        .join(subq, SensorReading.id == subq.c.max_id)
        .order_by(SensorReading.road_id.asc())
        .all()
    )
    return readings


@router.get(
    "/history/{road_id}",
    response_model=List[SensorReadingOut],
    summary="Get historical sensor readings for a road segment",
)
def get_sensor_history(
    road_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    normalized_id = road_id.strip().upper()
    road = db.query(RoadSegment).filter(RoadSegment.road_id == normalized_id).first()
    if road is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Road '{normalized_id}' not found.")

    readings = (
        db.query(SensorReading)
        .filter(SensorReading.road_id == normalized_id)
        .order_by(SensorReading.timestamp.desc(), SensorReading.id.desc())
        .limit(limit)
        .all()
    )
    return readings
