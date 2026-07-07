"""
Serviço de memória: usuários, mensagens e progresso no MongoDB.
"""
from datetime import datetime, timezone
from typing import Any, Optional

from app.database import (
    get_messages_collection,
    get_user_progress_collection,
    get_users_collection,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_phone(phone: str) -> str:
    """Mantém apenas dígitos do telefone."""
    return "".join(c for c in phone if c.isdigit())


def ensure_user(phone: str, name: Optional[str] = None) -> dict[str, Any]:
    """Cria ou atualiza registro do usuário."""
    phone = normalize_phone(phone)
    now = _utcnow()
    users = get_users_collection()

    update: dict[str, Any] = {"updated_at": now}
    if name:
        update["name"] = name

    users.update_one(
        {"phone": phone},
        {
            "$set": update,
            "$setOnInsert": {"phone": phone, "created_at": now},
        },
        upsert=True,
    )
    return users.find_one({"phone": phone}) or {"phone": phone}


def save_message(
    user_phone: str,
    role: str,
    content: str,
    topic: Optional[str] = None,
) -> None:
    """Salva uma mensagem na collection messages."""
    get_messages_collection().insert_one(
        {
            "user_phone": normalize_phone(user_phone),
            "role": role,
            "content": content,
            "topic": topic,
            "created_at": _utcnow(),
        }
    )


def get_conversation_history(
    user_phone: str, limit: int = 10
) -> list[dict[str, str]]:
    """
    Retorna histórico recente no formato para o Gemini:
    [{"role": "user"|"assistant", "content": "..."}]
    """
    phone = normalize_phone(user_phone)
    cursor = (
        get_messages_collection()
        .find({"user_phone": phone})
        .sort("created_at", -1)
        .limit(limit)
    )
    messages = list(cursor)
    messages.reverse()

    return [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("role") in ("user", "assistant")
    ]


def update_user_progress(
    user_phone: str,
    topic: Optional[str] = None,
    level: str = "iniciante",
) -> None:
    """Atualiza progresso do usuário após interação."""
    phone = normalize_phone(user_phone)
    now = _utcnow()
    progress = get_user_progress_collection()

    existing = progress.find_one({"phone": phone}) or progress.find_one(
        {"user_phone": phone}
    )

    topics_learned: list[str] = []
    if existing:
        topics_learned = list(existing.get("topics_learned", []))

    if topic and topic not in topics_learned:
        topics_learned.append(topic)

    progress.update_one(
        {"user_phone": phone},
        {
            "$set": {
                "user_phone": phone,
                "topics_learned": topics_learned[-20:],  # mantém últimos 20
                "level": level,
                "last_interaction": now,
            },
            "$setOnInsert": {
                "weak_topics": [],
            },
        },
        upsert=True,
    )


def extract_topic_hint(text: str) -> Optional[str]:
    """Extrai um tópico simples da pergunta para user_progress."""
    text_lower = text.lower()
    topic_map = {
        "rag": "RAG",
        "embedding": "Embeddings",
        "llm": "LLMs",
        "agente": "Agentes de IA",
        "langchain": "LangChain",
        "langgraph": "LangGraph",
        "prompt": "Prompt Engineering",
        "guardrail": "Guardrails",
        "mcp": "MCP",
        "vector": "Vector Database",
        "machine learning": "Machine Learning",
        "deep learning": "Deep Learning",
        "fine-tuning": "Fine-tuning",
        "token": "Tokens",
    }
    for key, label in topic_map.items():
        if key in text_lower:
            return label
    return "IA Geral"
