"""
NetworkX Road-Network & Intelligent Routing Engine.

Implements:
1. Shortest-distance routing.
2. Lowest-risk routing.
3. Vehicle-specific routing.
4. Blocked-road handling.
5. Unknown-road handling (especially conservative ambulance policy).
"""

from typing import Dict, List, Optional, Tuple
import networkx as nx

from app.config import settings
from app.models.db_models import RoadSegment
from app.schemas.analysis_schema import CombinedRoadAnalysis
from app.schemas.routing_schema import RouteComparisonResponse, RouteSummary


def _build_graph(
    roads: List[RoadSegment],
    analyses: Dict[str, CombinedRoadAnalysis],
    vehicle_type: str,
    exclude_blocked: bool = True,
    exclude_unknown_for_ambulance: bool = False,
    exclude_high_risk_for_ambulance: bool = False,
) -> Tuple[nx.Graph, List[str], List[str]]:
    """Build an undirected NetworkX graph of road segments with risk weights."""
    graph = nx.Graph()
    blocked_avoided: List[str] = []
    unknown_present: List[str] = []

    profile = settings.vehicle_profiles[vehicle_type]

    for road in roads:
        analysis = analyses.get(road.road_id)
        hazard_score = analysis.hazard.score if analysis else 55.0
        hazard_level = analysis.hazard.level if analysis else "UNKNOWN"
        confidence = analysis.sensor_trust.confidence if analysis else 0.0
        v_score = (
            analysis.vehicle_risk_details[vehicle_type].score
            if analysis and vehicle_type in analysis.vehicle_risk_details
            else hazard_score
        )

        is_unknown = hazard_level == "UNKNOWN"
        if is_unknown:
            unknown_present.append(road.road_id)

        is_blocked = road.is_manually_blocked or hazard_score >= settings.BLOCKED_HAZARD_THRESHOLD
        if exclude_blocked and is_blocked:
            blocked_avoided.append(road.road_id)
            continue

        if exclude_unknown_for_ambulance and is_unknown:
            continue

        if exclude_high_risk_for_ambulance and (
            v_score > settings.AMBULANCE_MAX_ACCEPTABLE_RISK or hazard_level == "DANGER"
        ):
            continue

        # Risk-weighted cost combines distance + vehicle risk + uncertainty penalty
        uncertainty_penalty = (1.0 - confidence) * 40.0
        risk_cost = road.length_km * (1.0 + (v_score + uncertainty_penalty) / 20.0)

        nominal_speed = max(15.0, profile.max_nominal_speed_kmph * max(0.3, 1.0 - v_score / 120.0))
        travel_time_min = (road.length_km / nominal_speed) * 60.0

        graph.add_edge(
            road.start_node,
            road.end_node,
            road_id=road.road_id,
            length_km=road.length_km,
            risk_cost=risk_cost,
            vehicle_risk=v_score,
            hazard_level=hazard_level,
            is_unknown=is_unknown,
            travel_time_min=travel_time_min,
        )

    return graph, blocked_avoided, unknown_present


def _summarize_path(graph: nx.Graph, nodes: List[str], reason: str) -> RouteSummary:
    road_ids: List[str] = []
    total_dist = 0.0
    total_time = 0.0
    risks: List[float] = []
    contains_unknown = False

    for u, v in zip(nodes[:-1], nodes[1:]):
        edge = graph[u][v]
        road_ids.append(edge["road_id"])
        total_dist += edge["length_km"]
        total_time += edge["travel_time_min"]
        risks.append(edge["vehicle_risk"])
        if edge["is_unknown"]:
            contains_unknown = True

    avg_risk = round(sum(risks) / len(risks), 1) if risks else 0.0
    max_risk = round(max(risks), 1) if risks else 0.0

    return RouteSummary(
        nodes=nodes,
        road_ids=road_ids,
        total_distance_km=round(total_dist, 2),
        estimated_travel_time_min=round(total_time, 1),
        aggregate_risk=avg_risk,
        max_segment_risk=max_risk,
        contains_unknown_roads=contains_unknown,
        reason=reason,
    )


def calculate_routes(
    roads: List[RoadSegment],
    analyses: Dict[str, CombinedRoadAnalysis],
    start_node: str,
    end_node: str,
    vehicle_type: str = "car",
    prefer_lowest_risk: bool = True,
) -> RouteComparisonResponse:
    """
    Calculate shortest-distance and lowest-risk routes, applying blocked-road
    and ambulance conservative routing policies.
    """
    start = start_node.strip().upper()
    end = end_node.strip().upper()

    base_graph, blocked_avoided, unknown_present = _build_graph(
        roads, analyses, vehicle_type, exclude_blocked=True
    )

    if start not in base_graph or end not in base_graph:
        raise ValueError(
            f"Start node '{start}' or end node '{end}' is unreachable or not in the road network."
        )

    shortest_route: Optional[RouteSummary] = None
    lowest_risk_route: Optional[RouteSummary] = None

    try:
        shortest_nodes = nx.shortest_path(base_graph, source=start, target=end, weight="length_km")
        shortest_route = _summarize_path(
            base_graph, shortest_nodes, "Shortest physical distance avoiding blocked segments."
        )
    except nx.NetworkXNoPath:
        shortest_route = None

    # For ambulances, try conservative graph excluding DANGER/high-risk and UNKNOWN roads first
    if vehicle_type == "ambulance":
        amb_graph, _, _ = _build_graph(
            roads,
            analyses,
            vehicle_type,
            exclude_blocked=True,
            exclude_unknown_for_ambulance=settings.vehicle_profiles["ambulance"].avoid_unknown_roads,
            exclude_high_risk_for_ambulance=True,
        )
        if start in amb_graph and end in amb_graph:
            try:
                amb_nodes = nx.shortest_path(amb_graph, source=start, target=end, weight="risk_cost")
                lowest_risk_route = _summarize_path(
                    amb_graph,
                    amb_nodes,
                    "Conservative ambulance policy: avoided high-risk, DANGER, and UNKNOWN roads.",
                )
            except nx.NetworkXNoPath:
                lowest_risk_route = None

    if lowest_risk_route is None:
        try:
            risk_nodes = nx.shortest_path(base_graph, source=start, target=end, weight="risk_cost")
            lowest_risk_route = _summarize_path(
                base_graph,
                risk_nodes,
                f"Lowest-risk route for {vehicle_type} factoring hazard score and sensor uncertainty.",
            )
        except nx.NetworkXNoPath:
            lowest_risk_route = None

    if lowest_risk_route is None and shortest_route is None:
        raise ValueError(f"No passable route found between {start} and {end} after avoiding blocked roads.")

    if prefer_lowest_risk and lowest_risk_route is not None:
        selected = lowest_risk_route
    else:
        selected = shortest_route or lowest_risk_route

    return RouteComparisonResponse(
        start_node=start,
        end_node=end,
        vehicle_type=vehicle_type,
        selected_route=selected,
        shortest_distance_route=shortest_route,
        lowest_risk_route=lowest_risk_route,
        blocked_roads_avoided=blocked_avoided,
        unknown_roads_present=unknown_present,
    )
