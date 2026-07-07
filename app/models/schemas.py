"""
Schemas Pydantic para validação de payloads.
"""
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class WebhookMessage(BaseModel):
    """Mensagem normalizada extraída do webhook."""

    phone: str = Field(..., description="Número do usuário (apenas dígitos)")
    text: str = Field(..., description="Texto da mensagem")
    name: Optional[str] = Field(None, description="Nome do contato, se disponível")
    raw_payload: Optional[dict[str, Any]] = None


class MessageCreate(BaseModel):
    user_phone: str
    role: Literal["user", "assistant"]
    content: str
    topic: Optional[str] = None


class UserProgress(BaseModel):
    user_phone: str
    topics_learned: list[str] = Field(default_factory=list)
    weak_topics: list[str] = Field(default_factory=list)
    level: Literal["iniciante", "intermediário", "avançado"] = "iniciante"
    last_interaction: Optional[datetime] = None


class HealthResponse(BaseModel):
    status: str
    app: str
    mongodb: str
    redis: str
