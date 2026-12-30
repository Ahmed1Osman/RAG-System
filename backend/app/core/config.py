"""
Application configuration using pydantic-settings.

This module provides centralized configuration management with
environment variable support and validation.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "RAG Portfolio API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(
        default="development",
        description="Environment: development, staging, production",
    )
    DEBUG: bool = Field(default=True, description="Debug mode")
    API_V1_PREFIX: str = "/api/v1"

    # Server
    BACKEND_HOST: str = Field(default="0.0.0.0", description="Backend server host")
    BACKEND_PORT: int = Field(default=8000, description="Backend server port")

    # CORS
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        description="Allowed CORS origins",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # PostgreSQL Database
    POSTGRES_SERVER: str = Field(
        default="localhost", description="PostgreSQL server host"
    )
    POSTGRES_PORT: int = Field(default=5432, description="PostgreSQL server port")
    POSTGRES_USER: str = Field(default="raguser", description="PostgreSQL username")
    POSTGRES_PASSWORD: str = Field(
        default="ragpassword", description="PostgreSQL password"
    )
    POSTGRES_DB: str = Field(default="ragdb", description="PostgreSQL database name")

    @property
    def DATABASE_URL(self) -> str:
        """Construct PostgreSQL connection URL."""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        """Construct async PostgreSQL connection URL."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # Redis
    REDIS_HOST: str = Field(default="localhost", description="Redis server host")
    REDIS_PORT: int = Field(default=6379, description="Redis server port")
    REDIS_PASSWORD: Optional[str] = Field(default=None, description="Redis password")
    REDIS_DB: int = Field(default=0, description="Redis database number")

    @property
    def REDIS_URL(self) -> str:
        """Construct Redis connection URL."""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # ChromaDB
    CHROMA_HOST: str = Field(default="localhost", description="ChromaDB server host")
    CHROMA_PORT: int = Field(default=8001, description="ChromaDB server port")
    CHROMA_COLLECTION_NAME: str = Field(
        default="rag_documents", description="ChromaDB collection name"
    )
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="./data/chroma", description="ChromaDB persistence directory"
    )

    # OpenAI (optional - can use OpenRouter instead)
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI model name")
    OPENAI_EMBEDDING_MODEL: str = Field(
        default="text-embedding-3-small", description="OpenAI embedding model"
    )

    # OpenRouter
    OPENROUTER_API_KEY: Optional[str] = Field(
        default=None, description="OpenRouter API key"
    )
    OPENROUTER_MODEL: str = Field(
        default="meta-llama/llama-3-8b-instruct", description="OpenRouter model name"
    )
    OPENROUTER_EMBEDDING_MODEL: str = Field(
        default="openai/text-embedding-3-small",
        description="OpenRouter embedding model",
    )

    # Ollama (Local LLM)
    OLLAMA_BASE_URL: str = Field(
        default="http://localhost:11434", description="Ollama server URL"
    )
    OLLAMA_MODEL: str = Field(default="llama3.2", description="Ollama model name")

    # LLM Configuration
    USE_LOCAL_LLM: bool = Field(
        default=True, description="Use local Ollama instead of OpenAI"
    )
    LLM_TEMPERATURE: float = Field(
        default=0.7, description="LLM temperature for generation"
    )
    LLM_MAX_TOKENS: int = Field(
        default=1024, description="Maximum tokens for LLM response"
    )

    # Embeddings
    EMBEDDING_MODEL_NAME: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="HuggingFace embedding model name",
    )
    EMBEDDING_DIMENSION: int = Field(
        default=384, description="Embedding vector dimension"
    )

    # RAG Configuration
    RAG_CHUNK_SIZE: int = Field(
        default=1000, description="Text chunk size for splitting"
    )
    RAG_CHUNK_OVERLAP: int = Field(default=200, description="Overlap between chunks")
    RAG_TOP_K: int = Field(default=5, description="Number of documents to retrieve")
    RAG_SCORE_THRESHOLD: float = Field(
        default=0.5, description="Minimum similarity score threshold"
    )

    # Data Paths
    DATA_DIR: str = Field(default="./data", description="Base data directory")
    RAW_DATA_DIR: str = Field(
        default="./data/raw", description="Raw PDF files directory"
    )
    PROCESSED_DATA_DIR: str = Field(
        default="./data/processed", description="Processed text files directory"
    )
    EMBEDDINGS_DIR: str = Field(
        default="./data/embeddings", description="Embeddings storage directory"
    )

    # Airflow
    AIRFLOW_HOME: str = Field(
        default="/opt/airflow", description="Airflow home directory"
    )

    # MLflow
    MLFLOW_TRACKING_URI: str = Field(
        default="http://localhost:5000", description="MLflow tracking server URI"
    )
    MLFLOW_EXPERIMENT_NAME: str = Field(
        default="rag-portfolio", description="MLflow experiment name"
    )

    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format string",
    )

    # Security
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT encoding",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30, description="JWT token expiration time"
    )

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(
        default=100, description="Rate limit requests per window"
    )
    RATE_LIMIT_WINDOW: int = Field(
        default=60, description="Rate limit window in seconds"
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: Application settings singleton
    """
    return Settings()


settings = get_settings()
