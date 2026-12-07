import httpx
import logging
from typing import Tuple
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class TelegramService:
    @staticmethod
    async def send_message(text: str, custom_token: str = None, custom_chat_id: str = None) -> Tuple[bool, str]:
        """Sends a markdown message via Telegram Bot API using httpx."""
        token = (custom_token or settings.TELEGRAM_BOT_TOKEN).strip()
        chat_id = (custom_chat_id or settings.TELEGRAM_CHAT_ID).strip()

        if not token or not chat_id:
            return False, "Telegram token or Chat ID is missing. Please configure them in Settings."

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        
        # Telegram limit is 4096 characters per message
        chunks = [text[i:i+4000] for i in range(0, len(text), 4000)] or [text]

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                for chunk in chunks:
                    payload = {
                        "chat_id": chat_id,
                        "text": chunk,
                        "parse_mode": "Markdown",
                        "disable_web_page_preview": True
                    }
                    resp = await client.post(url, json=payload)
                    # If Markdown parsing fails due to special characters, fallback to plain text
                    if resp.status_code != 200:
                        payload["parse_mode"] = None
                        fallback_resp = await client.post(url, json=payload)
                        if fallback_resp.status_code != 200:
                            return False, f"Telegram API error ({fallback_resp.status_code}): {fallback_resp.text}"

            return True, "Briefing sent to Telegram successfully!"
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False, f"Network error sending to Telegram: {str(e)}"
