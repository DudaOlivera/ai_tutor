"""
Worker RQ: processa mensagens da fila Redis.
Execute com: rq worker tutor_ia_messages --url redis://localhost:6379/0
Ou via docker-compose service 'worker'.
"""
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logging.getLogger("pymongo").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("groq").setLevel(logging.WARNING)
logging.getLogger("google_genai").setLevel(logging.WARNING)

from app.config import get_settings
from app.database import ensure_indexes
from app.prompts.tutor_prompt import GUARDRAIL_REFUSAL, OUT_OF_DOMAIN_MESSAGE
from app.services.classifier_service import classify_message
from app.services.gemini_service import get_gemini_service
from app.services.memory_service import (
    ensure_user,
    extract_topic_hint,
    get_conversation_history,
    save_message,
    update_user_progress,
)
from app.services.whatsapp_service import WhatsAppService

logger = logging.getLogger(__name__)


def process_incoming_message(
    phone: str, text: str, name: str | None = None
) -> dict:
    """
    Fluxo principal do worker:
    1. Garante usuário no MongoDB
    2. Salva mensagem do usuário
    3. Classifica domínio (IA ou não)
    4. Gera resposta (recusa ou Gemini)
    5. Salva resposta e atualiza progresso
    6. Envia resposta no WhatsApp
    """
    ensure_indexes()
    text = (text or "").strip()
    if not text:
        return {"status": "ignored", "reason": "empty_message"}

    phone = "".join(c for c in phone if c.isdigit())

    # Filtro: só responde números autorizados (se configurado)
    settings = get_settings()
    if settings.allowed_numbers and phone not in settings.allowed_numbers:
        logger.info("Número %s não autorizado, ignorando.", phone)
        return {"status": "ignored", "reason": "not_allowed"}
    logger.info("Processando mensagem de %s", phone)

    ensure_user(phone, name)
    save_message(phone, "user", text)

    classification = classify_message(text)
    whatsapp = WhatsAppService()

    if classification["reason"] == "malicious":
        reply = GUARDRAIL_REFUSAL
        save_message(phone, "assistant", reply, topic="guardrail")
        whatsapp.send_text(phone, reply)
        return {"status": "blocked", "reason": "malicious"}

    if not classification["allowed"]:
        reply = classification["response"] or OUT_OF_DOMAIN_MESSAGE
        save_message(phone, "assistant", reply, topic="out_of_domain")
        whatsapp.send_text(phone, reply)
        return {"status": "rejected", "reason": classification["reason"]}

    # Pergunta sobre IA — chama Gemini
    history = get_conversation_history(phone)
    # Remove a mensagem atual do histórico (já está no prompt)
    if history and history[-1]["role"] == "user":
        history = history[:-1]

    try:
        gemini = get_gemini_service()
        reply = gemini.generate_reply(text, history=history)
    except ValueError as exc:
        logger.error("Gemini não configurado: %s", exc)
        reply = (
            "O Tutor IA está temporariamente indisponível "
            "(API Gemini não configurada)."
        )

    topic = extract_topic_hint(text)
    save_message(phone, "assistant", reply, topic=topic)
    update_user_progress(phone, topic=topic)

    whatsapp.send_text(phone, reply)
    logger.info("Resposta enviada para %s", phone)

    return {
        "status": "ok",
        "topic": topic,
        "reply_length": len(reply),
    }
