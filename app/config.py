"""
Configurações centralizadas via variáveis de ambiente.
"""
import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Configurações da aplicação."""

    # App
    app_name: str = os.getenv("APP_NAME", "Tutor IA")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    # MongoDB
    mongodb_uri: str = os.getenv(
        "MONGODB_URI", "mongodb://mongo:27017"
    )
    mongodb_db: str = os.getenv("MONGODB_DB", "tutor_ia")

    # Redis / RQ
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    rq_queue_name: str = os.getenv("RQ_QUEUE_NAME", "tutor_ia_messages")

    # Gemini (opcional)
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    gemini_max_tokens: int = int(os.getenv("GEMINI_MAX_TOKENS", "1024"))
    max_response_chars: int = int(os.getenv("MAX_RESPONSE_CHARS", "2000"))

    # Groq
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    # Provider: "groq" ou "gemini"
    llm_provider: str = os.getenv("LLM_PROVIDER", "groq")

    # Histórico de conversa enviado ao LLM
    history_limit: int = int(os.getenv("HISTORY_LIMIT", "10"))

    # Evolution API
    evolution_api_url: str = os.getenv(
        "EVOLUTION_API_URL", "http://localhost:8080"
    )
    evolution_api_key: str = os.getenv("EVOLUTION_API_KEY", "")
    evolution_instance: str = os.getenv("EVOLUTION_INSTANCE", "tutor-ia")

    # Modo de teste: não envia WhatsApp real, só loga
    whatsapp_mock: bool = os.getenv("WHATSAPP_MOCK", "false").lower() == "true"

    # Números autorizados a usar o bot (vazio = aceita todos)
    # Formato: "5511999999999,5521888888888" (separados por vírgula)
    allowed_numbers: list[str] = [
        n.strip() for n in os.getenv("ALLOWED_NUMBERS", "").split(",") if n.strip()
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
