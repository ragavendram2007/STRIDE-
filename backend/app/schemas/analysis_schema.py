"""Pydantic schemas for risk, sensor trust, vehicle risk, speed advisory, and forecasting."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class HazardResult(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0)
    level: Literal["SAFE", "WARNING", "DANGER", "UNKNOWN"]
    simulation_disclaimer: str = (
        "Simulation assumption score (0-100); not a scientifically calibrated road-safety limit."
    )


class SensorTrustResult(BaseModel):
    confidence: float = Field(..., ge=0.0, le=1.0)
    status: Literal["TRUSTED", "PARTIAL", "UNRELIABLE", "FAULTY", "OFFLINE"]
    reliability_score: float = Field(..., ge=0.0, le=1.0)
    last_seen_timestamp: Optional[datetime] = None
    missing_fields: List[str] = Field(default_factory=list)
    anomalies: List[str] = Field(default_factory=list)
    fault_explanation: str


class VehicleRiskDetail(BaseModel):
    risk: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"]
    score: float = Field(..., ge=0.0, le=100.0)
    reason: str


class SpeedAdvisoryDetail(BaseModel):
    recommended_speed_kmph: Optional[float] = None
    category: Literal["NORMAL", "CAUTION", "SLOW", "AVOID", "UNKNOWN"]
    avoid_road: bool
    reason: str


class ForecastResult(BaseModel):
    status: str
    data_points_available: int
    observed_water_trend: Optional[str] = None
    observed_probe_trend: Optional[str] = None
    risk_slope_per_reading: Optional[float] = None
    simulated_next_hazard_estimate: Optional[float] = None
    early_warning: bool = False
    disclaimer: str = (
        "Experimental simulation trend; observed history is separated from simulated estimates."
    )


class CombinedRoadAnalysis(BaseModel):
    """Dashboard-ready combined road intelligence response."""

    road_id: str
    road_name: str
    timestamp: Optional[datetime] = None
    hazard: HazardResult
    sensor_trust: SensorTrustResult
    vehicle_risk: Dict[str, str]
    vehicle_risk_details: Dict[str, VehicleRiskDetail]
    speed_advisory: Dict[str, Any]
    speed_advisory_details: Dict[str, SpeedAdvisoryDetail]
    forecast: ForecastResult
    explanation: List[str] = Field(default_factory=list)
    missing_or_suspicious: List[str] = Field(default_factory=list)
