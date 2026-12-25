"""
STRIDE — Sub-surface Trench & Road Integrity Detection Ecosystem
Part 1: Intelligence Backend (FastAPI Application Entrypoint).
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analysis_routes import router as analysis_router
from app.api.municipal_routes import router as municipal_router
from app.api.routing_routes import router as routing_router
from app.api.sensor_routes import router as sensor_router
from app.config import settings
from app.database.session import SessionLocal, init_db
from app.services.road_network_seed import seed_road_network, seed_sample_telemetry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite tables and seed the simulated road network on startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_road_network(db)
        seed_sample_telemetry(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Sensor-trust-aware, vehicle-specific road-risk intelligence backend "
        "for TerraProbe Sentinel Tile v1.0 simulator integration."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sensor_router)
app.include_router(analysis_router)
app.include_router(routing_router)
app.include_router(municipal_router)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "RUNNING",
        "docs_url": "/docs",
        "note": "Simulation intelligence backend; outputs use configurable simulation assumptions.",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
