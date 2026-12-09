import logging

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, measurements
from app.routers.measurements import prediction_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Body Sim Learner AI API",
    description="API para predição de medidas corporais usando machine learning",
    version="1.0.0",
)

# Register routers
app.include_router(auth.router)
app.include_router(measurements.router)

# Configure CORS. Allowed origins come from CORS_ORIGINS (comma-separated).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    """Load the prediction model.

    Database tables are managed by Alembic (``alembic upgrade head``), not
    created here.
    """
    try:
        await prediction_service.initialize()
        logger.info("Prediction service initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize prediction service: {e}")
        raise


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Body Sim Learner AI API is running"}


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "model_loaded": prediction_service.is_model_loaded(),
        "model": prediction_service.model_name,
        "version": "1.0.0",
    }


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
