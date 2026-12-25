"""Pydantic schemas for municipal repair prioritisation and dashboard summary."""

from datetime import datetime
from typing import Any, Dict, List, Literal
from pydantic import BaseModel


class RepairPriorityItem(BaseModel):
    rank: int
    road_id: str
    road_name: str
    priority_level: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    priority_score: float
    hazard_score: float
    hazard_level: str
    sensor_confidence: float
    main_reason: str
    suggested_action: str


class RepairPriorityResponse(BaseModel):
    generated_at: datetime
    total_roads: int
    priorities: List[RepairPriorityItem]


class DashboardSummaryResponse(BaseModel):
    generated_at: datetime
    total_roads: int
    counts_by_hazard_level: Dict[str, int]
    average_sensor_confidence: float
    roads_with_early_warning: List[str]
    top_priority_repairs: List[RepairPriorityItem]
    roads: List[Dict[str, Any]]
