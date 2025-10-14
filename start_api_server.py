#!/usr/bin/env python3
"""
Start script for API server (api/main.py)
Ensures correct Python path for imports
Date: 30 September 2025, 17:20
"""

import sys
import os

# Add BE_py directory to Python path
BE_PY_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BE_PY_DIR)

# Add "nuove_funzioni" directory for CV analyzer imports
NUOVE_FUNZIONI_DIR = os.path.join(BE_PY_DIR, "nuove_funzioni")
sys.path.insert(0, NUOVE_FUNZIONI_DIR)

# Now import and run the main app
from api.main import app
import uvicorn
import logging

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8001))
    host = os.getenv("HOST", "0.0.0.0")

    logger.info(f"Starting Moobee AI Services API on {host}:{port}")
    logger.info(f"Python path: {sys.path[0]}")
    logger.info(f"Documentation: http://{host}:{port}/api/docs")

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