"""Configuration via environment variables (12-factor)."""
from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AGENTCHEM_", env_file=".env", extra="ignore")

    # LLM
    llm_provider: str = Field(default="mock", description="mock | openai")
    llm_base_url: str = Field(default="https://api.openai.com/v1")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_api_key: str = Field(default="")
    embed_provider: str = Field(default="mock", description="mock | openai")
    embed_dim: int = Field(default=384)

    # Storage
    db_path: str = Field(default="agentchem.db")
    index_dir: str = Field(default="data/index")
    vector_backend: str = Field(default="numpy", description="numpy | faiss")

    # Retrieval
    chunk_size: int = Field(default=800)
    chunk_overlap: int = Field(default=120)
    top_k: int = Field(default=4)

    # Security
    api_key: str = Field(default="dev-token")
    rate_limit_per_min: int = Field(default=60)
    max_upload_mb: int = Field(default=25)


settings = Settings()
