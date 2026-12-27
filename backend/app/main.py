"""FastAPI application entrypoint for Krikbuzz Live."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.matches import router as matches_router
from app.api.routes.ws import router as ws_router
from app.core.config import get_settings
from app.database.session import Base, get_engine, get_session_factory
from app.models import entities  # noqa: F401
from app.simulator.engine import demo_simulator, ensure_bootstrap_admin, ensure_demo_match
from app.websocket.hub import match_hub
from app.websocket.pubsub import pubsub_broker

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup: wire Pub/Sub broker, ensure demo match (when DB reachable), start simulator."""
    settings = get_settings()

    await pubsub_broker.start(match_hub.deliver_local)

    db_ready = False
    try:
        engine = get_engine()
        # Note: in production PostgreSQL, Alembic manages schema migrations.
        # In local development/test convenience, create missing tables cleanly if reachable.
        Base.metadata.create_all(bind=engine)
        db = get_session_factory()()
        try:
            ensure_bootstrap_admin(db)
            ensure_demo_match(db, settings.simulator_match_id)
        finally:
            db.close()
        db_ready = True
    except Exception as exc:
        logger.warning(
            "Database unavailable at startup (%s). API health stays online; "
            "configure DATABASE_URL (PostgreSQL) to enable live persistence & simulator.",
            exc,
        )

    if db_ready and settings.simulator_enabled:
        demo_simulator.start()

    try:
        yield
    finally:
        await demo_simulator.stop()
        await pubsub_broker.stop()


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="AI-powered real-time cricket match centre backend API.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # REST API routes under /api
    app.include_router(health_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(matches_router, prefix="/api")

    # WebSocket route at /ws?matchId=<id>&since=<seq>
    app.include_router(ws_router)

    return app


app = create_app()
