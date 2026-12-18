"""Configuration settings for the Self-Correcting Codebase Agent."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    llm_model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", ".chroma_store")
    chroma_collection: str = os.getenv("CHROMA_COLLECTION", "codebase_chunks")
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    docker_image: str = os.getenv("SANDBOX_DOCKER_IMAGE", "python:3.11-slim")
    docker_timeout_sec: int = int(os.getenv("DOCKER_TIMEOUT_SEC", "20"))
    use_docker_sandbox: bool = os.getenv("USE_DOCKER_SANDBOX", "true").lower() == "true"


settings = Settings()
