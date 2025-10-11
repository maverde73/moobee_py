"""
FastAPI Main Application
Moobee AI Services - READONLY Database Access
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import routers
from api.routers import health, cv_analysis, scoring, skills, cv_extractor, cv_analyzer
# from api.routers import rag  # Disabled for now - needs fixing

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Moobee AI Services API",
    description="Python AI/ML services for Moobee platform - READONLY DB Access",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS Configuration - ONLY from BE_nodejs
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Global middleware for authentication and logging
@app.middleware("http")
async def validate_and_log(request: Request, call_next):
    """
    Middleware for authentication validation and request logging.
    Skips health check endpoint.
    """
    # Skip health check and MVP test endpoints (no auth required)
    # TEMP: Allow cv-analyzer endpoints for E2E testing
    if request.url.path in ["/api/health", "/api/cv/extractor-health", "/api/cv/extract-mvp", "/api/cv-analyzer/health", "/api/cv-analyzer/stats", "/api/cv-analyzer/analyze-text", "/api/cv-analyzer/analyze-file"]:
        response = await call_next(request)
        return response

    # Validate Authorization header
    auth_header = request.headers.get("Authorization")
    expected_token = os.getenv("NODEJS_API_TOKEN", "")

    if not auth_header or not auth_header.startswith("Bearer "):
        logger.warning(f"Missing or invalid authorization from {request.client.host}")
        return JSONResponse(
            status_code=401,
            content={"error": "Missing or invalid authorization"}
        )

    token = auth_header.replace("Bearer ", "")
    if token != expected_token:
        logger.warning(f"Invalid token from {request.client.host}")
        return JSONResponse(
            status_code=401,
            content={"error": "Unauthorized"}
        )

    # Validate X-Request-ID header
    request_id = request.headers.get("X-Request-ID")
    if not request_id:
        return JSONResponse(
            status_code=400,
            content={"error": "Missing X-Request-ID header"}
        )

    # Validate X-Tenant-ID header
    tenant_id = request.headers.get("X-Tenant-ID")
    if not tenant_id:
        logger.warning(f"Missing X-Tenant-ID in request {request_id}")

    # Log incoming request
    logger.info(f"[{request_id}] {request.method} {request.url.path} - Tenant: {tenant_id or 'unknown'}")

    # Process request
    try:
        response = await call_next(request)
    except Exception as e:
        logger.error(f"[{request_id}] Internal error: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "request_id": request_id}
        )

    # Add response headers
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(datetime.utcnow())
    response.headers["X-Server"] = "BE_py_FastAPI"

    return response

# Register routers
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(cv_analysis.router, prefix="/api/cv", tags=["CV Analysis"])
app.include_router(cv_extractor.router, prefix="/api/cv", tags=["CV Extractor"])
app.include_router(cv_analyzer.router, prefix="/api", tags=["CV Analyzer - NEW"])  # ✅ NEW: Sistema completo con Qdrant
app.include_router(scoring.router, prefix="/api/scoring", tags=["Scoring"])
app.include_router(skills.router, prefix="/api/skills", tags=["Skills"])
# app.include_router(rag.router, prefix="/api/rag", tags=["RAG"])  # Disabled for now

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with service information"""
    return {
        "service": "Moobee AI Services",
        "version": "1.0.0",
        "status": "running",
        "docs": "/api/docs",
        "health": "/api/health",
        "timestamp": datetime.utcnow().isoformat()
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    request_id = request.headers.get("X-Request-ID", "unknown")
    logger.error(f"[{request_id}] HTTP {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "request_id": request_id,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler"""
    request_id = request.headers.get("X-Request-ID", "unknown")
    logger.error(f"[{request_id}] Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "request_id": request_id,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8001))
    host = os.getenv("HOST", "0.0.0.0")

    logger.info(f"Starting FastAPI server on {host}:{port}")

    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        access_log=True,
        reload=False,  # Set to True for development
        timeout_keep_alive=600,  # 10 minuti keep-alive
        timeout_graceful_shutdown=30  # 30 secondi shutdown graceful
    )