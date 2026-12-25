"""Pydantic schemas for simulator ingestion and standardized sensor readings."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class StandardSensorInput(BaseModel):
    """
    Standardized STRIDE sensor payload mapped from TerraProbe Sentinel Tile v1.0.
    All numerical fields that the simulator cannot supply remain Optional (None).
    """

    road_id: str = Field(..., min_length=1, max_length=32, description="Road segment identifier, e.g. R001")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="ISO-8601 UTC timestamp of the reading",
    )
    trench_active: Optional[bool] = Field(default=None, description="Simulator control: Form Sub-Surface Trench ON/OFF")
    rain_flood_active: Optional[bool] = Field(default=None, description="Simulator control: Rain & Flood Water ON/OFF")
    plunger_position: Optional[Literal["EXTENDED", "RETRACTED"]] = Field(
        default=None,
        description="Spring Plunger Rod state (discrete, not a depth measurement)",
    )
    microswitch_state: Optional[Literal["OPEN", "CLOSED", "FAULT"]] = Field(
        default=None,
        description="Internal Micro-Switch state (OPEN is valid, not auto-fault)",
    )
    flood_sensor_state: Optional[Literal["DRY", "WET"]] = Field(
        default=None,
        description="Flood / Ultrasonic discrete state",
    )
    water_depth_cm: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=500.0,
        description="Measured water depth in cm if available; null if unavailable",
    )
    probe_depth_cm: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=500.0,
        description="Measured probe displacement in cm if available; null if unavailable",
    )
    battery_percent: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Battery level percentage (0-100) if available",
    )
    power_mode: Optional[Literal["DEEP_SLEEP", "ACTIVE"]] = Field(
        default=None,
        description="ESP32 power state (DEEP_SLEEP is a power state, not proof of safety)",
    )
    sensor_status: Optional[Literal["ACTIVE", "DEGRADED", "FAULT", "OFFLINE"]] = Field(
        default=None,
        description="Reported sensor node status",
    )

    @field_validator("road_id")
    @classmethod
    def normalize_road_id(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("road_id must not be empty")
        return cleaned


class SensorIngestResponse(BaseModel):
    """Response returned after ingesting a simulator sensor reading."""

    status: str
    road_id: str
    timestamp: datetime
    reading_id: int
    adapter_notes: List[str] = Field(default_factory=list)
    analysis_summary: Dict[str, Any]


class SensorReadingOut(BaseModel):
    """Serialized historical sensor reading."""

    id: int
    road_id: str
    timestamp: datetime
    received_at: datetime
    trench_active: Optional[bool] = None
    rain_flood_active: Optional[bool] = None
    plunger_position: Optional[str] = None
    microswitch_state: Optional[str] = None
    flood_sensor_state: Optional[str] = None
    water_depth_cm: Optional[float] = None
    probe_depth_cm: Optional[float] = None
    battery_percent: Optional[float] = None
    power_mode: Optional[str] = None
    sensor_status: Optional[str] = None

    model_config = {"from_attributes": True}
