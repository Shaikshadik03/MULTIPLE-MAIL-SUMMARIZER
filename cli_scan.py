import asyncio
import argparse
import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app.core.database import SessionLocal, Base, engine
from backend.app.models.db_models import UserInbox, DailyBriefing, UserProfile
from backend.app.core.crypto import decrypt_password
from backend.app.services.imap_service import IMAPService
from backend.app.services.research_service import ResearchService
from backend.app.services.ai_service import AIService
from backend.app.services.telegram_service import TelegramService
from backend.app.core.config import settings
from datetime import datetime, timezone
import httpx

async def run_cli_scan(mode: str = "morning", hours_back: int = 24, send_telegram: bool = True):
    print("=" * 65)
    print(f">> Starting InboxAI Intelligence Scan ({mode.upper()})...")
    print("=" * 65)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        profile = db.query(UserProfile).first()
        profile_name = profile.name if profile else "Arsha"
        profile_interests = profile.target_interests if profile else ""
        groq_key = profile.groq_api_key if profile and profile.groq_api_key else settings.GROQ_API_KEY
        tg_token = profile.telegram_bot_token if profile and profile.telegram_bot_token else settings.TELEGRAM_BOT_TOKEN
        tg_chat = profile.telegram_chat_id if profile and profile.telegram_chat_id else settings.TELEGRAM_CHAT_ID

        # 1. Fetch Inboxes
        inboxes = db.query(UserInbox).filter(UserInbox.is_active == True).all()
        print(f"[*] Found {len(inboxes)} active inboxes in database.")

        inbox_payloads = []
        for ib in inboxes:
            try:
                pwd = decrypt_password(ib.encrypted_app_password)
                inbox_payloads.append({
                    "id": ib.id,
                    "email_address": ib.email_address,
                    "app_password": pwd,
                    "account_label": ib.account_label
                })
            except Exception as e:
                print(f"[-] Decryption error for {ib.email_address}: {e}")

        # 2. Concurrently Scan Inboxes
        print("[*] Scanning inboxes for unread and high-priority emails...")
        emails, count, statuses = await IMAPService.fetch_all_inboxes_async(inbox_payloads, hours_back=hours_back)
        print(f"[+] Scanned: {len(emails)} actionable emails across accounts.")

        # 3. Pull Opportunities
        print("[*] Scouting student scholarships, hackathons & tech signals...")
        opps = await ResearchService.fetch_opportunities(profile_interests)
        print(f"[+] Identified: {len(opps)} active opportunity radar entries.")

        # 4. AI Synthesis
        print("[*] Synthesizing Executive Briefing...")
        structured, md = AIService.generate_briefing(
            emails=emails,
            opportunities=opps,
            profile_name=profile_name,
            profile_interests=profile_interests,
            briefing_type=mode.capitalize(),
            custom_groq_key=groq_key
        )

        # 5. Save to Database
        briefing = DailyBriefing(
            briefing_type=mode.lower(),
            briefing_date=datetime.now().strftime("%Y-%m-%d"),
            headline=structured.get("headline", ""),
            markdown_content=md,
            structured_data=structured,
            emails_scanned_count=count,
            emails_flagged_count=len(structured.get("inbox_items", [])),
            opportunities_count=len(opps)
        )
        db.add(briefing)
        db.commit()
        print("[+] Briefing saved to database.")

        # 6. Telegram Dispatch
        if send_telegram and tg_token and tg_chat:
            print("[*] Dispatching to Telegram...")
            ok, msg = await TelegramService.send_message(md, custom_token=tg_token, custom_chat_id=tg_chat)
            if ok:
                print("[+] Dispatched to Telegram successfully!")
            else:
                print(f"[-] Telegram dispatch note: {msg}")

        # 7. Supabase Cloud Sync
        if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
            try:
                sb_url = f"{settings.SUPABASE_URL.rstrip('/')}/rest/v1/briefings"
                sb_headers = {
                    "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
                    "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                    "Content-Type": "application/json"
                }
                sb_payload = {
                    "mode": mode.lower(),
                    "content": md,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                async with httpx.AsyncClient(timeout=10.0) as client:
                    await client.post(sb_url, headers=sb_headers, json=sb_payload)
                print("[+] Synced to Supabase for mobile app availability.")
            except Exception as e:
                print(f"[-] Supabase sync note: {e}")

        print("\n" + "=" * 65)
        print("BRIEFING PREVIEW:")
        print("=" * 65)
        # Safe ASCII print for Windows console
        print(md.encode("ascii", errors="replace").decode("ascii"))
        print("=" * 65)

    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="InboxAI CLI Briefing Scanner")
    parser.add_argument("--mode", choices=["morning", "night", "manual"], default="morning", help="Briefing type")
    parser.add_argument("--hours", type=int, default=24, help="Hours back to check")
    parser.add_argument("--no-telegram", action="store_true", help="Skip Telegram notification")
    args = parser.parse_args()

    asyncio.run(run_cli_scan(mode=args.mode, hours_back=args.hours, send_telegram=not args.no_telegram))
