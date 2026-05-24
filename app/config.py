from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/customermate"

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-3-small"

    # Instagram
    instagram_app_id: str = ""
    instagram_app_secret: str = ""
    instagram_verify_token: str = "my_random_verify_token"
    instagram_page_access_token: str = ""

    # WhatsApp
    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""
    whatsapp_verify_token: str = "my_random_verify_token"
    whatsapp_app_secret: str = ""

    # Escalation
    slack_webhook_url: str = ""
    escalation_email: str = ""

    # App
    app_env: str = "development"
    secret_key: str = "change_me_in_production"
    log_level: str = "INFO"

    # RAG
    rag_chunk_size: int = 512
    rag_chunk_overlap: int = 50
    rag_top_k: int = 4
    rag_confidence_threshold: float = 0.75

    # Judge
    judge_max_retries: int = 2

    # Intent
    intent_confidence_threshold: float = 0.72

    # Typing simulator
    typing_chars_per_second: float = 0.03
    typing_max_delay: float = 4.0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
