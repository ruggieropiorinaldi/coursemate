"""Settings read from environment variables / the .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+psycopg://coursemate:coursemate@postgres:5432/coursemate"

    # Files
    upload_dir: str = "/data/uploads"

    # Providers (Factory Method reads these)
    llm_provider: str = "ollama"            # ollama | openai
    embedding_provider: str = "ollama"      # ollama | openai
    vector_store: str = "chroma"            # chroma | memory
    chunking_strategy: str = "recursive"    # recursive | fixed | page

    # Ollama
    ollama_url: str = "http://ollama:11434"
    ollama_llm_model: str = "llama3.2:3b"
    ollama_embedding_model: str = "nomic-embed-text"

    # OpenAI (alternative)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_llm_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Chroma
    chroma_host: str = "chroma"
    chroma_port: int = 8000
    chroma_collection: str = "coursemate_chunks"

    # RAG
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4
    relevance_threshold: float = 0.45
    llm_temperature: float = 0.0
    llm_timeout_s: float = 180.0

    # Security
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 600
    teacher_email: str = "teacher@coursemate.local"
    teacher_password: str = "teacher123"
    teacher_name: str = "Default Teacher"


@lru_cache
def get_settings() -> Settings:
    return Settings()
