from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.core.database import get_db
from backend.app.core.crypto import encrypt_password
from backend.app.models.db_models import UserInbox, DailyBriefing, UserProfile
from backend.app.services.research_service import CURATED_OPPORTUNITIES

router = APIRouter(prefix="/demo", tags=["Demo"])

@router.post("/load")
def load_demo_data(db: Session = Depends(get_db)):
    """Loads realistic sample inboxes and a rich executive briefing for instant preview."""
    # 1. Clear existing demo inboxes
    db.query(UserInbox).delete()
    db.query(DailyBriefing).delete()
    db.commit()

    # 2. Add 3 realistic inboxes
    demo_inboxes = [
        UserInbox(
            account_label="College",
            email_address="arsha.cse@university.edu",
            encrypted_app_password=encrypt_password("demo-pwd-college"),
            is_active=True,
            last_status="Connected (Demo)",
            last_synced_at=datetime.utcnow()
        ),
        UserInbox(
            account_label="Projects",
            email_address="arsha.builds@gmail.com",
            encrypted_app_password=encrypt_password("demo-pwd-projects"),
            is_active=True,
            last_status="Connected (Demo)",
            last_synced_at=datetime.utcnow()
        ),
        UserInbox(
            account_label="Career",
            email_address="arsha.dev@gmail.com",
            encrypted_app_password=encrypt_password("demo-pwd-career"),
            is_active=True,
            last_status="Connected (Demo)",
            last_synced_at=datetime.utcnow()
        )
    ]
    for ib in demo_inboxes:
        db.add(ib)
    db.commit()

    # 3. Create a realistic executive briefing
    structured_data = {
        "headline": "3 inboxes scanned • 52 noise emails stripped • 3 urgent replies required today",
        "inbox_items": [
            {
                "account": "College",
                "sender": "Dr. Ramanathan (Dept. Head)",
                "subject": "URGENT: Final Submission for DBMS Lab Project Portal",
                "summary": "Project submission portal closes strictly at 5:00 PM today; no extensions will be granted.",
                "action_required": "Push GitHub repository link and PDF report to the college portal before 5:00 PM.",
                "urgency": "High",
                "deadline": "Today, 5:00 PM"
            },
            {
                "account": "Projects",
                "sender": "Siddharth (Hackathon Team)",
                "subject": "Smart India Hackathon PPT & Video Link Confirmation",
                "summary": "Team needs the architecture diagram and 2-minute demo loom video link to complete team application.",
                "action_required": "Review slide 4 system diagram and reply with approved link.",
                "urgency": "High",
                "deadline": "Tonight, 9:00 PM"
            },
            {
                "account": "Career",
                "sender": "Ananya Sharma (Talent Acquisition)",
                "subject": "Interview Invitation: SDE Intern - Backend / AI Systems",
                "summary": "Shortlisted for Round 1 technical interview (45 mins covering DSA and Python backend).",
                "action_required": "Reply with available time slots for Wednesday or Thursday.",
                "urgency": "Medium",
                "deadline": "Tomorrow, 12:00 PM"
            }
        ],
        "top_opportunities": CURATED_OPPORTUNITIES[:4],
        "daily_technical_drill": {
            "topic": "Python Async Event Loops & Non-Blocking IMAP",
            "question_or_insight": "Why should network I/O libraries without native async support (like imaplib) be wrapped in asyncio.to_thread?",
            "quick_solution_hint": "Because blocking socket calls halt the entire async event loop, freezing all concurrent user requests until the network socket returns."
        },
        "top_action_for_tomorrow": "Submit DBMS Lab Project on college portal before 5 PM, then lock in interview time slot."
    }

    markdown_content = """🌅 **DAILY EXECUTIVE BRIEFING — MORNING**
*3 inboxes scanned • 52 noise emails stripped • 3 urgent replies required today*

---
### 📬 Inbox Action Items
- 🔴 [HIGH] **[College]** URGENT: Final Submission for DBMS Lab Project Portal
  - **From**: Dr. Ramanathan (Dept. Head)
  - **Action**: Push GitHub repository link and PDF report to the college portal before 5:00 PM.
  - **Deadline**: `Today, 5:00 PM`

- 🔴 [HIGH] **[Projects]** Smart India Hackathon PPT & Video Link Confirmation
  - **From**: Siddharth (Hackathon Team)
  - **Action**: Review slide 4 system diagram and reply with approved link.
  - **Deadline**: `Tonight, 9:00 PM`

- 🟡 [MED] **[Career]** Interview Invitation: SDE Intern - Backend / AI Systems
  - **From**: Ananya Sharma (Talent Acquisition)
  - **Action**: Reply with available time slots for Wednesday or Thursday.
  - **Deadline**: `Tomorrow, 12:00 PM`

---
### 🎯 Opportunity Radar
- **[Scholarship] Foundation For Excellence (FFE) Engineering Scholarship**
  - **Value**: ₹50,000 / year | **Deadline**: `Rolling (Oct - Dec)`
  - **Eligibility**: 1st-year B.Tech students with family income < ₹3 LPA and good rank.
  - **Link**: [https://ffe.org/scholarships/](https://ffe.org/scholarships/)

- **[Hackathon] Smart India Hackathon (SIH)**
  - **Value**: ₹1,00,000 per problem statement | **Deadline**: `Campus Nominations Open`
  - **Eligibility**: Teams of 6 students from recognized colleges.
  - **Link**: [https://sih.gov.in/](https://sih.gov.in/)

- **[Scholarship] Tata Capital Pankh Scholarship Scheme**
  - **Value**: Up to ₹50,000 | **Deadline**: `November 2026`
  - **Eligibility**: 1st year professional degree; family income < ₹2.5 LPA.
  - **Link**: [https://www.buddy4study.com/page/tata-capital-pankh-scholarship-program](https://www.buddy4study.com/page/tata-capital-pankh-scholarship-program)

---
### 💡 Daily Technical Drill: Python Async Event Loops & Non-Blocking IMAP
> Why should network I/O libraries without native async support (like imaplib) be wrapped in asyncio.to_thread?
**Takeaway:** Because blocking socket calls halt the entire async event loop, freezing all concurrent user requests until the network socket returns.

---
🎯 **Target #1 Action:** Submit DBMS Lab Project on college portal before 5 PM, then lock in interview time slot.
"""

    demo_briefing = DailyBriefing(
        briefing_type="morning",
        briefing_date=datetime.now().strftime("%Y-%m-%d"),
        headline=structured_data["headline"],
        markdown_content=markdown_content,
        structured_data=structured_data,
        emails_scanned_count=55,
        emails_flagged_count=3,
        opportunities_count=4
    )
    db.add(demo_briefing)
    db.commit()
    db.refresh(demo_briefing)

    return {"message": "Demo data loaded successfully!", "briefing": demo_briefing}

@router.post("/clear")
def clear_demo_data(db: Session = Depends(get_db)):
    """Clears all data so the user can start completely fresh with their real accounts."""
    db.query(UserInbox).delete()
    db.query(DailyBriefing).delete()
    db.commit()
    return {"message": "All data cleared successfully."}
