"""
Conexão com MongoDB usando pymongo.
"""
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from app.config import get_settings

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(settings.mongodb_uri)
    return _client


def get_database() -> Database:
    settings = get_settings()
    return get_client()[settings.mongodb_db]


def get_users_collection() -> Collection:
    return get_database()["users"]


def get_messages_collection() -> Collection:
    return get_database()["messages"]


def get_user_progress_collection() -> Collection:
    return get_database()["user_progress"]


def ensure_indexes() -> None:
    """Cria índices úteis para consultas frequentes."""
    get_users_collection().create_index("phone", unique=True)
    get_messages_collection().create_index([("user_phone", 1), ("created_at", -1)])
    get_user_progress_collection().create_index("user_phone", unique=True)
