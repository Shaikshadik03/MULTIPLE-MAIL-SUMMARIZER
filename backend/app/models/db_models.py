import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, JSON
from backend.app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class UserInbox(Base):
    __tablename__ = "user_inboxes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    account_label = Column(String(50), nullable=False) # e.g. College, Personal, Projects, Career
    email_address = Column(String(255), nullable=False)
    encrypted_app_password = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    last_synced_at = Column(DateTime, nullable=True)
    last_status = Column(String(100), default="Connected")
    created_at = Column(DateTime, default=datetime.utcnow)

class DailyBriefing(Base):
    __tablename__ = "daily_briefings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    briefing_type = Column(String(20), nullable=False) # 'morning', 'night', 'manual'
    briefing_date = Column(String(20), nullable=False) # YYYY-MM-DD
    headline = Column(String(255), nullable=True)
    markdown_content = Column(Text, nullable=False)
    structured_data = Column(JSON, nullable=True)
    emails_scanned_count = Column(Integer, default=0)
    emails_flagged_count = Column(Integer, default=0)
    opportunities_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class UserProfile(Base):
    __tablename__ = "user_profile"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), default="Arsha")
    academic_status = Column(String(100), default="1st Year B.Tech CSE")
    target_interests = Column(Text, default="Scholarships (FFE, Tata Pankh, Reliance), Hackathons (SIH, Devfolio, Unstop), AI & Tech Updates (FastAPI, Groq, Voice AI)")
    groq_api_key = Column(String(255), nullable=True)
    telegram_bot_token = Column(String(255), nullable=True)
    telegram_chat_id = Column(String(100), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
