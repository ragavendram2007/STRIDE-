"""
Progressive Erosion Forecasting Module.

Analyzes historical SQLite sensor readings and risk history using NumPy & Pandas.
Separates actual stored observations from simulated future estimates, and
returns 'INSUFFICIENT HISTORICAL DATA' when not enough points exist.
"""

from typing import List
import numpy as np
import pandas as pd

from app.config import settings
from app.models.db_models import RiskAnalysisRecord, SensorReading
from app.schemas.analysis_schema import ForecastResult


def _describe_series_trend(values: List[float], unit: str) -> str:
    clean = [v for v in values if v is not None]
    if len(clean) < 2:
        return "INSUFFICIENT NUMERICAL MEASUREMENTS"
    delta = clean[-1] - clean[0]
    if delta > 1.0:
        return f"INCREASING (+{delta:.1f} {unit} observed)"
    if delta < -1.0:
        return f"DECREASING ({delta:.1f} {unit} observed)"
    return f"STABLE (delta {delta:+.1f} {unit})"


def forecast_road_erosion(
    readings: List[SensorReading],
    risk_history: List[RiskAnalysisRecord],
) -> ForecastResult:
    """
    Compute progressive deterioration trend from stored observations.
    Designed so an ML time-series model can replace the linear slope estimator later.
    """
    n_points = min(len(readings), len(risk_history)) if risk_history else len(readings)

    if len(readings) < settings.MIN_FORECAST_POINTS or len(risk_history) < settings.MIN_FORECAST_POINTS:
        return ForecastResult(
            status="INSUFFICIENT HISTORICAL DATA",
            data_points_available=n_points,
            observed_water_trend=None,
            observed_probe_trend=None,
            risk_slope_per_reading=None,
            simulated_next_hazard_estimate=None,
            early_warning=False,
        )

    water_vals = [r.water_depth_cm for r in readings]
    probe_vals = [r.probe_depth_cm for r in readings]
    observed_water = _describe_series_trend(water_vals, "cm")
    observed_probe = _describe_series_trend(probe_vals, "cm")

    df = pd.DataFrame(
        {
            "step": np.arange(len(risk_history), dtype=float),
            "hazard_score": [float(r.hazard_score) for r in risk_history],
        }
    )

    slope, intercept = np.polyfit(df["step"], df["hazard_score"], 1)
    slope = round(float(slope), 2)
    next_step = float(len(risk_history))
    simulated_next = round(max(0.0, min(100.0, slope * next_step + float(intercept))), 1)

    early_warning = slope >= settings.FORECAST_WARNING_SLOPE or (
        simulated_next >= settings.risk_weights.danger_threshold and slope > 0.5
    )

    if slope >= settings.FORECAST_WARNING_SLOPE:
        status = "WORSENING_RAPIDLY"
    elif slope > 0.5:
        status = "WORSENING"
    elif slope < -0.5:
        status = "IMPROVING"
    else:
        status = "STABLE"

    return ForecastResult(
        status=status,
        data_points_available=len(risk_history),
        observed_water_trend=observed_water,
        observed_probe_trend=observed_probe,
        risk_slope_per_reading=slope,
        simulated_next_hazard_estimate=simulated_next,
        early_warning=early_warning,
    )
