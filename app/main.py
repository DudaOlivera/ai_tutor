"""
API FastAPI — webhook WhatsApp e endpoints de teste.
"""
import logging
import re
from contextlib import asynccontextmanager
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.config import get_settings
from app.database import ensure_indexes
from app.models.schemas import HealthResponse, WebhookMessage
from app.queue import enqueue_message, get_redis_connection
from app.worker import process_incoming_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Silencia logs verbosos de libs externas
logging.getLogger("pymongo").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("groq").setLevel(logging.WARNING)
logging.getLogger("google_genai").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicialização: índices MongoDB."""
    try:
        ensure_indexes()
        logger.info("Índices MongoDB garantidos.")
    except Exception as exc:
        logger.warning("MongoDB indisponível no startup: %s", exc)
    yield


app = FastAPI(
    title="Tutor IA",
    description="Agente WhatsApp especializado em Inteligência Artificial",
    version="1.0.0",
    lifespan=lifespan,
)


# --- Parsers de webhook (Evolution API e formatos genéricos) ---


def _extract_text_from_message_obj(msg: dict) -> str:
    """Extrai texto de diferentes formatos de mensagem WhatsApp."""
    if not msg:
        return ""
    if isinstance(msg.get("conversation"), str):
        return msg["conversation"]
    ext = msg.get("extendedTextMessage") or {}
    if isinstance(ext.get("text"), str):
        return ext["text"]
    img = msg.get("imageMessage") or {}
    if img.get("caption"):
        return str(img["caption"])
    btn = msg.get("buttonsResponseMessage") or {}
    if btn.get("selectedDisplayText"):
        return str(btn["selectedDisplayText"])
    lst = msg.get("listResponseMessage") or {}
    if lst.get("title"):
        return str(lst["title"])
    return ""


def _extract_phone(remote_jid: str) -> str:
    """5511999999999@s.whatsapp.net -> 5511999999999"""
    if not remote_jid:
        return ""
    return re.sub(r"\D", "", remote_jid.split("@")[0])


def parse_evolution_webhook(payload: dict[str, Any]) -> Optional[WebhookMessage]:
    """
    Parseia payload típico da Evolution API (messages.upsert).
    Suporta variações comuns de estrutura.
    """
    event = payload.get("event", "")
    data = payload.get("data") or payload

    # Lista de mensagens
    if isinstance(data, list):
        for item in data:
            parsed = parse_evolution_webhook({"data": item})
            if parsed:
                return parsed
        return None

    # messages.upsert
    key = data.get("key") or {}
    remote_jid = key.get("remoteJid") or data.get("remoteJid", "")
    from_me = key.get("fromMe", data.get("fromMe", False))

    if from_me:
        return None

    message = data.get("message") or {}
    text = _extract_text_from_message_obj(message)
    if not text:
        # Formato alternativo
        text = data.get("body") or data.get("text") or ""

    phone = _extract_phone(remote_jid)
    if not phone or not text.strip():
        return None

    push_name = data.get("pushName") or payload.get("pushName")
    return WebhookMessage(
        phone=phone,
        text=text.strip(),
        name=push_name,
        raw_payload=payload,
    )


def parse_simple_webhook(payload: dict[str, Any]) -> Optional[WebhookMessage]:
    """Formato simplificado para testes com curl/Postman."""
    phone = payload.get("phone") or payload.get("from") or ""
    text = payload.get("text") or payload.get("message") or payload.get("body") or ""
    phone = re.sub(r"\D", "", str(phone))
    if phone and text:
        return WebhookMessage(
            phone=phone,
            text=str(text).strip(),
            name=payload.get("name"),
            raw_payload=payload,
        )
    return None


# --- Endpoints ---


@app.get("/")
async def root():
    settings = get_settings()
    return {
        "app": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "webhook": "/webhook/whatsapp",
        "test": "/test/message",
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    settings = get_settings()
    mongo_status = "ok"
    redis_status = "ok"

    try:
        from app.database import get_database

        get_database().command("ping")
    except Exception:
        mongo_status = "error"

    try:
        get_redis_connection().ping()
    except Exception:
        redis_status = "error"

    return HealthResponse(
        status="ok" if mongo_status == "ok" and redis_status == "ok" else "degraded",
        app=settings.app_name,
        mongodb=mongo_status,
        redis=redis_status,
    )


@app.post("/webhook/whatsapp")
@app.post("/webhook/whatsapp/{event_type}")
async def whatsapp_webhook(request: Request, event_type: str = None):
    """
    Recebe mensagens do WhatsApp (Evolution API).
    Enfileira no Redis e responde rápido ao webhook.
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="JSON inválido")

    logger.info("Webhook recebido: event=%s", payload.get("event", "unknown"))

    msg = parse_evolution_webhook(payload) or parse_simple_webhook(payload)
    if not msg:
        return {"status": "ignored", "reason": "no_user_message"}

    job_id = enqueue_message(msg.phone, msg.text, msg.name)
    return {
        "status": "queued",
        "job_id": job_id,
        "phone": msg.phone,
    }


class TestMessageRequest(BaseModel):
    """Payload para testar sem WhatsApp."""

    phone: str = Field(..., examples=["5511999999999"])
    text: str = Field(..., examples=["O que é RAG?"])
    name: Optional[str] = None
    sync: bool = Field(
        False,
        description="Se true, processa na hora sem fila (útil para debug)",
    )


@app.post("/test/message")
async def test_message(body: TestMessageRequest):
    """
    Endpoint de teste local — simula mensagem do usuário.
    Use sync=true para resposta imediata sem worker.
    """
    if body.sync:
        result = process_incoming_message(body.phone, body.text, body.name)
        return {"status": "processed", "result": result}

    job_id = enqueue_message(body.phone, body.text, body.name)
    return {
        "status": "queued",
        "job_id": job_id,
        "hint": "Inicie o worker RQ para processar a fila",
    }


