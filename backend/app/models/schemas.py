from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class InboxCreate(BaseModel):
    account_label: str = Field(..., example="College", description="e.g. College, Personal, Projects, Career")
    email_address: str = Field(..., example="student@university.edu")
    app_password: str = Field(..., min_length=8, description="16-character Google App Password")

class InboxResponse(BaseModel):
    id: str
    account_label: str
    email_address: str
    is_active: bool
    last_synced_at: Optional[datetime] = None
    last_status: Optional[str] = "Connected"
    created_at: datetime

    class Config:
        from_attributes = True

class InboxTestRequest(BaseModel):
    email_address: str
    app_password: str

class TestResultResponse(BaseModel):
    success: bool
    message: str
    folder_count: Optional[int] = None

class BriefingTriggerRequest(BaseModel):
    briefing_type: str = Field(default="manual", description="morning, night, or manual")
    hours_back: int = Field(default=24, description="How many hours back to scan")
    send_telegram: bool = Field(default=False, description="Whether to dispatch via Telegram")

class BriefingItem(BaseModel):
    account: str
    sender: str
    subject: str
    summary: str
    action_required: str
    urgency: str # High, Medium, Low
    deadline: Optional[str] = None

class OpportunityItem(BaseModel):
    category: str # Scholarship, Hackathon, Tech Update
    title: str
    organization: str
    reward_or_value: str
    deadline: str
    link: str
    eligibility_notes: str

class DailyBriefingResponse(BaseModel):
    id: str
    briefing_type: str
    briefing_date: str
    headline: Optional[str] = None
    markdown_content: str
    structured_data: Optional[Dict[str, Any]] = None
    emails_scanned_count: int
    emails_flagged_count: int
    opportunities_count: int
    created_at: datetime

    class Config:
        from_attributes = True

class UserProfileSchema(BaseModel):
    name: str = "Arsha"
    academic_status: str = "1st Year B.Tech CSE"
    target_interests: str = "Scholarships, Hackathons, AI Tech News"
    groq_api_key: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None

class TelegramTestRequest(BaseModel):
    bot_token: Optional[str] = None
    chat_id: Optional[str] = None
    message: Optional[str] = "🔔 Test message from your Inbox AI Executive Assistant!"
