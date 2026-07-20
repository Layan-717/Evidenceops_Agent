from app.services.llm import configure_models
from app.config import config

configure_models()
print("LLM model:", config.llm_model)