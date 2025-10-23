"""
Main FastAPI application.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import logging

from app.core.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="CV Screening Automation API",
    description="AI-powered candidate screening with LLM evaluation and RAG",
    version="0.1.0-alpha",
    docs_url="/docs",
    redoc_url="/redoc",
    debug=settings.DEBUG
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("🚀 Starting CV Screening API...")
    logger.info(f"Environment: {'DEBUG' if settings.DEBUG else 'PRODUCTION'}")
    logger.info(f"Database: {settings.DATABASE_URL.split('@')[-1]}")  # Hide credentials
    logger.info(f"LLM Providers: {settings.llm_providers}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("👋 Shutting down CV Screening API...")


@app.get("/api", tags=["Root"])
async def api_root():
    """
    API information endpoint.
    """
    return {
        "message": "CV Screening Automation API",
        "version": "0.1.0-alpha",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    Returns API health status and service dependencies.
    """
    # TODO: Add database connection check
    # TODO: Add Redis connection check
    # TODO: Add LLM provider check
    
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "api": "online",
            "database": "unknown",  # Will implement in next step
            "redis": "unknown",
            "llm_providers": settings.llm_providers
        }
    )


@app.get("/config", tags=["Config"])
async def get_config():
    """
    Get public configuration (for debugging).
    Does not expose sensitive data.
    """
    return {
        "api_version": "0.1.0-alpha",
        "debug_mode": settings.DEBUG,
        "llm_providers": settings.llm_providers,
        "llm_model_replicate": settings.REPLICATE_MODEL,
        "llm_model_openrouter": settings.OPENROUTER_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
        "max_file_size_mb": settings.MAX_FILE_SIZE / (1024 * 1024),
        "allowed_file_types": settings.ALLOWED_FILE_TYPES
    }


# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# API route includes
from app.api.routes import upload, evaluate, logs, frontend, job_requirements

app.include_router(upload.router, prefix="/api/v1", tags=["Documents"])
app.include_router(evaluate.router, prefix="/api/v1", tags=["Evaluation"])
app.include_router(job_requirements.router, prefix="/api/v1", tags=["Job Requirements"])
app.include_router(logs.router, prefix="/api/v1", tags=["Logs"])

# Frontend routes (protected by auth)
if settings.FRONTEND_ENABLED:
    app.include_router(frontend.router, tags=["Frontend"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD
    )
