"""Main FastAPI application for Beacon v2 API."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from beacon_api import __version__
from beacon_api.api import (
    analyses_router,
    biosamples_router,
    cohorts_router,
    configuration_router,
    datasets_router,
    entry_types_router,
    g_variations_router,
    individuals_router,
    info_router,
    map_router,
    monitor_router,
    runs_router,
)
from beacon_api.core.config import get_settings


def _configure_app_logging(log_level: str) -> None:
    """Configure the beacon_api logger with a stream handler.

    Args:
        log_level: Log level string (e.g. "info", "debug").
    """
    app_logger = logging.getLogger("beacon_api")
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(levelname)s:     %(name)s - %(message)s")
        )
        app_logger.addHandler(handler)
    app_logger.setLevel(log_level.upper())


# Configure logging immediately at import time so it's available everywhere
_configure_app_logging(get_settings().log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler.

    Use this to initialize and cleanup resources like database connections.

    Args:
        app: FastAPI application instance

    Yields:
        None
    """
    settings = get_settings()
    if settings.auth_enabled:
        logger.info(
            "Authentication enabled — resolver=%s, jwks_uri=%s, issuer=%s",
            settings.auth_access_resolver,
            settings.auth_jwks_uri,
            settings.auth_jwt_issuer,
        )
        if settings.auth_access_resolver == "claim":
            logger.info(
                "Claim resolver — claim_path=%s, controlled_value=%s",
                settings.auth_access_claim_path,
                settings.auth_controlled_access_value,
            )
    else:
        logger.info("Authentication disabled — all requests get CONTROLLED access")
    yield


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    settings = get_settings()

    app = FastAPI(
        title="Beacon v2 API",
        description="A skeleton implementation of the GA4GH Beacon v2 API specification",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/openapi.json",
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # Include routers
    app.include_router(info_router, prefix="/api")
    app.include_router(configuration_router, prefix="/api")
    app.include_router(map_router, prefix="/api")
    app.include_router(entry_types_router, prefix="/api")
    app.include_router(individuals_router, prefix="/api")
    app.include_router(biosamples_router, prefix="/api")
    app.include_router(g_variations_router, prefix="/api")
    app.include_router(analyses_router, prefix="/api")
    app.include_router(cohorts_router, prefix="/api")
    app.include_router(datasets_router, prefix="/api")
    app.include_router(runs_router, prefix="/api")
    app.include_router(monitor_router, prefix="/api")

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, Any]:
        """Root endpoint redirecting to API info."""
        return {
            "message": "Beacon v2 API",
            "version": __version__,
            "docs": "/api/docs",
            "info": "/api/info",
            "monitor": "/api/monitor/health",
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "beacon_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level,
    )
