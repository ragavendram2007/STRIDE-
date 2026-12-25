"""
STRIDE Configuration & Simulation Assumptions.

NOTE: All risk weights, thresholds, vehicle vulnerability profiles, and speed
advisory rules defined here are SIMULATION ASSUMPTIONS for hackathon prototyping
and software demonstration. They are NOT scientifically calibrated or certified
civil-engineering / road-safety limits.
"""

import os
from typing import Dict, List
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class SensorSemanticsConfig(BaseModel):
    """Configurable interpretation of TerraProbe Sentinel Tile v1.0 discrete states."""

    # Which micro-switch state indicates a subsurface mechanical trigger (configurable)
    microswitch_trigger_state: str = "CLOSED"
    # Which micro-switch state indicates a hardware fault
    microswitch_fault_state: str = "FAULT"
    # Valid micro-switch states (OPEN is a valid operational state, never auto-treated as fault)
    valid_microswitch_states: List[str] = ["OPEN", "CLOSED", "FAULT"]

    # Plunger state indicating downward extension (possible void/trench, not a depth measurement)
    plunger_extended_state: str = "EXTENDED"
    valid_plunger_states: List[str] = ["EXTENDED", "RETRACTED"]

    valid_flood_states: List[str] = ["DRY", "WET"]
    valid_power_modes: List[str] = ["DEEP_SLEEP", "ACTIVE"]
    valid_sensor_statuses: List[str] = ["ACTIVE", "DEGRADED", "FAULT", "OFFLINE"]


class RiskWeightsConfig(BaseModel):
    """
    Simulation-assumption weights for the Sensor-Trust-Aware Risk Engine.
    """

    surface_water_weight: float = 0.35
    subsurface_weight: float = 0.35
    pre_existing_weakness_weight: float = 0.15
    uncertainty_penalty_weight: float = 0.15

    # Thresholds for hazard classification (0-100 scale)
    warning_threshold: float = 30.0
    danger_threshold: float = 60.0

    # Minimum sensor confidence required to classify a road as SAFE
    min_confidence_for_safe: float = 0.65
    # Below this confidence (with no confirmed hazard), road is classified UNKNOWN
    min_confidence_for_known: float = 0.45

    # Sudden jump threshold for numerical readings (anomaly detection)
    max_water_depth_jump_cm: float = 25.0
    max_probe_depth_jump_cm: float = 20.0


class VehicleProfile(BaseModel):
    """Configurable vulnerability profile for a vehicle class (simulation assumption)."""

    base_vulnerability: float
    water_sensitivity: float
    subsurface_sensitivity: float
    uncertainty_sensitivity: float
    max_nominal_speed_kmph: float
    avoid_risk_threshold: float
    avoid_unknown_roads: bool = False


class Settings(BaseSettings):
    """Application settings loaded from environment variables or defaults."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "STRIDE Intelligence Backend"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    DATABASE_URL: str = (
        "sqlite:////tmp/stride.db" if os.getenv("VERCEL") == "1" else "sqlite:///./stride.db"
    )
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "*",
    ]
    LOG_LEVEL: str = "INFO"

    # Sensor trust parameters (simulation assumptions)
    SENSOR_STALE_SECONDS: int = 300
    LOW_BATTERY_THRESHOLD: float = 20.0
    REPEATED_READING_LIMIT: int = 5

    # Forecasting parameters (simulation assumptions)
    MIN_FORECAST_POINTS: int = 4
    FORECAST_WARNING_SLOPE: float = 3.0

    # Routing parameters (simulation assumptions)
    BLOCKED_HAZARD_THRESHOLD: float = 85.0
    AMBULANCE_MAX_ACCEPTABLE_RISK: float = 55.0

    sensor_semantics: SensorSemanticsConfig = SensorSemanticsConfig()
    risk_weights: RiskWeightsConfig = RiskWeightsConfig()

    vehicle_profiles: Dict[str, VehicleProfile] = {
        "two_wheeler": VehicleProfile(
            base_vulnerability=1.20,
            water_sensitivity=1.35,
            subsurface_sensitivity=1.15,
            uncertainty_sensitivity=1.25,
            max_nominal_speed_kmph=50.0,
            avoid_risk_threshold=65.0,
            avoid_unknown_roads=False,
        ),
        "car": VehicleProfile(
            base_vulnerability=0.90,
            water_sensitivity=0.95,
            subsurface_sensitivity=0.90,
            uncertainty_sensitivity=1.00,
            max_nominal_speed_kmph=60.0,
            avoid_risk_threshold=75.0,
            avoid_unknown_roads=False,
        ),
        "heavy_vehicle": VehicleProfile(
            base_vulnerability=1.15,
            water_sensitivity=0.80,
            subsurface_sensitivity=1.40,
            uncertainty_sensitivity=1.15,
            max_nominal_speed_kmph=45.0,
            avoid_risk_threshold=65.0,
            avoid_unknown_roads=False,
        ),
        "ambulance": VehicleProfile(
            base_vulnerability=1.10,
            water_sensitivity=1.05,
            subsurface_sensitivity=1.20,
            uncertainty_sensitivity=1.30,
            max_nominal_speed_kmph=70.0,
            avoid_risk_threshold=55.0,
            avoid_unknown_roads=True,
        ),
    }


settings = Settings()
