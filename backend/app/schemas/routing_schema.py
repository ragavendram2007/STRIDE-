"""Pydantic schemas for NetworkX road-network routing."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    start_node: str = Field(..., min_length=1, description="Origin intersection node ID, e.g. N1")
    end_node: str = Field(..., min_length=1, description="Destination intersection node ID, e.g. N8")
    vehicle_type: Literal["two_wheeler", "car", "heavy_vehicle", "ambulance"] = "car"
    prefer_lowest_risk: bool = True


class RouteSummary(BaseModel):
    nodes: List[str]
    road_ids: List[str]
    total_distance_km: float
    estimated_travel_time_min: float
    aggregate_risk: float
    max_segment_risk: float
    contains_unknown_roads: bool
    reason: str


class RouteComparisonResponse(BaseModel):
    start_node: str
    end_node: str
    vehicle_type: str
    selected_route: RouteSummary
    shortest_distance_route: Optional[RouteSummary] = None
    lowest_risk_route: Optional[RouteSummary] = None
    blocked_roads_avoided: List[str] = Field(default_factory=list)
    unknown_roads_present: List[str] = Field(default_factory=list)
    simulation_note: str = (
        "Simulated road network routing; does not represent live traffic or real-world road closures."
    )
