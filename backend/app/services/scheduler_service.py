import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def scheduled_briefing_job(briefing_type: str):
    """Executes the daily briefing pipeline and dispatches to Telegram and database."""
    from backend.app.core.database import SessionLocal
    from backend.app.models.db_models import UserInbox, DailyBriefing, UserProfile
    from backend.app.core.crypto import decrypt_password
    from backend.app.services.imap_service import IMAPService
    from backend.app.services.research_service import ResearchService
    from backend.app.services.ai_service import AIService
    from backend.app.services.telegram_service import TelegramService
    from datetime import datetime

    logger.info(f"Starting scheduled {briefing_type} briefing...")
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).first()
        profile_name = profile.name if profile else "Student"
        profile_interests = profile.target_interests if profile else ""
        groq_key = profile.groq_api_key if profile and profile.groq_api_key else None
        tg_token = profile.telegram_bot_token if profile and profile.telegram_bot_token else None
        tg_chat = profile.telegram_chat_id if profile and profile.telegram_chat_id else None

        active_inboxes = db.query(UserInbox).filter(UserInbox.is_active == True).all()
        inbox_payloads = []
        for ib in active_inboxes:
            inbox_payloads.append({
                "id": ib.id,
                "email_address": ib.email_address,
                "app_password": decrypt_password(ib.encrypted_app_password),
                "account_label": ib.account_label
            })

        # 1. Fetch emails
        emails, count, statuses = await IMAPService.fetch_all_inboxes_async(inbox_payloads, hours_back=12)

        # 2. Fetch opportunities
        opps = await ResearchService.fetch_opportunities(profile_interests)

        # 3. AI synthesis
        structured, md = AIService.generate_briefing(
            emails=emails,
            opportunities=opps,
            profile_name=profile_name,
            profile_interests=profile_interests,
            briefing_type=briefing_type,
            custom_groq_key=groq_key
        )

        # 4. Save to DB
        new_briefing = DailyBriefing(
            briefing_type=briefing_type.lower(),
            briefing_date=datetime.now().strftime("%Y-%m-%d"),
            headline=structured.get("headline", ""),
            markdown_content=md,
            structured_data=structured,
            emails_scanned_count=count,
            emails_flagged_count=len(structured.get("inbox_items", [])),
            opportunities_count=len(opps)
        )
        db.add(new_briefing)
        db.commit()

        # 5. Telegram Dispatch
        if tg_token and tg_chat:
            await TelegramService.send_message(md, custom_token=tg_token, custom_chat_id=tg_chat)

        logger.info(f"Scheduled {briefing_type} briefing completed successfully.")
    except Exception as e:
        logger.error(f"Error in scheduled briefing job: {e}")
    finally:
        db.close()

def start_scheduler():
    """Initializes and starts background cron jobs."""
    try:
        # Morning Briefing at 08:00
        scheduler.add_job(
            scheduled_briefing_job,
            CronTrigger(hour=8, minute=0),
            args=["Morning"],
            id="morning_briefing",
            replace_existing=True
        )
        # Night Briefing at 20:00 (8:00 PM)
        scheduler.add_job(
            scheduled_briefing_job,
            CronTrigger(hour=20, minute=0),
            args=["Night"],
            id="night_briefing",
            replace_existing=True
        )
        scheduler.start()
        logger.info("APScheduler initialized for Morning (08:00) & Night (20:00) runs.")
    except Exception as e:
        logger.warning(f"Could not start APScheduler: {e}")
