from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Check your .env file."
        )
    return value


@dataclass
class Config:
    groq_api_key: str
    llm_model: str
    embedding_model: str
    data_dir: str
    storage_dir: str
    top_k: int
    model_provider: str


def load_config() -> Config:
    return Config(
        groq_api_key=_require_env("GROQ_API_KEY"),
        llm_model=os.getenv("LLM_MODEL", "nvidia/nemotron-3-super-120b-a12b:free"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        data_dir=os.getenv("DATA_DIR", "data"),
        storage_dir=os.getenv("STORAGE_DIR", "storage"),
        top_k=int(os.getenv("TOP_K", "3")),
        model_provider=os.getenv("MODEL_PROVIDER", "openai"),
    )


config = load_config()