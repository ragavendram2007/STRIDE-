"""
Simulated Road Network Seed Data (10 segments across 7 intersection nodes).

Provides a connected urban corridor topology with multiple alternative paths
so shortest-distance vs risk-aware and ambulance conservative routing can be
evaluated.
"""

from datetime import datetime, timedelta, timezone
from typing import List, Tuple
from sqlalchemy.orm import Session

from app.models.db_models import RoadSegment, SensorReading

SAMPLE_ROADS: List[Tuple[str, str, str, str, float, float]] = [
    # (road_id, name, start_node, end_node, length_km, pre_existing_weakness)
    ("R001", "MG Road Main Corridor", "N1", "N2", 1.2, 0.25),
    ("R002", "Station Underpass Link", "N2", "N4", 1.0, 0.45),
    ("R003", "Civic Center Bypass", "N1", "N3", 1.8, 0.10),
    ("R004", "Hospital Approach North", "N3", "N4", 1.5, 0.15),
    ("R005", "Canal Bank Road", "N2", "N5", 1.4, 0.50),
    ("R006", "Old Market Arterial", "N4", "N6", 1.1, 0.30),
    ("R007", "Ring Road East", "N3", "N6", 2.4, 0.10),
    ("R008", "Tech Park Spine", "N5", "N6", 1.3, 0.20),
    ("R009", "Medical College Avenue", "N4", "N7", 1.6, 0.15),
    ("R010", "Outer Expressway Link", "N6", "N7", 1.9, 0.05),
]


def seed_road_network(db: Session) -> None:
    """Insert initial simulated road segments if not already present."""
    existing_ids = {r[0] for r in db.query(RoadSegment.road_id).all()}
    added = False
    for road_id, name, start_node, end_node, length_km, weakness in SAMPLE_ROADS:
        if road_id not in existing_ids:
            db.add(
                RoadSegment(
                    road_id=road_id,
                    name=name,
                    start_node=start_node,
                    end_node=end_node,
                    length_km=length_km,
                    pre_existing_weakness=weakness,
                    is_manually_blocked=False,
                )
            )
            added = True
    if added:
        db.commit()


def seed_sample_telemetry(db: Session) -> None:
    """
    Seed initial stored telemetry for 8 road segments (R001-R008) when the
    database has no readings yet, leaving 2 segments (R009, R010) unmonitored
    ('Not available' / UNKNOWN) to demonstrate anti-false-safe handling.
    """
    if db.query(SensorReading).count() > 0:
        return

    from app.services.analysis_service import ingest_sensor_payload

    now = datetime.now(timezone.utc)
    sample_payloads = [
        {
            "road_id": "R001",
            "timestamp": (now - timedelta(seconds=60)).isoformat(),
            "trench_active": False,
            "rain_flood_active": False,
            "plunger_position": "RETRACTED",
            "microswitch_state": "OPEN",
            "flood_sensor_state": "DRY",
            "water_depth_cm": 0.0,
            "probe_depth_cm": 0.0,
            "battery_percent": 94.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R002",
            "timestamp": (now - timedelta(seconds=55)).isoformat(),
            "trench_active": True,
            "rain_flood_active": True,
            "plunger_position": "EXTENDED",
            "microswitch_state": "CLOSED",
            "flood_sensor_state": "WET",
            "water_depth_cm": 22.0,
            "probe_depth_cm": 8.5,
            "battery_percent": 82.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R003",
            "timestamp": (now - timedelta(seconds=50)).isoformat(),
            "trench_active": False,
            "rain_flood_active": False,
            "plunger_position": "RETRACTED",
            "microswitch_state": "OPEN",
            "flood_sensor_state": "DRY",
            "water_depth_cm": 0.0,
            "probe_depth_cm": 0.0,
            "battery_percent": 91.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R004",
            "timestamp": (now - timedelta(seconds=45)).isoformat(),
            "trench_active": False,
            "rain_flood_active": False,
            "plunger_position": "RETRACTED",
            "microswitch_state": "OPEN",
            "flood_sensor_state": "DRY",
            "water_depth_cm": 0.0,
            "probe_depth_cm": None,
            "battery_percent": 16.0,
            "power_mode": "DEEP_SLEEP",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R005",
            "timestamp": (now - timedelta(seconds=40)).isoformat(),
            "trench_active": True,
            "rain_flood_active": True,
            "plunger_position": "EXTENDED",
            "microswitch_state": "CLOSED",
            "flood_sensor_state": "WET",
            "water_depth_cm": 19.5,
            "probe_depth_cm": 6.0,
            "battery_percent": 78.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R006",
            "timestamp": (now - timedelta(seconds=35)).isoformat(),
            "trench_active": False,
            "rain_flood_active": True,
            "plunger_position": "RETRACTED",
            "microswitch_state": "OPEN",
            "flood_sensor_state": "WET",
            "water_depth_cm": 9.5,
            "probe_depth_cm": 0.0,
            "battery_percent": 88.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R007",
            "timestamp": (now - timedelta(seconds=30)).isoformat(),
            "trench_active": False,
            "rain_flood_active": False,
            "plunger_position": "RETRACTED",
            "microswitch_state": "OPEN",
            "flood_sensor_state": "DRY",
            "water_depth_cm": 0.0,
            "probe_depth_cm": 0.0,
            "battery_percent": 96.0,
            "power_mode": "ACTIVE",
            "sensor_status": "ACTIVE",
        },
        {
            "road_id": "R008",
            "timestamp": (now - timedelta(seconds=25)).isoformat(),
            "trench_active": True,
            "rain_flood_active": False,
            "plunger_position": "EXTENDED",
            "microswitch_state": "FAULT",
            "flood_sensor_state": "DRY",
            "water_depth_cm": 0.0,
            "probe_depth_cm": None,
            "battery_percent": 65.0,
            "power_mode": "ACTIVE",
            "sensor_status": "DEGRADED",
        },
    ]

    for payload in sample_payloads:
        ingest_sensor_payload(db, payload)
