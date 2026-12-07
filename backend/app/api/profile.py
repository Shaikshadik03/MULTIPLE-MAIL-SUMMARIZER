from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.core.database import get_db
from backend.app.models.db_models import UserProfile
from backend.app.models.schemas import UserProfileSchema, TelegramTestRequest, TestResultResponse
from backend.app.services.telegram_service import TelegramService

router = APIRouter(prefix="/profile", tags=["Profile & Settings"])

@router.get("", response_model=UserProfileSchema)
def get_user_profile(db: Session = Depends(get_db)):
    """Fetch current user profile and settings."""
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile(
            name="Arsha",
            academic_status="1st Year B.Tech CSE",
            target_interests="Scholarships (FFE, Tata Pankh, Reliance), Hackathons (SIH, Devfolio, Unstop), AI Builder Tech News (FastAPI, Groq, Voice AI)"
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile

@router.put("", response_model=UserProfileSchema)
def update_user_profile(data: UserProfileSchema, db: Session = Depends(get_db)):
    """Update profile and API credentials."""
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)

    profile.name = data.name
    profile.academic_status = data.academic_status
    profile.target_interests = data.target_interests
    if data.groq_api_key is not None:
        profile.groq_api_key = data.groq_api_key.strip()
    if data.telegram_bot_token is not None:
        profile.telegram_bot_token = data.telegram_bot_token.strip()
    if data.telegram_chat_id is not None:
        profile.telegram_chat_id = data.telegram_chat_id.strip()

    db.commit()
    db.refresh(profile)
    return profile

@router.post("/test-telegram", response_model=TestResultResponse)
async def test_telegram_message(req: TelegramTestRequest, db: Session = Depends(get_db)):
    """Sends a verification message to user's Telegram."""
    profile = db.query(UserProfile).first()
    token = req.bot_token or (profile.telegram_bot_token if profile else None)
    chat_id = req.chat_id or (profile.telegram_chat_id if profile else None)

    if not token or not chat_id:
        return TestResultResponse(
            success=False,
            message="Please provide both Telegram Bot Token and Chat ID."
        )

    msg = req.message or "🔔 *Test Message from Inbox AI Assistant*:\nYour Telegram delivery pipeline is working perfectly!"
    success, result_text = await TelegramService.send_message(msg, custom_token=token, custom_chat_id=chat_id)
    return TestResultResponse(success=success, message=result_text)
