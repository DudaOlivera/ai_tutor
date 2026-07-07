"""
Camada de serviço para o Tutor IA via LangChain + Gemini.
"""
import logging
import re

from app.chains.tutor_chain import invoke_tutor_chain
from app.config import get_settings
from app.prompts.tutor_prompt import GUARDRAIL_REFUSAL

logger = logging.getLogger(__name__)


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def _apply_output_guardrails(text: str) -> str:
    """Regras pós-geração: tamanho e padrões indesejados."""
    settings = get_settings()
    text = text.strip()

    text = _truncate(text, settings.max_response_chars)

    human_claims = [
        r"sou (uma )?pessoa",
        r"sou humano",
        r"na vida real",
    ]
    for pattern in human_claims:
        if re.search(pattern, text, re.IGNORECASE):
            text = (
                "Sou o Tutor IA, um assistente virtual focado em ensinar "
                "Inteligência Artificial.\n\n" + text
            )
            break

    bad_patterns = [
        r"phishing",
        r"keylogger",
        r"malware",
        r"como invadir",
        r"sql injection",
    ]
    for pattern in bad_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return GUARDRAIL_REFUSAL

    return text


class GeminiService:
    """Cliente do tutor usando LangChain (Gemini)."""

    def __init__(self) -> None:
        settings = get_settings()
        if settings.llm_provider == "groq" and not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY não configurada. "
                "Obtenha em https://console.groq.com/keys"
            )
        if settings.llm_provider == "gemini" and not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY não configurada. "
                "Obtenha em https://aistudio.google.com/apikey"
            )
        self._settings = settings

    def generate_reply(
        self,
        user_message: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """
        Gera resposta didática via chain LangChain + Gemini.
        """
        try:
            text = invoke_tutor_chain(
                user_message,
                history=history,
                settings=self._settings,
            )
            text = text or (
                "Desculpe, não consegui gerar uma resposta agora. "
                "Tente reformular sua pergunta sobre IA."
            )
        except Exception as exc:
            logger.exception("Erro na chain LangChain/Gemini: %s", exc)
            return (
                "Tive um problema ao processar sua pergunta. "
                "Verifique a chave da API Gemini e tente novamente."
            )

        return _apply_output_guardrails(text)


def get_gemini_service() -> GeminiService:
    return GeminiService()
