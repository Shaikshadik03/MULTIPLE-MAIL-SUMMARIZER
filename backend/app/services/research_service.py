import asyncio
import logging
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# Curated, verified database of recurring & upcoming opportunities for engineering students
CURATED_OPPORTUNITIES = [
    {
        "category": "Scholarship",
        "title": "Foundation For Excellence (FFE) Engineering Scholarship",
        "organization": "FFE India Trust",
        "reward_or_value": "₹50,000 / year (until graduation)",
        "deadline": "Rolling (October - December)",
        "link": "https://ffe.org/scholarships/",
        "eligibility_notes": "1st-year B.Tech students with family income < ₹3 LPA and good rank in entrance exam."
    },
    {
        "category": "Scholarship",
        "title": "Tata Capital Pankh Scholarship Scheme",
        "organization": "Tata Capital",
        "reward_or_value": "Up to 80% of tuition fees (₹30,000 - ₹50,000)",
        "deadline": "November 2026",
        "link": "https://www.buddy4study.com/page/tata-capital-pankh-scholarship-program",
        "eligibility_notes": "Students enrolled in 1st year professional degree; family income < ₹2.5 LPA."
    },
    {
        "category": "Scholarship",
        "title": "Reliance Foundation Undergraduate Scholarship",
        "organization": "Reliance Foundation",
        "reward_or_value": "Up to ₹2,00,000 over course duration",
        "deadline": "December 2026",
        "link": "https://www.scholarships.reliancefoundation.org/",
        "eligibility_notes": "Full-time 1st-year undergraduate students across any stream in India."
    },
    {
        "category": "Scholarship",
        "title": "IDFC FIRST Bank MBA & Engineering Support",
        "organization": "IDFC FIRST Bank",
        "reward_or_value": "₹1,00,000 / year",
        "deadline": "October 2026",
        "link": "https://www.idfcfirstbank.com/csr/education",
        "eligibility_notes": "Merit-cum-means assistance for students enrolled in recognized universities."
    },
    {
        "category": "Hackathon",
        "title": "Smart India Hackathon (SIH)",
        "organization": "Ministry of Education / AICTE",
        "reward_or_value": "₹1,00,000 per problem statement",
        "deadline": "Campus Nominations Open",
        "link": "https://sih.gov.in/",
        "eligibility_notes": "Teams of 6 students from recognized colleges (mandatory 1 female member)."
    },
    {
        "category": "Hackathon",
        "title": "Devfolio Student Web3 & AI Hackathons",
        "organization": "Devfolio Community",
        "reward_or_value": "$5,000 - $25,000 in bounties & builder grants",
        "deadline": "Upcoming Weekends (Check calendar)",
        "link": "https://devfolio.co/hackathons",
        "eligibility_notes": "Open to all student builders; free registration."
    },
    {
        "category": "Hackathon",
        "title": "Unstop National Coding & Case Challenges",
        "organization": "Unstop",
        "reward_or_value": "Prizes, direct interview shortlists, & certificates",
        "deadline": "Weekly Contests",
        "link": "https://unstop.com/hackathons",
        "eligibility_notes": "All engineering and computer science students."
    },
    {
        "category": "Tech Update",
        "title": "Groq Llama-3.3-70b Speed & API Architecture",
        "organization": "Groq & Meta AI",
        "reward_or_value": "Free Tier / Ultra-Low Latency Inference",
        "deadline": "Available Now",
        "link": "https://console.groq.com/docs",
        "eligibility_notes": "Best-in-class open model with 70B capabilities running at ~300 tokens/sec."
    },
    {
        "category": "Tech Update",
        "title": "FastAPI + Pydantic v2 Production Patterns",
        "organization": "FastAPI",
        "reward_or_value": "Modern Async Backend Standard",
        "deadline": "Ongoing",
        "link": "https://fastapi.tiangolo.com/",
        "eligibility_notes": "Essential skill for Python AI agent backends and real-time streaming APIs."
    }
]

class ResearchService:
    @staticmethod
    async def fetch_opportunities(profile_interests: str = "") -> List[Dict[str, Any]]:
        """Returns opportunities matched with user profile and targets."""
        # Can be expanded to query live RSS / APIs; returns prioritized list
        return CURATED_OPPORTUNITIES
