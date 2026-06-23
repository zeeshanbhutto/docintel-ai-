from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env into environment variables.
# This helps Langfuse SDK read LANGFUSE_* values.
load_dotenv()


class Settings(BaseSettings):
    app_name: str = "DocIntel AI"
    backend_cors_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+psycopg2://docintel_user:docintel_pass@localhost:5432/docintel"

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "doc_chunks"
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    # LLM provider: groq or gemini
    llm_provider: str = "groq"

    # RAG quality guardrails
    min_retrieval_score: float = 0.08
    min_reliable_sources: int = 1
    
    # Groq
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"

    # Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Langfuse observability
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_base_url: str = "https://cloud.langfuse.com"
    langfuse_host: str = "https://cloud.langfuse.com"
    langfuse_tracing_environment: str = "local"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()