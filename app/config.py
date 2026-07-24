import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_TESSERACT_CMD = "tesseract" if os.name != "nt" else r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Base Paths
    BASE_DIR: Path = _BASE_DIR
    UPLOAD_DIR: Path = _BASE_DIR / "data" / "uploads"
    OUTPUT_DIR: Path = _BASE_DIR / "data" / "outputs"
    CACHE_DIR: Path = _BASE_DIR / "data" / "cache"

    # Server Configuration
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DEBUG: bool = False
    CORS_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000"
    MAX_UPLOAD_SIZE_MB: int = 25
    MAX_IMAGE_PIXELS: int = 20_000_000
    MAX_CONCURRENT_JOBS: int = 1
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60
    MAX_WEBSOCKET_CONNECTIONS: int = 100
    API_AUTH_TOKEN: str = ""
    DATABASE_PATH: Path = _BASE_DIR / "data" / "cache" / "jobs.sqlite3"

    # API Keys / Authentication (Optional)
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5.4-mini"
    VLM_MAX_IMAGE_DIMENSION: int = 1600
    VLM_JPEG_QUALITY: int = 82
    VLM_MAX_OUTPUT_TOKENS: int = 450
    VLM_REQUEST_TIMEOUT_SECONDS: int = 45

    # Vision / OCR settings
    OCR_ENGINE: str = "paddleocr"  # Options: paddleocr, tesseract
    TESSERACT_CMD: str = _DEFAULT_TESSERACT_CMD

    # AI Model Settings
    DEFAULT_DEVICE: str = "cpu"  # cpu, cuda
    USE_LOCAL_INFERENCE: bool = False

    # Model Weights Paths / HuggingFace IDs
    YOLO_MODEL_PATH: str = "yolov11x-obb.pt"
    SAM_MODEL_PATH: str = "sam2_hiera_large.pt"
    FLORENCE_MODEL_ID: str = "microsoft/Florence-2-large"
    QWEN_MODEL_ID: str = "Qwen/Qwen2.5-VL-7B-Instruct"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

# Initialize global settings
settings = Settings()

# Ensure directories exist
for directory in [settings.UPLOAD_DIR, settings.OUTPUT_DIR, settings.CACHE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

settings.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
