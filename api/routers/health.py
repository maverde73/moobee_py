"""
Health check endpoint for FastAPI service
"""
from fastapi import APIRouter
from datetime import datetime
import psutil
import logging
from typing import Optional

from api.models.responses import HealthCheckResponse, HealthStatus, SystemMetrics
from db.context import DBContext

router = APIRouter()
logger = logging.getLogger(__name__)


async def check_database_connection() -> str:
    """
    Check database connection status (READONLY)
    Returns: "connected", "disconnected", or "error"
    """
    try:
        with DBContext(ensure_schema=False, ensure_tables=False):
            # Connection successful just by creating context
            return "connected"
    except Exception as e:
        logger.error(f"Database connection check failed: {str(e)}")
        return "disconnected"


def get_system_metrics() -> SystemMetrics:
    """
    Get current system metrics
    """
    try:
        return SystemMetrics(
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=psutil.virtual_memory().percent,
            disk_percent=psutil.disk_usage('/').percent
        )
    except Exception as e:
        logger.error(f"Failed to get system metrics: {str(e)}")
        return SystemMetrics(
            cpu_percent=0.0,
            memory_percent=0.0,
            disk_percent=0.0
        )


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    Health check endpoint with system metrics.
    This endpoint does not require authentication.

    Returns:
        HealthCheckResponse: Service health status and metrics
    """
    try:
        # Check database connection
        db_status = await check_database_connection()

        # Get system metrics
        system_metrics = get_system_metrics()

        # Determine overall health status
        status = HealthStatus.HEALTHY

        if db_status != "connected":
            status = HealthStatus.DEGRADED

        if system_metrics.cpu_percent > 90 or system_metrics.memory_percent > 90:
            status = HealthStatus.DEGRADED

        if system_metrics.disk_percent > 95:
            status = HealthStatus.UNHEALTHY

        # Model status (simplified - in production would check actual model loading)
        models_status = {
            "llm_desc": "loaded",
            "llm_tournament": "loaded",
            "llm_class": "loaded",
            "model_version": "gpt-4.1-mini"
        }

        return HealthCheckResponse(
            status=status,
            service="BE_py_FastAPI",
            version="1.0.0",
            timestamp=datetime.utcnow(),
            system=system_metrics,
            database=db_status,
            models=models_status
        )

    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")

        return HealthCheckResponse(
            status=HealthStatus.UNHEALTHY,
            service="BE_py_FastAPI",
            version="1.0.0",
            timestamp=datetime.utcnow(),
            system=None,
            database="error",
            models={"status": "error", "message": str(e)}
        )