"""SQLAlchemy ORM models for STRIDE historical and operational data."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RoadSegment(Base):
    """Simulated road segment metadata and baseline structural weakness."""

    __tablename__ = "road_segments"

    road_id = Column(String(32), primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    start_node = Column(String(64), nullable=False)
    end_node = Column(String(64), nullable=False)
    length_km = Column(Float, nullable=False)
    pre_existing_weakness = Column(Float, default=0.0, nullable=False)  # 0.0 to 1.0 simulation assumption
    is_manually_blocked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    readings = relationship("SensorReading", back_populates="road", cascade="all, delete-orphan")


class SensorReading(Base):
    """Normalized sensor reading received from TerraProbe Sentinel Tile v1.0."""

    __tablename__ = "sensor_readings"
    __table_args__ = (
        UniqueConstraint("road_id", "timestamp", name="uq_sensor_road_timestamp"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    received_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    trench_active = Column(Boolean, nullable=True)
    rain_flood_active = Column(Boolean, nullable=True)
    plunger_position = Column(String(32), nullable=True)
    microswitch_state = Column(String(32), nullable=True)
    flood_sensor_state = Column(String(32), nullable=True)
    water_depth_cm = Column(Float, nullable=True)
    probe_depth_cm = Column(Float, nullable=True)
    battery_percent = Column(Float, nullable=True)
    power_mode = Column(String(32), nullable=True)
    sensor_status = Column(String(32), nullable=True)
    raw_payload = Column(JSON, nullable=True)

    road = relationship("RoadSegment", back_populates="readings")


class SensorReliabilityRecord(Base):
    """Historical sensor trust & reliability assessments."""

    __tablename__ = "sensor_reliability_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    sensor_status = Column(String(32), nullable=False)
    reliability_score = Column(Float, nullable=False)
    confidence_contribution = Column(Float, nullable=False)
    last_seen_timestamp = Column(DateTime(timezone=True), nullable=True)
    missing_fields = Column(JSON, nullable=False, default=list)
    anomalies = Column(JSON, nullable=False, default=list)
    fault_explanation = Column(Text, nullable=False)


class RiskAnalysisRecord(Base):
    """Historical road hazard analysis outputs."""

    __tablename__ = "risk_analysis_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    hazard_score = Column(Float, nullable=False)
    hazard_level = Column(String(32), nullable=False)
    sensor_confidence = Column(Float, nullable=False)
    explanation = Column(JSON, nullable=False, default=list)
    missing_or_suspicious = Column(JSON, nullable=False, default=list)


class VehicleRiskRecord(Base):
    """Historical vehicle-specific risk scores."""

    __tablename__ = "vehicle_risk_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    results = Column(JSON, nullable=False)


class SpeedRecommendationRecord(Base):
    """Historical flood-adaptive speed advisory outputs."""

    __tablename__ = "speed_recommendation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    recommendations = Column(JSON, nullable=False)


class ForecastRecord(Base):
    """Historical progressive erosion forecast outputs."""

    __tablename__ = "forecast_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    status = Column(String(64), nullable=False)
    trend = Column(String(64), nullable=True)
    early_warning = Column(Boolean, default=False, nullable=False)
    details = Column(JSON, nullable=False)


class RoutingResultRecord(Base):
    """Stored route calculation comparisons."""

    __tablename__ = "routing_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    start_node = Column(String(64), nullable=False)
    end_node = Column(String(64), nullable=False)
    vehicle_type = Column(String(32), nullable=False)
    selected_route = Column(JSON, nullable=False)
    total_distance_km = Column(Float, nullable=False)
    aggregate_risk = Column(Float, nullable=False)
    reason = Column(Text, nullable=False)


class RepairPriorityRecord(Base):
    """Stored municipal repair prioritisation snapshots."""

    __tablename__ = "repair_priority_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    road_id = Column(String(32), ForeignKey("road_segments.road_id"), nullable=False, index=True)
    priority_level = Column(String(32), nullable=False)
    priority_score = Column(Float, nullable=False)
    main_reason = Column(Text, nullable=False)
    suggested_action = Column(Text, nullable=False)
