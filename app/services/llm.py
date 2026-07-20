from __future__ import annotations

import logging

from llama_index.core import Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.groq import Groq

from app.config import config

logger = logging.getLogger(__name__)


def configure_models() -> None:
    """Configure the shared LLM (via Groq) and local embedding model."""
    if config.model_provider != "groq":
        raise RuntimeError(
            f"Unsupported MODEL_PROVIDER: {config.model_provider}. "
            f"Only 'groq' is implemented currently."
        )

    logger.info(
        "Configuring models | llm=%s | embedding=%s",
        config.llm_model,
        config.embedding_model,
    )

    Settings.llm = Groq(
        model=config.llm_model,
        api_key=config.groq_api_key,
        temperature=0.1,
    )
    Settings.embed_model = HuggingFaceEmbedding(model_name=config.embedding_model)