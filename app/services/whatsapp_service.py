"""
Envio de mensagens via Evolution API.
"""
import logging

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Cliente HTTP para a Evolution API."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "apikey": self._settings.evolution_api_key,
        }

    def _base_url(self) -> str:
        return self._settings.evolution_api_url.rstrip("/")

    def send_text(self, phone: str, message: str) -> dict:
        """
        Envia mensagem de texto via Evolution API.
        Em modo mock, apenas registra no log.
        """
        if self._settings.whatsapp_mock:
            logger.info("[MOCK WhatsApp] -> %s: %s", phone, message[:200])
            return {"status": "mock", "phone": phone, "message": message}

        instance = self._settings.evolution_instance
        url = f"{self._base_url()}/message/sendText/{instance}"
        payload = {
            "number": phone,
            "text": message,
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, json=payload, headers=self._headers())
                response.raise_for_status()
                data = response.json()
                logger.info("Mensagem enviada para %s via Evolution API", phone)
                return data
        except httpx.HTTPError as exc:
            logger.exception("Erro ao enviar WhatsApp via Evolution: %s", exc)
            raise
