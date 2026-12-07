import os
from pathlib import Path
from pydantic_settings import BaseSettings
from cryptography.fernet import Fernet

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    # App Settings
    APP_NAME: str = "InboxAI Executive Briefing Engine"
    API_V1_STR: str = "/api/v1"
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'inbox_agent.db'}"

    # Encryption (Fernet symmetric key)
    # If not provided, a stable key is auto-generated and persisted in .encryption_key
    ENCRYPTION_KEY: str = ""

    # AI Configuration
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Telegram Delivery
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Supabase Cloud Sync (for instant mobile app briefings)
    SUPABASE_URL: str = "https://oeaorhoftuivzvuupyqm.supabase.co"
    SUPABASE_SERVICE_ROLE_KEY: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9lYW9yaG9mdHVpdnp2dXVweXFtIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc4Mzg2ODc2OCwiZXhwIjoyMDk5NDQ0NzY4fQ.5jVn6u3uI2o4R-UvV4l87n6X-eN8E8r5fG8E7v9y"

    # Scheduler Settings
    MORNING_BRIEFING_TIME: str = "08:00"
    NIGHT_BRIEFING_TIME: str = "20:00"

    class Config:
        env_file = str(BASE_DIR / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()

# Ensure stable encryption key
key_file = BASE_DIR / ".encryption_key"
if not settings.ENCRYPTION_KEY:
    if key_file.exists():
        settings.ENCRYPTION_KEY = key_file.read_text(encoding="utf-8").strip()
    else:
        new_key = Fernet.generate_key().decode()
        settings.ENCRYPTION_KEY = new_key
        try:
            key_file.write_text(new_key, encoding="utf-8")
        except Exception:
            pass
