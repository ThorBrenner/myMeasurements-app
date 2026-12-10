import os
from typing import Tuple

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Body Sim Learner AI"

    # Model Settings
    # BMnet checkpoint: only its frozen backbones are used (image features).
    MODEL_PATH: str = "models/bmnet.pth"
    # Linear + ridge-residual model written by ml/export_ridge.py (not in git).
    RIDGE_MODEL_PATH: str = "models/ridge_v1.npz"
    DEVICE: str = "cuda" if os.system("nvidia-smi") == 0 else "cpu"

    # Image Processing Settings
    IMAGE_SIZE: Tuple[int, int] = (224, 224)
    MAX_IMAGE_SIZE: int = 10 * 1024 * 1024  # 10MB

    # Database
    DATABASE_URL: str

    # Authentication. SECRET_KEY has no default on purpose: the app must not
    # start with a guessable signing key.
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Comma-separated list of allowed browser origins (CORS).
    CORS_ORIGINS: str = "http://localhost:8080,http://localhost"

    # Request limits per address or user (see app/core/rate_limit.py).
    RATE_LIMIT_ENABLED: bool = True

    # Directories
    UPLOAD_DIR: str = "uploads"
    TEMP_DIR: str = "temp"

    class Config:
        env_file = ".env"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return ``CORS_ORIGINS`` as a list of non-empty origins."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

# Create directories if they don't exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.TEMP_DIR, exist_ok=True)
os.makedirs("models", exist_ok=True)
