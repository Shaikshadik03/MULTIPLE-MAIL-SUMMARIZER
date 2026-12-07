from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from backend.app.core.database import get_db
from backend.app.core.crypto import decrypt_password
from backend.app.models.db_models import UserInbox, DailyBriefing, UserProfile
from backend.app.models.schemas import DailyBriefingResponse, BriefingTriggerRequest
from backend.app.services.imap_service import IMAPService
from backend.app.services.research_service import ResearchService
from backend.app.services.ai_service import AIService
from backend.app.services.telegram_service import TelegramService

router = APIRouter(prefix="/briefings", tags=["Briefings"])

@router.post("/generate", response_model=DailyBriefingResponse)
async def generate_briefing(req: BriefingTriggerRequest, db: Session = Depends(get_db)):
    """Triggers an on-demand scan of all active inboxes, pulls research signals, synthesizes AI briefing, and optionally dispatches via Telegram."""
    # 1. Fetch user profile
    profile = db.query(UserProfile).first()
    profile_name = profile.name if profile else "Arsha"
    profile_interests = profile.target_interests if profile else ""
    groq_key = profile.groq_api_key if profile and profile.groq_api_key else None
    tg_token = profile.telegram_bot_token if profile and profile.telegram_bot_token else None
    tg_chat = profile.telegram_chat_id if profile and profile.telegram_chat_id else None

    # 2. Fetch active inboxes
    active_inboxes = db.query(UserInbox).filter(UserInbox.is_active == True).all()
    inbox_payloads = []
    for ib in active_inboxes:
        try:
            pwd = decrypt_password(ib.encrypted_app_password)
            inbox_payloads.append({
                "id": ib.id,
                "email_address": ib.email_address,
                "app_password": pwd,
                "account_label": ib.account_label
            })
        except Exception as e:
            ib.last_status = f"Decryption error: {str(e)[:30]}"

    # 3. Scan inboxes concurrently
    emails, scanned_count, statuses = await IMAPService.fetch_all_inboxes_async(inbox_payloads, hours_back=req.hours_back)
    
    # Update last_status and last_synced_at on inboxes
    for ib in active_inboxes:
        if ib.id in statuses:
            ib.last_status = statuses[ib.id]
        ib.last_synced_at = datetime.utcnow()
    db.commit()

    # 4. Fetch opportunities & tech updates
    opportunities = await ResearchService.fetch_opportunities(profile_interests)

    # 5. AI Synthesis via Groq / Fallback
    structured, markdown_text = AIService.generate_briefing(
        emails=emails,
        opportunities=opportunities,
        profile_name=profile_name,
        profile_interests=profile_interests,
        briefing_type=req.briefing_type.capitalize(),
        custom_groq_key=groq_key
    )

    # 6. Save briefing to database
    briefing = DailyBriefing(
        briefing_type=req.briefing_type.lower(),
        briefing_date=datetime.now().strftime("%Y-%m-%d"),
        headline=structured.get("headline", ""),
        markdown_content=markdown_text,
        structured_data=structured,
        emails_scanned_count=scanned_count,
        emails_flagged_count=len(structured.get("inbox_items", [])),
        opportunities_count=len(opportunities)
    )
    db.add(briefing)
    db.commit()
    db.refresh(briefing)

    # 7. Telegram notification if requested
    if req.send_telegram and tg_token and tg_chat:
        await TelegramService.send_message(markdown_text, custom_token=tg_token, custom_chat_id=tg_chat)

    # 8. Sync to Supabase for mobile app access
    try:
        from backend.app.core.config import settings
        from datetime import timezone
        import httpx
        if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
            sb_url = f"{settings.SUPABASE_URL.rstrip('/')}/rest/v1/briefings"
            sb_headers = {
                "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "Content-Type": "application/json"
            }
            sb_mode = "morning" if "morning" in req.briefing_type.lower() else "night"
            sb_payload = {
                "mode": sb_mode,
                "content": markdown_text,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(sb_url, headers=sb_headers, json=sb_payload)
    except Exception:
        pass

    return briefing

@router.get("/latest", response_model=Optional[DailyBriefingResponse])
def get_latest_briefing(db: Session = Depends(get_db)):
    """Returns the most recent briefing. Supports mobile and Flutter consumers."""
    latest = db.query(DailyBriefing).order_by(DailyBriefing.created_at.desc()).first()
    return latest

@router.get("/history", response_model=List[DailyBriefingResponse])
def get_briefing_history(limit: int = 10, db: Session = Depends(get_db)):
    """Returns recent briefing history."""
    return db.query(DailyBriefing).order_by(DailyBriefing.created_at.desc()).limit(limit).all()

@router.get("/mobile-compatible")
def get_mobile_compatible_briefings(db: Session = Depends(get_db)):
    """Returns briefings formatted specifically for the existing Flutter briefing_screen.dart format."""
    morning = db.query(DailyBriefing).filter(DailyBriefing.briefing_type == "morning").order_by(DailyBriefing.created_at.desc()).first()
    night = db.query(DailyBriefing).filter(DailyBriefing.briefing_type == "night").order_by(DailyBriefing.created_at.desc()).first()
    latest = db.query(DailyBriefing).order_by(DailyBriefing.created_at.desc()).first()

    return {
        "morning": {
            "content": morning.markdown_content if morning else (latest.markdown_content if latest else "No morning briefing yet."),
            "created_at": (morning.created_at if morning else (latest.created_at if latest else datetime.utcnow())).isoformat()
        },
        "night": {
            "content": night.markdown_content if night else "No night briefing yet. Trigger or wait for 8:00 PM.",
            "created_at": (night.created_at if night else datetime.utcnow()).isoformat()
        }
    }
