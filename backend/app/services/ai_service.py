import json
import logging
from typing import List, Dict, Any, Tuple
from groq import Groq
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an elite, highly concise AI Executive Assistant for an ambitious student engineer and builder.
Your job is to read triaged emails across all connected inboxes (College, Personal, Projects, Freelance) along with external student opportunities (scholarships, hackathons, tech radar).

Filter out any remaining noise. Give zero fluff. Focus strictly on action items, critical deadlines, and high-value opportunities.

Always return a valid JSON object matching this schema:
{
  "headline": "Short punchy 1-line status (e.g. '3 inboxes scanned • 2 urgent replies needed • FFE Scholarship closing')",
  "inbox_items": [
    {
      "account": "College / Projects / Personal",
      "sender": "Sender name",
      "subject": "Email subject",
      "summary": "1-sentence summary of what this is about",
      "action_required": "Concrete next step (e.g. 'Submit assignment 3 before 5 PM', 'Reply to client regarding API key')",
      "urgency": "High" | "Medium" | "Low",
      "deadline": "Deadline if mentioned, or null"
    }
  ],
  "top_opportunities": [
    {
      "category": "Scholarship" | "Hackathon" | "Tech Update",
      "title": "Title of opportunity",
      "reward_or_value": "Grant or prize amount",
      "deadline": "Deadline",
      "link": "URL",
      "eligibility_notes": "Quick eligibility criteria"
    }
  ],
  "daily_technical_drill": {
    "topic": "Concept title (DSA / System / AI)",
    "question_or_insight": "1 punchy interview question or architectural insight",
    "quick_solution_hint": "Key takeaway in 1 sentence"
  },
  "top_action_for_tomorrow": "The single most important non-negotiable action to execute today/tomorrow."
}
"""

def generate_heuristic_briefing(emails: List[Dict[str, Any]], opportunities: List[Dict[str, Any]], profile_name: str) -> Dict[str, Any]:
    """Fallback generator when Groq API key is not configured or offline."""
    inbox_items = []
    for em in emails[:10]:
        subj_lower = em.get("subject", "").lower()
        urgency = "High" if any(k in subj_lower for k in ["urgent", "deadline", "important", "action required", "exam", "fee"]) else "Medium"
        inbox_items.append({
            "account": em.get("account_label", "Inbox"),
            "sender": em.get("sender", "Unknown"),
            "subject": em.get("subject", "No Subject"),
            "summary": em.get("snippet", "")[:120] + "...",
            "action_required": "Review email and reply if necessary." if urgency == "High" else "Review information.",
            "urgency": urgency,
            "deadline": "Check email for date" if urgency == "High" else None
        })

    return {
        "headline": f"{len(emails)} actionable emails across inboxes • {len(opportunities)} opportunities active",
        "inbox_items": inbox_items,
        "top_opportunities": opportunities[:4],
        "daily_technical_drill": {
            "topic": "Async I/O in Python & Event Loops",
            "question_or_insight": "Why does asyncio.to_thread prevent blocking the FastAPI event loop during IMAP SSL operations?",
            "quick_solution_hint": "Because IMAP socket operations are synchronous C-extensions in python's imaplib; delegating them to a thread pool allows FastAPI to handle concurrent user requests without latency spikes."
        },
        "top_action_for_tomorrow": "Clear urgent college & project emails, then review the top scholarship/hackathon deadlines."
    }

def format_markdown_briefing(data: Dict[str, Any], briefing_type: str = "Morning") -> str:
    """Renders briefing data into clean, readable GitHub/Telegram Markdown."""
    icon = "🌅" if "morning" in briefing_type.lower() else ("🌙" if "night" in briefing_type.lower() else "⚡")
    lines = [
        f"{icon} **DAILY EXECUTIVE BRIEFING — {briefing_type.upper()}**",
        f"*{data.get('headline', 'Zero noise, pure clarity.')}*",
        "",
        "---",
        "### 📬 Inbox Action Items",
    ]

    inbox_items = data.get("inbox_items", [])
    if not inbox_items:
        lines.append("✅ **All inboxes clear!** No urgent action items or unaddressed flags.")
    else:
        for item in inbox_items:
            urg_badge = "🔴 [HIGH]" if item.get("urgency") == "High" else "🟡 [MED]"
            lines.append(f"- {urg_badge} **[{item.get('account')}]** {item.get('subject')}")
            lines.append(f"  - **From**: {item.get('sender')}")
            lines.append(f"  - **Action**: {item.get('action_required')}")
            if item.get("deadline"):
                lines.append(f"  - **Deadline**: `{item.get('deadline')}`")
            lines.append("")

    lines.extend([
        "---",
        "### 🎯 Opportunity Radar",
    ])
    opps = data.get("top_opportunities", [])
    if not opps:
        lines.append("No new opportunities matching profile today.")
    else:
        for opp in opps:
            lines.append(f"- **[{opp.get('category')}] {opp.get('title')}**")
            lines.append(f"  - **Value**: {opp.get('reward_or_value')} | **Deadline**: `{opp.get('deadline')}`")
            lines.append(f"  - **Eligibility**: {opp.get('eligibility_notes')}")
            lines.append(f"  - **Link**: [{opp.get('link')}]({opp.get('link')})")
            lines.append("")

    drill = data.get("daily_technical_drill")
    if drill:
        lines.extend([
            "---",
            f"### 💡 Daily Technical Drill: {drill.get('topic', '')}",
            f"> {drill.get('question_or_insight', '')}",
            f"**Takeaway:** {drill.get('quick_solution_hint', '')}",
            ""
        ])

    top_act = data.get("top_action_for_tomorrow")
    if top_act:
        lines.extend([
            "---",
            f"🎯 **Target #1 Action:** {top_act}",
            ""
        ])

    return "\n".join(lines)

class AIService:
    @staticmethod
    def generate_briefing(
        emails: List[Dict[str, Any]],
        opportunities: List[Dict[str, Any]],
        profile_name: str = "Student",
        profile_interests: str = "",
        briefing_type: str = "Morning",
        custom_groq_key: str = None
    ) -> Tuple[Dict[str, Any], str]:
        """Synthesizes structured briefing using Groq LLM, with graceful fallback."""
        api_key = custom_groq_key or settings.GROQ_API_KEY
        
        # If no valid API key, use intelligent heuristic generator
        if not api_key:
            logger.info("No Groq API key configured; using heuristic briefing generator.")
            structured = generate_heuristic_briefing(emails, opportunities, profile_name)
            md = format_markdown_briefing(structured, briefing_type)
            return structured, md

        try:
            client = Groq(api_key=api_key)
            prompt_content = f"""
Student Profile:
Name: {profile_name}
Interests & Academic Stage: {profile_interests or '1st-year B.Tech CSE'}
Briefing Type: {briefing_type}

Filtered Emails Across Inboxes:
{json.dumps(emails, indent=2)}

Available Opportunities & Tech Signals:
{json.dumps(opportunities, indent=2)}

Synthesize the briefing JSON now.
"""
            completion = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt_content}
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=2500
            )

            raw_resp = completion.choices[0].message.content
            structured = json.loads(raw_resp)
            md = format_markdown_briefing(structured, briefing_type)
            return structured, md

        except Exception as e:
            logger.warning(f"Groq API synthesis encountered error: {e}. Falling back to heuristic briefing.")
            structured = generate_heuristic_briefing(emails, opportunities, profile_name)
            md = format_markdown_briefing(structured, briefing_type)
            return structured, md
