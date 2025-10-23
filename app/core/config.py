"""
Application configuration management.
Loads settings from environment variables.
"""
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True
    CORS_ORIGINS: List[str] = ["*"]
    
    # Database Configuration
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Celery Configuration
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    
    # LLM Configuration - PRIMARY (Replicate)
    REPLICATE_API_TOKEN: str
    REPLICATE_MODEL: str = "meta/meta-llama-3.1-70b-instruct"
    
    # LLM Configuration - BACKUP (OpenRouter)
    OPENROUTER_API_KEY: str
    OPENROUTER_MODEL: str = "meta-llama/llama-3.1-70b-instruct"
    
    # LLM Fallback Strategy
    LLM_PROVIDER_PRIORITY: str = "replicate,openrouter"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 2000
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 3
    
    # Embedding Configuration
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # RAG Configuration
    CHROMA_DB_PATH: str = "./data/chromadb"
    RAG_TOP_K: int = 5
    RAG_SIMILARITY_THRESHOLD: float = 0.75
    
    # File Storage Configuration
    UPLOAD_DIR: str = "./data/uploads"
    REFERENCE_DOCS_DIR: str = "./data/reference_docs"
    MAX_FILE_SIZE: int = 10485760  # 10MB in bytes
    ALLOWED_FILE_TYPES: List[str] = [".pdf"]
    
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./data/logs/app.log"
    LOG_FORMAT: str = "json"
    
    # Development Settings
    DEBUG: bool = True
    TESTING: bool = False
    
    # Frontend Configuration
    ADMIN_PASSWORD: str = "admin123"  # Change in production via .env
    FRONTEND_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def llm_providers(self) -> List[str]:
        """Get list of LLM providers in priority order."""
        return [p.strip() for p in self.LLM_PROVIDER_PRIORITY.split(",")]


# Global settings instance
settings = Settings()
